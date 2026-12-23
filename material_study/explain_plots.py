#!/usr/bin/env python3
"""
Figures for the definition and result slides: one sketch per quantity (fig/sketch_*.png) and the curves (fig/res_*.png).
d0, momentum and angle curves are the model today (same card and tool as scan_material.py); the calorimeter curves are
only the FSR Table 13 formulae.  Same setup as scan_material.py.
"""

import shutil
import tempfile
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

import scan_material as scan

plt.rcParams["text.usetex"] = False
FIG = scan.HERE / "fig"
FIG.mkdir(exist_ok=True)
INK, GREY, BLUE, ORANGE, RED = "#1a1a1a", "#9a9a9a", "#257de0", "#f47230", "#c0392b"
LIMIT = "#c0101f"  # the FSR requirement, as in slide_plots.py


def sketch_axis(ax, xlim, ylim):
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal")
    ax.axis("off")


def grid(ax):
    ax.grid(True, which="both", color="#e5e5e5", lw=0.6)


def model(p, theta, res=True, ms=True):
    geom = scan.ROOT.SolGeom(str(scan.CARD).encode())
    geom.SetBfield(scan.BFIELD)
    return scan.perf_multi.eval_point(p, theta, geom, 3, 6, True, res, ms)


def target_d0(p, theta):
    """FSR Table 13: 3 um (+) 15 um / (p sin^1.5 theta)."""
    return np.hypot(3.0, 15.0 / (p * np.sin(np.radians(theta)) ** 1.5))


