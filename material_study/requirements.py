#!/usr/bin/env python3
"""
Today's design against the FSR requirements as written, expressed as material.

Scans a factor s on the non-active part of the vertex layers and disks in the card (everything above the 50 um of
sensor silicon); beam pipe, drift chamber and wrapper stay. s = 1 is today's model, s = 0 bare sensors.
Setup as scan_material.py.  Writes scan/requirements.md and .json.
"""

import json
import shutil
import tempfile
from pathlib import Path

import numpy as np

import scan_material as scan
from scenarios import target_d0

SENSOR = 50e-6  # m, sensor silicon, inner and outer layers (k4geo VertexComplete_IDEA_o1_v03.xml)
PT = np.geomspace(1, 100, 25)


def main():
    build = Path(tempfile.mkdtemp(prefix="kalman_"))
    shutil.copytree(scan.KALMAN / "examples" / "classes", build / "examples" / "classes",
                    ignore=shutil.ignore_patterns("*.so", "*.d", "*.pcm"))
    scan.perf_multi.load_cpp(str(build / "examples" / "classes"), True)
    card = build / "card.txt"
    limits = scan.FSR["momentum_limit_percent"]
    p_mom = scan.FSR["momentum_at_pt_GeV"]

    def evaluate(s):
        """Worst sigma(d0) / target per angle, and the momentum resolution in percent, with factor s."""
        lines = []
        for line in scan.CARD.read_text().split("\n"):
            f = line.split()
            if len(f) > 5 and f[1].startswith("VTX"):
                f[5] = f"{SENSOR + s * (float(f[5]) - SENSOR):.4e}"
                line = " ".join(f)
            if line.strip():
                lines.append(line)
        card.write_text("\n".join(lines) + "\n")
        geom = scan.ROOT.SolGeom(str(card).encode())
        geom.SetBfield(scan.BFIELD)
        fit = lambda p, theta: scan.perf_multi.eval_point(float(p), theta, geom, 3, 6, True, True, True)
        d0 = {theta: max(fit(pt / np.sin(np.radians(theta)), theta)["D"]
                         / target_d0(pt / np.sin(np.radians(theta)), theta) for pt in PT) for theta in scan.THETAS}
        return d0, 100 * fit(p_mom, 90)["Pt"]

    out = {"today": evaluate(1.0), "sensors only": evaluate(0.0)}
    worst = lambda s: max(evaluate(s)[0].values())
    factor = None
    if max(out["sensors only"][0].values()) <= 1:
        low, high = 0.0, 1.0
        for _ in range(12):
            mid = (low + high) / 2
            low, high = (mid, high) if worst(mid) <= 1 else (low, mid)
        factor = low
        out["meets d0"] = evaluate(factor)

    lines = ["# Today's model against the FSR requirements (IDEA card, 2 T)", "",
             "Factor on the non-active part of the vertex layers and disks (all but 50 um of silicon per layer).", "",
             "| Case | " + " | ".join(f"d0 / target, {t} deg" for t in scan.THETAS) + " | sigma(p)/p at 50 GeV |",
             "|---" * (len(scan.THETAS) + 2) + "|"]
    for name, (d0, momentum) in out.items():
        label = f"{name} (factor {factor:.2f})" if name == "meets d0" else name
        lines.append(f"| {label} | " + " | ".join(f"{d0[t]:.2f}" for t in scan.THETAS) + f" | {momentum:.3f} % |")
    lines += ["", f"Momentum limits: {limits['conservative']} % (conservative), {limits['aggressive']} % (aggressive).", ""]
    (scan.OUT / "requirements.md").write_text("\n".join(lines))
    (scan.OUT / "requirements.json").write_text(json.dumps(
        {"d0_factor": factor, "sensor_thickness_m": SENSOR,
         "cases": {k: {"d0_over_target": v[0], "momentum_percent": v[1]} for k, v in out.items()}}, indent=1))
    shutil.rmtree(build)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
