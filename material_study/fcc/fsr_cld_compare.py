#!/usr/bin/env python3
"""
CLD tracker material: FSR Fig. 101 next to our scan of the k4geo model, drawn the same way.
Run on a key4hep stack:  python3 fsr_cld_compare.py <fsr_vol1.pdf>
"""
import csv
import subprocess
import sys
import tempfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams["text.usetex"] = False
HERE = Path(__file__).resolve().parent
PARTS = [("Beam pipe", "#ff0000", "beam_pipe", "beam_pipe_MDI"), ("Vertex detector", "#0000ff", "vertex", "vertex"),
         ("Inner tracker", "#00ff00", "inner_tracker", "inner_tracker"), ("Outer tracker", "#666666", "outer_tracker", "outer_tracker")]


def main():
    pdf = sys.argv[1]
    with open(HERE / "fsr_cld_fig101.csv") as handle:
        fsr = list(csv.DictReader(handle))
    with open(HERE / "material_CLD_o2_v08_theta.csv") as handle:
        ours = sorted(csv.DictReader(handle), key=lambda r: float(r["theta_deg"]))
    theta = np.array([int(float(r["theta_deg"])) for r in ours])
    mine = [np.array([float(r[k + "_passive_percentX0"]) + float(r[k + "_sensitive_percentX0"]) for r in ours]) for *_, k in PARTS]
    theirs = [np.array([float(fsr[t][k + "_percentX0"]) for t in theta]) for _, _, k, _ in PARTS]

    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdftoppm", "-f", "173", "-l", "173", "-r", "250", "-png", "-singlefile", pdf, f"{tmp}/p"], check=True)
        page = plt.imread(f"{tmp}/p.png")
    px = lambda points: int(round(points * 250 / 72))
    crop = page[px(380):px(597), px(178):px(432)]

    fig, axes = plt.subplots(1, 3, figsize=(17, 4.8))
    axes[0].imshow(crop, interpolation="antialiased")
    axes[0].axis("off")
    axes[0].set_title("FSR Vol. 1, Fig. 101")
    edges = np.r_[theta - 0.5, theta[-1] + 0.5]
    below = np.zeros(len(theta))
    for (label, colour, *_), values in zip(PARTS, mine):
        axes[1].stairs(below + values, edges, baseline=below, fill=True, color=colour if colour != "#666666" else "#666666", label=label)
        below = below + values
    axes[1].set_xlim(0, 90)
    axes[1].set_ylim(0, 31.5)
    axes[1].set_xlabel("theta [deg]")
    axes[1].set_ylabel("material budget x/X0 [%]")
    axes[1].set_title("Our scan of CLD_o2_v08")
    handles, labels = axes[1].get_legend_handles_labels()
    axes[1].legend(handles[::-1], labels[::-1], frameon=False, loc="upper right")
    totals = [("total without beam pipe", slice(1, None), "#1a1a1a"), ("vertex + inner tracker", slice(1, 3), "#257de0")]
    for label, which, colour in totals:
        axes[2].plot(theta, sum(theirs[which]), color=colour, lw=2, ls="--", label=f"FSR: {label}")
        axes[2].plot(theta, sum(mine[which]), color=colour, lw=2, label=f"ours: {label}")
    axes[2].set_xlim(0, 90)
    axes[2].set_ylim(0, 31.5)
    axes[2].set_xlabel("theta [deg]")
    axes[2].set_title("Overlaid")
    axes[2].legend(frameon=False, loc="upper right", fontsize=8.5)
    fig.tight_layout()
    fig.savefig(HERE / "cld_vs_fsr.png", dpi=200)

    ratio = sum(mine[1:]) / sum(theirs[1:])
    pair = sum(mine[1:3]) / sum(theirs[1:3])
    print(f"# ours / FSR, theta {theta[0]}-{theta[-1]} deg: total without beam pipe median {np.median(ratio):.3f}"
          f" (10th-90th percentile {np.percentile(ratio, 10):.3f}-{np.percentile(ratio, 90):.3f});"
          f" vertex+inner median {np.median(pair):.3f} ({np.percentile(pair, 10):.3f}-{np.percentile(pair, 90):.3f})")


if __name__ == "__main__":
    main()
