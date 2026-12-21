"""Small regression checks, independent of Pi hardware and a running compositor."""

import os
import runpy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "deck"))
import metrics
import preview

edit = runpy.run_path(str(ROOT / "session/deck-session"))["edit"]


class LightDM(unittest.TestCase):
    def test_round_trip(self):
        for session in ("", "autologin-session=rpd-labwc\n", " autologin-session = custom\n"):
            original = (
                "[LightDM]\n# note\n[Seat:*]\nautologin-user=pilot\n"
                + session
                + "# keep this\n[Seat:other]\nautologin-session=other\n"
            )
            after = edit(original, "deck", "pilot")
            self.assertEqual(after.count("autologin-session=deck\n"), 1)
            self.assertEqual(edit(after, "deck", "pilot"), after)
            self.assertEqual(edit(after, "restore", "pilot"), original)

    def test_refuse_to_enable_or_hijack_autologin(self):
        for section in ("#autologin-user=pilot", "autologin-user=other", "user-session=rpd-labwc"):
            with self.assertRaises(SystemExit):
                edit("[Seat:*]\n" + section + "\n", "deck", "pilot")

    def test_unmanaged_session_is_preserved(self):
        with self.assertRaises(SystemExit):
            edit("[Seat:*]\nautologin-user=pilot\nautologin-session=deck\n", "restore", "pilot")

    def test_explicit_legacy_migration(self):
        old = "[Seat:*]\nautologin-user=pilot\nautologin-session=deck\n"
        for action in ("deck", "check"):
            with self.assertRaisesRegex(SystemExit, "adopt-pi"):
                edit(old, action, "pilot")
        adopted = edit(old, "adopt-pi", "pilot")
        self.assertEqual(edit(adopted, "deck", "pilot"), adopted)
        self.assertEqual(edit(adopted, "restore", "pilot"), old.replace("=deck", "=rpd-labwc"))
        for text, user in (
            (old, "other"),
            (adopted, "pilot"),
            (old.replace("=deck", "=custom"), "pilot"),
        ):
            with self.assertRaises(SystemExit):
                edit(text, "adopt-pi", user)


class Preview(unittest.TestCase):
    def test_unknown_startup_refuses_capture(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            start = root / "start"
            start.write_text("exec python3 home.py\n")
            with (
                patch.object(preview, "__file__", str(root / "preview.py")),
                self.assertRaisesRegex(SystemExit, "sample data"),
            ):
                preview.prepare()
            self.assertEqual(start.read_text(), "exec python3 home.py\n")


class BatteryMonitor(unittest.TestCase):
    def setUp(self):
        self.tracker = metrics.Discharge()
        self.bat = metrics.Battery(50, 4, -0.5, -2, "Discharging", 10)

    def test_thresholds_and_bounce(self):
        levels = [25, 20, 20, 21, 19, 10, 5, 6, 5, 3]
        warnings = [self.tracker.update(self.bat._replace(pct=p), False)[1] for p in levels]
        self.assertEqual([x for x in warnings if x], [20, 10, 5])
        self.tracker.update(self.bat._replace(pct=24, state="Charging"), True)
        self.assertEqual(self.tracker.update(self.bat._replace(pct=19), False)[1], 20)

    def test_low_start_and_no_false_alerts(self):
        low = self.bat._replace(pct=4)
        for b, ac in (
            (None, False),
            (low, True),
            (low._replace(watts=0), False),
            (low._replace(state="Charging"), False),
        ):
            self.assertEqual(self.tracker.update(b, ac), ("", None))
        self.assertEqual(self.tracker.update(low, False), ("", 5))
        self.assertEqual(self.tracker.update(low, False), ("", None))

    def test_rolling_average_and_reset(self):
        for _ in range(7):
            self.assertEqual(self.tracker.update(self.bat, False)[0], "")
        self.assertEqual(self.tracker.update(self.bat, False)[0], "~5h 00m left")
        for _ in range(45):
            estimate, _ = self.tracker.update(self.bat._replace(watts=-4), False)
        self.assertEqual(estimate, "~2h 30m left")
        self.assertEqual(self.tracker.update(self.bat._replace(remaining_wh=0), False)[0], "")
        self.assertEqual(self.tracker.update(self.bat, True), ("", None))
        self.assertEqual(self.tracker.update(self.bat, False)[0], "")

    def test_runtime_expires(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.dict(os.environ, {"XDG_RUNTIME_DIR": folder}),
        ):
            path = metrics.runtime_path()
            self.assertEqual(metrics.runtime(), "")
            path.write_text("~1h 20m left")
            self.assertEqual(metrics.runtime(), "~1h 20m left")
            os.utime(path, (0, 0))
            self.assertEqual(metrics.runtime(), "")

    def test_alerts(self):
        with (
            patch.dict(os.environ, {"DECK_TEST": ""}),
            patch.object(metrics.subprocess, "run") as send,
        ):
            metrics.warn(4, 5)
            args = send.call_args.args[0]
            self.assertIn("critical", args)
            self.assertIn("Battery at 4%", args)
            self.assertEqual(args[args.index("-t") + 1], "0")
            send.side_effect = OSError
            metrics.warn(10, 10)
            os.environ["DECK_TEST"] = "1"
            metrics.warn(19, 20)
            self.assertEqual(send.call_count, 2)


class Telemetry(unittest.TestCase):
    def test_absent_battery(self):
        with patch.object(
            metrics, "read", return_value="POWER_SUPPLY_PRESENT=0\nPOWER_SUPPLY_CAPACITY=100"
        ):
            self.assertIsNone(metrics.battery())

    def test_partial_readings(self):
        for raw in ("POWER_SUPPLY_PRESENT=1", "POWER_SUPPLY_PRESENT=invalid"):
            with patch.object(metrics, "read", return_value=raw):
                self.assertIsNone(metrics.battery())

    def test_signed_power(self):
        for current in (-500000, 500000):
            with patch.object(
                metrics,
                "read",
                return_value=(
                    "POWER_SUPPLY_PRESENT=1\nPOWER_SUPPLY_CAPACITY=50\nPOWER_SUPPLY_VOLTAGE_NOW=4000000\n"
                    f"POWER_SUPPLY_CURRENT_NOW={current}\nPOWER_SUPPLY_POWER_NOW=0"
                ),
            ):
                self.assertEqual(metrics.battery()[3], current * 4e-6)

    def test_wifi_link(self):
        for freq, band in ((2412, "2.4 GHz"), (5180, "5 GHz")):
            with patch.object(
                metrics.subprocess,
                "check_output",
                return_value=f"SSID: Field: test\nfreq: {freq} MHz",
            ):
                self.assertEqual(metrics.wifi_link(), ("Field: test", band))
        with patch.object(metrics.subprocess, "check_output", return_value="Not connected."):
            self.assertEqual(metrics.wifi_link(), ("Offline", ""))
        with patch.object(metrics.subprocess, "check_output", side_effect=OSError):
            self.assertEqual(metrics.wifi_link(), ("Wi-Fi", ""))

    def test_missing_sensors(self):
        with patch.object(metrics, "read", return_value=""):
            self.assertIsNone(metrics.battery())
            self.assertEqual(metrics.status(None)["text"], "AC only")


if __name__ == "__main__":
    unittest.main()
