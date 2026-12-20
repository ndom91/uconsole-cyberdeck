#!/usr/bin/python3
import json
import signal
import sys
import time
from pathlib import Path


def read(path, default=""):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return default


def battery():
    raw = dict(
        line.split("=", 1)
        for line in read("/sys/class/power_supply/axp20x-battery/uevent").splitlines()
        if "=" in line
    )

    def val(k):
        return int(raw.get("POWER_SUPPLY_" + k, "0"))

    if not val("PRESENT"):
        return None
    volts, amps = val("VOLTAGE_NOW") / 1e6, val("CURRENT_NOW") / 1e6
    return val("CAPACITY"), volts, amps, volts * amps, raw.get("POWER_SUPPLY_STATUS", "Unknown")


def rssi():
    for line in read("/proc/net/wireless").splitlines():
        if line.strip().startswith("wlan0:"):
            try:
                value = int(float(line.split()[3]))
                if -130 < value < 0:
                    return value
            except (ValueError, IndexError):
                pass
    return None


def status(module):
    if module == "radio":
        db = rssi()
        return {
            "text": f"  {db} dBm" if db else "Wi-Fi off",
            "tooltip": "Network settings  •  Alt+N",
        }
    b = battery()
    if not b:
        return {"text": "AC only", "tooltip": "Battery not detected"}
    pct, v, a, w, state = b
    icon = (
        ""
        if w > 0
        else ""
        if pct >= 85
        else ""
        if pct >= 60
        else ""
        if pct >= 35
        else ""
        if pct >= 12
        else ""
    )
    return {
        "text": f"{icon} {pct}%  {w:+.1f} W",
        "tooltip": f"{state}  •  {v:.2f} V  {a:+.2f} A\nBattery power  •  Click for power menu",
        "class": "charging" if w > 0 else "low" if pct <= 15 else "normal",
    }


if __name__ == "__main__":
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    while True:
        print(json.dumps(status(sys.argv[1])), flush=True)
        time.sleep(4)
