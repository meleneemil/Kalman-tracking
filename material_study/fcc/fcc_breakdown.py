#!/usr/bin/env python3
"""
What today's tracker material is made of, at theta = 90 deg: active, structure, cables, cooling.
    source /cvmfs/sw-nightlies.hsf.org/key4hep/setup.sh
    python3 fcc_breakdown.py IDEA <compact.xml>     # walks the k4geo geometry, writes breakdown_IDEA.csv
    python3 fcc_breakdown.py plot                   # table (breakdown.md) and slide plot, from the csv files
Lines from the origin, 90 +- 3 deg, spread in phi. The class of a volume follows from its name and material.
The allowance drawn on top is read from ../scan/scenarios.json; the card comparison from the Kalman geometry file.
"""
import csv
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CARD = os.path.join(HERE, "../GeoIDEA_NewDCH_clean.txt")
CLASSES = ["sensors and chips", "gas and wires", "support structure", "cables on the stave", "cooling on the stave", "air"]
PLACES = [(1.25, 1.9, "inner layer 1"), (1.9, 2.9, "inner layer 2"), (2.9, 4.3, "inner layer 3"), (4.3, 8.0, "tube at 5 cm"),
          (8.0, 22.0, "outer layer 1"), (22.0, 34.0, "outer layer 2")]
# tracker parts by the name of the top-level detector, which differs between the concepts ("SiWrB", "Silicon wrapper")
TRACKER = {"vertex detector": r"vertex", "drift chamber": r"dch|drift", "silicon wrapper": r"siwr|wrapper"}


def classify(detector, path, material):
    if material == "Air":
        return "air"
    if detector == "drift chamber":
        return "support structure" if re.search("vessel", path) else "gas and wires"
    if re.search("coolingPipes", path):
        return "cooling on the stave"
    if re.search("flex", path):
        return "cables on the stave"
    if material in ("Silicon", "G4_Si"):
        return "sensors and chips"
    if re.search("support|vertex_tube", path):
        return "support structure"
    raise ValueError(f"unclassified volume: {detector} {path} {material}")


def walk(name, compact):
    import dd4hep
    import numpy as np
    import ROOT
    ROOT.gInterpreter.Declare(r"""
    #include "TGeoManager.h"
    #include <cmath>
    #include <map>
    #include <string>
    std::map<std::string, double> acc;  // top index|path|material|radius bin (mm) -> sum of length / X0
    void walk(double theta, double phi) {
      double o[3] = {0,0,0}, d[3] = {std::sin(theta)*std::cos(phi), std::sin(theta)*std::sin(phi), std::cos(theta)};
      gGeoManager->InitTrack(o, d);
      double t = 0;
      for (int step = 0; step < 100000 && !gGeoManager->IsOutside(); ++step) {
        int level = gGeoManager->GetLevel();
        TGeoVolume *v = gGeoManager->GetCurrentVolume();
        std::string path;
        int top = -1;
        if (level > 0) {
          top = gGeoManager->GetTopVolume()->GetNodes()->IndexOf(gGeoManager->GetMother(level - 1));
          for (int up = level - 2; up >= 0; --up) path += std::string(gGeoManager->GetMother(up)->GetVolume()->GetName()) + "/";
          path += v->GetName();
        }
        double radlen = v->GetMaterial()->GetRadLen();
        std::string material = v->GetMaterial()->GetName();
        gGeoManager->FindNextBoundaryAndStep();
        double len = gGeoManager->GetStep();
        if (top >= 0 && radlen > 0) {
          int rbin = int(std::floor((t + 0.5 * len) * std::sin(theta) * 10));
          acc[std::to_string(top) + "|" + path + "|" + material + "|" + std::to_string(rbin)] += len / radlen;
        }
        t += len;
        if (t * std::sin(theta) > 215.) break;
      }
    }
    """)
    description = dd4hep.Detector.getInstance()
    description.fromXML(compact)
    top = ROOT.gGeoManager.GetTopVolume().GetNodes()
    names = {top.IndexOf(e.placement().ptr()): str(n) for n, e in description.world().children() if e.placement().isValid()}
    n = 3600
    rng = np.random.default_rng(1)
    for i in range(n):
        ROOT.walk(math.radians(90 + rng.uniform(-3, 3)), 2 * math.pi * (i + 0.37) / n)
    with open(os.path.join(HERE, f"breakdown_{name}.csv"), "w", newline="") as handle:
        out = csv.writer(handle)
        out.writerow(["detector", "volume", "material", "radius_cm", "x0_percent"])
        for key, value in ROOT.acc:
            index, path, material, rbin = str(key).split("|")
            out.writerow([names.get(int(index), "?"), path, material, int(rbin) / 10, f"{100 * value / n:.6f}"])


