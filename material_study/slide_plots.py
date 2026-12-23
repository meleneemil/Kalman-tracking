#!/usr/bin/env python3
"""
Figures: where the seven places are, d0 against momentum, today against the requirements, resolution against extra
material, allowances.
Needs scan_material.py, scenarios.py and requirements.py to have run; same setup.  Writes fig/*.png.
"""

import csv
import json

import numpy as np
import matplotlib.transforms
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

import scan_material as scan
from scenarios import single_allowances, target_d0

plt.rcParams["text.usetex"] = False
FIG = scan.HERE / "fig"
FIG.mkdir(exist_ok=True)
PLACES = list(scan.LOCATIONS)
COLOUR = dict(zip(PLACES, scan.COLOURS))  # same colour for a place as in plot C
INK, GREY = "#1a1a1a", "#9a9a9a"
DASHES = (0, (3, 2))
ADDED = "#c0101f"  # the FSR requirement, on every plot that has one
POINT = "#e00000"  # the collision point in the layout plot
REAL, LABEL = "#d2d2d2", "#555555"  # layout plot: light grey for what the model holds
# the same hues as COLOUR (plot C), made deep enough to read on that grey and under white text
STRONG = dict(zip(PLACES, ["#0a56c2", "#d94300", "#007a62", "#a86800", "#cc1f68", "#00630f", "#4a25c9"]))


def where():
    """r-z view of the model with the seven places marked: a strong shade of each place's plot C colour on light grey,
    every place named beside its line."""
    card = [line.split() for line in scan.CARD.read_text().split("\n") if line.split()[:1] in (["1"], ["2"])]
    assert [p.split()[0] for p in PLACES] == ["on", "on", "shell", "shell", "shell", "shell", "inner-barrel"], PLACES
    fig = plt.figure(figsize=(13.5, 4.6))
    left, right = fig.add_axes([0.05, 0.22, 0.215, 0.7]), fig.add_axes([0.545, 0.22, 0.23, 0.7])
    for ax, (zmax, rmax, title) in zip((left, right), [(36, 40, "vertex region"), (30, 7, "zoom on the innermost layers")]):
        for row in card:
            if row[0] == "1":
                z1, z2, r = 100 * np.array([float(x) for x in row[2:5]])
                ax.plot([z1, z2], [r, r], color=REAL, lw=7, solid_capstyle="butt")
            else:
                r1, r2, z = 100 * np.array([float(x) for x in row[2:5]])
                ax.plot([z, z], [r1, r2], color=REAL, lw=7, solid_capstyle="butt")
        for place in PLACES:
            for surface in scan.LOCATIONS[place]:
                if surface[0] == "barrel":
                    _, r, half = 100 * np.array([0.0, *surface[1:]])
                    ax.plot([-half, half], [r, r], color=STRONG[place], lw=2.8, ls=DASHES)
                else:
                    z, r1, r2 = 100 * np.array(surface[1:])
                    ax.plot([z, z], [r1, r2], color=STRONG[place], lw=2.8, ls=DASHES)
        ax.plot(0, 0, marker="x", color=POINT, ms=12, mew=3, clip_on=False, ls="none", zorder=5)
        ax.set_xlim(-zmax, zmax)
        ax.set_ylim(0, rmax)
        ax.set_xlabel("z, along the beam [cm]", fontsize=12)
        ax.set_ylabel("r, from the beam [cm]", fontsize=12)
        ax.set_title(title, fontsize=13)

    def name(ax, text, points, height, place=None):
        """One label to the right of the panel, boxed in the colour that place has in the curve plots (plot C),
        with a thin leader to each line it names."""
        ink = "white" if place else LABEL
        box = {"boxstyle": "round,pad=0.25", "facecolor": STRONG[place] if place else "white", "edgecolor": "none"}
        where_at = (ax.get_xlim()[1] * 1.13, height)
        for i, point in enumerate(points):
            ax.annotate(text if i == 0 else " ", point, where_at, fontsize=13.5, color=ink, va="center", ha="left",
                        fontweight="bold" if place else "normal", annotation_clip=False, bbox=box if i == 0 else None,
                        arrowprops={"arrowstyle": "-", "color": STRONG[place] if place else LABEL, "lw": 1.6,
                                    "shrinkA": 0, "shrinkB": 0})

    inner, outer, s12, s54, s10, s33, disks = PLACES
    name(left, "shell r = 33 cm", [(33, 33)], 37, s33)
    name(left, "on each outer vertex layer", [(32.6, 31.5), (16.3, 14)], 24, outer)
    name(left, "end disks, z = ±26.8 cm", [(26.8, 12.5)], 14.8, disks)
    name(left, "shell r = 10 cm", [(25.7, 10)], 10, s10)
    name(left, "shell r = 5.4 cm", [(25.7, 5.4)], 5.6, s54)
    name(left, "inner layers: see zoom", [(25.7, 3.4)], 1.4)
    name(right, "end disks, z = ±26.8 cm", [(26.8, 6.4)], 6.5, disks)
    name(right, "shell r = 5.4 cm", [(25.7, 5.4)], 5.4, s54)
    name(right, "on each inner vertex layer", [(25.7, 3.4), (16, 2.28), (9.6, 1.38)], 2.8, inner)
    name(right, "shell r = 1.2 cm", [(9.6, 1.2)], 0.75, s12)
    right.text(-28, 0.62, "beam pipe", fontsize=11, color=LABEL)
    right.annotate("collision point", (0, 0), (0, 0.12), ha="center", va="bottom", fontsize=11, color=POINT, fontweight="bold")
    left.text(0, 36.8, "drift chamber", ha="center", va="center", fontsize=11, color=LABEL,
              bbox={"facecolor": "white", "edgecolor": "none"})
    fig.legend([Line2D([], [], color=REAL, lw=7), Line2D([], [], color=INK, lw=2.8, ls=DASHES)],
               ["in the model today", "dashed, in colour: added passive layer, at one of seven places at a time"],
               loc="lower center", ncol=2, frameon=False, fontsize=13, handlelength=3)
    fig.savefig(FIG / "locations.png", dpi=180)


