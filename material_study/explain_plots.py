#!/usr/bin/env python3
"""
Figures for the slides that explain the resolutions other than d0: momentum, track angle, calorimeter energy.
Momentum and angle curves are the model today (same card and tool as scan_material.py); the energy curves are
only the FSR Table 13 formulae.  Same setup as scan_material.py.  Writes fig/explain_*.png.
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


def momentum():
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(7.2, 7.4), height_ratios=[1, 1.35])
    # sketch: a track bending in the field, seen along the beam; the sagitta is exaggerated
    x = np.linspace(0, 10, 200)
    bend = 1.5 * (1 - ((x - 5) / 5) ** 2)
    top.plot([0, 10], [0, 0], color=GREY, lw=1.6, ls="--")
    top.plot(x, bend, color=BLUE, lw=2.5)
    for hit in (0.6, 1.3, 2.4, 4, 6, 8, 9.6):
        top.plot(hit, 1.5 * (1 - ((hit - 5) / 5) ** 2), marker="o", color=INK, ms=6)
    top.annotate("", (5, 1.5), (5, 0), arrowprops={"arrowstyle": "<->", "color": RED, "lw": 2, "shrinkA": 0, "shrinkB": 0})
    top.text(5.2, 0.6, "sagitta s", color=RED, fontsize=13, fontweight="bold")
    top.text(0, -0.55, "collision point", fontsize=11)
    top.text(10, -0.55, "outer tracker, L ≈ 2 m", fontsize=11, ha="right")
    top.text(8.2, 1.35, "track", color=BLUE, fontsize=12)
    top.text(0, 2.05, "view along the beam, bending exaggerated; dots: hits", fontsize=10, color="#666666")
    sketch_axis(top, (-0.4, 10.4), (-0.8, 2.3))
    # model today at 90 degrees, split into its two sources
    p = np.geomspace(1, 100, 60)
    for label, colour, style, res, ms in (("model today", BLUE, "-", True, True), ("hit precision alone", INK, ":", True, False),
                                          ("multiple scattering alone", ORANGE, "--", False, True)):
        bottom.plot(p, [100 * model(v, 90, res, ms)["Pt"] for v in p], color=colour, lw=2, ls=style, label=label)
    bottom.plot(50, 0.2, marker="v", color=RED, ms=10, ls="none", label="FSR: 0.2 % (aggressive 0.1 %)")
    bottom.plot(50, 0.1, marker="v", color=RED, ms=10, mfc="white", ls="none")
    bottom.set_xscale("log")
    bottom.set_yscale("log")
    bottom.set_ylim(0.01, 1)
    bottom.set_yticks([0.01, 0.1, 1], ["0.01", "0.1", "1"])
    bottom.set_xlabel("momentum p [GeV], θ = 90°")
    bottom.set_ylabel("σ(p)/p [%]")
    bottom.legend(frameon=False, fontsize=10, loc="upper left")
    grid(bottom)
    fig.tight_layout()
    fig.savefig(FIG / "explain_momentum.png", dpi=180)


def angle():
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(7.2, 7.4), height_ratios=[1, 1.35])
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
    top.text(-1.5, -2.2, "back to\nback", color="#666666", fontsize=10, ha="right")
    top.text(1.0, 0.35, "θ", color=RED, fontsize=16)
    arc = np.radians(np.linspace(0, 62, 30))
    top.plot(0.8 * np.cos(arc), 0.8 * np.sin(arc), color=RED, lw=2)
    top.text(-5, 2.7, "side view, not to scale", fontsize=10, color="#666666")
    sketch_axis(top, (-5.3, 5.3), (-3.2, 3.0))
    p = np.geomspace(1, 100, 60)
    for theta, colour in ((90, BLUE), (20, ORANGE)):
        bottom.plot(p, [1e3 * model(v, theta)["Theta"] for v in p], color=colour, lw=2, label=f"model today, θ = {theta}°")
    bottom.axhline(0.1, color=RED, lw=2, ls="--", label="FSR: 0.1 mrad (muons near 45 GeV)")
    bottom.set_xscale("log")
    bottom.set_yscale("log")
    bottom.set_xlabel("momentum p [GeV]")
    bottom.set_ylabel("σ(θ) [mrad]")
    bottom.legend(frameon=False, fontsize=10, loc="upper right")
    grid(bottom)
    fig.tight_layout()
    fig.savefig(FIG / "explain_angle.png", dpi=180)


def energy():
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(7.2, 7.4), height_ratios=[1, 1.35])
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
    top.text(0.2, 1.15, "electron, photon", color=BLUE, fontsize=11)
    top.text(0.2, -0.65, "hadron", color="#b4501c", fontsize=11)
    sketch_axis(top, (-0.1, 10.1), (-2.1, 2.5))
    e = np.geomspace(1, 100, 100)
    for a, colour, style, label in ((50, ORANGE, "-", "HCAL 50 %/√E"), (30, ORANGE, "--", "HCAL 30 %/√E (aggressive)"),
                                    (10, BLUE, "-", "ECAL 10 %/√E"), (3, BLUE, "--", "ECAL 3 %/√E (aggressive)")):
        bottom.plot(e, a / np.sqrt(e), color=colour, lw=2, ls=style, label=label)
    bottom.set_xscale("log")
    bottom.set_yscale("log")
    bottom.set_yticks([0.3, 1, 3, 10, 30], ["0.3", "1", "3", "10", "30"])
    bottom.set_xlabel("energy E [GeV]")
    bottom.set_ylabel("required σ(E)/E [%]")
    bottom.legend(frameon=False, fontsize=10, ncol=2, loc="upper right")
    bottom.set_ylim(0.25, 150)
    grid(bottom)
    fig.tight_layout()
    fig.savefig(FIG / "explain_energy.png", dpi=180)


if __name__ == "__main__":
    build = Path(tempfile.mkdtemp(prefix="kalman_"))  # compile a copy, as scan_material.py does: nothing written in that repo
    shutil.copytree(scan.KALMAN / "examples" / "classes", build / "examples" / "classes",
                    ignore=shutil.ignore_patterns("*.so", "*.d", "*.pcm"))
    scan.perf_multi.load_cpp(str(build / "examples" / "classes"), True)
    scan.ROOT.gRandom.SetSeed(1)
    momentum()
    angle()
    energy()
    for p in (1, 10, 50):
        total, hits, ms = (100 * model(p, 90, *flags)["Pt"] for flags in ((True, True), (True, False), (False, True)))
        print(f"p={p} GeV sigma(p)/p total {total:.4f} % hits {hits:.4f} % scattering {ms:.4f} %; "
              f"sigma(theta) 90deg {1e3 * model(p, 90)['Theta']:.4f} mrad, 20deg {1e3 * model(p, 20)['Theta']:.4f} mrad")
    print(f"# written: {FIG}")