def save_sketch(fig, name):
    fig.tight_layout()
    fig.savefig(FIG / f"sketch_{name}.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def sketch_d0():
    fig, top = plt.subplots(figsize=(7.2, 3.4))
    # sketch: a B meson decays away from the collision point; one of its tracks, extended back, misses that point
    origin, decay = np.array([0.0, 0.0]), np.array([3.4, 1.7])
    unit = lambda angle: np.array([np.cos(np.radians(angle)), np.sin(np.radians(angle))])
    top.plot(*np.c_[origin, decay], color=INK, lw=2, ls="--")
    for angle, colour in ((12, BLUE), (38, GREY), (64, GREY)):
        top.plot(*np.c_[decay, decay + 3.8 * unit(angle)], color=colour, lw=2)
    along = unit(12)
    foot = decay + np.dot(origin - decay, along) * along  # closest point of the extended track
    top.plot(*np.c_[foot - 1.2 * along, decay], color=BLUE, lw=1.6, ls=":")
    top.annotate("", foot, origin, arrowprops={"arrowstyle": "<->", "color": RED, "lw": 2, "shrinkA": 0, "shrinkB": 0})
    top.text(*(foot / 2 + [-0.2, 0]), "d0", color=RED, fontsize=15, ha="right", va="center", fontweight="bold")
    top.plot(*origin, marker="o", color=INK, ms=8)
    top.plot(*decay, marker="o", color=INK, ms=5)
    top.text(-0.3, -0.65, "collision point", fontsize=13)
    top.text(2.0, 0.45, "B meson", fontsize=13)
    top.text(decay[0] + 0.25, decay[1] - 0.45, "B decays here", fontsize=13)
    top.text(*(decay + 3.8 * along + [0.15, 0]), "a track from the decay", color=BLUE, fontsize=13, va="center")
    top.text(-2.6, 2.35, "the same track, extended back", color=BLUE, fontsize=12)
    top.text(-2.6, 4.4, "view along the beam, not to scale", fontsize=12, color="#666666")
    sketch_axis(top, (-3.0, 11.0), (-0.9, 5.4))
    save_sketch(fig, "d0")


def sketch_momentum():
    fig, top = plt.subplots(figsize=(7.2, 2.3))
    # sketch: a track bending in the field, seen along the beam; the sagitta is exaggerated
    x = np.linspace(0, 10, 200)
    bend = 1.5 * (1 - ((x - 5) / 5) ** 2)
    top.plot([0, 10], [0, 0], color=GREY, lw=1.6, ls="--")
    top.plot(x, bend, color=BLUE, lw=2.5)
    for hit in (0.6, 1.3, 2.4, 4, 6, 8, 9.6):
        top.plot(hit, 1.5 * (1 - ((hit - 5) / 5) ** 2), marker="o", color=INK, ms=6)
    top.annotate("", (5, 1.5), (5, 0), arrowprops={"arrowstyle": "<->", "color": RED, "lw": 2, "shrinkA": 0, "shrinkB": 0})
    top.text(5.2, 0.6, "sagitta s", color=RED, fontsize=13, fontweight="bold")
    top.text(0, -0.55, "collision point", fontsize=13)
    top.text(10, -0.55, "outer tracker, L ≈ 2 m", fontsize=13, ha="right")
    top.text(8.2, 1.35, "track", color=BLUE, fontsize=12)
    top.text(0, 2.05, "view along the beam, bending exaggerated; dots: hits", fontsize=12, color="#666666")
    sketch_axis(top, (-0.4, 10.4), (-0.8, 2.3))
    save_sketch(fig, "momentum")


def sketch_angle():
    fig, top = plt.subplots(figsize=(7.2, 4.3))
    # sketch: a muon pair that is not back to back, because the two beam energies differ in this collision
    origin = np.array([0.0, 0.0])
    unit = lambda angle: np.array([np.cos(np.radians(angle)), np.sin(np.radians(angle))])
    top.annotate("", (-0.25, 0), (-5, 0), arrowprops={"arrowstyle": "->", "color": INK, "lw": 2.5})
    top.annotate("", (0.25, 0), (5, 0), arrowprops={"arrowstyle": "->", "color": INK, "lw": 1.6})
    top.text(-5, 0.2, "e⁻ beam", fontsize=12)
    top.text(5, 0.2, "e⁺ beam", fontsize=12, ha="right")
    for direction, label in ((62, "μ⁺"), (-105, "μ⁻")):
        top.annotate("", origin + 2.4 * unit(direction), origin, arrowprops={"arrowstyle": "->", "color": BLUE, "lw": 2.5})
        top.text(*(origin + 2.75 * unit(direction)), label, color=BLUE, fontsize=15, ha="center", va="center")
    top.plot([0, -2.2 * unit(62)[0]], [0, -2.2 * unit(62)[1]], color=GREY, lw=1.4, ls=":")
    top.text(-1.5, -2.2, "back to\nback", color="#666666", fontsize=12, ha="right")
    top.text(1.0, 0.35, "θ", color=RED, fontsize=16)
    arc = np.radians(np.linspace(0, 62, 30))
    top.plot(0.8 * np.cos(arc), 0.8 * np.sin(arc), color=RED, lw=2)
    top.text(-5, 2.7, "side view, not to scale", fontsize=12, color="#666666")
    sketch_axis(top, (-5.3, 5.3), (-3.2, 3.0))
    save_sketch(fig, "angle")


def sketch_energy():
    fig, top = plt.subplots(figsize=(7.2, 3.3))
    # sketch: tracker, then the two calorimeters; an electron or photon stops in the first, a hadron reaches the second
    for x, width, colour, label in ((0, 3, "#eef3f8", "tracker"), (3.2, 2.4, "#d6ead9", "ECAL"), (5.8, 4.2, "#f7e6cf", "HCAL")):
        top.add_patch(Rectangle((x, -2), width, 4.4, color=colour))
        top.text(x + width / 2, 2.05, label, ha="center", va="center", fontsize=13)
    rng = np.random.default_rng(1)

    def shower(start, height, reach, spread, colour, count):
        for _ in range(count):
            end = np.array([start + rng.uniform(0.4, 1) * reach, height + rng.normal(0, spread)])
            top.plot([start, end[0]], [height, end[1]], color=colour, lw=1)

    top.plot([0, 3.4], [0.9, 0.9], color=BLUE, lw=2)
    shower(3.4, 0.9, 1.9, 0.3, BLUE, 25)
    top.plot([0, 6.1], [-0.9, -0.9], color=ORANGE, lw=2)
    shower(6.1, -0.9, 3.5, 0.45, ORANGE, 30)
    top.text(0.2, 1.15, "electron, photon", color=BLUE, fontsize=13)
    top.text(0.2, -0.65, "hadron", color="#b4501c", fontsize=13)
    sketch_axis(top, (-0.1, 10.1), (-2.1, 2.5))
    save_sketch(fig, "energy")


# the curves, drawn small: several of them share one slide
SMALL = {"font.size": 12, "axes.labelsize": 12, "xtick.labelsize": 11, "ytick.labelsize": 11, "legend.fontsize": 10.5}


def panel():
    return plt.subplots(figsize=(5.0, 3.2))


def save_panel(fig, ax, name, xlabel="momentum p [GeV]"):
    ax.set_xscale("log")
    ax.set_xlim(1, 100)
    ax.set_xticks([1, 10, 100], ["1", "10", "100"])
    ax.set_xlabel(xlabel)
    grid(ax)
    fig.tight_layout(pad=0.4)
    fig.savefig(FIG / f"res_{name}.png", dpi=200)
    plt.close(fig)


def curves_d0():
    p = np.geomspace(1, 100, 200)
    sigma = {theta: np.array([model(v, theta)["D"] for v in p]) for theta in (90, 20)}  # already in um
    fig, ax = panel()
    for theta, colour in ((90, BLUE), (20, ORANGE)):
        ax.plot(p, sigma[theta], color=colour, lw=2, label=f"model, θ = {theta}°")
        ax.plot(p, target_d0(p, theta), color=LIMIT, lw=2, ls="--", label="FSR" if theta == 20 else None)
    ax.set_yscale("log")
    ax.set_ylim(1.5, 100)
    ax.set_yticks([3, 10, 30, 100], ["3", "10", "30", "100"])
    ax.set_ylabel("σ(d0) [µm]")
    ax.legend(frameon=False, loc="upper right")
    save_panel(fig, ax, "d0")
    # the same as a ratio: the excess is too small to see on the log scale above
    fig, ax = panel()
    for theta, colour in ((90, BLUE), (20, ORANGE)):
        ratio = sigma[theta] / target_d0(p, theta)
        ax.plot(p, ratio, color=colour, lw=2, label=f"θ = {theta}°")
        worst = ratio.argmax()
        ax.text(p[worst], ratio[worst] + 0.03, f"{ratio[worst]:.2f}×", color=colour, fontsize=12, fontweight="bold", ha="center")
    ax.axhline(1, color=LIMIT, lw=2, ls="--")
    ax.axhspan(1, 1.25, color=LIMIT, alpha=0.08)
    ax.text(1.08, 1.19, "over", color=LIMIT, fontsize=11)
    ax.set_ylim(0.6, 1.25)
    ax.set_ylabel("model / FSR")
    ax.legend(frameon=False, loc="lower left")
    save_panel(fig, ax, "d0_ratio")


def curves_momentum():
    """Model today at 90 degrees, split into its two sources."""
    p = np.geomspace(1, 100, 60)
    fig, ax = panel()
    for label, colour, style, res, ms in (("model", BLUE, "-", True, True), ("hits alone", INK, ":", True, False),
                                          ("scattering alone", ORANGE, "--", False, True)):
        ax.plot(p, [100 * model(v, 90, res, ms)["Pt"] for v in p], color=colour, lw=2, ls=style, label=label)
    ax.plot(50, 0.2, marker="v", color=LIMIT, ms=10, ls="none", label="FSR 0.2 % / 0.1 %")
    ax.plot(50, 0.1, marker="v", color=LIMIT, ms=10, mfc="white", ls="none")
    ax.set_yscale("log")
    ax.set_ylim(0.01, 1)
    ax.set_yticks([0.01, 0.1, 1], ["0.01", "0.1", "1"])
    ax.set_ylabel("σ(p)/p [%]")
    ax.legend(frameon=False, loc="upper left")
    save_panel(fig, ax, "momentum")


def curves_angle():
    p = np.geomspace(1, 100, 60)
    fig, ax = panel()
    for theta, colour in ((90, BLUE), (20, ORANGE)):
        ax.plot(p, [1e3 * model(v, theta)["Theta"] for v in p], color=colour, lw=2, label=f"model, θ = {theta}°")
    # a point, not a line: the number is set for muons from Z decays only, none is given at other momenta
    ax.plot(45, 0.1, marker="v", color=LIMIT, ms=11, ls="none", label="FSR 0.1 mrad (Z → μμ)")
    ax.set_yscale("log")
    ax.set_ylabel("σ(θ) [mrad]")
    ax.legend(frameon=False, loc="upper right")
    save_panel(fig, ax, "angle")


def curves_energy():
    """Requirements only, no model: in red like every requirement."""
    e = np.geomspace(1, 100, 100)
    fig, ax = panel()
    for a, colour, style, label in ((50, "#e8707a", "-", "HCAL 50 %/√E"), (30, "#e8707a", "--", "HCAL 30 %/√E"),
                                    (10, LIMIT, "-", "ECAL 10 %/√E"), (3, LIMIT, "--", "ECAL 3 %/√E")):
        ax.plot(e, a / np.sqrt(e), color=colour, lw=2, ls=style, label=label)
    ax.set_yscale("log")
    ax.set_ylim(0.25, 300)
    ax.set_yticks([0.3, 1, 3, 10, 30], ["0.3", "1", "3", "10", "30"])
    ax.set_ylabel("required σ(E)/E [%]")
    ax.legend(frameon=False, ncol=2, loc="upper right")
    save_panel(fig, ax, "energy", "energy E [GeV]")


if __name__ == "__main__":
    build = Path(tempfile.mkdtemp(prefix="kalman_"))  # compile a copy, as scan_material.py does: nothing written in that repo
    shutil.copytree(scan.KALMAN / "examples" / "classes", build / "examples" / "classes",
                    ignore=shutil.ignore_patterns("*.so", "*.d", "*.pcm"))
    scan.perf_multi.load_cpp(str(build / "examples" / "classes"), True)
    scan.ROOT.gRandom.SetSeed(1)
    for draw in (sketch_d0, sketch_momentum, sketch_angle, sketch_energy):
        draw()
    with plt.rc_context(SMALL):
        for draw in (curves_d0, curves_momentum, curves_angle, curves_energy):
            draw()
    for p in (1, 5, 20, 50):
        print(f"p={p} GeV sigma(d0) [um], required / model: " + "; ".join(
            f"{t}deg {target_d0(p, t):.2f} / {model(p, t)['D']:.2f}" for t in (90, 20)))
    for p in (1, 10, 50):
        total, hits, ms = (100 * model(p, 90, *flags)["Pt"] for flags in ((True, True), (True, False), (False, True)))
        print(f"p={p} GeV sigma(p)/p total {total:.4f} % hits {hits:.4f} % scattering {ms:.4f} %; "
              f"sigma(theta) 90deg {1e3 * model(p, 90)['Theta']:.4f} mrad, 20deg {1e3 * model(p, 20)['Theta']:.4f} mrad")
    print(f"# written: {FIG}")
