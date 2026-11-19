"""Run resumable CharLib benchmark cells inside the pinned container."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib

from libertydiff.reader import read_library
from .validate import kit_root


CELL_INFO = {
    "inv_1": (["A"], "Y", "!A"),
    "inv_2": (["A"], "Y", "!A"),
    "buf_1": (["A"], "X", "A"),
    "nand2_1": (["A", "B"], "Y", "!(A&B)"),
    "nand3_1": (["A", "B", "C"], "Y", "!(A&B&C)"),
    "nor2_1": (["A", "B"], "Y", "!(A|B)"),
    "nor3_1": (["A", "B", "C"], "Y", "!(A|B|C)"),
    "and2_1": (["A", "B"], "X", "A&B"),
    "or2_1": (["A", "B"], "X", "A|B"),
    "xor2_1": (["A", "B"], "X", "A^B"),
}


def full_cell_name(kit: str, cell: str) -> str:
    return ("sky130_fd_sc_hd__" if kit == "sky130_fd_sc_hd" else "sg13g2_") + cell


def fetch_kit(name: str, definition: dict, pdk_root: Path) -> None:
    root = kit_root(definition, pdk_root)
    if (root / definition["foundry"]).exists() and (root / definition["netlist"]).exists():
        return
    pdk_root.mkdir(exist_ok=True)
    family = "sky130A" if name == "sky130_fd_sc_hd" else "ihp-sg13g2"
    libraries = ["sky130_fd_sc_hd", "sky130_fd_pr"] if name == "sky130_fd_sc_hd" else ["sg13g2_stdcell", "sg13g2_pr"]
    command = ["uv", "tool", "run", "--from", "ciel", "ciel", "fetch",
               "--pdk-root", str(pdk_root), "--pdk-family", family]
    for library in libraries:
        command += ["-l", library]
    command.append(definition["version"])
    subprocess.run(command, check=True, timeout=1800)


def first_table(library, cell: str, table_name: str):
    return next(table for table in library.cells[cell] if table.name == table_name)


def grid(library, cell: str) -> tuple[list[float], list[float]]:
    table = first_table(library, cell, "cell_rise")
    axes = {axis.name: list(axis.values) for axis in table.axes}
    return axes["input_net_transition"], axes["total_output_net_capacitance"]


def write_config(kit: str, definition: dict, cell: str, foundry, path: Path) -> None:
    full_name = full_cell_name(kit, cell)
    inputs, output, function = CELL_INFO[cell]
    slews, loads = grid(foundry, full_name)
    if kit == "sky130_fd_sc_hd":
        models = "/work/work/bench-models/sky130_fd_sc_hd.spice"
        nodes = """        primary_ground: {name: VGND, voltage: 0}
        pwell: {name: VNB, voltage: 0}
        nwell: {name: VPB, voltage: 1.8}"""
    else:
        models = "/work/work/bench-models/sg13g2_stdcell.spice"
        nodes = "        primary_ground: {name: VSS, voltage: 0}"
    power_name = "VPWR" if kit == "sky130_fd_sc_hd" else "VDD"
    if definition["netlist"].startswith("/pdk/") or definition["netlist"].startswith("/work/"):
        netlist = definition["netlist"]
    elif definition["netlist"].startswith("/"):
        netlist = f"/work{definition['netlist']}"
    else:
        netlist = f"/pdk/{definition['netlist']}"
    text = f"""settings:
    lib_name: {full_name}_benchmark
    temperature: {definition['temperature']}
    simulation:
        backend: ngspice-shared
        combinational_dynamic_power_procedure: null
    named_nodes:
        primary_power: {{name: {power_name}, voltage: {definition['voltage']}}}
{nodes}
    logic_thresholds: {{low: 0.2, high: 0.8, rising: 0.5, falling: 0.5}}
    cell_defaults:
        netlist: {netlist}
        models: [{models}]
        data_slews: [{', '.join(f'{v:.10g}' for v in slews)}]
        loads: [{', '.join(f'{v:.10g}' for v in loads)}]
cells:
    {full_name}:
        inputs: [{', '.join(inputs)}]
        outputs: ['{output}']
        functions: [{output}={function}]
"""
    path.write_text(text)


def prepare_models(repo: Path, pdk_root: Path, definition: dict, kit: str) -> None:
    target_dir = repo / "work" / "bench-models"
    target_dir.mkdir(parents=True, exist_ok=True)
    if kit == "sky130_fd_sc_hd":
        root = kit_root(definition, pdk_root)
        primitive = root / "sky130A/libs.ref/sky130_fd_pr/spice"
        (target_dir / "sky130_fd_sc_hd.spice").write_text("""* Typical models required by the benchmark cells
