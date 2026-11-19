# Milestone 8 release candidate

## Release branch

Created local branch `release` from `main`; nothing was pushed.

The tree contains only:

- `libertydiff/`
- `bench/`
- `docker/`
- `tests/`
- `results/`
- `docs/findings.md`
- `docs/third-party.md`
- `README.md`
- `LICENSE`
- `pyproject.toml`
- `.github/workflows/`
- `.gitignore`

It does not contain `AGENTS.md`, `TASKS.md`, `PROGRESS.md`, `.github/agents/`, `.github/copilot-instructions.md`, `docs/BLUEPRINT.md`, `docs/SPEC.md`, `reports/` or `checker/`. Internal `docs/measurement-rules.md` was also removed because it is not in the allowed release list.

Verification on the release branch:

```sh
uv run --python 3.12 --with '.[test]' python -m pytest -q
```

Result: **11 tests passed in 0.30 s** on the final release tree.

## Blocked or incomplete tasks

No task was marked `BLOCKED`. The following work is incomplete by measured runtime or owner direction:

- IHP `inv_2`, `buf_1` and `nor2_1`: not finished within three hours on this machine.
- IHP `nand3_1`, `nor3_1`, `and2_1`, `or2_1` and `xor2_1`: not run because of runtime.
- Task 7.4 third kit and task 7.5 second corners: skipped by owner direction because IHP cells exceed three hours.
- libretto in milestone 3: no valid result because energy simulations stalled.

## README figure provenance

Every headline figure was recomputed from its linked CSV using median/maximum absolute values.

| README row | Points | Median % / ps | Worst % / ps | Source |
|---|---:|---:|---:|---|
| SkyWater `inv_1`, schematic | 196 | 14.5941% / 20.5034 ps | 405.277% / 229.335 ps | `results/sky130_fd_sc_hd-inv_1-schematic.csv` |
| SkyWater `inv_1`, extracted | 196 | 14.6039% / 24.5942 ps | 260.480% / 235.390 ps | `results/sky130_fd_sc_hd-inv_1-extracted.csv` |
| SkyWater `nand2_1`, schematic | 392 | 9.30062% / 13.4552 ps | 284.899% / 163.884 ps | `results/sky130_fd_sc_hd-nand2_1-schematic.csv` |
| IHP `sg13g2_inv_1` | 196 | 4.65003% / 15.2825 ps | 64.5966% / 240.681 ps | `results/sg13g2_stdcell-inv_1-schematic.csv` |
| IHP `sg13g2_nand2_1` | 392 | 3.50945% / 13.5150 ps | 82.0697% / 256.866 ps | `results/sg13g2_stdcell-nand2_1-schematic.csv` |

Coverage statements come from `results/sky130_fd_sc_hd.md` and `results/sg13g2_stdcell.md`. Cross-check statements come from `results/crosscheck.md`.

**STOP: release candidate created and verified; no push performed.**
