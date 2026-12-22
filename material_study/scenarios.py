#!/usr/bin/env python3
"""
Material scenarios: how much can sit at all seven places AT ONCE, for a few requirement choices, at 2 and 3 T.

All scenarios use the same split between places (in proportion to what each takes alone at 5 %, scan/budget.md)
and differ only in the overall factor, raised until the scenario's limit is reached:
A, B: the worst d0, z0 or pT is A/B % worse than the model today.
C:    absolute limits (FSR): d0 within N x its target and momentum resolution within its limit.
Setup and inputs as scan_material.py (run that first). Writes scan/scenarios.md, .json and d0_curve.csv.
"""

import csv
import json
import shutil
import tempfile
from pathlib import Path

import numpy as np

import scan_material as scan

OUT = scan.OUT
CHOICES, FSR = scan.CHOICES, scan.FSR
PLACES = list(scan.LOCATIONS)
SCENARIOS = CHOICES["scenarios"]
P_CURVE = np.geomspace(1, 100, 25)


def single_allowances():
    """x/X0 (%) each place takes alone for 5 % degradation at 2 T, from scan.csv."""
    worst = {}
    with open(OUT / "scan.csv") as handle:
        for row in csv.DictReader(handle):
            key = (row["location"], row["parameter"], float(row["added_xx0_percent"]))
            worst[key] = max(worst.get(key, -1e9), float(row["degradation_percent"]))
    shape = {}
    for place in PLACES:
        found = [scan.allowed(scan.XX0_PERCENT, [worst[place, label, x] for x in scan.XX0_PERCENT], 5)
                 for label in scan.PARAMS.values()]
        shape[place] = min(v for v in found if v is not None)
    return shape


def bisect(ok):
    """Largest multiplier for which ok(k) holds."""
    low, high = 0.0, 1.0
    while ok(high) and high < 128:
        low, high = high, 2 * high
    for _ in range(12):
        mid = (low + high) / 2
        low, high = (mid, high) if ok(mid) else (low, mid)
    return low


def target_d0(p, theta):
    return np.hypot(FSR["d0_a_um"], FSR["d0_b_um_GeV"] / (p * np.sin(np.radians(theta)) ** 1.5))


