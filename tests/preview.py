"""Publish only synthetic telemetry. Called in a disposable copy by smoke.sh."""

import json
import sys
from pathlib import Path
from types import SimpleNamespace


def prepare():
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

    class Demo(Home):
        def tick(self, *_):
            self.uptime = 87
            self.bat = (82, 3.94, -0.61, -2.4, "Discharging")
            self.cpu = 6
            self.mem = SimpleNamespace(used=0.8 * 2**30, percent=21)
            self.disk = SimpleNamespace(used=9.6 * 2**30, percent=32)
            self.ssid, self.band, self.ip = "Field Station", "5 GHz", "192.0.2.42"
            return False

    Demo()
    Gtk.main()
