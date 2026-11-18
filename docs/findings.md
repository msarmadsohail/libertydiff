# Findings

## Measured differences

All comparisons use CharLib with ngspice 44.2, each kit's typical corner, and the foundry file's own slew/load grid. Percentage and absolute differences are reported together. These are differences, not proof that either file is wrong.

| Kit and cell | Netlist | Points | Unmatched | Median absolute difference | Worst absolute difference |
|---|---|---:|---:|---:|---:|
| SkyWater `inv_1` | schematic | 196 | 0 | 14.5941% / 20.5034 ps | 405.277% / 229.335 ps |
| SkyWater `inv_1` | Magic-extracted | 196 | 0 | 14.6039% / 24.5942 ps | 260.480% / 235.390 ps |
| SkyWater `nand2_1` | schematic | 392 | 0 | 9.30062% / 13.4552 ps | 284.899% / 163.884 ps |
| IHP `sg13g2_inv_1` | supplied schematic | 196 | 0 | 4.65003% / 15.2825 ps | 64.5966% / 240.681 ps |
| IHP `sg13g2_nand2_1` | supplied schematic | 392 | 0 | 3.50945% / 13.5150 ps | 82.0697% / 256.866 ps |

SkyWater covers **10 of 10 cells**, with **3,724 schematic and 3,724 extracted points**, zero unmatched. IHP covers **2 of 10 cells**, with **588 points**, zero unmatched. `inv_2`, `buf_1` and `nor2_1` did not finish within three hours; the other five IHP cells were not run because of runtime.

The percentage gap is much larger on SkyWater than IHP, but the median absolute errors are similar in magnitude. This supports a kit/model/library-dependent percentage gap rather than a uniform simulator-only gap. It does not separate transistor-model effects from the unknown methods used to produce the foundry files.

## Independent method agreement

The hand-written ngspice bench and CharLib were compared on the same extracted SkyWater inverter. All **196 of 196 points** matched; median differences were below 1 ps for every table:

- `cell_fall`: 0.189200 ps median, 8.38200 ps worst.
- `cell_rise`: 0.295000 ps median, 354.519 ps worst.
- `fall_transition`: 0.946200 ps median, 241.055 ps worst.
- `rise_transition`: 0.468900 ps median, 208.029 ps worst.

The largest disagreements occur at the slowest input and largest load. Most of the grid therefore does not show two independent large implementation errors.

IHP's independent hand bench also matched at **196 of 196 points**, with per-table medians of 0.491–2.380 ps and worst differences of 27.357–160.230 ps.

## Two early mistakes

### 1. Input ramp definition

The first hand bench treated the table's input transition as the full 0–100% ramp. The Liberty header defines it as the **20%–80% time**, with slew derating 1.0. The full linear ramp must therefore last `transition / 0.6`.

At one SkyWater inverter point, the four signed errors changed from:

- `cell_fall`: -31.8481% to -15.1304%;
- `cell_rise`: -11.6454% to +7.62445%;
- `fall_transition`: -29.4216% to -10.3498%;
- `rise_transition`: +1.96942% to +4.18491%.

The median absolute error over those four points fell from 20.5335% to 8.98713%. The owner review independently reproduced approximately -15%, +8%, -10% and +4%, which caught the setup error.

### 2. Table orientation

CharLib writes `index_1` as load and `index_2` as input transition, with values transposed relative to the foundry layout. An early checker swapped the axis labels but not the values, manufacturing a worst reported error of 6795%.

The defect was caught by inspecting the ten worst points and CharLib's writer, then checking the foundry file against itself and a copy with one value changed by 10%. The corrected checker reports zero on **247,352 self-comparison points** and exactly one 10% point on the modified copy. The new reader matches axes by **variable name**, not position.

## What remains unexplained

- The foundry files' production tools and complete simulator settings are unknown. The IHP header names IHP, a date and revision, but no producer.
- The kits use different transistor models, netlist content and grids. No controlled substitution isolates model physics from foundry methodology.
- Large percentage errors at near-zero delays are not meaningful alone; absolute picosecond differences are required.
- Extracted parasitics improve some falling-edge results but do not make the full grid uniformly close.
- IHP PSP simulations are much slower than SkyWater on this machine, so most IHP cells remain unmeasured.
- Nothing is compared with measured silicon, and no claim is made about which side is right.
