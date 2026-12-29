"""Offline CSV reader for R01, RouteProof and BenchCapture. Standard library only."""
import csv
import json
import math
import re
from array import array
from collections import Counter, defaultdict
from pathlib import Path

STOP = Path(__file__).resolve().parents[3] / "环境暂停.flag"
LIMIT = 1800.0
SIZES = ("screen", "camera", "scaled", "desktop")
PROFILE = (*SIZES, "urp_render_scale", "quality", "fsr_requested", "urp_fsr", "vsync", "target_fps")
MODES = ("stand", "walk_hand")
STATES = [(n, b, d) for d in range(5) for b in range(2) for n in range(2)]


def check():
    if STOP.exists():
        raise InterruptedError("环境暂停.flag")


def rows(path):
    check()
    with path.open(encoding="utf-8-sig", newline="") as f:
        for i, row in enumerate(csv.DictReader(f), 2):
            if i % 2048 == 0:
                check()
            if None in row or None in row.values():
                raise ValueError(f"{path.name}:{i} incomplete row")
            yield row


def number(value):
    x = float(value)
    if not math.isfinite(x):
        raise ValueError(f"non-finite number: {value}")
    return x


def profile(r):
    sizes = tuple(r.get(k+"_w", "?")+"x"+r.get(k+"_h", "?") for k in SIZES)
    p = sizes + tuple(r[k] for k in PROFILE[4:])
    good = (all(x == "2560x1600" for x in sizes[:3]) and p[4] != "" and
            number(p[4]) == 1 and p[5:] == ("3", "0", "0", "0", "-1"))
    return p, good


