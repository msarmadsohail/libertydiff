# libertydiff

Compare two Liberty (`.lib`) timing files point by point.

The comparison tool is tested, and the benchmark harness and result tables are included. SkyWater has results for 10 of 10 cells; IHP has results for 2 of 10 cells, with the remaining cells explicitly marked unfinished or not run.

## What it does

Given a generated Liberty file and a reference one, `libertydiff`:

- matches cells, timing arcs and tables between the two files;
- aligns table axes by variable name, not by position, so a table written load-first compares correctly against one written transition-first;
- reports every point: the value in each file, the percentage difference, and the absolute difference in picoseconds;
- lists points that exist in only one file instead of dropping them;
- summarises median and worst difference per cell and per table, always with the number of points compared.

It does not say which file is right. It measures differences.

## Install

Python 3.10 or newer. No dependencies outside the standard library.

```sh
git clone https://github.com/msarmadsohail/libertydiff.git
cd libertydiff
pip install -e .
```

## Use

```sh
# median and worst difference per cell and table
python -m libertydiff compare generated.lib reference.lib --summary

# one cell, every point written to a CSV file
python -m libertydiff compare generated.lib reference.lib --cells sky130_fd_sc_hd__inv_1 --csv points.csv
```

| Option | Meaning |
|---|---|
| `--cells A B ...` | compare only the named cells |
| `--summary` | print median and worst per cell and table |
| `--csv FILE` | write one row per point |
| `--json FILE` | write the differences and the summary as JSON |
| `--min-abs PS` | report separately the points whose absolute difference is below this many picoseconds |

`--min-abs` exists because a large percentage of a near-zero delay is not a meaningful error. Percentage and picosecond figures are always given together.

## Why it exists

Comparing a characterised cell against a foundry file is easy to get wrong in ways that still produce plausible numbers. Two such mistakes happened while this project was taking its first measurements:

- **The input transition was applied as the full ramp time.** The foundry tables define it as the 20%-to-80% time, so the full linear ramp lasts the table value divided by 0.6. Getting this wrong made one inverter point look 20% off when it was 9% off.
- **A table was read with its axes in the wrong order.** One tool writes load first and transition second. Reading it the other way round produced a median error of 53% and a worst case of 6795%, none of it real.

The tool handles the second case by construction. The first is a property of the test bench, and the benchmark states its ramp definition explicitly.

## Benchmark reproduction

With Docker and Python installed:

```sh
docker build -f docker/Dockerfile -t cellchar-bench:m6 .
python -m bench.run --kit sky130_fd_sc_hd --cells inv_1 --jobs 8
python -m bench.report
```

The benchmark definition and pinned versions are in `bench/benchmark.toml` and `docker/Dockerfile`. Generated Liberty files, logs and run records stay under `work/`; difference tables are under `results/`. Finished cells resume without rerunning. Containers use `--init`, deterministic names, a 12-CPU cap and one OpenMP thread; a timeout stops the named container.

## Headline results

Generated with CharLib running ngspice 44.2 at each kit's typical corner, compared against the foundry Liberty file shipped with the kit. Delay and transition tables. These are differences, not findings that either side is wrong.

| Kit and cell | Netlist | Points | Unmatched | Median absolute difference | Worst absolute difference | Source |
|---|---|---:|---:|---:|---:|---|
| SkyWater `inv_1` | schematic | 196 | 0 | 14.5941% / 20.5034 ps | 405.277% / 229.335 ps | [CSV](results/sky130_fd_sc_hd-inv_1-schematic.csv) |
| SkyWater `inv_1` | extracted | 196 | 0 | 14.6039% / 24.5942 ps | 260.480% / 235.390 ps | [CSV](results/sky130_fd_sc_hd-inv_1-extracted.csv) |
| SkyWater `nand2_1` | schematic | 392 | 0 | 9.30062% / 13.4552 ps | 284.899% / 163.884 ps | [CSV](results/sky130_fd_sc_hd-nand2_1-schematic.csv) |
| IHP `sg13g2_inv_1` | supplied schematic | 196 | 0 | 4.65003% / 15.2825 ps | 64.5966% / 240.681 ps | [CSV](results/sg13g2_stdcell-inv_1-schematic.csv) |
| IHP `sg13g2_nand2_1` | supplied schematic | 392 | 0 | 3.50945% / 13.5150 ps | 82.0697% / 256.866 ps | [CSV](results/sg13g2_stdcell-nand2_1-schematic.csv) |

SkyWater has complete results for **10 of 10 cells**, with **3,724 schematic points and 3,724 extracted points**, zero unmatched. See [the full table](results/sky130_fd_sc_hd.md).

IHP has complete results for **2 of 10 cells**, with **588 points**, zero unmatched. `inv_2`, `buf_1` and `nor2_1` did not finish within three hours on this machine; the other five cells were not run because of runtime. See [the full table](results/sg13g2_stdcell.md).

An independent hand-written ngspice bench agrees with CharLib within **1 ps median difference per table** on the SkyWater extracted inverter, over **196 of 196 points**. The IHP hand-bench medians are 0.491–2.380 ps per table over **196 of 196 points**. Details: [cross-check](results/crosscheck.md).

How to read this:

- The two methods agree with each other and both differ from the foundry file, so the difference is unlikely to come from the characterisation method.
- In picoseconds the two kits look alike; the percentage is larger on the SkyWater inverter.
- The largest percentages are at the smallest load with the slowest input, where the delay itself is close to zero.
- Nothing here separates the effect of the transistor models from the effect of how each foundry file was produced.

## What this does not show

- Three cells is three cells. No statement is made about a whole library.
- Sequential cells, setup and hold times, power tables and the CCS model are not covered.
- How the foundry files were produced is not known.
- ngspice is the only simulator used.
- Nothing is compared with measured silicon.

## Tests

```sh
pip install -e ".[test]"
pytest
```

The tests use small fixtures and need no chip kit.

## Licence

Apache-2.0. See `LICENSE` and `docs/third-party.md`.

CharLib, ngspice, Magic and the chip kits are separate projects under their own licences. They are used as external tools and data, and none of them is included in this repository.
