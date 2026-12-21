#!/usr/bin/python3
import json
import os
import signal
import subprocess
import time
from collections import deque
from pathlib import Path
from typing import NamedTuple


def read(path, default=""):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return default


class Battery(NamedTuple):
    pct: int
    volts: float
    amps: float
    watts: float
    state: str
    remaining_wh: float = 0


def battery():
    raw = dict(
        line.split("=", 1)
        for line in read("/sys/class/power_supply/axp20x-battery/uevent").splitlines()
        if "=" in line
    )

    try:
        if raw.get("POWER_SUPPLY_PRESENT") != "1":
            return None
        volts = int(raw["POWER_SUPPLY_VOLTAGE_NOW"]) / 1e6
        amps = int(raw["POWER_SUPPLY_CURRENT_NOW"]) / 1e6
        pct = int(raw["POWER_SUPPLY_CAPACITY"])
        if not 0 <= pct <= 100 or volts <= 0:
            return None
    except (ValueError, KeyError):
        return None
    energy = raw.get("POWER_SUPPLY_ENERGY_NOW", "")
    return Battery(
        pct,
        volts,
        amps,
        volts * amps,
        raw.get("POWER_SUPPLY_STATUS", "Unknown"),
        int(energy) / 1e6 if energy.isdecimal() else 0,
    )


class Discharge:
    """One sampler for all workspaces. Keep a three-minute window at four seconds per sample."""

    def __init__(self):
        self.watts = deque(maxlen=45)
        self.warned = set()

    def update(self, bat, plugged):
        if bat is None:
            self.watts.clear()
            return "", None
        # A small recovery margin prevents repeat alerts when the gauge bounces.
        self.warned = {level for level in self.warned if bat.pct < level + 3}
        if plugged or bat.state != "Discharging" or bat.watts >= 0:
            self.watts.clear()
            return "", None

        crossed = {level for level in (20, 10, 5) if bat.pct <= level} - self.warned
        self.warned.update(crossed)
        self.watts.append(-bat.watts)
        estimate = ""
        if len(self.watts) >= 8 and bat.remaining_wh > 0:
            minutes = round(60 * bat.remaining_wh * len(self.watts) / sum(self.watts))
            hours, mins = divmod(max(minutes, 1), 60)
            estimate = f"~{hours}h {mins:02}m left" if hours else f"~{mins}m left"
        return estimate, min(crossed, default=None)


def warn(pct, level):
    if os.getenv("DECK_TEST"):
        return
    message = {
        20: "Connect USB-C when convenient.",
        10: "Save your work and connect USB-C.",
        5: "Connect USB-C now or shut down safely.",
    }[level]
    try:
        subprocess.run(
            [
                "notify-send",
                "-a",
                "Deck",
                "-u",
                "critical" if level <= 10 else "normal",
                "-t",
                "0" if level == 5 else "12000",
                f"Battery at {pct}%",
                message,
            ],
            timeout=3,
            check=True,
            stdout=subprocess.DEVNULL,
        )
    except (OSError, subprocess.SubprocessError):
        # A missing notification daemon must not take down the power display.
        pass


def runtime_path():
    return Path(os.environ["XDG_RUNTIME_DIR"]) / "deck-runtime"


def runtime():
    try:
        path = runtime_path()
        if time.time() - path.stat().st_mtime < 15:
            return read(path)
    except (KeyError, OSError):
        pass
    return ""


def wifi_link():
    """Read the connected network without needing root or triggering a scan."""
    try:
        link = subprocess.check_output(
            ["/usr/sbin/iw", "dev", "wlan0", "link"], text=True, timeout=1, errors="replace"
        )
        info = dict(line.lstrip().split(": ", 1) for line in link.splitlines() if ": " in line)
        freq = float(info.get("freq", "0").split()[0])
        return info.get("SSID", "Offline"), "5 GHz" if freq > 4900 else "2.4 GHz" if freq else ""
    except (OSError, ValueError, subprocess.SubprocessError):
        return "Wi-Fi", ""


def status(b, estimate=""):
    if not b:
        return {"text": "AC only", "tooltip": "Battery not detected"}
    pct, v, a, w, state, _ = b
    levels = [(85, ""), (60, ""), (35, ""), (12, "")]
    icon = "" if w > 0 else next((glyph for level, glyph in levels if pct >= level), "")
    return {
        "text": f"{icon} {pct}%  {w:+.1f} W",
        "tooltip": f"{state}  •  {v:.2f} V  {a:+.2f} A\n{estimate or 'Battery power'}  •  Click for power menu",
        "class": "charging" if w > 0 else "low" if pct <= 15 else "normal",
    }


if __name__ == "__main__":
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    tracker = Discharge()
    while True:
        bat = battery()
        plugged = read("/sys/class/power_supply/axp22x-ac/online").strip() == "1"
        estimate, level = tracker.update(bat, plugged)
        print(json.dumps(status(bat, estimate)), flush=True)
        if level is not None:
            warn(bat.pct, level)
        # Share only the estimate with Home, in the user's volatile runtime directory.
        try:
            runtime_path().write_text(estimate)
        except (KeyError, OSError):
            pass
        time.sleep(4)
