#!/usr/bin/python3
"""uConsole CM4 speaker routing, using the stock GPIO levels."""

import os
import subprocess
import sys
import time
import traceback
from pathlib import Path


def monitor():
    import gpiod
    from gpiod.line import Bias, Direction, Edge, Value

    if b"Raspberry Pi Compute Module 4 Rev" not in Path("/proc/device-tree/model").read_bytes():
        raise RuntimeError("Expected the uConsole CM4")
    jack = gpiod.LineSettings(
        direction=Direction.INPUT, bias=Bias.DISABLED, edge_detection=Edge.BOTH
    )
    with gpiod.request_lines(
        "/dev/gpiochip0", consumer="uconsole-jack", config={10: jack}
    ) as lines:
        previous = None
        while True:
            plugged = lines.get_value(10) == Value.ACTIVE
            if plugged != previous:
                # Leave the output available to ClockworkPi's shutdown hook.
                subprocess.run(
                    ["/usr/bin/pinctrl", "set", "11", "op", "dl" if plugged else "dh"], check=True
                )
                previous = plugged
            lines.read_edge_events()  # Sleep in the kernel until the jack changes.
            time.sleep(0.05)  # Let the mechanical contact settle before sampling.


if __name__ == "__main__":
    try:
        monitor()
    except (ImportError, OSError, RuntimeError, ValueError, subprocess.SubprocessError):
        traceback.print_exc()
        # Keep audio working even if a future kernel lacks GPIO edge support.
        os.execl(sys.executable, sys.executable, "/usr/local/bin/audio_3.5_patch.py")
