"""Extract benchmark cells with Magic and run CharLib on extracted netlists."""

import argparse
import json
from pathlib import Path
import re
import subprocess
try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib

from .run import run_cell
from .validate import kit_root


def extract_cell(cell: str, repo: Path, root: Path, image: str) -> Path:
    full_name = "sky130_fd_sc_hd__" + cell
    source = root / "sky130A/libs.ref/sky130_fd_sc_hd/mag" / f"{full_name}.mag"
    if not source.exists():
        raise FileNotFoundError(source)
    output_dir = repo / "work" / "extracted" / "sky130_fd_sc_hd"
    output_dir.mkdir(parents=True, exist_ok=True)
    output = output_dir / f"{cell}.spice"
    script = output_dir / f"{cell}.tcl"
    log = output_dir / f"{cell}.log"
    script.write_text(f"""drc off
load /pdk/sky130A/libs.ref/sky130_fd_sc_hd/mag/{full_name}.mag
select top cell
extract all
ext2spice lvs
ext2spice cthresh 0
ext2spice rthresh 0
ext2spice -o /work/work/extracted/sky130_fd_sc_hd/{cell}.spice
quit -noprompt
""")
    subprocess.run([
        "docker", "run", "--rm", "-v", f"{repo}:/work", "-v", f"{root}:/pdk",
        "-e", "PDK_ROOT=/pdk", "-e", "PDK=sky130A", image,
        "magic", "-dnull", "-noconsole", "-T", "/pdk/sky130A/libs.tech/magic/sky130A.tech",
        f"/work/work/extracted/sky130_fd_sc_hd/{cell}.tcl",
    ], check=True, stdout=log.open("w"), stderr=subprocess.STDOUT, timeout=600)
    text = output.read_text()
    capacitors = len(re.findall(r"(?m)^C\d+\s", text))
    if capacitors == 0:
        raise RuntimeError(f"No parasitic capacitance extracted for {cell}")
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cells", nargs="+")
    parser.add_argument("--image", default="cellchar-magic:latest")
    parser.add_argument("--charlib-image", default="cellchar-bench:m6")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[1]
    definition = tomllib.loads((repo / "bench/benchmark.toml").read_text())["sky130_fd_sc_hd"]
    root = kit_root(definition, repo / "pdk")
    cells = args.cells or definition["cells"]
    for cell in cells:
        benchmark = repo / "work" / "benchmark" / "sky130_fd_sc_hd"
        schematic_lib = benchmark / f"{cell}.lib"
        schematic_record = benchmark / f"{cell}.json"
        if schematic_lib.exists():
            backup_lib = benchmark / f"{cell}-schematic.lib"
            backup_record = benchmark / f"{cell}-schematic.json"
            if not backup_lib.exists():
                backup_lib.write_bytes(schematic_lib.read_bytes())
                backup_record.write_bytes(schematic_record.read_bytes())
        extracted = extract_cell(cell, repo, root, args.image)
        extracted_def = dict(definition)
        extracted_def["netlist"] = "/work/" + str(extracted.relative_to(repo)).replace("\\", "/")
        record = run_cell("sky130_fd_sc_hd", extracted_def, cell, repo, repo / "pdk",
                          args.charlib_image, args.jobs)
        record["netlist"] = "extracted"
        record_path = repo / "work" / "benchmark" / "sky130_fd_sc_hd" / f"{cell}.json"
        record_path.write_text(json.dumps(record, indent=2))
        print(f"{cell}: {record['status']} with extracted netlist")


if __name__ == "__main__":
    main()
