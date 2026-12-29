"""R01 Q09, Python 3.9+.  python 床凳回归.py B04 B04c [--steps]
Read only W/取证/<batch>/access/{access_ticks,access}.csv.
stdout: one JSON document. 0=complete (inspect checks), 2=invalid/incomplete.
Coordinates are metres. Tick deltas include the boundary from the preceding leg.
"""
import csv
import json
import math
import re
import sys
from pathlib import Path

W = Path(__file__).resolve().parents[1]
ROUTES = {
    "51": "spawn in_landing in_stool arrive out_stool out_landing exit".split(),
    "52": "spawn in_ring in_door arrive out_door out_ring exit".split(),
}
KEYS = [(face, n) for face in ("A", "B") for n in ROUTES]
TOL = 0.00001   # 0.01 mm for text roundoff and physics jitter
REST = 0.001    # report recovery to within 1 mm of nominal height
DT = 0.02


def require(condition, message):
    if not condition:
        raise ValueError(message)


def guard():
    require(not (W.parent / "环境暂停.flag").exists(), "STOP: 环境暂停.flag")


def read_rows(folder, file):
    groups = {k: [] for k in KEYS}
    with (folder / file).open(encoding="utf-8-sig", newline="") as f:
        for i, row in enumerate(csv.DictReader(f), 2):
            key = row["face"], row["id"]
            require(key in groups and None not in row and None not in row.values(),
                    f"{file} malformed row {i}")
            groups[key].append(row)
    return groups


def load(batch):
    guard()
    require(re.fullmatch(r"[A-Za-z0-9_-]+", batch), "expected batch name, e.g. B04")
    root = (W / "取证").resolve()
    folder = (root / batch / "access").resolve()
    require(folder.parent.parent == root, "invalid access folder")
    ticks = read_rows(folder, "access_ticks.csv")
    stages = read_rows(folder, "access.csv")
    for key, data in ticks.items():
        where = batch + "/" + "".join(key)
        for i, row in enumerate(data, 1):
            for col in "tick frame".split():
                row[col] = int(row[col])
            require(row["tick"] == i, f"{where} duplicate, missing or unordered tick {i}")
            for col in "x s y dt capsule eyeY eyeAboveFeet targetX targetS markGap nodeGap".split():
                row[col] = float(row[col])
                require(math.isfinite(row[col]), f"{where} nonfinite {col} t{i}")
            for col in ("grounded", "crouch"):
                require(row[col] in ("True", "False"), f"{where} invalid {col} t{i}")
                row[col] = row[col] == "True"
            row["foot"] = [row[x] for x in ("x", "s", "y")]
            row["above"] = row["eyeY"] - row["y"]
            prev = data[i - 2] if i > 1 else row
            row["eye_dy"] = row["eyeY"] - prev["eyeY"]
            row["foot_dy"] = row["y"] - prev["y"]
        legs = stages[key]
        require([x["phase"] for x in legs] == ROUTES[key[1]], where + " invalid stage list")
        start = 0
        for leg in legs:
            end = int(leg["tick"])
            require(start < end <= len(data) and
                    all(r["phase"] == leg["phase"] for r in data[start:end]),
                    where + " incomplete or mismatched stage " + leg["phase"])
            start = end
        require(start == len(data) and len(data) == (319 if key[1] == "51" else 351),
                where + " wrong route length for B04 comparison")
    return ticks, stages


def peak(rows, name):
    row = max(rows, key=lambda r: abs(r[name]))
    return {"tick": row["tick"], "dy_m": round(row[name], 8),
            "abs_m": round(abs(row[name]), 8)}


def metrics(rows):
    low = min(rows, key=lambda r: r["above"])
    return {"eye_peak": peak(rows, "eye_dy"), "foot_peak": peak(rows, "foot_dy"),
            "eye_above_feet_min_m": round(low["above"], 8), "min_tick": low["tick"],
            "air_ticks": [r["tick"] for r in rows if not r["grounded"]],
            "dt_s": sorted({r["dt"] for r in rows}),
            "capsules_m": sorted({r["capsule"] for r in rows})}


def rest(rows):
    last = rows[-1]
    # Find the final stationary run in plan, not the entire "arrive" phase.
    i = len(rows) - 1
    while i and math.dist(rows[i-1]["foot"][:2], last["foot"][:2]) <= TOL:
        i -= 1
    hold = rows[i:]
    target = 0.9 if last["crouch"] else 1.5
    count = 0
    for row in reversed(hold):
        if abs(row["above"] - target) > REST or not row["grounded"]:
            break
        count += 1
    return {"stationary_ticks": len(hold), "target_m": target,
            "end_m": round(last["above"], 8), "stable_tail_ticks": count,
            "stable_from_tick": hold[-count]["tick"] if count else None,
            "recovered": count >= 3}