def d0_curve():
    with open(scan.OUT / "d0_curve.csv") as handle:
        rows = list(csv.DictReader(handle))
    cases = [("today", "model today", "#257de0")]
    fig, axes = plt.subplots(2, 2, figsize=(12, 7.5), sharex=True, height_ratios=[2.2, 1])
    for column, theta in enumerate((90, 20)):
        p = np.geomspace(1, 100, 200)
        top, bottom = axes[0, column], axes[1, column]
        top.plot(p, target_d0(p, theta), color=INK, lw=2, ls="--", label="FSR target")
        top.plot(p, 2 * target_d0(p, theta), color=INK, lw=1.5, ls=":", label="2 x FSR target")
        for case, label, colour in cases:
            x, y = np.array([[float(r["p_GeV"]), float(r["sigma_d0_um"])] for r in rows
                             if r["case"] == case and int(r["theta_deg"]) == theta]).T
            top.plot(x, y, color=colour, lw=2, label=label)
            bottom.plot(x, y / target_d0(x, theta), color=colour, lw=2)
        bottom.axhline(1, color=INK, lw=2, ls="--")
        top.set_xscale("log")
        top.set_yscale("log")
        top.set_ylim(1, 150)
        top.set_title(f"theta = {theta} deg" + (" (across the beam)" if theta == 90 else " (forward)"))
        bottom.set_ylim(0, 1.5)
        bottom.set_xlabel("momentum p [GeV]")
        for ax in (top, bottom):
            ax.grid(True, color="#e5e5e5", lw=0.6)
    axes[0, 0].set_ylabel("sigma(d0) [um]")
    axes[1, 0].set_ylabel("model / FSR target")
    axes[0, 0].legend(frameon=False, loc="upper right")
    fig.tight_layout()
    fig.savefig(FIG / "d0_vs_momentum.png", dpi=180)