def read(name):
    with open(os.path.join(HERE, f"breakdown_{name}.csv")) as handle:
        rows = list(csv.DictReader(handle))
    for r in rows:
        r["detector"] = next((part for part, pattern in TRACKER.items() if re.search(pattern, r["detector"], re.IGNORECASE)), None)
    rows = [r for r in rows if r["detector"]]
    for part in TRACKER:
        if not any(r["detector"] == part for r in rows):
            raise ValueError(f"no {part} found in breakdown_{name}.csv")
    for r in rows:
        r["class"] = classify(r["detector"], r["volume"], r["material"])
        r["x"], r["r"] = float(r["x0_percent"]), float(r["radius_cm"])
    return rows


def total(rows, **where):
    return sum(r["x"] for r in rows if all(r[k] == v for k, v in where.items()))


def card():
    """x/X0 [%] of the fast-simulation geometry, barrel only: vertex layers, drift chamber, wrapper."""
    sums = {}
    with open(CARD) as handle:
        for line in handle:
            f = line.split()
            if len(f) > 6 and f[0] == "1":
                label = f[1]
                sums.setdefault(label, []).append(100 * float(f[5]) / float(f[6]))
    return {"inner vertex layers": sum(sums["VTXLOW"]), "outer vertex layers": sum(sums["VTXHIGH"]),
            "drift chamber inner wall": sum(sums["DCHCANI"]), "drift chamber gas and wires": sum(sums["DCH"]),
            "drift chamber outer wall": sum(sums["DCHCANO"]), "silicon wrapper": sum(sums["BSILWRP"])}


def table(header, rows):
    return ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)] + ["| " + " | ".join(r) + " |" for r in rows] + [""]


def report(data):
    lines = ["# What the modelled tracker material is made of", "",
             "Made by `fcc/fcc_breakdown.py`, theta = 90 +- 3 deg, % X0, k4geo of 2026-12-22. Without the beam pipe.", ""]
    for name, rows in data.items():
        everything = total(rows)
        body = [[c] + [f"{sum(r['x'] for r in rows if r['class'] == c and r['detector'] == d):.2f}" for d in TRACKER]
                + [f"{total(rows, **{'class': c}):.2f}", f"{100 * total(rows, **{'class': c}) / everything:.0f} %"] for c in CLASSES]
        body.append(["**total**"] + [f"{total(rows, detector=d):.2f}" for d in TRACKER] + [f"{everything:.2f}", "100 %"])
        lines += [f"## {name}", ""] + table(["% X0"] + list(TRACKER) + ["tracker", "share"], body)
    rows = data["IDEA"]
    body = []
    for lo, hi, place in PLACES:
        sel = [r for r in rows if r["detector"] == "vertex detector" and lo <= r["r"] < hi]
        body.append([place] + [f"{sum(r['x'] for r in sel if r['class'] == c):.3f}" for c in CLASSES if c != "gas and wires"]
                    + [f"{sum(r['x'] for r in sel):.3f}"])
    lines += ["## IDEA vertex detector, place by place", ""] + table(["place"] + [c for c in CLASSES if c != "gas and wires"] + ["total"], body)

    def vertex(lo, hi):
        return sum(r["x"] for r in rows if r["detector"] == "vertex detector" and lo <= r["r"] < hi)

    wall = lambda lo, hi: sum(r["x"] for r in rows if r["detector"] == "drift chamber" and r["class"] == "support structure" and lo <= r["r"] < hi)
    model = {"inner vertex layers": vertex(1.25, 4.3), "outer vertex layers": vertex(8, 34), "drift chamber inner wall": wall(0, 100),
             "drift chamber gas and wires": total(rows, detector="drift chamber", **{"class": "gas and wires"}),
             "drift chamber outer wall": wall(100, 300), "silicon wrapper": total(rows, detector="silicon wrapper")}
    fast = card()
    lines += ["## Fast-simulation card against the k4geo model (IDEA)", ""]
    lines += table(["", "card", "k4geo", "card / k4geo"], [[k, f"{fast[k]:.2f}", f"{model[k]:.2f}", f"{fast[k] / model[k]:.2f}"] for k in model])
    with open(os.path.join(HERE, "../scan/breakdown.md"), "w") as handle:
        handle.write("\n".join(lines))
    print("\n".join(lines))


