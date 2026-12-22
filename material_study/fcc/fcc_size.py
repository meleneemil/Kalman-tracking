#!/usr/bin/env python3
"""
Size, silicon sensor area and mass of the tracker in a k4geo detector model. One detector per process:
    source /cvmfs/sw-nightlies.hsf.org/key4hep/setup.sh
    python3 fcc_size.py <compact.xml> <out.json>
Mass: volume x density over all tracker volumes (the beam pipe / MDI is left out). Silicon area: volume / thickness of
the sensitive silicon volumes. Extent: farthest sensitive volume hit by straight lines from the origin.
"""
import json
import math
import re
import sys

import dd4hep
import numpy as np
import ROOT

from fcc_material import GROUPS

ROOT.gInterpreter.Declare(r"""
#include "DD4hep/Volumes.h"
#include "TGeoCompositeShape.h"
#include "TGeoManager.h"
#include "TGeoTube.h"
#include "TRandom3.h"
#include <algorithm>
#include <cmath>
#include <map>
struct Sum { double mass = 0, area = 0, filled = 0; };  // g, cm2, cm3
std::map<TGeoVolume *, Sum> memo;

double capacity(TGeoShape *shape) {
  if (!shape->InheritsFrom(TGeoCompositeShape::Class())) return shape->Capacity();
  auto *box = static_cast<TGeoBBox *>(shape);  // boolean solids: sample the bounding box
  TRandom3 random(1);
  const int n = 20000;
  int inside = 0;
  for (int i = 0; i < n; ++i) {
    double p[3] = {box->GetOrigin()[0] + box->GetDX() * random.Uniform(-1, 1),
                   box->GetOrigin()[1] + box->GetDY() * random.Uniform(-1, 1),
                   box->GetOrigin()[2] + box->GetDZ() * random.Uniform(-1, 1)};
    inside += shape->Contains(p);
  }
  return 8. * box->GetDX() * box->GetDY() * box->GetDZ() * inside / n;
}

Sum total(TGeoVolume *volume) {
  auto found = memo.find(volume);
  if (found != memo.end()) return found->second;
  Sum sum;
  for (int i = 0; i < volume->GetNdaughters(); ++i) {
    Sum child = total(volume->GetNode(i)->GetVolume());
    sum.mass += child.mass;
    sum.area += child.area;
    sum.filled += child.filled;
  }
  if (!volume->IsAssembly()) {
    double cap = capacity(volume->GetShape());
    sum.mass += std::max(cap - sum.filled, 0.) * volume->GetMaterial()->GetDensity();
    sum.filled = cap;
    TString material = volume->GetMaterial()->GetName();
    if (dd4hep::Volume(volume).isSensitive() && (material.Contains("Silicon", TString::kIgnoreCase) || material == "G4_Si")) {
      auto *box = static_cast<TGeoBBox *>(volume->GetShape());
      double thickness = 2. * std::min({box->GetDX(), box->GetDY(), box->GetDZ()});
      if (auto *tube = dynamic_cast<TGeoTube *>(volume->GetShape()))
        thickness = std::min(tube->GetRmax() - tube->GetRmin(), 2. * tube->GetDz());
      sum.area += cap / thickness;
    }
  }
  memo[volume] = sum;
  return sum;
}

// farthest radius and |z| (cm) of sensitive volumes of the top-level volumes in "wanted", along one line from the origin
void reach(double theta, double phi, const std::vector<int> &wanted, double *out) {
  double o[3] = {0., 0., 0.};
  double d[3] = {std::sin(theta) * std::cos(phi), std::sin(theta) * std::sin(phi), std::cos(theta)};
  gGeoManager->InitTrack(o, d);
  double t = 0.;
  for (int step = 0; step < 100000 && !gGeoManager->IsOutside(); ++step) {
    int level = gGeoManager->GetLevel();
    TGeoVolume *volume = gGeoManager->GetCurrentVolume();
    int top = level > 0 ? gGeoManager->GetTopVolume()->GetNodes()->IndexOf(gGeoManager->GetMother(level - 1)) : -1;
    gGeoManager->FindNextBoundaryAndStep();
    t += gGeoManager->GetStep();
    if (std::find(wanted.begin(), wanted.end(), top) != wanted.end() && dd4hep::Volume(volume).isSensitive()) {
      out[0] = std::max(out[0], t * std::sin(theta));
      out[1] = std::max(out[1], std::abs(t * std::cos(theta)));
    }
    if (t * std::sin(theta) > 250. || t > 2000.) break;
  }
}
""")


def main():
    description = dd4hep.Detector.getInstance()
    description.fromXML(sys.argv[1])
    top = ROOT.gGeoManager.GetTopVolume().GetNodes()
    wanted, groups = ROOT.std.vector("int")(), {}
    for name, element in description.world().children():
        placement = element.placement()
        if not placement.isValid():
            continue
        match = [g for g, pattern in GROUPS if re.search(pattern, str(name), re.IGNORECASE)]
        if match and match[0] != "beam_pipe_MDI":
            index = top.IndexOf(placement.ptr())
            wanted.push_back(index)
            s = ROOT.total(top.At(index).GetVolume())
            g = groups.setdefault(match[0], {"mass_kg": 0.0, "silicon_m2": 0.0})
            g["mass_kg"] += s.mass / 1000
            g["silicon_m2"] += s.area / 1e4
    reach = np.zeros(2)
    for theta in np.radians(np.arange(8.0, 90.0, 0.25)):
        for i in range(12):
            ROOT.reach(theta if i % 2 == 0 else math.pi - theta, 2 * math.pi * (i + 0.37) / 12, wanted, reach)
    out = {"sensor_radius_m": reach[0] / 100, "sensor_half_length_m": reach[1] / 100, "groups": groups,
           "mass_kg": sum(g["mass_kg"] for g in groups.values()),
           "silicon_m2": sum(g["silicon_m2"] for g in groups.values())}
    with open(sys.argv[2], "w") as handle:
        json.dump(out, handle, indent=1)
    print(json.dumps(out))


if __name__ == "__main__":
    main()
