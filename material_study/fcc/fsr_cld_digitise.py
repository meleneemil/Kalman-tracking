#!/usr/bin/env python3
"""
Read the values behind Fig. 101 of the FCC Feasibility Study Report Vol. 1 (CLD tracker material vs polar angle)
from its vector outlines. Standard library only:  python3 -I fsr_cld_digitise.py <fsr_vol1.pdf> <out.csv>
"""
import csv
import re
import subprocess
import sys
import tempfile
from pathlib import Path

# figure coordinates, from the major tick marks: local = (svg - offset) / SCALE (y axis points up)
SCALE, X_OFF, Y_OFF = 0.0479387, 175.744252, 605.188915
THETA0, PER_DEG, ZERO, PER_PERCENT = 987.5, 47.25, 865.0, 112.75
# fill colour -> cumulative stack up to and including this part
FILLS = [("100%,0%,0%", "beam_pipe"), ("0%,0%,100%", "vertex"), ("0%,100%,0%", "inner_tracker"),
         ("39.988708%,39.988708%,39.988708%", "outer_tracker")]


def main():
    pdf, out = sys.argv[1], sys.argv[2]
    with tempfile.TemporaryDirectory() as tmp:
        svg_path = Path(tmp) / "page.svg"
        subprocess.run(["pdftocairo", "-svg", "-f", "173", "-l", "173", pdf, str(svg_path)], check=True)
        svg = svg_path.read_text()
    body = svg[svg.rfind("</defs>"):]
    top = {}
    for tag in re.findall(r"<path\b[^>]*?>", body):
        attrs = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        fill = re.search(r"fill:rgb\(([^)]*)\)", attrs.get("style", "") + " fill:" + attrs.get("fill", ""))
        if not fill or len(attrs.get("d", "")) < 1000:
            continue
        points = [(float(x), float(y)) for x, y in re.findall(r"[ML] (-?[\d.]+) (-?[\d.]+)", attrs["d"])]
        values = [0.0] * 90
        for (xa, ya), (xb, yb) in zip(points, points[1:]):
            if abs(ya - yb) > 1e-4:
                continue
            value = ((Y_OFF - ya) / SCALE - ZERO) / PER_PERCENT
            low, high = sorted((((x - X_OFF) / SCALE - THETA0) / PER_DEG) for x in (xa, xb))
            for degree in range(90):
                if low <= degree <= high:
                    values[degree] = max(values[degree], value)
        top[fill.group(1)] = values
    missing = [name for colour, name in FILLS if colour not in top]
    if missing:
        sys.exit(f"no outline found for: {missing}")
    with open(out, "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["theta_deg"] + [name + "_percentX0" for _, name in FILLS])
        for degree in range(90):
            below, row = 0.0, [degree]
            for colour, _ in FILLS:
                value = top[colour][degree]
                row.append(round(max(0.0, value - below), 3))
                below = max(below, value)
            writer.writerow(row)
    print(f"# written {out}")


if __name__ == "__main__":
    main()