.param mc_mm_switch=0 mc_pr_switch=0
.option ngbehavior=ps scale=1e-6
.include "/pdk/sky130A/libs.ref/sky130_fd_pr/spice/sky130_fd_pr__nfet_01v8__tt.pm3.spice"
.include "/pdk/sky130A/libs.ref/sky130_fd_pr/spice/sky130_fd_pr__nfet_01v8__mismatch.corner.spice"
.include "/pdk/sky130A/libs.ref/sky130_fd_pr/spice/sky130_fd_pr__pfet_01v8_hvt__tt.pm3.spice"
.include "/pdk/sky130A/libs.ref/sky130_fd_pr/spice/sky130_fd_pr__pfet_01v8_hvt__mismatch.corner.spice"
""")
    else:
        (target_dir / "sg13g2_stdcell.spice").write_text(
            f'.lib "/pdk/{definition["models"]}" {definition["model_section"]}\n'
        )
        init_dir = repo / "work" / "m3c-ihp-init"
        init_dir.mkdir(parents=True, exist_ok=True)
        osdi_dir = repo / "work" / "m3c-osdi"
        osdi_dir.mkdir(parents=True, exist_ok=True)
        root = kit_root(definition, pdk_root)
        for model in ["psp103", "psp103_nqs"]:
            output = osdi_dir / f"{model}.osdi"
            source = root / f"ihp-sg13g2/libs.tech/verilog-a/psp103/{model}.va"
            if not output.exists():
                subprocess.run([
                    "docker", "run", "--rm", "-v", f"{repo}:/work", "-v", f"{root}:/pdk",
                    "cellchar-openvaf:latest", "/work/.tools/openvaf/openvaf-r",
                    "-o", f"/work/work/m3c-osdi/{model}.osdi",
                    f"/pdk/ihp-sg13g2/libs.tech/verilog-a/psp103/{model}.va",
                ], check=True, timeout=600)
        (init_dir / ".spiceinit").write_text(
            "setcs sourcepath = ( $sourcepath /pdk/ihp-sg13g2/libs.tech/ngspice/models /pdk/ihp-sg13g2/libs.ref/sg13g2_stdcell/spice )\n"
            "osdi /work/work/m3c-osdi/psp103.osdi\n"
            "osdi /work/work/m3c-osdi/psp103_nqs.osdi\n"
        )


def run_cell(kit: str, definition: dict, cell: str, repo: Path, pdk_root: Path,
             image: str, jobs: int) -> dict:
    started = datetime.now(timezone.utc)
    output_dir = repo / "work" / "benchmark" / kit
    output_dir.mkdir(parents=True, exist_ok=True)
    lib_path = output_dir / f"{cell}.lib"
    record_path = output_dir / f"{cell}.json"
    if lib_path.exists() and record_path.exists():
        record = json.loads(record_path.read_text())
        if record.get("status") == "finished" and record.get("netlist") == definition["netlist"]:
            return {**record, "resumed": True}
    root = kit_root(definition, pdk_root)
    foundry = read_library(root / definition["foundry"])
    config = output_dir / f"{cell}.yml"
    write_config(kit, definition, cell, foundry, config)
    log_path = output_dir / f"{cell}.log"
    begin = time.monotonic()
    container_name = f"cellchar-{kit}-{cell}"
    command = [
        "docker", "run", "--rm", "--init", "--name", container_name,
        "--cpus", "12", "-e", "OMP_NUM_THREADS=1",
        "-v", f"{repo}:/work",
        "-v", f"{root}:/pdk",
        "-w", "/work/work/m3c-ihp-init" if kit != "sky130_fd_sc_hd" else "/work",
        image,
        "charlib", "run", f"/work/work/benchmark/{kit}/{cell}.yml",
        "--output", f"/work/work/benchmark/{kit}/{cell}.lib", "-j", str(jobs),
    ]
    with log_path.open("w") as log:
        try:
            result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, timeout=10800)
            returncode = result.returncode
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "stop", container_name], check=False, timeout=30)
            returncode = 124
    status = "finished" if returncode == 0 and lib_path.exists() else "failed"
    record = {
        "kit": kit, "cell": cell, "status": status, "returncode": returncode,
        "netlist": definition["netlist"],
        "started": started.isoformat(), "wall_seconds": time.monotonic() - begin,
        "image": image, "command": command, "log": str(log_path.relative_to(repo)),
    }
    record_path.write_text(json.dumps(record, indent=2))
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", required=True)
    parser.add_argument("--cells", nargs="+")
    parser.add_argument("--jobs", type=int, default=8)
    parser.add_argument("--image", default="cellchar-bench:m6")
    parser.add_argument("--definition", type=Path, default=Path("bench/benchmark.toml"))
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[1]
    definitions = tomllib.loads(args.definition.read_text())
    if args.kit not in definitions:
        raise SystemExit(f"Unknown kit: {args.kit}")
    definition = definitions[args.kit]
    pdk_root = repo / "pdk"
    fetch_kit(args.kit, definition, pdk_root)
    prepare_models(repo, pdk_root, definition, args.kit)
    cells = args.cells or definition["cells"]
    unknown = set(cells) - set(definition["cells"])
    if unknown:
        raise SystemExit(f"Unknown cells: {sorted(unknown)}")
    results = []
    for cell in cells:
        record = run_cell(args.kit, definition, cell, repo, pdk_root, args.image, args.jobs)
        results.append(record)
        print(f"{args.kit} {cell}: {record['status']} ({record['wall_seconds']:.3f} s){' resumed' if record.get('resumed') else ''}")
    if any(record["status"] != "finished" for record in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