def main():
    build = Path(tempfile.mkdtemp(prefix="kalman_"))
    shutil.copytree(scan.KALMAN / "examples" / "classes", build / "examples" / "classes",
                    ignore=shutil.ignore_patterns("*.so", "*.d", "*.pcm"))
    scan.perf_multi.load_cpp(str(build / "examples" / "classes"), True)
    card = build / "card.txt"
    shape = single_allowances()

    def evaluate(amounts):
        scan.write_card(card, [(scan.LOCATIONS[p], x / 100) for p, x in amounts.items() if x > 0])
        return scan.resolutions(card)

    def worst_change(result, base):
        return {label: max(100 * (result[key][par] / base[key][par] - 1) for key in base)
                for par, label in scan.PARAMS.items()}

    results = {}
    for field in CHOICES["scenario_bfields_T"]:
        scan.BFIELD = field
        base = evaluate({})
        momentum = FSR["momentum_at_pt_GeV"], 90

        def d0_ratio(result):
            return max(result[pt, th]["D"] / target_d0(pt / np.sin(np.radians(th)), th) for pt, th in result)

        for key, spec in SCENARIOS.items():
            filled = lambda k: evaluate({p: k * shape[p] for p in PLACES})
            if "max_degradation_percent" in spec:
                limit = spec["max_degradation_percent"]
                checks = {f"{limit} % worse than today": lambda r: max(worst_change(r, base).values()) <= limit}
            else:
                n, limit = spec["d0_times_target"], FSR["momentum_limit_percent"][spec["momentum_level"]]
                checks = {f"d0 at {n} x target": lambda r: d0_ratio(r) <= n,
                          f"momentum at {limit} %": lambda r: 100 * r[momentum]["Pt"] <= limit}
            factors = {name: bisect(lambda k: ok(filled(k))) for name, ok in checks.items()}
            binding = min(factors, key=factors.get)
            factor = factors[binding]
            amounts = {p: factor * shape[p] for p in PLACES}
            final = evaluate(amounts)
            results[f"{key} {field:g}"] = {
                "amounts_percent": amounts, "factor": factor, "set_by": binding,
                "worse_than_today_percent": worst_change(final, base),
                "d0_over_target": d0_ratio(final), "momentum_percent": 100 * final[momentum]["Pt"],
                "today_d0_over_target": d0_ratio(base), "today_momentum_percent": 100 * base[momentum]["Pt"]}
            r = results[f"{key} {field:g}"]
            print(f"# {key} at {field:g} T: factor {factor:.2f} ({binding}), d0/target {r['d0_over_target']:.2f},"
                  f" momentum {r['momentum_percent']:.3f} %", flush=True)

    # d0 against momentum, for the plot: model today, and with scenarios B and C filled in (2 T)
    scan.BFIELD = 2.0
    cases = {"today": {}, "B": results["B 2"]["amounts_percent"], "C": results["C 2"]["amounts_percent"]}
    with open(OUT / "d0_curve.csv", "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["case", "theta_deg", "p_GeV", "sigma_d0_um"])
        for name, amounts in cases.items():
            scan.write_card(card, [(scan.LOCATIONS[p], x / 100) for p, x in amounts.items()])
            geom = scan.ROOT.SolGeom(str(card).encode())
            geom.SetBfield(2.0)
            for theta in (90, 20):
                for p in P_CURVE:
                    r = scan.perf_multi.eval_point(float(p), theta, geom, 3, 6, True, True, True)
                    writer.writerow([name, theta, round(float(p), 4), round(r["D"], 4)])

    (OUT / "scenarios.json").write_text(json.dumps({"single_allowance_percent": shape, "results": results}, indent=1))
    safety = CHOICES["safety_factor"]
    lines = ["# Material scenarios: all places filled at once (IDEA card)", "",
             f"Extra x/X0 [%] on top of the model, written as: no safety factor / divided by {safety}.", ""]
    for field in CHOICES["scenario_bfields_T"]:
        rs = {k: results[f"{k} {field:g}"] for k in SCENARIOS}
        lines += [f"## B = {field:g} T", "",
                  "| Where | " + " | ".join(f"{k}: {v['name']}" for k, v in SCENARIOS.items()) + " |",
                  "|---" * (len(SCENARIOS) + 1) + "|"]
        lines.append("| **set by** | " + " | ".join(rs[k]["set_by"] for k in SCENARIOS) + " |")
        lines.append("| factor on the single-place allowances | " + " | ".join(f"{rs[k]['factor']:.2f}" for k in SCENARIOS) + " |")
        for p in PLACES:
            lines.append(f"| {p} | " + " | ".join(
                f"{rs[k]['amounts_percent'][p]:.2g} / {rs[k]['amounts_percent'][p] / safety:.2g}" for k in SCENARIOS) + " |")
        for label in scan.PARAMS.values():
            lines.append(f"| sigma({label}) worse than today | "
                         + " | ".join(f"{rs[k]['worse_than_today_percent'][label]:.0f} %" for k in SCENARIOS) + " |")
        lines.append("| highest d0 / FSR target | " + " | ".join(f"{rs[k]['d0_over_target']:.2f}" for k in SCENARIOS) + " |")
        lines.append("| sigma(p)/p at 50 GeV, 90 deg | " + " | ".join(f"{rs[k]['momentum_percent']:.3f} %" for k in SCENARIOS) + " |")
        r = rs["A"]
        lines += ["", f"Model today at this field: d0 / target up to {r['today_d0_over_target']:.2f}, "
                      f"momentum {r['today_momentum_percent']:.3f} %.", ""]
    (OUT / "scenarios.md").write_text("\n".join(lines))
    shutil.rmtree(build)
    print(f"# written: {OUT}/scenarios.md, scenarios.json, d0_curve.csv")


if __name__ == "__main__":
    main()
