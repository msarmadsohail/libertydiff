"""Write per-point and per-cell/table benchmark results."""

import argparse
import csv
import json
from pathlib import Path
try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib

from libertydiff.diff import compare_paths, summary_text, write_csv
from .validate import kit_root


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--definition", type=Path, default=Path("bench/benchmark.toml"))
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[1]
    definitions = tomllib.loads(args.definition.read_text())
    results_dir = repo / "results"
    results_dir.mkdir(exist_ok=True)
    for kit, definition in definitions.items():
        root = kit_root(definition, repo / "pdk")
        foundry = root / definition["foundry"]
        rows = []
        markdown = [f"# {kit} benchmark", "",
                    "| Cell | Netlist | Table | Compared | Unmatched | Median % | Worst % | Median ps | Worst ps |",
                    "|---|---|---|---:|---:|---:|---:|---:|---:|"]
        for cell in definition["cells"]:
            variants = [("schematic", repo / "work" / "benchmark" / kit / f"{cell}-schematic.lib")]
            if kit == "sky130_fd_sc_hd":
                variants.append(("extracted", repo / "work" / "benchmark" / kit / f"{cell}.lib"))
            for netlist_kind, generated in variants:
                if netlist_kind == "schematic" and not generated.exists():
                    generated = repo / "work" / "benchmark" / kit / f"{cell}.lib"
                record_path = generated.with_suffix(".json")
                if not record_path.exists():
                    markdown.append(f"| {cell} | {netlist_kind} | all | 0 | 0 | not run | not run | not run | not run |")
                    continue
                record = json.loads(record_path.read_text())
                if not generated.exists() and record.get("status") == "finished":
                    raise FileNotFoundError(f"Finished record has no Liberty file: {generated}")
                if record.get("status") != "finished":
                    outcome = "not finished within 3 hours" if record.get("returncode") == 124 else "failed"
                    markdown.append(f"| {cell} | {netlist_kind} | all | 0 | 0 | {outcome} | {outcome} | {outcome} | {outcome} |")
                    continue
                full_name = ("sky130_fd_sc_hd__" if kit == "sky130_fd_sc_hd" else "sg13g2_") + cell
                comparison = compare_paths(generated, foundry, cells=[full_name])
                point_csv = results_dir / f"{kit}-{cell}-{netlist_kind}.csv"
                write_csv(comparison, point_csv)
                with point_csv.open(newline="", encoding="utf-8") as stream:
                    for row in csv.DictReader(stream):
                        row["kit"] = kit
                        row["benchmark_cell"] = cell
                        row["netlist"] = netlist_kind
                        rows.append(row)
                for summary in comparison.summary():
                    median_pct = "n/a" if summary.median_percentage is None else f"{summary.median_percentage:.6f}%"
                    worst_pct = "n/a" if summary.worst_percentage is None else f"{summary.worst_percentage:.6f}%"
                    markdown.append(f"| {cell} | {netlist_kind} | {summary.table} | {summary.points_compared} | {summary.points_unmatched} | {median_pct} | {worst_pct} | {summary.median_absolute_ps:.6f} | {summary.worst_absolute_ps:.6f} |")
        combined = results_dir / f"{kit}.csv"
        fields = ["kit", "benchmark_cell", "netlist", "cell", "arc", "table", "axes", "value_a", "value_b",
                  "percentage_difference", "absolute_difference_ps"]
        with combined.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        (results_dir / f"{kit}.md").write_text("\n".join(markdown) + "\n")
        print(f"{kit}: {len(rows)} compared points; {combined} and {results_dir / f'{kit}.md'}")


if __name__ == "__main__":
    main()
