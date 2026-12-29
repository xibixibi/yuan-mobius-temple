"""Offline V0.2 performance audit. Python 3.10+, standard library only."""
from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import math
import re
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

BENCH = ("native", "repeat")
# RouteProof.Drive and 复测.ps1, in the order (night, back, hand).
DRIVES = {"moveA": (True, False, False), "moveB": (True, True, True),
          "sunA": (False, False, False), "sunB": (False, True, True)}
RUNS = (*BENCH, *DRIVES, "switch")
# V0.2 paths 1..6. Each path has len(p)/3 - 1 destination nodes.
ROUTES = ((99, [1, 2, 3, 4, 5, 6, 7]), (113, [7, 8, 11, 10, 15, 13, 14]),
          (29, [4, 9, 10]), (11, [9, 12]), (3, [6]), (2, [10, 11, 8]))
GPU = r"NVIDIA GeForce RTX 5070 Laptop GPU"
B90, B60 = 1000 / 90, 1000 / 60
LABEL = {"all": "全部记录", "cold": "首段切景", "transition": "后续切景", "warmup": "预热",
         "steady": "热稳态", "priming": "路线起步", "entry": "过门", "cruise": "其余移动",
         "motion": "移动含过门", "initial": "首轮首房", "jump": "其余跳房"}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def number(raw, key, *, positive=False):
    v = float(raw)
    require(math.isfinite(v) and (not positive or v > 0), f"{key} 非法值 {raw!r}")
    return v


