# Independent hand-bench cross-check

Absolute generated-value differences between CharLib and the independent ngspice hand bench.

## SkyWater `inv_1`

Reused the milestone 3c extracted-netlist cross-check as directed; no new SkyWater simulation was run for this task. **196 of 196 points matched.**

| Table | Points | Median difference | Worst difference |
|---|---:|---:|---:|
| `cell_fall` | 49 | 0.189200 ps | 8.38200 ps |
| `cell_rise` | 49 | 0.295000 ps | 354.519 ps |
| `fall_transition` | 49 | 0.946200 ps | 241.055 ps |
| `rise_transition` | 49 | 0.468900 ps | 208.029 ps |

## IHP `sg13g2_inv_1`

Ran `python -m bench.handbench --kit sg13g2_stdcell --jobs 2` without CharLib, using the foundry grid and compiled PSP models. **196 of 196 points matched, zero unmatched.**

| Table | Points | Median difference | Worst difference |
|---|---:|---:|---:|
| `cell_fall` | 49 | 0.505000 ps | 27.3570 ps |
| `cell_rise` | 49 | 0.491000 ps | 137.300 ps |
| `fall_transition` | 49 | 2.37990 ps | 86.0360 ps |
| `rise_transition` | 49 | 2.27800 ps | 160.230 ps |

The IHP hand deck initially had overlapping PWL edges and a missing VSS source; both were corrected before the accepted run. Threshold measurements use the same 50% delay and 20%/80% transition definitions as CharLib.
