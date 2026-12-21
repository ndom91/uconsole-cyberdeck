"""Publish only synthetic telemetry. Called in a disposable copy by smoke.sh."""

import json
import sys
from pathlib import Path
from types import SimpleNamespace


def prepare():
    start = Path(__file__).with_name("start")
    lines = start.read_text().splitlines()
    if lines.count("exec ./home.py") != 1:
        raise SystemExit("Cannot safely substitute sample data for this installation.")
    lines[lines.index("exec ./home.py")] = "exec python3 ./preview.py"
    start.write_text("\n".join(lines) + "\n")
    config = Path(__file__).with_name("waybar.json")
    bar = json.loads(config.read_text())
    values = [" 36°C", "  -58 dBm", "  40%", " 82%  -2.4 W", "14:28"]
    bar["modules-right"] = [f"custom/demo{i}" for i in range(len(values))]
    for key, value in zip(bar["modules-right"], values):
        bar[key] = {"format": value}
    config.write_text(json.dumps(bar))
    with config.with_name("waybar.css").open("a") as style:
        style.write(
            "\n#custom-demo0, #custom-demo1, #custom-demo2, #custom-demo3, #custom-demo4 { padding: 0 12px; }\n"
        )
        style.write("#custom-demo4 { background: #18212b; color: #ffbd65; padding: 0 16px; }\n")


if __name__ == "__main__":
    if "--prepare" in sys.argv:
        prepare()
        raise SystemExit
    from home import Gtk, Home
    from metrics import Battery

    class Demo(Home):
        def tick(self, *_):
            self.uptime = 87
            self.bat = Battery(82, 3.94, -0.61, -2.4, "Discharging", 20.33)
            self.estimate = "~8h 28m left"
            self.cpu = 6
            self.mem = SimpleNamespace(used=0.8 * 2**30, percent=21)
            self.disk = SimpleNamespace(used=9.6 * 2**30, percent=32)
            self.ssid, self.band, self.ip = "Field Station", "5 GHz", "192.0.2.42"
            self.set_title("Deck sample data")
            return False

    Demo()
    Gtk.main()
