# Reverse material study: FCC-ee inner tracker (IDEA)

**How much non-active material (supports, services) can be added before the track resolution suffers?**
The usual question turned around: requirements given, material asked for.

> **Status: indicative, not validated.** Fast simulation only; material model not reviewed by detector experts.

## Run

```bash
cd material_study
source setup.sh             # LCG_105 from cvmfs
python3 scan_material.py    # one passive layer at one place, x/X0 raised step by step
python3 scenarios.py        # all places filled at once
python3 requirements.py     # today's model against the requirements
python3 slide_plots.py      # figures
python3 explain_plots.py    # sketches and curves of d0, momentum, angle, energy
```

In this order; about 3 minutes in all.

## Results

| File | What it says |
|---|---|
| `scan/budget.md` | extra x/X0 allowed per place, for 5 % and 10 % worse |
| `scan/fsr_check.md`, `scan/requirements.md` | today's model against the requirements |
| `scan/scenarios.md` | all places filled at once |
| `scan/breakdown.md` | what the material is made of |
| `scan/scan.csv` | every scan point |
| `fig/` | figures (not in git) |

In short (2 T, IDEA card):

- d0 is **already 5–9 % over** the FSR target at a few GeV.
- Momentum, 50 GeV, 90°: 0.178 %. Meets 0.2 %, not 0.1 %.
- "5 % worse than today", one place at a time: from 0.08 % X0 (each inner vertex layer) to 0.75 % (end disks);
  all places at once, about a third of that.

## Change the inputs

All in `inputs.json`: quoted requirements (FCC Feasibility Study Report Vol. 1,
[arXiv:2505.00272](https://arxiv.org/abs/2505.00272), Table 13) kept apart from our own choices.
The card `GeoIDEA_NewDCH_clean.txt` is a copy of `Geometries/GeoIDEA_NewDCH.txt` at commit b092833.

## Material of the full geometry (`fcc/`)

Stored results (csv, json) from k4geo, nightly of 2026-12-22.

```bash
python3 fcc/fcc_breakdown.py plot               # vertex layers by kind
python3 fcc/fcc_compare.py                      # material against eta, IDEA, ALLEGRO, CLD, ILD
python3 fcc/fsr_cld_compare.py <fsr_vol1.pdf>   # own CLD scan against FSR Fig. 101 (needs pdftoppm)
```

To redo the scans themselves: a key4hep stack and a detector's compact XML; usage at the top of
`fcc_material.py`, `fcc_size.py`, `fcc_breakdown.py`.
