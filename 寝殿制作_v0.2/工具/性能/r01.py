"""Explicit Win64 launcher or offline analysis. Never launches a player on import."""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import subprocess
import sys
import time

sys.dont_write_bytecode = True
from r01_report import LIMIT, STATES, analyze, check, number, profile, rows

WINDOW = ["-popupwindow", "-screen-fullscreen", "0", "-screen-width", "2560", "-screen-height", "1600"]


def win64(exe):
    if os.name != "nt" or exe.suffix.lower() != ".exe" or not exe.with_name(exe.stem+"_Data").is_dir():
        raise ValueError("expected Windows Unity Player and matching _Data directory")
    with exe.open("rb") as f:
        if f.read(2) != b"MZ":
            raise ValueError("not a PE executable")
        f.seek(60)
        f.seek(int.from_bytes(f.read(4), "little"))
        if f.read(6) != b"PE\0\0\x64\x86":
            raise ValueError("not an x64 Windows Player")


def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat()


class Session:
    def __init__(self, exe, out, timeout):
        check()
        self.exe, self.out = exe.resolve(strict=True), out.resolve()
        win64(self.exe)
        check()
        self.out.mkdir(parents=True, exist_ok=False)
        self.t0 = time.monotonic()
        self.deadline = self.t0 + timeout

    def job(self, subdir, flag, *opts):
        check()
        folder = self.out/subdir
        if folder != self.out:
            folder.mkdir(parents=True, exist_ok=False)
        command = [str(self.exe), *WINDOW, "-logFile", str(folder/"player.log"), flag, str(folder), *opts]
        job = dict(directory=subdir, exe=self.exe.name, start_utc=utc(), flags=[flag, *opts])
        print(job, flush=True)
        check()
        start = time.monotonic()
        if start >= self.deadline:
            raise TimeoutError("session timeout")
        p = subprocess.Popen(command, cwd=self.exe.parent, stdin=subprocess.DEVNULL)
        error = None
        try:
            while p.poll() is None:
                check()
                if time.monotonic() >= self.deadline:
                    raise TimeoutError("session timeout")
                if "-r01Stress" in opts and time.monotonic()-start > 90 and not (folder/"r01.start").is_file():
                    raise RuntimeError("no r01.start: check player integration")
                time.sleep(.25)
        except (Exception, KeyboardInterrupt) as e:
            error = e
            if p.poll() is None:
                p.terminate()  # Only the child created by this call.
                p.wait(timeout=15)
        end = time.monotonic()
        check()
        job.update(end_utc=utc(), wall_s=end-start, session_s=end-self.t0, exit=p.returncode)
        if error is not None:
            job["error"] = str(error)
        with (self.out/"clock.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(job, ensure_ascii=False)+"\n")
        if error is not None:
            raise error
        if p.returncode:
            raise RuntimeError(f"exit={p.returncode} in {subdir}, see player.log")
        return folder

    def stock(self):
        """Old build: repeat complete map cycles. Never certify this as an R01 soak."""
        seconds, rnd = 0.0, 0
        while seconds < LIMIT:
            rnd += 1
            base = f"round_{rnd:04d}/"
            bench = self.job(base+"bench", "-benchStudio", "-benchAll", "1")
            summary = list(rows(bench/"summary.csv"))
            states = {tuple(int(r[k]) for k in ("night", "back", "dirt"))
                      for r in summary if r["room"] == "R01"}
            if len(summary) != 300 or states != set(STATES) or not (bench/"frames.csv").is_file():
                raise ValueError("incomplete -benchAll matrix")
            for r in summary:
                p, _ = profile(r)
                if (p[:2] != ("2560x1600",)*2 or number(p[4]) != 1 or
                        p[5:] != ("3", "0", "0", "0", "-1") or int(r["steady_frames"]) != 200):
                    raise ValueError("wrong BenchCapture profile, see summary.csv")
            n = 0
            for r in rows(bench/"frames.csv"):
                if r["phase"] == "steady":
                    seconds += number(r["interval_ms"])/1000
                    n += 1
            if n != 60000:
                raise ValueError("incomplete BenchCapture raw frames")
            for night in (0, 1):
                for back in (0, 1):
                    drive = self.job(base+f"walk_{night}_{back}", "-driveStudio", "-driveShort", "1",
                                     "-driveWalk", "1", "-driveBack", str(back), "-hour", "night" if night else "dawn",
                                     "-hand", "1", "-driveFsr", "0")
                    msg = (drive/"motion.txt").read_text(encoding="utf-8-sig")
                    if not all(x in msg for x in ("DRIVE 2/2", "hand=True", "captures=0",
                                                  f"back={bool(back)}", f"night={bool(night)}", "fsr=False")):
                        raise ValueError("motion flags / completion mismatch")
                    seen = False
                    for r in rows(drive/"motion.csv"):
                        if r["phase"] == "2":
                            if not profile(r)[1]:
                                raise ValueError("wrong RouteProof profile, see motion.csv")
                            seconds += number(r["interval_ms"])/1000
                            seen |= r["room"] == "1"
                    if not seen:
                        raise ValueError("no R01 drive frames")
            print(f"stock round={rnd} all_rooms_steady_s={seconds:.3f}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("run", "stock"):
        cmd = sub.add_parser(name, help="single R01 build" if name == "run" else "original multi-room build")
        cmd.add_argument("player", type=Path)
        cmd.add_argument("new_output", type=Path)
        cmd.add_argument("--timeout", type=int, default=7200, help="whole-session watchdog, seconds")
    offline = sub.add_parser("analyze", help="offline raw CSV analysis only")
    offline.add_argument("raw", type=Path)
    offline.add_argument("new_report", type=Path)
    args = parser.parse_args()
    check()
    if args.action == "analyze":
        return analyze(args.raw.resolve(strict=True), args.new_report)
    if args.timeout <= LIMIT:
        parser.error("--timeout must exceed 1800 seconds")
    session = Session(args.player, args.new_output, args.timeout)
    try:
        if args.action == "run":
            session.job(".", "-driveStudio", "-r01Stress", "1", "-driveShort", "1")
            if not (session.out/"r01.start").is_file():
                raise RuntimeError("wrong build: no r01.start")
        else:
            session.stock()
    except (OSError, RuntimeError, ValueError, KeyError) as e:
        check()
        print(f"aborted: {e}", file=sys.stderr)
        if (session.out/"r01.start").is_file() or any(session.out.glob("round_*/bench/frames.csv")):
            analyze(session.out, session.out/"report")
        return 2
    return analyze(session.out, session.out/"report")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError, IndexError, KeyError) as error:
        print(f"R01: {error}", file=sys.stderr)
        sys.exit(2)
