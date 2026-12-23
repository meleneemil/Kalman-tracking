#!/usr/bin/env python3
"""
FCC-ee tracker material (from fcc_material.py): figures and table, smoothed in eta.
Run on a key4hep or LCG stack:  python3 fcc_compare.py
"""
import csv
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent

plt.rcParams["text.usetex"] = False
STEP = 0.02
SIGMA = 0.1  # smoothing width in eta, for the figures only
PARTS = [("beam pipe / MDI", "#666666", ["beam_pipe_MDI"]),
         ("vertex: sensors", "#257de0", ["vertex:sensitive"]),
         ("vertex: local supports, cooling, flex, glue", "#f47230", ["vertex:passive"]),
         ("drift chamber (gas, wires, walls, end plates)", "#00b894", ["drift_chamber"]),
         ("silicon wrapper", "#f2a600", ["silicon_wrapper"]),
         ("inner tracker, incl. supports and vertex cables", "#ee7fac", ["inner_tracker"]),
         ("outer tracker, incl. supports", "#008a17", ["outer_tracker"]),
         ("TPC (gas, field cage, end plates)", "#00a888", ["tpc"]),
         ("outer silicon layer (SET)", "#d28e05", ["set"])]
DETECTORS = ["IDEA_o1_v03", "ALLEGRO_o1_v04", "CLD_o2_v08", "ILD_FCCee_v02"]
LINES = {"IDEA_o1_v03": "#257de0", "ALLEGRO_o1_v04": "#f47230", "CLD_o2_v08": "#008a17", "ILD_FCCee_v02": "#6a4ce2"}
ANGLES = [90, 45, 20, 10]


def load(path):
    with open(path) as handle:
        rows = list(csv.DictReader(handle))
    return np.array([float(r["eta"]) for r in rows]), rows


def smooth(values, step):
    """Gaussian smoothing in eta, mirrored at both ends."""
    half = int(4 * SIGMA / step)
    kernel = np.exp(-0.5 * (np.arange(-half, half + 1) * step / SIGMA) ** 2)
    padded = np.r_[values[half - 1::-1], values, values[:-half - 1:-1]]
    return np.convolve(padded, kernel / kernel.sum(), mode="valid")


def part(rows, column):
    """% X0 per eta bin of one group, or of its sensitive / passive half ("group:kind")."""
    group, _, kind = column.partition(":")
    names = [f"{group}_{k}_percentX0" for k in ([kind] if kind else ["passive", "sensitive"])]
    return sum(np.array([float(r.get(n, 0.0)) for r in rows]) for n in names)


def allowed_vs_eta(eta):
    """Extra % X0 each scenario puts on a straight line from the collision point, at 2 T (scan/scenarios.json)."""
    places = json.loads((HERE.parent / "inputs.json").read_text())["locations_m"]
    results = json.loads((HERE.parent / "scan" / "scenarios.json").read_text())["results"]
    theta = 2 * np.arctan(np.exp(-eta))
    out = {}
    for key in ("A", "B", "C"):
        total = np.zeros_like(eta)
        for place, amount in results[f"{key} 2"]["amounts_percent"].items():
            for surface in places[place]:
                if surface[0] == "barrel":
                    _, r, half = surface
                    total += np.where(r / np.tan(theta) <= half, amount / np.sin(theta), 0)
                elif surface[1] > 0:  # disks: the one on this side
                    _, z, rmin, rmax = surface
                    r = z * np.tan(theta)
                    total += np.where((r >= rmin) & (r <= rmax), amount / np.cos(theta), 0)
        out[key] = total
    return out


def removed_vs_eta(eta):
    """% X0 to take out of today's vertex layers, on a straight line, to meet the FSR d0 target (scan/requirements.json)."""
    need = json.loads((HERE.parent / "scan" / "requirements.json").read_text())
    card = json.loads((HERE.parent / "inputs.json").read_text())["model"]["card"]
    card = HERE.parent / card
    theta = 2 * np.arctan(np.exp(-eta))
    total = np.zeros_like(eta)
    for f in (line.split() for line in card.read_text().split("\n")):
        if len(f) > 6 and f[1].startswith("VTX"):
            a, b, c, thickness, x0 = map(float, f[2:7])
            amount = 100 * (1 - need["d0_factor"]) * (thickness - need["sensor_thickness_m"]) / x0
            if f[0] == "1":  # barrel: zmin zmax r
                total += np.where((c / np.tan(theta) >= a) & (c / np.tan(theta) <= b), amount / np.sin(theta), 0)
            elif c > 0:  # disk on this side: rmin rmax z
                r = c * np.tan(theta)
                total += np.where((r >= a) & (r <= b), amount / np.cos(theta), 0)
    return total