def rows(path, fields):
    """Keep source line numbers. Reject malformed records instead of skipping them."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        header = next(reader, [])
        missing = set(fields.split()) - set(header)
        require(not missing and len(header) == len(set(header)),
                f"{path.name} 表头重复或缺列 {sorted(missing)}")
        for values in reader:
            line = reader.line_num
            require(len(values) == len(header), f"{path.name}:{line} 列数错误")
            yield line, dict(zip(header, values))


def text(path):
    return path.read_text(encoding="utf-8-sig")


def percentile(sorted_ms, percent):
    # NumPy default linear percentile, distinct from the C# nearest rank.
    index, fraction = divmod((len(sorted_ms) - 1) * percent, 100)
    a = sorted_ms[index]
    return a if not fraction else a + (sorted_ms[index + 1] - a) * (fraction / 100)


@dataclass(slots=True)
class Frame:
    line: int
    room: str
    phase: str
    ms: float
    case: str
    gc: int | None = None
    gpu: float | None = None
    cpu: float | None = None
    location: str = ""


def metrics(frames):
    ordered = sorted(f.ms for f in frames)
    n = len(ordered)
    require(n, "空样本")
    total = math.fsum(ordered)
    tail = (n + 99) // 100
    avg = 1000 * n / total
    low = 1000 * tail / math.fsum(ordered[-tail:])
    worst = max(frames, key=lambda f: f.ms)
    gpu = sorted(f.gpu for f in frames if f.gpu is not None)
    cpu = [f.cpu for f in frames if f.cpu is not None]
    gc = [f.gc for f in frames if f.gc is not None]
    out = dict(n=n, seconds=total / 1000, avg_fps=avg, low1_fps=low, tail_n=tail,
               p50_ms=percentile(ordered, 50), p95_ms=percentile(ordered, 95),
               p99_ms=percentile(ordered, 99), max_ms=worst.ms, worst_line=worst.line,
               worst_case=worst.case, worst_room=worst.room)
    for fps, budget in ((90, B90), (60, B60)):
        count = sum(x > budget for x in ordered)
        out[f"over{fps}"] = count
        out[f"over{fps}_pct"] = count * 100 / n
        out[f"avg_ge{fps}"] = avg >= fps
        out[f"low1_ge{fps}"] = low >= fps
        out[f"gpu_over{fps}"] = sum(x > budget for x in gpu) if gpu else None
    out.update(gc0=sum(gc) if gc else None,
               cpu_n=len(cpu), cpu_mean_ms=math.fsum(cpu) / len(cpu) if cpu else None,
               gpu_n=len(gpu), gpu_mean_ms=math.fsum(gpu) / len(gpu) if gpu else None,
               gpu_p99_ms=percentile(gpu, 99) if gpu else None, gpu_max_ms=max(gpu, default=None))
    return out


def slow_row(tag, f):
    return dict(run=tag, line=f.line, room=f.room, phase=f.phase, case=f.case,
                location=f.location, interval_ms=f.ms, over90=f.ms > B90, over60=f.ms > B60,
                gc0=f.gc, cpu_latest_ms=f.cpu, gpu_latest_ms=f.gpu,
                gpu_over90=None if f.gpu is None else f.gpu > B90,
                gpu_over60=None if f.gpu is None else f.gpu > B60)


def device(folder):
    log = text(folder / "player.log")
    require(not re.search(r"Exception:|STUDIO FAIL|Shader error|Render Graph Execution error|"
                          r"^ERROR:|out of memory", log, re.I | re.M), "player.log 报错")
    require(re.search(r"^\s*Renderer:\s+" + GPU + r"(?: \(ID=.*\))?\s*$", log, re.M)
            and re.search(r"^\s*Version:\s+Direct3D 12\b", log, re.M)
            and "Shutdown." in log, "需 RTX 5070 Laptop GPU、D3D12 与正常退出")

    def value(key):
        match = re.search(r"^\s*" + key + r":\s*(\d+) MB\s*$", log, re.M)
        return int(match[1]) if match else None

    info = dict(renderer=GPU, api="Direct3D 12", vram_log_MB=value("VRAM"),
                app_budget_log_MB=value("App VRAM Budget"))
    return log, info


def adapter(path):
    fields = ("player_dedicated_mib", "player_shared_mib", "device_temp_C",
              "device_gpu_busy_percent", "device_power_W")
    samples = {key: [] for key in fields}
    elapsed = -1
    count = 0
    if path.exists():
        for line, r in rows(path, "elapsed_s"):
            now = number(r["elapsed_s"], "elapsed_s")
            require(now >= 0 and now > elapsed, f"adapter.csv:{line} 时间异常")
            elapsed = now
            count += 1
            for key in fields:
                if not r.get(key):
                    continue
                v = number(r[key], key)
                require(v >= 0 and (key != "device_gpu_busy_percent" or v <= 100),
                        f"adapter.csv:{line} {key} 越界")
                # ProofMemory.memory returns 0 on PDH failure as well as actual zero usage.
                if key.startswith("player_") and v == 0:
                    continue
                samples[key].append(v)
    return dict(samples=count, last_s=elapsed if count else None,
                **{key: dict(n=len(v), peak=max(v, default=None)) for key, v in samples.items()})


def profile(r):
    return (r["quality"] == "3" and r["fsr_requested"] == r["urp_fsr"] == "0"
            and number(r["urp_render_scale"], "urp_render_scale") == 1.0
            and r["vsync"] == "0" and r["target_fps"] == "-1"
            and all((r[f"{k}_w"], r[f"{k}_h"]) == ("2560", "1600")
                    for k in ("screen", "camera", "desktop")))


def state(room, night, back, dirt):
    return f"{room}_{'Night' if night else 'Dawn'}_{'B' if back else 'A'}_D{dirt}"


def compare_summary(meta, group, steady):
    """Recompute all timing aggregates. Blank counters stay unknown."""
    trans, warm = group[:-230], group[-230:-200]
    ms = sorted(f.ms for f in group[-200:])
    expected = dict(transition_ms=math.fsum(f.ms for f in trans),
                    transition_max_ms=max(f.ms for f in trans),
                    warmup_ms=math.fsum(f.ms for f in warm),
                    steady_ms=steady["seconds"] * 1000, mean_fps=steady["avg_fps"],
                    low_1pct_fps=steady["low1_fps"], below_60_pct=steady["over60_pct"],
                    p50_ms=ms[99], p95_ms=ms[189], p99_ms=ms[197], max_ms=ms[-1],
                    gc0_count=steady["gc0"])
    for key in ("cpu_n", "gpu_n", "cpu_mean_ms", "gpu_mean_ms"):
        expected[key] = steady[key]
    for key, v in expected.items():
        raw = meta[key]
        ok = (raw == "") if v is None else math.isclose(number(raw, key), v, rel_tol=1e-9, abs_tol=1e-6)
        require(ok, f"summary.csv 段 {meta['segment']} 的 {key} 与逐帧不符")


def timing(r, previous, where):
    stamp = r.get("timing_frame_start", "")
    if stamp:
        require(int(stamp) > previous, f"{where} 重复或倒退的计时戳")
        previous = int(stamp)
    cpu, gpu = (number(r[k], k, positive=True) if r.get(k) else None
                for k in ("cpu_latest_ms", "gpu_latest_ms"))
    require(stamp or (cpu is None and gpu is None), f"{where} 帧计时缺少时间戳")
    return previous, cpu, gpu


PROFILE = ("quality fsr_requested screen_w screen_h camera_w camera_h desktop_w desktop_h "
           "urp_render_scale urp_fsr vsync target_fps")
SUMMARY = ("segment room night back dirt transition_frames transition_ms transition_max_ms "
           "warmup_frames warmup_ms steady_frames steady_ms mean_fps low_1pct_fps p50_ms "
           "p95_ms p99_ms max_ms below_60_pct gc0_count cpu_mean_ms cpu_n gpu_mean_ms gpu_n ")
RAW = ("segment unity_frame phase end_realtime_s interval_ms gc0_count timing_frame_start "
       "cpu_latest_ms gpu_latest_ms")


def bench(folder):
    log = text(folder / "run.log")
    start = re.search(r"mode=all segments=300 warmup=30 samples=200 frame_timing=(True|False)", log)
    finish = re.search(r"exit=0 segments=300 steady_frames=60000 mean_fps=([\d.]+) "
                       r"below_60_pct=([\d.]+)\s*\Z", log)
    require(start and finish and log.count("exit=") == 1 and GPU + " | Direct3D 12" in log,
            "run.log 缺少原生全矩阵、目标设备或成功结束记录")
    logged = re.findall(r"^(\d+,R\d\d,\d,\d,\d,\d,\d) mean_fps=([\d.]+) low_1pct_fps=([\d.]+) "
                        r"p99_ms=([\d.]+) below_60=(\d+)/200$", log, re.M)
    require(len(logged) == 300, "run.log 场景条数不符")
    summary = list(rows(folder / "summary.csv", SUMMARY + PROFILE))
    require(len(summary) == 300, "需 300 段 summary.csv")
    ledger = iter(rows(folder / "frames.csv", RAW))
    result, cases = [], []
    last_frame, last_end, last_stamp = None, 0, 0
    for seg, (line, r) in enumerate(summary, 1):
        # BenchCapture.Plan loops room → (night + 2*back) → dirt.
        room_id, slot = divmod(seg - 1, 20)
        flags, dirt = divmod(slot, 5)
        room = f"R{room_id + 1:02}"
        night, back = flags % 2, flags // 2
        require([r[k] for k in ("segment", "room", "night", "back", "dirt")] ==
                list(map(str, (seg, room, night, back, dirt))), f"summary.csv:{line} 场景矩阵错误")
        require(profile(r), f"summary.csv:{line} 非 Q3 原生 2560×1600 或限帧设置错误")
        case = state(room, night, back, dirt)
        count = int(r["transition_frames"])
        require(count > 0 and r["warmup_frames"] == "30" and r["steady_frames"] == "200",
                f"summary.csv:{line} 阶段长度错误")
        group = []
        for i in range(count + 230):
            raw = next(ledger, None)
            require(raw is not None, f"frames.csv 段 {seg} 未完")
            line, row = raw
            where = f"frames.csv:{line}"
            phase = "transition" if i < count else "warmup" if i < count + 30 else "steady"
            require(row["segment"] == str(seg) and row["phase"] == phase, f"{where} 段或阶段错误")
            frame = int(row["unity_frame"])
            require(frame >= 0 and (last_frame is None or frame == last_frame + 1),
                    f"{where} Unity 帧号不连续")
            ms = number(row["interval_ms"], where, positive=True)
            end = number(row["end_realtime_s"], where, positive=True)
            # Report()/Next() writes to disk between segments, outside the next interval.
            gap = (end - last_end) * 1000 - ms
            require(end > last_end and (abs(gap) <= 1e-5 or (i == 0 and gap > 0)),
                    f"{where} 结束时间与帧间隔不符")
            last_frame, last_end = frame, end
            last_stamp, cpu, gpu = timing(row, last_stamp, where)
            gc = int(row["gc0_count"])
            require(gc >= 0, f"{where} GC 计数错误")
            if seg == 1 and phase == "transition":
                phase = "cold"
            group.append(Frame(line, room, phase, ms, case, gc, gpu, cpu,
                               f"segment={seg} unity_frame={frame} end_s={end}"))
        steady = metrics(group[-200:])
        compare_summary(r, group, steady)
        scenario, avg, low, p99, below = logged[seg - 1]
        require(scenario == f"{seg},{room},{night},{back},{dirt},3,0"
                and abs(float(avg) - steady["avg_fps"]) <= .005001
                and abs(float(low) - steady["low1_fps"]) <= .005001
                and abs(float(p99) - float(r["p99_ms"])) <= .000501
                and int(below) == steady["over60"], f"run.log 段 {seg} 与逐帧记录不符")
        cases.append(dict(case=case, index=seg, phase="steady", **steady))
        result.extend(group)
    require(next(ledger, None) is None, "frames.csv 有多余记录")
    steady = metrics([f for f in result if f.phase == "steady"])
    require(abs(float(finish[1]) - steady["avg_fps"]) <= 0.000501 and
            abs(float(finish[2]) - steady["over60_pct"]) <= 0.000501,
            "run.log 汇总与逐帧不符")
    require(start[1] == "True" or not last_stamp, "run.log 计时开关与实测值矛盾")
    return result, cases, "steady", True


def check_optional_profile(r, where):
    # Future RouteProof exports can append the same fields as BenchCapture.
    keys = PROFILE.split()
    if not any(k in r for k in keys):
        return False
    require(all(k in r for k in keys) and profile(r), f"{where} 渲染条件不完整或不符")
    return True


def drive(folder, log):
    tag = folder.name
    night, back, hand = DRIVES[tag]
    peak = 5 if hand else 4
    info = text(folder / "motion.txt").strip()
    pattern = (rf"DRIVE 6/6 roomMask=7FFF hand={hand} max={peak} frames=(\d+) captures=0 "
               rf"back={back} night={night} fsr=False")
    match = re.fullmatch(pattern, info)
    require(match and "STUDIO PASS " + info in log, "motion.txt 与路线、镜像、持灯或日志不符")
    fields = "route room node phase interval_ms peak_lights gc x y z yaw"
    raw = rows(folder / "motion.csv", fields)
    result, cases = [], []
    last_stamp = high = 0
    for route, (key, items) in enumerate(itertools.groupby(raw, lambda pair: pair[1]["route"]), 1):
        require(route <= 6 and key == str(route), f"motion.csv 路线顺序错误 {key}")
        nodes, expected = ROUTES[route - 1]
        case = f"route={route}"
        group, visits = [], []
        last_node = 0
        age = entry = 0.0
        started = False
        for line, r in items:
            where = f"motion.csv:{line}"
            verified = check_optional_profile(r, where)
            room, node = int(r["room"]), int(r["node"])
            require(1 <= room <= 15 and 1 <= node <= nodes and 0 <= node - last_node <= 1,
                    f"{where} 房间或路线节点错误")
            last_node = node
            ms = number(r["interval_ms"], where, positive=True)
            gc, lights = int(r["gc"]), int(r["peak_lights"])
            require(gc >= 0 and 1 <= lights <= peak, f"{where} GC 或灯数异常")
            high = max(high, lights)
            pos = [number(r[k], k) for k in ("x", "y", "z", "yaw")]
            last_stamp, cpu, gpu = timing(r, last_stamp, where)
            # RouteProof clips simulation dt only. Actual interval_ms is never clipped.
            new_room = not visits or visits[-1] != room
            dt = min(ms, 45)
            entry = 0.0 if new_room else entry + dt
            if new_room:
                visits.append(room)
                entered_at = line
            phase = r["phase"]
            if phase == "0":
                require(not started and len(visits) == 1 and node == 1, f"{where} 起步阶段错误")
            else:
                require(age >= 949.9 and phase in ("1", "2"), f"{where} 起步不足或阶段非法")
                # CSV rounds ms to 4 decimals, while simulated time uses floats.
                require((phase == "1" and entry <= 400.1) or (phase == "2" and entry >= 399.9),
                        f"{where} 过门计时错误")
                started = True
            age += dt
            name = {"0": "priming", "1": "entry", "2": "cruise"}[phase]
            group.append(Frame(line, f"R{room:02}", name, ms, case, gc, gpu, cpu,
                               f"node={node} visit_frame={line - entered_at} "
                               f"x={pos[0]} y={pos[1]} z={pos[2]} yaw={pos[3]}"))
        require(visits == expected and last_node == nodes and started,
                f"motion.csv 路线 {route} 的房间或节点未走全")
        moving = [f for f in group if f.phase != "priming"]
        cases.append(dict(case=case, index=route, phase="motion", **metrics(moving)))
        result.extend(group)
    require(len(cases) == 6 and high == peak and len(result) == int(match[1]),
            "motion.csv 路线数、峰值灯数或总帧数与日志不符")
    return result, cases, "motion", verified


def switches(folder, log, length):
    require("STUDIO PASS Switches 45" in log, "player.log 无 45 次跳房完成记录")
    raw = iter(rows(folder / "switches.csv", "pass room frame ready ms since_start"))
    result, cases = [], []
    last_stamp = 0
    for index in range(45):
        batch, room = index // 15 + 1, f"R{index % 15 + 1:02}"
        case = f"pass={batch} {room}"
        phase = "initial" if not index else "jump"
        group = []
        ready_s = None
        previous = 0.0
        for frame in range(length):
            pair = next(raw, None)
            require(pair is not None, f"switches.csv {case} 未完")
            line, r = pair
            where = f"switches.csv:{line}"
            verified = check_optional_profile(r, where)
            require((int(r["pass"]), int(r["room"]), int(r["frame"])) ==
                    (batch, index % 15 + 1, frame), f"{where} 跳房序列错误")
            ms = number(r["ms"], where, positive=True)
            since = number(r["since_start"], where, positive=True)
            # First since_start includes FrameRoom itself, ms starts after that call.
            delta = (since - previous) * 1000 - ms
            require(since >= previous and (abs(delta) < .2 or (not frame and delta > 0)),
                    f"{where} 跳房累计时间错误")
            previous = since
            require(r["ready"] in ("0", "1"), f"{where} ready 非法")
            if r["ready"] == "1" and ready_s is None:
                ready_s = since
            last_stamp, cpu, gpu = timing(r, last_stamp, where)
            group.append(Frame(line, room, phase, ms, case, None, gpu, cpu,
                               f"frame={frame} ready={r['ready']} since_start={since}"))
        require(ready_s is not None and r["ready"] == "1", f"{case} 末帧未就绪")
        cases.append(dict(case=case, index=index + 1, phase=phase,
                          first_ready_s=ready_s, **metrics(group)))
        result.extend(group)
    require(next(raw, None) is None, "switches.csv 有多余记录")
    return result, cases, "jump", verified


def groups(frames, main):
    parts = defaultdict(list)
    for f in frames:
        parts[f.phase].append(f)
    if main == "motion":
        parts[main] = [f for f in frames if f.phase != "priming"]
    parts["all"] = frames
    return {key: metrics(group) for key, group in parts.items()}


def weakest(records, field):
    result = {}
    for key in ("avg_fps", "low1_fps"):
        row = min(records, key=lambda r: r[key])
        result[key] = {field: row[field], key: row[key]}
    return result


def meets(m, fps):
    return m[f"avg_ge{fps}"] and m[f"low1_ge{fps}"]


def audit(folder, length=48):
    tag = folder.name
    log, hardware = device(folder)
    hardware["adapter"] = adapter(folder / "adapter.csv")
    if tag in BENCH:
        source = "frames.csv"
        frames, cases, main, proof = bench(folder)
    elif tag in DRIVES:
        source = "motion.csv"
        frames, cases, main, proof = drive(folder, log)
    else:
        source = "switches.csv"
        frames, cases, main, proof = switches(folder, log, length)
    overall = groups(frames, main)
    by_room = defaultdict(list)
    for f in frames:
        by_room[f.room].append(f)
    rooms = []
    for room, subset in sorted(by_room.items()):
        for phase, stats in groups(subset, main).items():
            row = dict(run=tag, room=room, phase=phase, **stats)
            if phase == "steady":
                minimum = weakest([c for c in cases if c["worst_room"] == room], "case")
                for key, worst in minimum.items():
                    row[f"min_case_{key}"] = worst[key]
                    row[f"case_for_{key}"] = worst["case"]
            rooms.append(row)
    main_rooms = [r for r in rooms if r["phase"] == main]
    main_cases = [c for c in cases if c["phase"] == main]
    gates = {}
    for fps in (90, 60):
        # Explicitly report subgroup misses, even when overall numbers are strong.
        gates[fps] = dict(primary=meets(overall[main], fps),
                          rooms_below_avg=sum(r["avg_fps"] < fps for r in main_rooms),
                          rooms_below_low1=sum(r["low1_fps"] < fps for r in main_rooms),
                          cases_below_avg=sum(c["avg_fps"] < fps for c in main_cases),
                          cases_below_low1=sum(c["low1_fps"] < fps for c in main_cases))
    slow = [slow_row(tag, f) for f in frames if f.ms > B90 or (f.gpu is not None and f.gpu > B90)]
    evidence = ("summary.csv 每段验证" if tag in BENCH else "逐行验证" if proof else
                "仅记录 fsr=False，Q3 与尺寸待补证" if tag in DRIVES else "Q3、尺寸与 FSR 待补证")
    info = dict(source=source, sha256=hashlib.sha256((folder / source).read_bytes()).hexdigest(),
                profile_verified=proof, evidence=evidence, hardware=hardware, main=main, phases=overall,
                worst_room=weakest(main_rooms, "room"), worst_case=weakest(main_cases, "case"),
                main_cases=len(main_cases), limits=gates, slow_rows=len(slow))
    return info, rooms, [dict(run=tag, **c) for c in cases], slow


def audit_all(root, tags, length=48):
    reports, rooms, cases, slow = {}, [], [], []
    for tag in tags:
        try:
            info, by_room, by_case, spikes = audit(root / tag, length)
        except (ValueError, csv.Error, OSError, KeyError, OverflowError) as error:
            raise ValueError(f"{tag} / {error}") from error
        require(not any(info["sha256"] == earlier["sha256"] for earlier in reports.values()),
                f"{tag} 与另一组逐帧文件完全相同，不能作为独立实测")
        reports[tag] = info
        rooms.extend(by_room)
        cases.extend(by_case)
        slow.extend(spikes)
    return reports, rooms, cases, slow


def fmt(value, precision=2):
    return "缺测" if value is None else f"{value:.{precision}f}"


def rating(m):
    return "达到90" if meets(m, 90) else "达到60" if meets(m, 60) else "低于60"


def overview(reports):
    yield "# V0.2 原生性能离线核验\n"
    yield "数据来自 RTX 5070 Laptop GPU、Direct3D 12 的 Player 日志。各轮独立统计。"
    yield "平均帧率与 1% Low 均达到 90 为目标，均达到 60 为底线。超过预算的单帧另计。"
    yield "定点的热稳态指就绪并预热后的采样，不能证明设备温度已稳定。\n"
    totals = [r["phases"]["all"] for r in reports.values()]
    yield (f"共核对 **{sum(m['n'] for m in totals):,}** 个间隔，含首载、起步和预热。"
           f"其中 **{sum(m['over90'] for m in totals)}** 个超过 90 FPS 预算，"
           f"包含 **{sum(m['over60'] for m in totals)}** 个超过 60 FPS 预算的间隔。")
    if any(not r["profile_verified"] for r in reports.values()):
        yield "标为待补证的组仅报告日志中的帧率，不能确认运行时极高原生 2560×1600。"
    for tag, r in reports.items():
        if not meets(r["phases"]["all"], 60):
            yield f"**{tag}** 含首载等全部记录时未守住 60 FPS 底线。"
    yield "\n## 主样本与最差房间\n"
    yield "|组|阶段|帧数|平均 FPS|1% Low|达标档|最低平均房间及 FPS|最低 Low 房间及 FPS|配置证据|"
    yield "|---|---|---:|---:|---:|---|---|---|---|"
    for tag, r in reports.items():
        main = r["main"]
        m = r["phases"][main]
        a, b = (r["worst_room"][k] for k in ("avg_fps", "low1_fps"))
        yield (f"|{tag}|{LABEL[main]}|{m['n']}|{m['avg_fps']:.2f}|{m['low1_fps']:.2f}|{rating(m)}|"
               f"{a['room']} {a['avg_fps']:.2f}|{b['room']} {b['low1_fps']:.2f}|{r['evidence']}|")
    yield "\n## 最差场景、路线或跳房\n"
    yield "低于阈值的组数按平均 FPS、1% Low 的顺序列出。跳房单组帧数少时，Low 仅反映最慢一帧。\n"
    yield "|组|组数|最低平均及 FPS|最低 Low 及 FPS|低于90|低于60|"
    yield "|---|---:|---|---|---:|---:|"
    for tag, r in reports.items():
        a, b = (r["worst_case"][k] for k in ("avg_fps", "low1_fps"))
        counts = [f"{v['cases_below_avg']} / {v['cases_below_low1']}" for v in r["limits"].values()]
        yield (f"|{tag}|{r['main_cases']}|{a['case']} {a['avg_fps']:.2f}|"
               f"{b['case']} {b['low1_fps']:.2f}|{counts[0]}|{counts[1]}|")
    yield "\n## 全部实测间隔\n"
    yield "“移动含过门”汇总过门和其余移动。全部记录含首载、起步等原始阶段。汇总行与分项有重叠。"
    yield "超预算为严格大于 1000/90 和 1000/60 ms。最长间隔旁标出原 CSV 行号，含表头。\n"
    yield "|组|阶段|帧数|平均 FPS|1% Low|达标档|P99 ms|最长 ms @行|超90预算|超60预算|GPU 有效帧|GPU 均值 ms|GPU P99 ms|"
    yield "|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|"
    for tag, r in reports.items():
        for key, m in r["phases"].items():
            yield (f"|{tag}|{LABEL[key]}|{m['n']}|{m['avg_fps']:.2f}|{m['low1_fps']:.2f}|"
                   f"{rating(m)}|{m['p99_ms']:.3f}|{m['max_ms']:.3f} @{m['worst_line']}|{m['over90']}|"
                   f"{m['over60']}|{m['gpu_n']}|{fmt(m['gpu_mean_ms'],3)}|{fmt(m['gpu_p99_ms'],3)}|")
    yield "\n## 显存与设备采样\n"
    yield "进程专用与共享显存分别取 PDH 采样峰值，括号内为有效样本数。日志容量、应用预算与进程占用不能换算出实时空闲显存。"
    yield "GPU 帧时可能滞后。设备利用率和温度由 NVML 设备 0 提供，不能逐帧归因。\n"
    yield "|组|容量 MB|应用预算 MB|采样数|专用峰值 MiB|共享峰值 MiB|最高温 °C|最高功率 W|"
    yield "|---|---:|---:|---:|---:|---:|---:|---:|"
    for tag, r in reports.items():
        hw = r["hardware"]
        a = hw["adapter"]
        d, s = (a[k] for k in ("player_dedicated_mib", "player_shared_mib"))
        yield (f"|{tag}|{fmt(hw['vram_log_MB'],0)}|{fmt(hw['app_budget_log_MB'],0)}|{a['samples']}|"
               f"{fmt(d['peak'])} ({d['n']})|{fmt(s['peak'])} ({s['n']})|"
               f"{fmt(a['device_temp_C']['peak'],0)}|{fmt(a['device_power_W']['peak'],3)}|")


def save(target, reports, rooms, cases, slow):
    target.mkdir(parents=True, exist_ok=False)
    for filename, records in (("rooms.csv", rooms), ("cases.csv", cases), ("slow.csv", slow)):
        columns = list(dict.fromkeys(key for row in records for key in row))
        if not columns:
            columns = list(slow_row("", Frame(0, "", "", 0, "")))
        with (target / filename).open("x", encoding="utf-8-sig", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=columns)
            writer.writeheader()
            writer.writerows(records)
    (target / "概览.md").write_text("\n".join(overview(reports)) + "\n", encoding="utf-8")
    # Write the machine-readable summary last so a failed export has no complete marker.
    (target / "summary.json").write_text(
        json.dumps(reports, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("data", type=Path, help="实测数据目录，含 native、moveA 等子目录")
    ap.add_argument("--runs", nargs="+", choices=RUNS, help="只核验指定组，默认完整且自动识别 repeat")
    ap.add_argument("--out", type=Path, help="新建结果目录，默认只输出终端摘要")
    ap.add_argument("--gate", type=int, choices=(60, 90), default=60, help="主样本平均和 Low 的退出码门槛")
    ap.add_argument("--require-profile", action="store_true", help="缺少运行时原生配置证据时返回 1")
    ap.add_argument("--switch-frames", type=int, default=48, help="与 -switchFrames 一致，默认 48")
    args = ap.parse_args(argv)
    root = args.data.resolve()
    tags = args.runs or [t for t in RUNS if t != "repeat" or (root / t).exists()]
    try:
        require(len(set(tags)) == len(tags), "重复指定了同一组")
        require(24 <= args.switch_frames <= 110, "跳房帧数应为 24–110")
        if args.out:
            target = args.out.resolve()
            require(not target.is_relative_to(root), "结果请放在实测数据目录之外")
            require(not target.exists(), "输出目录已存在，请指定新目录")
        data = audit_all(root, tags, args.switch_frames)
        if args.out:
            save(target, *data)
    except (ValueError, OSError, csv.Error) as problem:
        print(f"核验失败　{problem}", file=sys.stderr)
        return 2
    failed = False
    for tag, r in data[0].items():
        m = r["phases"][r["main"]]
        total = r["phases"]["all"]
        profile_gap = not r["profile_verified"]
        passed = meets(m, args.gate) and not (args.require_profile and profile_gap)
        failed |= not passed
        dedicated = r["hardware"]["adapter"]["player_dedicated_mib"]["peak"]
        print(f"{tag:<7} {LABEL[r['main']]} {m['n']} 帧，平均 {m['avg_fps']:.2f}，"
              f"1% Low {m['low1_fps']:.2f}，全量超90/60预算 {total['over90']}/{total['over60']}，"
              f"GPU 均值 {fmt(m['gpu_mean_ms'], 3)} ms ({m['gpu_n']}/{m['n']})，"
              f"专用峰值 {fmt(dedicated)} MiB，{r['evidence']}，{'通过' if passed else '未通过'}所选条件")
    if args.out:
        print(f"已写入 {target}")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
