#!/usr/bin/env python3
"""
How much extra material can sit at a given place before the track resolution gets worse by N %?

Baseline card (active material and what is already in it) against the same card plus one passive material
at one location, scanned in x/X0. Uses the Kalman-tracking code in the folder above, without changing it.
Setup:  source setup.sh   (in this folder)
Run:    python3 scan_material.py            (inputs: inputs.json; outputs in ./scan next to this file)
"""

import csv
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True  # leave no __pycache__ in the Kalman repo
HERE = Path(__file__).resolve().parent
KALMAN = HERE.parent  # the Kalman-tracking checkout
sys.path.insert(0, str(KALMAN))

import ROOT  # noqa: E402
import perf_multi  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams["text.usetex"] = False  # perf_multi turns it on, and LaTeX eats the "%" signs

IN = json.loads((HERE / "inputs.json").read_text())
FSR, CHOICES, MODEL = IN["fsr_requirements"], IN["our_choices"], IN["model"]
WORKSHOP = IN["workshop_values"]  # second source, reported next to the FSR
CARD = HERE / MODEL["card"]  # own copy: edits to Geometries/ do not change the results
OUT = HERE / "scan"
BFIELD = MODEL["bfield_T"]
PTS = CHOICES["pt_GeV"]
THETAS = CHOICES["theta_deg"]
XX0_PERCENT = CHOICES["added_xx0_percent"]
TARGETS = CHOICES["degradation_targets_percent"]
SAFETY = CHOICES["safety_factor"]
PARAMS = {"D": "d0", "Z0": "z0", "Pt": "pT"}
X0_AL = 0.089  # m; only x/X0 matters here
# location -> list of surfaces: ("barrel", r, half length) or ("disk", z, rmin, rmax), metres
LOCATIONS = {name: surfaces for name, surfaces in IN["locations_m"].items() if not name.startswith("_")}
COLOURS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2"]  # fixed order


def write_card(path, additions):
    """additions: list of (surfaces, x/X0 as a fraction)."""
    lines = [line for line in CARD.read_text().split("\n") if line.strip()]
    for surfaces, xx0 in additions:
        for surface in surfaces:
            thickness = xx0 * X0_AL
            if surface[0] == "barrel":
                _, r, half = surface
                new = f"1 ADDED {-half} {half} {r} {thickness:.3e} {X0_AL} 0 0 0 0 0 0"
                after = [i for i, line in enumerate(lines) if line.split()[0] == "1" and float(line.split()[4]) <= r]
                lines.insert(after[-1] + 1, new)
            else:
                _, z, rmin, rmax = surface
                lines.append(f"2 ADDED {rmin} {rmax} {z} {thickness:.3e} {X0_AL} 0 0 0 0 0 0")
    path.write_text("\n".join(lines) + "\n")


def resolutions(card):
    geom = ROOT.SolGeom(str(card).encode())
    geom.SetBfield(BFIELD)
    out = {}
    for theta in THETAS:
        for pt in PTS:
            p = pt / np.sin(np.radians(theta))
            out[pt, theta] = perf_multi.eval_point(p, theta, geom, 3, 6, True, True, True)
    return out


def allowed(xx0, worst, target):
    """x/X0 (%) at which the worst-case degradation reaches target; None if not reached in the scan."""
    xs, ys = np.r_[0.0, xx0], np.maximum.accumulate(np.r_[0.0, worst])
    if ys[-1] < target:
        return None
    i = int(np.argmax(ys >= target))
    return float(np.interp(target, ys[i - 1:i + 1], xs[i - 1:i + 1]))