def plot(rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    with open(os.path.join(HERE, "../scan/scenarios.json")) as handle:
        scenarios = json.load(handle)
    places = [p for p in PLACES if p[2] != "tube at 5 cm"]
    classes = [("sensors and chips", "#257de0"), ("support structure", "#f47230"), ("cables on the stave", "#00b894"),
               ("cooling on the stave", "#f2a600"), ("air", "#b9bfc6")]
    fig, ax = plt.subplots(figsize=(11, 5.6))
    bottom = [0.0] * len(places)
    for label, colour in classes:
        values = [sum(r["x"] for r in rows if r["detector"] == "vertex detector" and lo <= r["r"] < hi and r["class"] == label) for lo, hi, _ in places]
        ax.bar(range(len(places)), values, 0.62, bottom=bottom, color=colour, label=label, edgecolor="white", linewidth=1.2)
        bottom = [b + v for b, v in zip(bottom, values)]
    base = list(bottom)
    previous = [0.0] * len(places)
    for key, hatch in (("A", "////"), ("B", "\\\\\\\\"), ("C", "....")):
        extra = [allowance(scenarios, key, place) for _, _, place in places]
        ax.bar(range(len(places)), [e - p for e, p in zip(extra, previous)], 0.62, bottom=[b + p for b, p in zip(base, previous)],
               facecolor="white", edgecolor="#4a5560", hatch=hatch, linewidth=0.8, label=f"allowed on top, scenario {key}")
        previous = extra
    need = json.load(open(os.path.join(HERE, "../scan/requirements.json")))
    for i, ((_, _, place), b) in enumerate(zip(places, base)):
        card_xx0 = (280e-6 if place.startswith("inner") else 470e-6) / 0.0937  # silicon-equivalent layer of the card
        si = need["sensor_thickness_m"] / 0.0937
        limit = b * (si + need["d0_factor"] * (card_xx0 - si)) / card_xx0  # card's factor applied to this layer
        ax.plot([i - 0.38, i + 0.38], [limit, limit], color="#c0101f", lw=3.5, zorder=5,
                label="FSR d0 target: today's layer should be below this" if i == 0 else None)
    for i, (b, p) in enumerate(zip(base, previous)):
        ax.text(i, b + p + 0.012, f"{b:.2f} today\n+{p:.2f} (C)", ha="center", va="bottom", fontsize=9)
    ax.set_xticks(range(len(places)), [p[2] for p in places])
    ax.set_ylabel("x/X0 at 90 deg [%]")
    ax.set_ylim(0, 1.12)
    ax.set_title("IDEA vertex layers: today's material and the extra allowed (all places filled at once, no safety factor)", fontsize=11)
    ax.legend(frameon=False, ncol=2, fontsize=9, loc="upper left")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    os.makedirs(os.path.join(HERE, "../fig"), exist_ok=True)
    fig.savefig(os.path.join(HERE, "../fig/breakdown.png"), dpi=150)


def allowance(scenarios, key, place):
    wanted = "inner vertex layer" if place.startswith("inner") else "outer vertex layer"
    for name, value in scenarios["results"][f"{key} 2"]["amounts_percent"].items():  # at 2 T
        if wanted in name:
            return value
    raise KeyError(f"no allowance for {wanted} in scenario {key}")


if __name__ == "__main__":
    if sys.argv[1] == "plot":
        data = {n: read(n) for n in ("IDEA", "ALLEGRO") if os.path.exists(os.path.join(HERE, f"breakdown_{n}.csv"))}
        report(data)
        plot(data["IDEA"])
    else:
        walk(sys.argv[1], sys.argv[2])
