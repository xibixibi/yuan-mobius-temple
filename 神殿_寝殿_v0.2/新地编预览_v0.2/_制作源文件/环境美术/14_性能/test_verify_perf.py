"""Unit tests and optional read-only comparison with the delivered lighting V0.2 reports."""
import argparse
import contextlib
import io
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import verify_perf as perf

BASELINE = None


class MathTests(unittest.TestCase):
    def test_tail_and_budgets(self):
        # Numerical boundary cases only. Never exported as Player measurements.
        samples = [5] * 98 + [perf.B90, perf.B60, 300]
        frames = [perf.Frame(i, "R01", "steady", ms, "test") for i, ms in enumerate(samples)]
        result = perf.metrics(frames)
        self.assertEqual(result["tail_n"], 2)
        self.assertAlmostEqual(result["avg_fps"], 101000 / sum(samples))
        self.assertAlmostEqual(result["low1_fps"], 2000 / (300 + perf.B60))
        self.assertEqual(result["over90"], 2)
        self.assertEqual(result["over60"], 1)
        self.assertEqual(result["p99_ms"], perf.B60)
        self.assertFalse(perf.meets(result, 60))
        self.assertIsNone(result["gpu_mean_ms"])
        self.assertIsNone(result["gpu_over60"])
        self.assertEqual(perf.percentile([1, 5], 50), 3)

    def test_invalid_intervals(self):
        for value in ("", "NaN", "Inf", "0", "-2"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                perf.number(value, "ms", positive=True)

    def test_stale_timing(self):
        with self.assertRaises(ValueError):
            perf.timing({"timing_frame_start": "7", "gpu_latest_ms": "6.2"}, 7, "test")
        with self.assertRaises(ValueError):
            perf.timing({"gpu_latest_ms": "6.2"}, 0, "test")

    def test_missing_and_ambiguous_pdh(self):
        with patch.object(Path, "exists", return_value=False):
            data = perf.adapter(Path("adapter.csv"))
        self.assertEqual(data["samples"], 0)
        self.assertIsNone(data["player_dedicated_mib"]["peak"])
        row = {"elapsed_s": "1", "player_dedicated_mib": "0", "device_gpu_busy_percent": "0"}
        with patch.object(Path, "exists", return_value=True), patch.object(perf, "rows", return_value=[(2, row)]):
            data = perf.adapter(Path("adapter.csv"))
        self.assertIsNone(data["player_dedicated_mib"]["peak"])
        self.assertEqual(data["device_gpu_busy_percent"]["peak"], 0)

    def test_profile_extensions(self):
        r = dict(quality="3", urp_render_scale="1", vsync="0", target_fps="-1",
                 urp_fsr="0", fsr_requested="0", screen_w="2560", camera_w="2560",
                 desktop_w="2560", screen_h="1600", camera_h="1600", desktop_h="1600")
        self.assertTrue(perf.check_optional_profile(r, "test"))
        self.assertFalse(perf.check_optional_profile({}, "test"))
        for key, value in (("quality", "2"), ("camera_w", "1920"), ("fsr_requested", "1"),
                           ("urp_render_scale", "0.77"), ("vsync", "1")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                perf.check_optional_profile({**r, key: value}, "test")


def old_report(name):
    return json.loads((BASELINE.parent / (name + ".json")).read_text(encoding="utf-8-sig"))


class LightingRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if BASELINE is None:
            raise unittest.SkipTest("pass --baseline <实测数据> to check original logs")
        cls.reports, cls.rooms, cls.cases, cls.slow = perf.audit_all(BASELINE, perf.RUNS)

    def compare(self, new, old):
        keys = dict(n="samples", avg_fps="avg", low1_fps="low1", p50_ms="p50", p95_ms="p95",
                    p99_ms="p99", max_ms="max", over60="over60", seconds="seconds")
        for key, ref in keys.items():
            self.assertAlmostEqual(new[key], old[ref], delta=0.000051, msg=key)

    def test_fixed_and_rooms(self):
        first = old_report("性能统计")
        again = old_report("单次_repeat")
        for tag, old, cold in (("native", first, first["first"]["native"]), ("repeat", again, again["cold"])):
            r = self.reports[tag]
            source = old["profiles"][tag]
            for phase in ("steady", "warmup", "transition"):
                self.compare(r["phases"][phase], source[phase])
            self.compare(r["phases"]["cold"], cold)
            self.assertTrue(r["profile_verified"])
            self.assertEqual(r["worst_room"]["avg_fps"]["room"], "R06")
            self.assertEqual(r["worst_case"]["low1_fps"]["case"], source["weakest"]["image"])
            selected = [m for m in self.rooms if m["run"] == tag and m["phase"] == "steady"]
            self.assertEqual(len(selected), 15)
            for row in selected:
                self.compare(row, source["rooms"][row["room"]])
        self.assertEqual(self.reports["repeat"]["phases"]["steady"]["gpu_n"], 59997)

    def test_motion_and_jump(self):
        old = old_report("试走统计")
        for tag in perf.DRIVES:
            r = self.reports[tag]
            self.assertFalse(r["profile_verified"])
            for phase in ("motion", "entry", "priming"):
                self.compare(r["phases"][phase], old["routes"][tag][phase])
                self.assertIsNone(r["phases"][phase]["gpu_mean_ms"])
            a = r["hardware"]["adapter"]
            self.assertEqual(a["player_dedicated_mib"]["peak"], old["routes"][tag]["gpu"]["dedicated"])
        jumps = self.reports["switch"]["phases"]
        self.compare(jumps["jump"], old["switches"])
        self.assertTrue(perf.meets(jumps["jump"], 90))
        self.assertFalse(perf.meets(jumps["all"], 60))

    def test_all_rows_counted_once(self):
        self.assertEqual(len(self.cases), 669)
        self.assertEqual(sum(r["phases"]["all"]["n"] for r in self.reports.values()), 253454)
        self.assertEqual(len(set((s["run"], s["line"]) for s in self.slow)), 37)
        self.assertEqual(sum(s["over60"] for s in self.slow), 22)
        for tag, r in self.reports.items():
            phases = r["phases"]
            for key in ("n", "over90", "over60"):
                self.assertEqual(phases["all"][key],
                                 sum(m[key] for k, m in phases.items() if k not in {"all", "motion"}))
            with (BASELINE / tag / r["source"]).open(encoding="utf-8-sig") as stream:
                self.assertEqual(sum(1 for _ in stream) - 1, phases["all"]["n"])
            found = [s for s in self.slow if s["run"] == tag]
            self.assertEqual(len(found), phases["all"]["over90"])
            self.assertEqual(sum(s["over60"] for s in found), phases["all"]["over60"])

    def test_bad_records_rejected_in_memory(self):
        original = perf.rows
        for tag, source, line, changes in (
            ("native", "frames.csv", 5, None),
            ("native", "summary.csv", 2, {"mean_fps": "900"}),
            ("native", "summary.csv", 2, {"quality": "2"}),
            ("native", "summary.csv", 3, {"dirt": "0"}),
            ("moveA", "motion.csv", 3, {"phase": "1"}),
            ("moveB", "motion.csv", 3, {"interval_ms": "nan"}),
            ("switch", "switches.csv", 2161, None),
            ("switch", "switches.csv", 49, {"ready": "0"}),
        ):
            def damaged(path, fields):
                for i, row in original(path, fields):
                    if path.name == source and i == line:
                        if changes is None:
                            continue
                        row.update(changes)
                    yield i, row

            with self.subTest(tag=tag, damage=changes), patch.object(perf, "rows", damaged):
                with self.assertRaises(ValueError):
                    perf.audit(BASELINE / tag)

    def test_cli(self):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            args = [str(BASELINE), "--runs", "switch", "--gate", "90"]
            self.assertEqual(perf.main(args), 0)
            self.assertEqual(perf.main(args + ["--require-profile"]), 1)
            self.assertEqual(perf.main(args + ["--out", str(BASELINE)]), 2)
            self.assertEqual(perf.main(args + ["--out", str(BASELINE.parent)]), 2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", type=Path)
    args, rest = parser.parse_known_args()
    BASELINE = args.baseline
    unittest.main(argv=[sys.argv[0], *rest])
