# Third-party tools and data

The benchmark uses external tools inside a container. Their source code is not copied into this repository.

| Component | Pinned version | Licence / notice |
|---|---|---|
| CharLib | commit `987e90f5286b11c3a548749f93b689a7b8723003` | GNU GPL v2. See the upstream `LICENSE`. |
| Modified PySpice used by CharLib | commit `da81c4d013c9140c8833711be05c52299b260e16` | See the upstream PySpice licence and notices. |
| ngspice | Debian `44.2+ds-1` | Heterogeneous: Spice3f5 under the modified/new BSD licence; other components retain their own licences, including LGPL components. See upstream `COPYING`. |
| Magic | commit `2c6d97b2f21003fa1778d5658eb02b32724399ab`, reports 8.3.703 | Regents of the University of California permissive licence; see upstream `LICENSE`. |
| OpenVAF Reloaded | `v24.0.2mob` | See the upstream OpenVAF licence and notices. |
| ciel | 3.2.0 | Apache-2.0. |
| SkyWater `sky130_fd_sc_hd` | ciel version `e7a6777d157a9d94c7ac757457b9e4309e9e9000` | SkyWater PDK authors; see the kit's licence files. |
| IHP SG13G2 | ciel version `cc9afba57e0ec1b5ba77e6bbb638ba9dbe5866b8` | IHP PDK authors; see the kit's licence files. |

The container base is `python:3.12-trixie` pinned by digest in `docker/Dockerfile`. The locally recorded benchmark image digest is in `docker/image-digest.txt`.

## Data publication

No foundry Liberty file, transistor model, cell netlist, layout or other chip-kit data is committed to this repository. The `results/` directory contains **difference tables only**: generated and reference values at compared points, plus summaries. Generated Liberty files and chip-kit inputs remain under ignored `work/` and `pdk/`.

The kit licences were not independently reviewed for permission to republish complete generated Liberty files. Until that is established, do not add generated Liberty files to the release; publish the difference tables only.
