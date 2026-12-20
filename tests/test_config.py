"""Small regression checks, independent of Pi hardware and a running compositor."""

import runpy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "deck"))
import metrics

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


class Telemetry(unittest.TestCase):
    def test_absent_battery(self):
        with patch.object(
            metrics, "read", return_value="POWER_SUPPLY_PRESENT=0\nPOWER_SUPPLY_CAPACITY=100"
        ):
            self.assertIsNone(metrics.battery())

    def test_signed_power(self):
        for current in (-500000, 500000):
            with patch.object(
                metrics,
                "read",
                return_value=(
                    "POWER_SUPPLY_PRESENT=1\nPOWER_SUPPLY_VOLTAGE_NOW=4000000\n"
                    f"POWER_SUPPLY_CURRENT_NOW={current}\nPOWER_SUPPLY_POWER_NOW=0"
                ),
            ):
                self.assertEqual(metrics.battery()[3], current * 4e-6)

    def test_rssi(self):
        with patch.object(metrics, "read", return_value="wlan0: 0000 41. -69. -256"):
            self.assertEqual(metrics.rssi(), -69)
        with patch.object(metrics, "read", return_value=""):
            self.assertIsNone(metrics.rssi())


if __name__ == "__main__":
    unittest.main()