def today_vs_fsr():
    """Today's model against the FSR table (scan/requirements.json): worst d0 / target, momentum, momentum limits."""
    today = json.loads((scan.OUT / "requirements.json").read_text())["cases"]["today"]
    return max(today["d0_over_target"].values()), today["momentum_percent"], scan.FSR["momentum_limit_percent"]


def where_we_stand():
    """The requirement, today, and today with a 5 % / 10 % budget used (scenarios A and B), for d0 and momentum."""
    d0, momentum, limits = today_vs_fsr()
    results = json.loads((scan.OUT / "scenarios.json").read_text())["results"]
    names = ["today", "“5 % worse” budget used", "“10 % worse” budget used"]
    values = [(d0, results["A 2"]["d0_over_target"], results["B 2"]["d0_over_target"]),
              (momentum, results["A 2"]["momentum_percent"], results["B 2"]["momentum_percent"])]
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 3.5), sharey=True)
    y = np.arange(3)
    for ax, v, fmt in zip(axes, values, ("{:.2f}×", "{:.3f} %")):
        ax.barh(y, v, height=0.56, color="#2a6fc0")
        for yy, x in zip(y, v):
            if ax is axes[1]:  # inside the bar: outside, the value would sit on the 0.2 % line
                ax.text(x - 0.004, yy, fmt.format(x), va="center", ha="right", fontsize=13, color="white", fontweight="bold")
            else:
                ax.text(x * 1.015, yy, fmt.format(x), va="center", fontsize=13, color=INK)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(labelsize=12)
    ax = axes[0]
    ax.barh(y, [x - 1 for x in values[0]], left=1, height=0.56, color=ADDED)
    ax.axvline(1, color=ADDED, lw=3, ls="--")
    ax.text(0.985, -0.62, "FSR target", color=ADDED, fontsize=12.5, fontweight="bold", ha="right", va="center")
    ax.text(1.015, -0.62, "over it", color=ADDED, fontsize=12.5, ha="left", va="center")
    ax.set_xlim(0, 1.35)
    ax.set_title("d0, worst point: resolution / FSR target", fontsize=13.5)
    ax = axes[1]
    for level, ls, word in (("aggressive", ":", "missed"), ("conservative", "--", "met")):
        ax.axvline(limits[level], color=ADDED, lw=3, ls=ls)
        ax.text(limits[level] - 0.004, -0.62, f"{limits[level]} %: {word}", color=ADDED, fontsize=12.5, fontweight="bold", ha="right", va="center")
    ax.set_xlim(0, 0.245)
    ax.set_title("momentum, 50 GeV, 90°: σ(p)/p", fontsize=13.5)
    axes[0].set_yticks(y, names)
    axes[0].set_ylim(2.45, -0.9)
    fig.tight_layout()
    fig.savefig(FIG / "where_we_stand.png", dpi=180)