class Stats:
    def __init__(self):
        self.ms = array("d")
        self.events = 0
        self.last_hitch = -1

    def add(self, ms, seq):
        self.ms.append(ms)
        if ms > 1000/30:
            self.events += self.last_hitch + 1 != seq
            self.last_hitch = seq

    def result(self):
        a = sorted(self.ms)
        n = len(a)
        seconds = math.fsum(a)/1000
        k = (n + 99)//100
        tail = math.fsum(a[-k:])/k
        fps, low = n/seconds, 1000/tail
        return dict(frames=n, seconds=seconds, mean_fps=fps,
                    worst_1pct_n=k, worst_1pct_mean_ms=tail, low_1pct_fps=low,
                    p99_ms=a[(99*n+99)//100-1], max_ms=a[-1],
                    below_60_pct=100*sum(x > 1000/60 for x in a)/n,
                    hitch_events=self.events, gt_33_33ms=sum(x > 1000/30 for x in a),
                    gt_50ms=sum(x > 50 for x in a), gt_100ms=sum(x > 100 for x in a),
                    gt_1000ms=sum(x > 1000 for x in a), meets_fps=(fps >= 90 and low >= 60))


def table(dest, records):
    records = iter(records)
    first = next(records, None)
    if first is None:
        return
    check()
    with dest.open("x", encoding="utf-8-sig", newline="") as f:
        out = csv.DictWriter(f, fieldnames=list(first))
        out.writeheader()
        out.writerow(first)
        out.writerows(records)


class Report:
    def __init__(self):
        self.parts = defaultdict(Stats)
        self.states = defaultdict(Stats)
        self.configs = Counter()
        self.problems = set()
        self.seq = self.bad = self.credit = self.sampled = self.all_raw = 0
        self.max_gap = 0
        self.span = self.elapsed = self.device = None

    def add(self, rnd, state, mode, phase, row, config):
        ms = number(row["interval_ms"])
        if ms <= 0:
            raise ValueError("non-positive frame interval")
        p, good = config
        self.configs[(rnd, mode, phase, *p, good)] += 1
        self.sampled += ms/1000
        self.seq += 1
        for key in ((rnd, phase, "all"), (rnd, phase, mode), (0, phase, "all"), (0, phase, mode)):
            self.parts[key].add(ms, self.seq)
        if phase == "steady":
            self.bad += not good
            if good and ms <= 1000:
                self.credit += ms/1000
            self.states[(rnd, mode, *state)].add(ms, self.seq)
        return ms

    def soak(self, root, paths):
        marker, done = root/"r01.start", root/"r01.done"
        if marker.is_file():
            self.device = marker.read_text(encoding="utf-8-sig").splitlines()[1]
        else:
            self.problems.add("missing r01.start")
        end = start = prev_frame = None
        for rnd, path in enumerate(paths, 1):
            if path.name != f"r01_{rnd:04d}.csv":
                self.problems.add("nonconsecutive rounds")
            first = True
            warm = Counter()
            motion = {}
            for r in rows(path):
                state = tuple(int(r[k]) for k in ("night", "back", "dirt"))
                hand, q = int(r["hand"]), int(r["phase"])
                if (int(r["round"]) != rnd or r["room"] != "1" or state not in STATES or
                        hand not in (0, 1) or q not in (0, 1, 2) or not 1 <= int(r["peak_lights"]) <= 5):
                    raise ValueError(f"bad R01 row in {path.name}")
                mode = MODES[hand]
                phase = ("transition", "warmup", "steady")[q]
                stamp, frame = number(r["end_s"]), int(r["unity_frame"])
                ms = self.add(rnd, state, mode, phase, r, profile(r))
                gap = stamp-ms/1000
                if end is None:
                    start = gap
                else:
                    if frame != prev_frame+1 or gap < end-.00001 or (not first and abs(gap-end) > .00001):
                        self.problems.add("frame sequence / clock discontinuity")
                    if first:
                        self.max_gap = max(self.max_gap, gap-end)
                end, prev_frame, first = stamp, frame, False
                key = (rnd, mode, *state)
                if q == 1:
                    warm[key] += 1
                elif q == 2 and hand:
                    x, z = number(r["x"]), number(r["z"])
                    x0, z0 = motion.setdefault(state, (x, z))[:2]
                    motion[state] = (x0, z0, math.hypot(x-x0, z-z0), int(r["node"]))
            for state in STATES:
                for mode in MODES:
                    key = (rnd, mode, *state)
                    if key not in self.states or warm[key] < 30:
                        self.problems.add(f"round {rnd} missing states / warmup")
                    elif mode == "stand" and len(self.states[key].ms) != 200:
                        self.problems.add(f"round {rnd} incomplete stand")
                if state not in motion or motion[state][2] < 5 or motion[state][3] != 5:
                    self.problems.add(f"round {rnd} incomplete movement")
        self.all_raw = self.sampled
        if end is not None:
            self.span = end-start
        if done.is_file():
            count, elapsed, credit = done.read_text(encoding="utf-8-sig").strip().split(",")
            self.elapsed = number(elapsed)
            if (int(count) != len(paths) or abs(number(credit)-self.credit) > .01 or
                    self.span is None or self.elapsed+.01 < self.span):
                self.problems.add("completion marker disagrees with CSV")
        else:
            self.problems.add("missing r01.done")
        if len(paths) < 2 or self.credit < LIMIT:
            self.problems.add("need >=2 rounds and 1800 s of native steady intervals")
        if self.bad:
            self.problems.add("non-native / wrong profile in steady phase")

    def stock(self, root):
        bench = sorted(root.rglob("frames.csv"))
        drives = sorted(root.rglob("motion.csv"))
        if not bench and not drives:
            raise ValueError("no R01, BenchCapture or RouteProof data")
        self.problems.add("stock captures cannot certify continuous R01")
        def round_of(path, fallback):
            m = re.search(r"(?:^|/)round_(\d+)/", path.relative_to(root).as_posix())
            return int(m[1]) if m else fallback
        for i, path in enumerate(bench, 1):
            rnd = round_of(path, i)
            summary = {s["segment"]: s for s in rows(path.with_name("summary.csv"))}
            self.seq += 1
            for r in rows(path):
                self.all_raw += number(r["interval_ms"])/1000
                s = summary.get(r["segment"])
                if s is None:
                    self.problems.add(f"unmapped segment in round {rnd}")
                    continue
                if s["room"] != "R01":
                    continue
                state = tuple(int(s[k]) for k in ("night", "back", "dirt"))
                self.add(rnd, state, "bench", r["phase"], r, profile(s))
        for i, path in enumerate(drives, 1):
            rnd = round_of(path, i)
            status = path.with_name("motion.txt")
            msg = status.read_text(encoding="utf-8-sig") if status.is_file() else ""
            flags = {k: int(v == "True") for k, v in re.findall(r"(night|back|hand)=(True|False)", msg)}
            if len(flags) != 3 or "captures=0" not in msg:
                self.problems.add(f"unverified motion flags / screenshots in round {rnd}")
            state = (flags.get("night", -1), flags.get("back", -1), 4)
            mode = {0: "drive", 1: "drive_hand"}.get(flags.get("hand"), "drive_unknown")
            self.seq += 1
            for r in rows(path):
                self.all_raw += number(r["interval_ms"])/1000
                if r["room"] != "1":
                    self.seq += 1
                    continue
                phase = {"0": "warmup", "1": "transition", "2": "steady"}[r["phase"]]
                self.add(rnd, state, mode, phase, r, profile(r))

    def save(self, out, integrated, clock):
        groups = {k: v.result() for k, v in self.parts.items()}
        overall = groups.get((0, "steady", "all"), {})
        if not overall:
            self.problems.add("no R01 steady frames")
        if clock:
            if any(j["exit"] != 0 for j in clock):
                self.problems.add("player did not exit cleanly")
            if integrated and (len(clock) != 1 or clock[0]["wall_s"]+.1 < (self.elapsed or 0)):
                self.problems.add("process clock disagrees with player")
        valid = integrated and not self.problems
        device_ok = bool(re.search(r"\b5070\s+Laptop\b", self.device or "", re.I))
        status = ("STOCK_ONLY" if not integrated else "INCOMPLETE" if not valid else
                  "CHECK_GPU" if not device_ok else "PASS" if overall["meets_fps"] else "BELOW_TARGET")
        data = dict(status=status, problems=sorted(self.problems), gpu=self.device,
                    process_count=len(clock) or None,
                    launch_to_last_exit_s=clock[-1]["session_s"] if clock else None,
                    sum_process_wall_s=sum(j["wall_s"] for j in clock) if clock else None,
                    player_soak_s=self.elapsed, csv_span_s=self.span, max_round_io_gap_s=self.max_gap,
                    all_rooms_raw_s=self.all_raw, r01_raw_s=self.sampled,
                    r01_verified_steady_s=self.credit, steady_unverified_frames=self.bad,
                    rounds=len({k[0] for k in self.parts if k[0]}), r01_steady=overall)
        check()
        out.mkdir(parents=True, exist_ok=False)
        table(out/"rounds.csv", (dict(round=k[0] or "ALL", phase=k[1], mode=k[2], **v)
                                 for k, v in sorted(groups.items())))
        table(out/"states.csv", (dict(round=k[0], mode=k[1], night=k[2], back=k[3], dirt=k[4], **v.result())
                                 for k, v in sorted(self.states.items())))
        names = ("round", "mode", "phase", *PROFILE, "verified_native_profile")
        table(out/"resolutions.csv", (dict(zip(names, k), frames=v) for k, v in sorted(self.configs.items())))
        check()
        (out/"summary.json").write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf-8")
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return {"PASS": 0, "BELOW_TARGET": 1, "INCOMPLETE": 2, "STOCK_ONLY": 3, "CHECK_GPU": 4}[status]


def analyze(root, out):
    check()
    clock = root/"clock.jsonl"
    jobs = [json.loads(x) for x in clock.read_text(encoding="utf-8").splitlines()] if clock.is_file() else []
    report = Report()
    paths = sorted(root.glob("r01_*.csv"))
    integrated = bool(paths or (root/"r01.start").is_file())
    if integrated:
        report.soak(root, paths)
    else:
        report.stock(root)
    return report.save(out, integrated, jobs)