def state(r):
    return [r["frame"], r["dt"], *r["foot"], round(r["foot_dy"], 8), r["eyeY"],
            round(r["eye_dy"], 8), round(r["above"], 8), r["grounded"],
            r["crouch"], r["capsule"], r["hit"]]


def compare(key, old, new, verbose):
    a, b = old[0][key], new[0][key]
    bad = {}
    details = []
    distances = []
    for x, y in zip(a, b):
        t = x["tick"]
        def check(label, ok):
            if not ok:
                bad.setdefault(label, []).append(t)
        dist = math.dist(x["foot"], y["foot"])
        distances.append(dist)
        check("foot_xyz", dist <= TOL)
        check("dt", all(abs(r["dt"] - DT) <= 1e-8 for r in (x, y)))
        for col in ("phase", "grounded", "crouch", "flags", "hit"):
            check(col, x[col] == y[col])
        for col in ("capsule", "targetX", "targetS", "markGap", "nodeGap"):
            check(col, abs(x[col] - y[col]) <= TOL)
        check("eye_column", all(abs(r["eyeAboveFeet"] - r["above"]) <= TOL for r in (x, y)))
        if key[1] == "52":
            check("wardrobe_eye", abs(x["eyeY"] - y["eyeY"]) <= TOL)
        if verbose or (key[1] == "51" and t in (69, 70, 116, 117)):
            details.append({"tick": t, "phase": y["phase"], "base": state(x),
                            "candidate": state(y), "foot_diff_m": round(dist, 8)})
    legs = {}
    for before, after in zip(old[1][key], new[1][key]):
        phase = before["phase"]
        u, v = ([r for r in rows if r["phase"] == phase] for rows in (a, b))
        ok = before["pass"] == after["pass"] == "1"
        if not ok:
            bad.setdefault("stage_fail", []).append(v[-1]["tick"])
        legs[phase] = {"pass_both": ok, "ticks": [v[0]["tick"], v[-1]["tick"]],
                       "base": metrics(u), "candidate": metrics(v),
                       "base_hold": rest(u), "candidate_hold": rest(v),
                       "foot_diff_max_m": round(max(distances[r["tick"]-1] for r in v), 8),
                       "end_mark_gap_m": v[-1]["markGap"]}
    return {"ticks": len(b), "base": metrics(a), "candidate": metrics(b),
            "foot_diff_max_m": round(max(distances), 8),
            "eye_diff_max_m": round(max(abs(x["eyeY"]-y["eyeY"]) for x,y in zip(a,b)), 8),
            "mismatch_ticks": bad, "legs": legs, "samples": details}


def main(args):
    verbose = "--steps" in args
    args = [s for s in args if s != "--steps"]
    require(len(args) == 2, "usage: python 床凳回归.py B04 B04c [--steps]")
    old, new = map(load, args)
    routes = {"".join(k): compare(k, old, new, verbose) for k in KEYS}
    beds = [routes[f+"51"] for f in ("A","B")]
    peak_m = max(r["candidate"]["eye_peak"]["abs_m"] for r in beds)
    checks = {
        "route_dt_physics_and_columns": all(not r["mismatch_ticks"] for r in routes.values()),
        "wardrobe_unchanged": all(not routes[f+"52"]["mismatch_ticks"] for f in ("A","B")),
        "restored_all_holds": all(leg["candidate_hold"]["recovered"]
                                  for r in routes.values() for leg in r["legs"].values()),
        "bed_eye_le_49mm": peak_m <= 0.049 + TOL,
        "bed_eye_le_32mm": peak_m <= 0.032 + TOL,
    }
    guard()
    return {"base": args[0], "candidate": args[1], "self_compare": args[0] == args[1],
            "checks": checks, "bed_eye_peak_m": peak_m,
            "limits": {"dt_s": DT, "diff_m": TOL, "hold_error_m": REST, "hold_tail_min_ticks": 3},
            "sample_columns": "frame dt x s foot_y foot_dy eye_y eye_dy eye_above_feet grounded crouch capsule hit".split(),
            "all_steps": verbose, "routes": routes}


if __name__ == "__main__":
    try:
        print(json.dumps(main(sys.argv[1:]), allow_nan=False, separators=(",", ":")))
    except (OSError, ValueError, csv.Error, KeyError, TypeError, OverflowError) as exc:
        print(json.dumps({"error": str(exc)}))
        sys.exit(2)