def degradation():
    """Plot C again from scan/scan.csv, with the FSR limits drawn in the same units (change against today)."""
    with open(scan.OUT / "scan.csv") as handle:
        rows = list(csv.DictReader(handle))
    worst = {}
    for r in rows:
        key = (r["location"], r["parameter"], float(r["added_xx0_percent"]))
        worst[key] = max(worst.get(key, -1e9), float(r["degradation_percent"]))
    d0, momentum, limits = today_vs_fsr()
    d0_line, p_line = 100 * (1 / d0 - 1), 100 * (limits["conservative"] / momentum - 1)
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.6), sharey=True)
    for ax, label in zip(axes, scan.PARAMS.values()):
        for name in PLACES:
            ax.plot(scan.XX0_PERCENT, [worst[name, label, x] for x in scan.XX0_PERCENT], color=COLOUR[name], lw=2,
                    marker="o", ms=4, label=name)
        for target in scan.TARGETS:
            ax.axhline(target, color="#888888", lw=0.8, ls="--")
            ax.text(0.021, target - 2.3 if (label, target) == ("pT", 10) else target + 0.5, f"+{target} %", fontsize=9.5, color="#555555")
        ax.axhline(0, color=INK, lw=1.4)
        ax.text(11.5, -0.8, "today", fontsize=11.5, color=INK, ha="right", va="top")  # under the line, clear of the curves
        ax.set_xscale("log")
        ax.set_xlabel("extra material x/X0 [%]")
        ax.set_title(rf"$\sigma$({label})")
        ax.grid(True, color="#e5e5e5", lw=0.6)
        ax.set_ylim(-16, 40)
    box = {"facecolor": "white", "edgecolor": "none", "alpha": 0.9, "pad": 1.5}
    ax = axes[0]
    ax.axhline(d0_line, color=ADDED, lw=3)
    ax.axhspan(-16, d0_line, color="#dcefdc", zorder=0)
    ax.text(0.021, d0_line - 3.4, f"FSR d0 target: {d0_line:.0f} % (today is over it)", fontsize=11.5, color=ADDED, fontweight="bold")
    axes[1].text(0.021, -9, "no FSR target for z0", fontsize=11.5, color="#555555", style="italic", bbox=box)
    ax = axes[2]
    ax.axhline(p_line, color=ADDED, lw=3)
    ax.text(0.021, p_line + 1.2, f"FSR momentum {limits['conservative']} % (50 GeV, 90°)", fontsize=11.5, color=ADDED,
            fontweight="bold", bbox=box)
    ax.text(0.021, -9, f"{limits['aggressive']} %: {100 * (limits['aggressive'] / momentum - 1):.0f} %, far below the plot",
            fontsize=11.5, color=ADDED, bbox=box)
    axes[0].set_ylabel("change against today [%]")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=4, frameon=False)
    fig.tight_layout(rect=(0, 0.13, 1, 1))
    fig.savefig(FIG / "degradation_fsr.png", dpi=150)


def momentum_limit_places():
    """Extra x/X0 at one place at which the momentum at 50 GeV, 90 deg reaches the conservative FSR limit."""
    _, momentum, limits = today_vs_fsr()
    need = 100 * (limits["conservative"] / momentum - 1)
    with open(scan.OUT / "scan.csv") as handle:
        rows = [r for r in csv.DictReader(handle)
                if r["parameter"] == "pT" and int(r["pt_GeV"]) == scan.FSR["momentum_at_pt_GeV"] and int(r["theta_deg"]) == 90]
    out = {}
    for place in PLACES:
        v = np.maximum.accumulate([0.0] + [float(r["degradation_percent"]) for r in rows if r["location"] == place])
        if v[-1] > need:
            out[place] = float(np.interp(need, v, [0.0] + list(scan.XX0_PERCENT)))
    return out


