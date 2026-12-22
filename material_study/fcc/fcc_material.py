#!/usr/bin/env python3
"""
Material (% X0) crossed by straight lines from the origin through the tracker of a k4geo detector, vs polar angle,
averaged over phi and split by sub-detector and by sensitive / passive volumes. One detector per process:
    source /cvmfs/sw-nightlies.hsf.org/key4hep/setup.sh
    python3 fcc_material.py <compact.xml> <out.csv> [theta]
"""
import csv
import math
import re
import sys

import dd4hep
import numpy as np
import ROOT

ROOT.gInterpreter.Declare(r"""
#include "DD4hep/Volumes.h"
#include "TGeoManager.h"
#include <cmath>
#include <cstdlib>
// sum x/X0 along a line from the origin into out[2 * top volume + sensitive]; stops at radius rMax
void crossed(double theta, double phi, double rMax, double *out) {
  double o[3] = {0., 0., 0.};
  double d[3] = {std::sin(theta) * std::cos(phi), std::sin(theta) * std::sin(phi), std::cos(theta)};
  gGeoManager->InitTrack(o, d);
  double t = 0.;
  for (int step = 0; step < 100000 && !gGeoManager->IsOutside(); ++step) {
    int level = gGeoManager->GetLevel();
    TGeoVolume *volume = gGeoManager->GetCurrentVolume();
    int top = level > 0 ? gGeoManager->GetTopVolume()->GetNodes()->IndexOf(gGeoManager->GetMother(level - 1)) : -1;
    double radlen = volume->GetMaterial()->GetRadLen();
    gGeoManager->FindNextBoundaryAndStep();
    double length = gGeoManager->GetStep();
    if (top >= 0 && radlen > 0) out[2 * top + (dd4hep::Volume(volume).isSensitive() ? 1 : 0)] += length / radlen;
    t += length;
    if (t * std::sin(theta) > rMax || t > 2000.) break;
  }
}
""")

# sub-detector name -> group; anything else (calorimeters, solenoid, muon system) is not part of the tracker
GROUPS = [("beam_pipe_MDI", r"beam|synch|compsol|screensol|lumi|^hom|^qc"), ("vertex", r"vertex"),
          ("drift_chamber", r"dch|drift"), ("silicon_wrapper", r"siwr|wrapper"),
          ("inner_tracker", r"innertracker"), ("outer_tracker", r"outertracker"), ("tpc", r"^tpc$"), ("set", r"^set$")]
# IDEA's "EndPlateAbsorber" is a lead plate standing in for the solenoid in the end caps: not tracker material
ETA_MAX, ETA_BIN, N_PHI = 3.0, 0.02, 180
R_MAX = 220.0  # cm, outside the tracker


def main():
    compact, out = sys.argv[1], sys.argv[2]
    by_theta = len(sys.argv) > 3 and sys.argv[3] == "theta"  # 1 degree bins in theta, to compare with published figures
    description = dd4hep.Detector.getInstance()
    description.fromXML(compact)
    top = ROOT.gGeoManager.GetTopVolume().GetNodes()
    group_of = {}
    for name, element in description.world().children():
        placement = element.placement()
        if placement.isValid():
            index = top.IndexOf(placement.ptr())
            match = [g for g, pattern in GROUPS if re.search(pattern, str(name), re.IGNORECASE)]
            if match:
                group_of[index] = match[0]
            print(f"# {name!s:40s} -> {match[0] if match else 'not tracker'}")
    columns = [f"{g}_{kind}" for g, _ in GROUPS for kind in ("passive", "sensitive")]
    etas = np.arange(ETA_BIN / 2, ETA_MAX, ETA_BIN)  # bin centres: a line at exactly 90 deg runs along z = 0 boundaries
    with open(out, "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["eta", "theta_deg"] + [c + "_percentX0" for c in columns])
        angles = [2 * math.atan(math.exp(-eta)) for eta in etas]
        if by_theta:
            angles = [math.radians(a + 0.5) for a in range(89, 8, -1)]
            etas = [-math.log(math.tan(a / 2)) for a in angles]
        for eta, theta in zip(etas, angles):
            total = np.zeros(2 * top.GetEntries())
            for i in range(N_PHI):
                phi = 2 * math.pi * (i + 0.37) / N_PHI
                ROOT.crossed(theta if i % 2 == 0 else math.pi - theta, phi, R_MAX, total)
            sums = dict.fromkeys(columns, 0.0)
            for index, group in group_of.items():
                sums[group + "_passive"] += total[2 * index]
                sums[group + "_sensitive"] += total[2 * index + 1]
            writer.writerow([round(float(eta), 3), round(math.degrees(theta), 2)] + [round(100 * sums[c] / N_PHI, 4) for c in columns])
    print(f"# written {out}")


if __name__ == "__main__":
    main()
