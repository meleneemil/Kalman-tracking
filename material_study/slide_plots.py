#!/usr/bin/env python3
"""
Figures: where the seven places are, d0 against momentum, today against the requirements, resolution against extra
material, allowances, impact parameter sketch.
Needs scan_material.py, scenarios.py and requirements.py to have run; same setup.  Writes fig/*.png.
"""

import csv
import json

import numpy as np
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
    order = sorted(PLACES, key=value[5].get)
    y = np.arange(len(order))
    fig, ax = plt.subplots(figsize=(8.6, 6.0))
    for shift, target, colour in ((-0.19, 5, "#1b5fb0"), (0.19, 10, "#8fbcf0")):
        v = [value[target][place] for place in order]
        ax.barh(y + shift, v, height=0.34, color=colour, label=f"{target} % worse")
        for yy, x in zip(y + shift, v):
            ax.text(x + 0.02, yy, f"{x:.2f} %  ({x * 2.6:.1f} mm CF)", va="center", fontsize=12, color=INK)
    ax.set_yticks(y, [name.replace("inner-barrel ", "").replace("r=", "r = ").replace("z=", "z = ") for name in order])
    for tick, place in zip(ax.get_yticklabels(), order):  # each name boxed in its colour, as on the layout plot
        tick.set(color="white", fontsize=12, fontweight="bold",
                 bbox={"boxstyle": "round,pad=0.25", "facecolor": STRONG[place], "edgecolor": "none"})
    ax.tick_params(axis="y", length=0, pad=8)
    ax.invert_yaxis()
    ax.set_xlim(0, 2.45)
    ax.set_xlabel("extra x/X0 [%], one place at a time, no safety factor", fontsize=12)
    ax.spines[["top", "right"]].set_visible(False)
    ax.axvline(0, color=ADDED, lw=6, clip_on=False, zorder=5, label="FSR d0 target: 0 (already over)")
    for i, place in enumerate(order):
        x = momentum_limit_places().get(place)
        if x is not None:
            ax.plot(x, i + 0.49, "D", color=ADDED, ms=8, zorder=6)
            ax.text(x + 0.04, i + 0.49, f"momentum limit {x:.1f} %", va="center", fontsize=10.5, color=ADDED)
    ax.plot([], [], "D", color=ADDED, ms=8, ls="none", label="momentum 0.2 % limit")
    ax.legend(frameon=False, loc="upper right", fontsize=11.5)
    fig.tight_layout()
    fig.savefig(FIG / "allowances.png", dpi=180)


def impact_parameter():
    fig, ax = plt.subplots(figsize=(9, 5.2))
    origin, decay = np.array([0.0, 0.0]), np.array([3.4, 1.7])
    unit = lambda angle: np.array([np.cos(np.radians(angle)), np.sin(np.radians(angle))])
    ax.plot(*np.c_[origin, decay], color=INK, lw=2, ls="--")
    for angle, colour in ((12, "#257de0"), (38, GREY), (64, GREY)):
        ax.plot(*np.c_[decay, decay + 3.8 * unit(angle)], color=colour, lw=2)
    along = unit(12)
    foot = decay + np.dot(origin - decay, along) * along  # closest point of the extended track
    ax.plot(*np.c_[foot - 1.2 * along, decay], color="#257de0", lw=1.6, ls=":")
    ax.annotate("", foot, origin, arrowprops={"arrowstyle": "<->", "color": "#c0392b", "lw": 2,
                                              "shrinkA": 0, "shrinkB": 0})
    ax.text(*(foot / 2 + [-0.2, 0]), "d0", color="#c0392b", fontsize=17, ha="right", va="center", fontweight="bold")
    ax.plot(*origin, marker="o", color=INK, ms=9)
    ax.plot(*decay, marker="o", color=INK, ms=6)
    ax.text(-0.3, -0.45, "collision point", fontsize=12)
    ax.text(2.0, 0.55, "B meson", fontsize=12)
    ax.text(decay[0] + 0.25, decay[1] - 0.35, "B decays here", fontsize=12)
    ax.text(*(decay + 3.8 * along + [-0.2, 0.3]), "a track from the decay", color="#257de0", fontsize=12, ha="center")
    ax.text(-1.0, 1.55, "the same track, extended backwards", color="#257de0", fontsize=11)
    ax.text(-2.0, 4.9, "view along the beam, not to scale", fontsize=10, color="#666666")
    ax.set_xlim(-2.2, 8.2)
    ax.set_ylim(-0.8, 5.3)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.tight_layout()
    fig.savefig(FIG / "impact_parameter.png", dpi=180)


if __name__ == "__main__":
    where()
    d0_curve()
    where_we_stand()
    degradation()
    allowances()
    impact_parameter()
    print(f"# written: {FIG}")