def plot_allowed(data):
    """Today's tracker with the material the scenarios allow on top, and what the d0 target asks for."""
    eta = data["IDEA_o1_v03"][0]
    today = sum(data["IDEA_o1_v03"][1][1:])
    extra = allowed_vs_eta(eta)
    limit = -math.log(math.tan(math.radians(20) / 2))  # the scan stops at theta = 20 deg
    seen = eta <= limit
    totals = {k: today + smooth(v, STEP) for k, v in extra.items()}
    removed = removed_vs_eta(eta)
    fig, ax = plt.subplots(figsize=(10, 6))
    for top in (25,):
        below = today
        for key, colour, label in (("A", "#0e3d7e", "A: at most 5 % worse than today"), ("B", "#338ced", "B: at most 10 % worse"),
                                   ("C", "#a9d0fa", "C: relaxed physics")):
            ax.fill_between(eta[seen], below[seen], totals[key][seen], color=colour, lw=0, label=f"+ allowed in the vertex region, {label}")
            below = totals[key]
        ax.plot(eta, today, color="#1a1a1a", lw=2, label="whole IDEA tracker today: vertex + drift chamber + silicon wrapper")
        ax.plot(eta[seen], (today - smooth(removed, STEP))[seen], color="#c0101f", lw=3,
                label="FSR d0 target: the most today's tracker could have (today is above it)")
        ax.axvspan(limit, 2.5, color="#f0f0f0", zorder=0)
        ax.text((limit + 2.5) / 2, top * 0.04, "not studied", ha="center", fontsize=9, color="#666666")
        ax.set_xlim(0, 2.5)
        ax.set_ylim(0, top)
        ax.set_xlabel("|eta|")
        angles = [90, 45, 30, 20, 15, 10]
        axis = ax.secondary_xaxis("top")
        axis.set_xticks([-math.log(math.tan(math.radians(a) / 2)) for a in angles], [f"{a}°" for a in angles])
    ax.set_ylabel("material crossed, without beam pipe [% X0]")
    ax.legend(frameon=False, loc="upper left", fontsize=9)
    fig.suptitle("IDEA, whole tracker: vertex-region scenarios on top of today, and the FSR d0 limit below it (2 T)",
                 fontsize=11)
    fig.tight_layout()
    fig.savefig(HERE / "allowed_vs_eta.png", dpi=180)
    at = lambda a: int(np.argmin(np.abs(eta - max(-math.log(math.tan(math.radians(a) / 2)), 0))))
    print("\n| extra allowed, % X0 | 90 deg | 45 deg | 20 deg |\n|---|---|---|---|")
    for key, values in extra.items():
        print(f"| {key} (as computed) | " + " | ".join(f"{values[at(a)]:.2f}" for a in (90, 45, 20)) + " |")
    print("| to remove for the d0 target | " + " | ".join(f"{removed[at(a)]:.2f}" for a in (90, 45, 20)) + " |")


def main():
    data = {}
    for det in DETECTORS:
        eta, rows = load(HERE / f"material_{det}.csv")
        data[det] = (eta, [smooth(sum(part(rows, c) for c in cols), STEP) for _, _, cols in PARTS])

    fig, axes = plt.subplots(2, 2, figsize=(14, 10), sharex=True, sharey=True)
    for ax, det in zip(axes.flat, DETECTORS):
        eta, values = data[det]
        shown = [(p, v) for p, v in zip(PARTS, values) if v.max() > 0.005]
        ax.stackplot(eta, *[v for _, v in shown], labels=[p[0] for p, _ in shown], colors=[p[1] for p, _ in shown],
                     edgecolor="white", linewidth=0.8)
        ax.set_xlim(0, 2.5)  # beyond, luminosity calorimeter and compensating solenoid dominate (up to 700 % X0)
        ax.set_ylim(0, 60)
        ax.set_title(det, pad=30)
        top = ax.secondary_xaxis("top")
        angles = [90, 45, 30, 20, 15, 10]
        top.set_xticks([-math.log(math.tan(math.radians(a) / 2)) for a in angles], [f"{a}°" for a in angles])
        handles, labels = ax.get_legend_handles_labels()
        ax.legend(handles[::-1], labels[::-1], frameon=False, loc="upper left", fontsize=8.5)
    for ax in axes[1]:
        ax.set_xlabel("|eta|")
    for ax in axes[:, 0]:
        ax.set_ylabel("material crossed [% X0]")
    fig.suptitle("FCC-ee trackers as modelled in k4geo (smoothed)", fontsize=11)
    fig.tight_layout()
    fig.savefig(HERE / "fcc_tracker_material.png", dpi=200)

    plot_allowed(data)
    at = lambda grid, angle: int(np.argmin(np.abs(grid - max(-math.log(math.tan(math.radians(angle) / 2)), 0))))
    line = lambda name, cells: "| " + name + " | " + " | ".join(cells) + " |"
    print(line("% X0 at theta =", [f"{a} deg" for a in ANGLES]))
    print("|---" * (len(ANGLES) + 1) + "|")
    for det in DETECTORS:
        eta, values = data[det]
        for (name, _, _), v in zip(PARTS, values):
            if v.max() > 0.005:
                print(line(f"{det.split('_')[0]}: {name}", [f"{v[at(eta, a)]:.2f}" for a in ANGLES]))
        print(line(f"**{det.split('_')[0]}: total**", [f"**{sum(values)[at(eta, a)]:.1f}**" for a in ANGLES]))
        print(line(f"**{det.split('_')[0]}: without beam pipe**", [f"**{sum(values[1:])[at(eta, a)]:.1f}**" for a in ANGLES]))


if __name__ == "__main__":
    main()