def fsr_check(base, momentum, soft):
    """Baseline against the FSR table, and the material the momentum limit leaves. momentum: location -> [sigma_p/p %]."""
    a, b, pt = FSR["d0_a_um"], FSR["d0_b_um_GeV"], FSR["momentum_at_pt_GeV"]
    text = ["# Baseline card against the FSR requirements (no extra material)", "",
            f"sigma(d0) target: {a} (+) {b} / (p sin^1.5 theta) um. Numbers below are card / target (1 = at the limit).", "",
            "| theta [deg] | " + " | ".join(f"pT {p} GeV" for p in PTS) + " |", "|---" * (len(PTS) + 1) + "|"]
    worst = 0
    for theta in THETAS:
        cells = []
        for p_t in PTS:
            sine = np.sin(np.radians(theta))
            ratio = base[p_t, theta]["D"] / np.hypot(a, b / (p_t / sine * sine ** 1.5))
            worst = max(worst, ratio)
            cells.append(f"{ratio:.2f}")
        text.append(f"| {theta} | " + " | ".join(cells) + " |")
    now = 100 * base[pt, 90]["Pt"]
    text += ["", f"Highest ratio: {worst:.2f}.", "",
             f"## Momentum: sigma(p)/p at pT = {pt} GeV, theta = 90 deg", "",
             f"Card without extra material: {now:.3f} %.", ""]
    for level, limit in FSR["momentum_limit_percent"].items():
        if now > limit:
            text.append(f"- {level} (< {limit} %): **not met even with no extra material.**")
            continue
        text.append(f"- {level} (< {limit} %): met. Extra x/X0 until the limit, one location at a time:")
        for name, values in momentum.items():
            ys = np.maximum.accumulate(np.r_[now, values])
            x = f"{np.interp(limit, ys, np.r_[0.0, XX0_PERCENT]):.2g} %" if ys[-1] > limit else f"> {XX0_PERCENT[-1]} %"
            text.append(f"  - {name}: {x}")
    pt_ms, limit = WORKSHOP["momentum_ms_proxy_pt_GeV"], WORKSHOP["momentum_ms_only_limit_percent"]
    now = 100 * base[pt_ms, 90]["Pt"]
    text += ["", f"## Second source (tracking workshop): sigma(pT)/pT < {limit} % from multiple scattering alone", "",
             f"Proxy: sigma at pT = {pt_ms} GeV, 90 deg, where the hit-resolution term is negligible. Card: {now:.3f} %.", ""]
    for name, values in soft.items():
        ys = np.maximum.accumulate(np.r_[now, values])
        x = f"{np.interp(limit, ys, np.r_[0.0, XX0_PERCENT]):.2g} %" if ys[-1] > limit else f"> {XX0_PERCENT[-1]} %"
        text.append(f"- {name}: extra x/X0 until the limit {x}")
    (OUT / "fsr_check.md").write_text("\n".join(text) + "\n")


