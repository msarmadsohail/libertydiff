"""Independent ngspice hand bench for one inverter's full timing grid."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import subprocess
try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib

from libertydiff.reader import read_library
from .run import full_cell_name, grid
from .validate import kit_root


def deck_text(kit: str, definition: dict, slew: float, load: float) -> str:
    full = slew / 0.6
    end = max(12.0, 4 + 4 * full + 40 * load)
    if kit == "sky130_fd_sc_hd":
        includes = """.param mc_mm_switch=0 mc_pr_switch=0
.include "/pdk/sky130A/libs.ref/sky130_fd_pr/spice/sky130_fd_pr__nfet_01v8__tt.pm3.spice"
.include "/pdk/sky130A/libs.ref/sky130_fd_pr/spice/sky130_fd_pr__nfet_01v8__mismatch.corner.spice"
.include "/pdk/sky130A/libs.ref/sky130_fd_pr/spice/sky130_fd_pr__pfet_01v8_hvt__tt.pm3.spice"
.include "/pdk/sky130A/libs.ref/sky130_fd_pr/spice/sky130_fd_pr__pfet_01v8_hvt__mismatch.corner.spice"
.include "/pdk/sky130A/libs.ref/sky130_fd_sc_hd/spice/sky130_fd_sc_hd.spice"
.option ngbehavior=ps scale=1e-6
VDD VPWR 0 1.8
VNB VNB 0 0
VPB VPB 0 1.8
XINV A 0 VNB VPB VPWR Y sky130_fd_sc_hd__inv_1"""
        vdd = 1.8
    else:
        includes = """.lib "/pdk/ihp-sg13g2/libs.tech/ngspice/models/cornerMOSlv.lib" mos_tt
.include "/pdk/ihp-sg13g2/libs.ref/sg13g2_stdcell/spice/sg13g2_stdcell.spice"
VDD VDD 0 1.2
VSS VSS 0 0
XINV Y A VDD VSS sg13g2_inv_1"""
        vdd = 1.2
    return f"""Independent hand-written inverter bench
{includes}
.option autostop
.temp {definition['temperature']}
.option autostop
.save all
CLOAD Y 0 {load:.10g}p
VIN A 0 PWL(0 0 1n 0 {1 + full:.12g}n {vdd} {3 + full + 2:.12g}n {vdd} {5 + 2 * full:.12g}n 0)
.tran 0.0001n {end:.12g}n
.meas tran t_in_rise WHEN v(A)={vdd / 2} rise=1
.meas tran t_in_fall WHEN v(A)={vdd / 2} fall=1
.meas tran t_out_fall WHEN v(Y)={vdd / 2} fall=1
.meas tran t_out_rise WHEN v(Y)={vdd / 2} rise=1
.meas tran t_out_fall_80 WHEN v(Y)={vdd * 0.8} fall=1 td=0.5n
.meas tran t_out_fall_20 WHEN v(Y)={vdd * 0.2} fall=1 td=0.5n
.meas tran t_out_rise_20 WHEN v(Y)={vdd * 0.2} rise=1 td=0.5n
.meas tran t_out_rise_80 WHEN v(Y)={vdd * 0.8} rise=1 td=0.5n
.meas tran transition_fall param='t_out_fall_20-t_out_fall_80'
.meas tran transition_rise param='t_out_rise_80-t_out_rise_20'
.meas tran delay_fall param='t_out_fall-t_in_rise'
.meas tran delay_rise param='t_out_rise-t_in_fall'
.end
"""


def run(kit: str, definition: dict, repo: Path, jobs: int) -> Path:
    root = kit_root(definition, repo / "pdk")
    cell = full_cell_name(kit, "inv_1")
    foundry = read_library(root / definition["foundry"])
    slews, loads = grid(foundry, cell)
    output = repo / "work" / "handbench" / kit
    output.mkdir(parents=True, exist_ok=True)
    points = [(row, column, slew, load) for row, slew in enumerate(slews) for column, load in enumerate(loads)]

    def simulate(point):
        row, column, slew, load = point
        stem = output / f"r{row}-c{column}"
        deck = stem.with_suffix(".cir")
        log = stem.with_suffix(".log")
        deck.write_text(deck_text(kit, definition, slew, load))
        if not log.exists() or "failed" in log.read_text():
            subprocess.run([
                "docker", "run", "--rm", "-v", f"{repo}:/work", "-v", f"{root}:/pdk",
                "-w", "/work/work/m3c-ihp-init" if kit != "sky130_fd_sc_hd" else "/work",
                "cellchar-openvaf:latest", "ngspice", "-b",
                f"/work/work/handbench/{kit}/{deck.name}", "-o", f"/work/work/handbench/{kit}/{log.name}",
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=1800)
        return log

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        logs = list(pool.map(simulate, points))
    records = []
    for (_, _, slew, load), log in zip(points, logs):
        text = log.read_text()
        for measurement, table in [("delay_fall", "cell_fall"), ("delay_rise", "cell_rise"),
                                   ("transition_fall", "fall_transition"), ("transition_rise", "rise_transition")]:
            match = re.search(rf"(?m)^{measurement}\s*=\s*([0-9.eE+-]+)", text)
            if not match:
                raise RuntimeError(f"Missing {measurement} in {log}")
            records.append({"cell": cell, "arc": "A->Y", "table": table,
                            "input_transition": slew, "load": load,
                            "value": float(match.group(1)) * 1e9})
    output_path = output / "inv_1.json"
    output_path.write_text(json.dumps(records, indent=2))
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", required=True)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--definition", type=Path, default=Path("bench/benchmark.toml"))
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[1]
    definitions = tomllib.loads(args.definition.read_text())
    path = run(args.kit, definitions[args.kit], repo, args.jobs)
    print(path)


if __name__ == "__main__":
    main()