def allowances():
    with open(scan.OUT / "scan.csv") as handle:
        rows = list(csv.DictReader(handle))
    worst = {}
    for r in rows:
        key = (r["location"], r["parameter"], float(r["added_xx0_percent"]))
        worst[key] = max(worst.get(key, -1e9), float(r["degradation_percent"]))
    value = {t: {place: min(v for v in (scan.allowed(scan.XX0_PERCENT,
                 [worst[place, q, x] for x in scan.XX0_PERCENT], t) for q in scan.PARAMS.values()) if v is not None)
                 for place in PLACES} for t in (5, 10)}
    names = {"d0": "d0", "z0": "z0", "pT": "pT"}
    setby = {}
    for place in PLACES:
        for t in (5, 10):
            each = {q: scan.allowed(scan.XX0_PERCENT, [worst[place, q, x] for x in scan.XX0_PERCENT], t) for q in scan.PARAMS.values()}
            first = ", ".join(names[q] for q, v in each.items() if v is not None and v <= 1.2 * value[t][place])
            assert setby.setdefault(place, first) == first, (place, setby[place], first)
    order = sorted(PLACES, key=value[5].get)
    lost = momentum_limit_places()  # places where momentum leaves the FSR 0.2 % within the scanned 10 % X0
    dark, light, light_text = "#1b5fb0", "#a9ccf5", "#4a8ad4"
    fig = plt.figure(figsize=(12.2, 3.95))
    ax = fig.add_axes([0.597, 0.13, 0.378, 0.68])  # the bars; names and numbers are a table to their left
    across = matplotlib.transforms.blended_transform_factory(fig.transFigure, ax.transData)
    ax.set_xlim(0, 2.0)
    ax.set_ylim(len(order) - 0.5, -0.5)
    groups = ((5, 0.297, 0.434, dark, "up to 5 % worse"), (10, 0.438, 0.575, light_text, "up to 10 % worse"))
    for target, left, right, colour, title in groups:
        fig.text((left + right) / 2, 0.93, title, ha="center", fontsize=12.5, fontweight="bold", color=colour)
        fig.add_artist(Line2D([left + 0.008, right - 0.008], [0.905, 0.905], color=colour, lw=2.5, transform=fig.transFigure))
        for x, unit in ((left + 0.034, "% X0"), (left + 0.101, "mm CF")):
            fig.text(x, 0.835, unit, ha="center", fontsize=11.5, color="#555555")
    fig.text(0.262, 0.835, "set by", ha="center", fontsize=11.5, color="#555555")
    fig.text(0.597, 0.835, "extra material, % X0", fontsize=11.5, color="#555555")
    for x in (0.231, 0.293, 0.436, 0.580):  # names | set by | 5 % | 10 % | bars
        fig.add_artist(Line2D([x, x], [0.13, 0.97], color="#8a8a8a", lw=1.1, transform=fig.transFigure))
    fig.add_artist(Line2D([0.02, 0.985], [0.81, 0.81], color="#333333", lw=1.2, transform=fig.transFigure))
    for row, place in enumerate(order):
        five, ten = value[5][place], value[10][place]
        name = (place.replace("on each inner vertex layer", "each of 3 inner vertex layers")
                .replace("on each outer vertex layer", "each of 2 outer vertex layers")
                .replace("inner-barrel ", "").replace("r=", "r = ").replace("z=", "z = "))
        fig.text(0.222, row, name, transform=across, ha="right", va="center", fontsize=11.5, color="white", fontweight="bold",
                 bbox={"boxstyle": "round,pad=0.25", "facecolor": STRONG[place], "edgecolor": "none"})
        fig.text(0.262, row, setby[place], transform=across, ha="center", va="center", fontsize=12, color=INK)
        for target, left, _, _, _ in groups:
            amount = value[target][place]
            for x, text in ((left + 0.034, f"{amount:.2f}"), (left + 0.101, f"{round(amount, 2) * 2.6:.1f}")):
                fig.text(x, row, text, transform=across, ha="center", va="center", fontsize=12.5, color=INK,
                         fontweight="bold" if target == 5 else "normal")
        if row:
            fig.add_artist(Line2D([0.236, 0.575], [row - 0.5, row - 0.5], color="#e2e2e2", lw=0.8, transform=across))
        ax.barh(row, five, height=0.56, color=dark)
        ax.barh(row, ten - five, left=five, height=0.56, color=light)
        limit = lost.get(place)
        if limit is not None:
            ax.plot([ten, limit], [row, row], color=GREY, lw=1.2, ls=":")
            ax.plot(limit, row, "D", color="black", ms=9)
            ax.text(limit + 0.035, row, f"momentum misses 0.2 % ({limit:.2f} %)", va="center", fontsize=11, color="black")
    ax.set_yticks([])
    ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(FIG / "allowances.png", dpi=180)


if __name__ == "__main__":
    where()
    d0_curve()
    where_we_stand()
    degradation()
    allowances()
    print(f"# written: {FIG}")