def main():
    build = Path(tempfile.mkdtemp(prefix="kalman_"))
    shutil.copytree(KALMAN / "examples" / "classes", build / "examples" / "classes",
                    ignore=shutil.ignore_patterns("*.so", "*.d", "*.pcm"))
    perf_multi.load_cpp(str(build / "examples" / "classes"), True)
    ROOT.gRandom.SetSeed(1)
    OUT.mkdir(exist_ok=True)

    card = build / "card.txt"
    write_card(card, [])
    base = resolutions(card)

    rows, worst, momentum, soft = [], {}, {}, {}
    for name, surfaces in LOCATIONS.items():
        for xx0 in XX0_PERCENT:
            write_card(card, [(surfaces, xx0 / 100)])
            result = resolutions(card)
            momentum.setdefault(name, []).append(100 * result[FSR["momentum_at_pt_GeV"], 90]["Pt"])
            soft.setdefault(name, []).append(100 * result[WORKSHOP["momentum_ms_proxy_pt_GeV"], 90]["Pt"])
            for par, label in PARAMS.items():
                ratios = {key: 100 * (result[key][par] / base[key][par] - 1) for key in base}
                for (pt, theta), value in ratios.items():
                    rows.append((name, xx0, label, pt, theta, round(value, 3)))
                key = max(ratios, key=lambda k: ratios[k])
                worst.setdefault((name, label), []).append((ratios[key], key))
        print(f"# done: {name}")

    with open(OUT / "scan.csv", "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["location", "added_xx0_percent", "parameter", "pt_GeV", "theta_deg", "degradation_percent"])
        writer.writerows(rows)

    text = ["# Extra material allowed per location (IDEA card, Kalman fit, B = 2 T)", "",
            "Worst case over pT = " + ", ".join(map(str, PTS)) + " GeV and theta = " + ", ".join(map(str, THETAS))
            + " deg. 'Extra' is on top of what the baseline card already has. 'On each layer' is per layer.",
            "Equivalents: phi-averaged thickness of carbon fibre / Al / Cu, without safety factor.", ""]
    def combined(amounts, scale):
        """Worst degradation with every location filled at once (amounts in percent)."""
        write_card(card, [(LOCATIONS[name], scale * x / 100) for name, x in amounts.items()])
        result = resolutions(card)
        return max(100 * (result[key][par] / base[key][par] - 1) for key in base for par in PARAMS)

    for target in TARGETS:
        amounts = {}
        text += [f"## At most {target} % worse", "",
                 f"| Location | Parameter | Extra x/X0 | with safety {SAFETY} | CF [mm] | Al [um] | Cu [um] | set by |",
                 "|---|---|---|---|---|---|---|---|"]
        for name in LOCATIONS:
            found = {}
            for label in PARAMS.values():
                values = [v for v, _ in worst[name, label]]
                found[label] = allowed(XX0_PERCENT, values, target)
            reached = {k: v for k, v in found.items() if v is not None}
            if not reached:
                text.append(f"| {name} | all | > {XX0_PERCENT[-1]} % | | | | | not reached |")
                continue
            label = min(reached, key=reached.get)
            x = reached[label]
            amounts[name] = x
            index = int(np.searchsorted(XX0_PERCENT, x))
            pt, theta = worst[name, label][min(index, len(XX0_PERCENT) - 1)][1]
            text.append(f"| {name} | {label} | {x:.2g} % | {x / SAFETY:.2g} % | {x * 2.6:.2g} | {x * 890:.0f} "
                        f"| {x * 144:.0f} | pT {pt} GeV, {theta} deg |")
        together = combined(amounts, 1.0)
        low, high = 0.0, 1.0
        for _ in range(10):
            mid = (low + high) / 2
            low, high = (mid, high) if combined(amounts, mid) <= target else (low, mid)
        text += ["", f"**All locations filled at once** with these amounts: {together:.0f} % worse, not {target} %. "
                 f"To stay within {target} % with all of them, scale every amount by {low:.2f}.", ""]
    (OUT / "budget.md").write_text("\n".join(text))
    fsr_check(base, momentum, soft)

    fig, axes = plt.subplots(1, 3, figsize=(15, 5.2), sharey=True)
    for ax, label in zip(axes, PARAMS.values()):
        for colour, name in zip(COLOURS, LOCATIONS):
            ax.plot(XX0_PERCENT, [v for v, _ in worst[name, label]], color=colour, lw=2, marker="o", ms=4, label=name)
        for target in TARGETS:
            ax.axhline(target, color="#888888", lw=0.8, ls="--")
        ax.set_xscale("log")
        ax.set_xlabel("extra material x/X0 [%]")
        ax.set_title(rf"$\sigma$({label})")
        ax.grid(True, color="#e5e5e5", lw=0.6)
        ax.set_ylim(0, 40)
    axes[0].set_ylabel("worst-case degradation [%]")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=4, frameon=False)
    fig.tight_layout(rect=(0, 0.13, 1, 1))
    fig.savefig(OUT / "degradation.png", dpi=150)
    shutil.rmtree(build)
    print(f"# written: {OUT}/scan.csv, budget.md, degradation.png")


if __name__ == "__main__":
    main()
