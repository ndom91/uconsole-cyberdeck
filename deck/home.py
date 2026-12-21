#!/usr/bin/python3
"""The uConsole home workspace. All telemetry is read as the desktop user."""

import math
import os
import signal
import socket
import subprocess
import sys
import time
from threading import Thread

import cairo
import gi
import psutil

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk
from metrics import battery, read, runtime, wifi_link
from theme import BASE, PALETTE, TERMINAL, apply, current

GLib.set_prgname("deck-home")
GLib.set_application_name("Deck")
BG, EDGE = "090c10", "2b3742"
FG, DIM, MINT = "f1f5f8", "a6b5c3", "79deb5"
MONO, SANS, ICON = "JetBrains Mono", "Noto Sans", "Symbols Nerd Font"
ACTIONS = [
    ("", TERMINAL, "T", "terminal"),
    ("", "Neovim", "E", "editor"),
    ("", "Browser", "B", "web"),
    ("", "Files", "F", "files"),
    ("", "System monitor", "M", "monitor"),
    ("", "Wi-Fi settings", "N", "network"),
    ("", "Audio", "V", "audio"),
    ("", "All apps", "A", "apps"),
    ("", "Power", "P", "power"),
]
KEYS = [
    [
        ("Alt  1", "Home"),
        ("Alt  2–5", "Workspace"),
        ("Alt  Tab", "Next workspace"),
        ("Alt  ← / →", "Focus window"),
        ("Alt  Shift  2–5", "Move window"),
        ("Alt  W", "Tabs"),
        ("Alt  E", "Split layout"),
        ("Alt  F", "Full screen"),
        ("Alt  Shift  Q", "Close window"),
    ],
    [
        ("Alt  Enter", "New terminal"),
        ("Alt  Space", "Find an app"),
        ("Alt  B", "Browser"),
        ("Alt  N", "Wi-Fi settings"),
        ("Alt  M", "System monitor"),
        ("Alt  [ / ]", "Brightness"),
        ("Alt  L", "Lock screen"),
        ("Alt  P", "Power menu"),
        ("Alt  /", "This guide"),
    ],
]


def ink(ctx, hexcode, opacity=1):
    ctx.set_source_rgba(*(v / 255 for v in bytes.fromhex(hexcode)), opacity)


def rect(c, x, y, w, h, color, r=0, alpha=1):
    ink(c, color, alpha)
    if r:
        c.new_sub_path()
        for i, (a, b) in enumerate(
            ((x + w - r, y + r), (x + w - r, y + h - r), (x + r, y + h - r), (x + r, y + r))
        ):
            c.arc(a, b, r, (i - 1) * math.pi / 2, i * math.pi / 2)
        c.close_path()
    else:
        c.rectangle(x, y, w, h)
    c.fill()


def txt(c, x, y, label, size=20, color=FG, bold=False, font=MONO, align="left", limit=None):
    c.select_font_face(
        font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL
    )
    c.set_font_size(size)
    label = str(label)
    width = c.text_extents(label).x_advance
    if limit and width > limit:
        while label and c.text_extents(label + "…").x_advance > limit:
            label = label[:-1]
        label += "…"
        width = c.text_extents(label).x_advance
    if align == "right":
        x -= width
    if align == "center":
        x -= width / 2
    ink(c, color)
    c.move_to(round(x), round(y))
    c.show_text(label)


def silicon(accent):
    # Rasterize once at startup and when changing palette, never on a timer.
    svg = (BASE / "silicon.svg").read_bytes()
    if accent != PALETTE[0][1]:
        svg = svg.replace(b"#d6a461", ("#" + accent).encode("ascii"))
    loader = GdkPixbuf.PixbufLoader.new_with_type("svg")
    loader.write(svg)
    loader.close()
    return Gdk.cairo_surface_create_from_pixbuf(loader.get_pixbuf(), 1, None)


class Home(Gtk.Window):
    def __init__(self):
        super().__init__(title="Deck")
        self.set_decorated(False)
        self.set_default_size(1100, 600)
        self.index = current()
        self.banner = silicon(PALETTE[self.index][1])
        self.selected = 0
        self.guide = "keys" in sys.argv
        self.bounds = []
        self.ssid, self.band, self.ip = "Wi-Fi", "", "No address"
        self.next_link = 0
        self.sample = 0
        self.paused = False
        self.add_events(
            Gdk.EventMask.BUTTON_PRESS_MASK
            | Gdk.EventMask.SCROLL_MASK
            | Gdk.EventMask.POINTER_MOTION_MASK
        )
        self.connect("destroy", Gtk.main_quit)
        self.connect("key-press-event", self.key)
        self.connect("motion-notify-event", self.hover)
        self.connect("button-press-event", self.click)
        self.connect("scroll-event", self.scroll)
        self.connect("draw", self.draw)
        self.tick()
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGUSR1, self.guide_toggle)
        self.show_all()

    def request_sample(self):
        # Wayland pauses the frame clock on hidden workspaces and dark outputs.
        # Keep at most one sample pending until Sway presents Home again.
        self.add_tick_callback(self.tick)
        return GLib.SOURCE_REMOVE

    def damage(self, x, y, w, h):
        if hasattr(self, "scale"):
            self.queue_draw_area(
                math.floor(self.dx + x * self.scale),
                math.floor(self.dy + y * self.scale),
                math.ceil(w * self.scale) + 1,
                math.ceil(h * self.scale) + 1,
            )

    def read_link(self):
        # iw can take up to a second. Only touch GTK on the main thread.
        GLib.idle_add(self.update_link, *wifi_link())

    def update_link(self, ssid, band):
        if (ssid, band) != (self.ssid, self.band):
            self.ssid, self.band = ssid, band
            self.damage(454, 518, 800, 65)
        return GLib.SOURCE_REMOVE

    def tick(self, *_):
        if self.guide and self.sample:
            self.paused = True
            return GLib.SOURCE_REMOVE
        last_ip = self.ip
        uptime = int(float(read("/proc/uptime", "0").split()[0]) // 60)
        if uptime != getattr(self, "uptime", None):
            self.uptime = uptime
            self.damage(476, 173, 300, 38)
        self.bat = battery()
        self.estimate = runtime() if self.bat and self.bat.watts < 0 else ""
        self.cpu = psutil.cpu_percent()
        self.mem = psutil.virtual_memory()
        self.disk = psutil.disk_usage("/")
        self.ip = next(
            (
                a.address
                for a in psutil.net_if_addrs().get("wlan0", [])
                if a.family == socket.AF_INET
            ),
            "No address",
        )
        if self.ip != last_ip:
            self.damage(454, 518, 800, 65)
        if time.monotonic() >= self.next_link or self.ip != last_ip:
            self.next_link = time.monotonic() + 12
            Thread(target=self.read_link, daemon=True).start()
        self.sample += 1
        self.damage(452, 246, 804, 247)
        GLib.timeout_add_seconds(3, self.request_sample)
        return GLib.SOURCE_REMOVE

    def guide_toggle(self):
        self.guide = not self.guide
        if self.paused:
            self.paused = False
            self.request_sample()
        self.queue_draw()
        return True

    def run(self, action):
        if action == "keys":
            self.guide_toggle()
        elif action == "color":
            self.index = (self.index + 1) % len(PALETTE)
            apply(self.index)
            self.banner = silicon(PALETTE[self.index][1])
            subprocess.Popen(["swaymsg", "-q", "reload"])
            if not os.getenv("DECK_TEST"):
                subprocess.Popen(["makoctl", "reload"])
            self.queue_draw()
        else:
            subprocess.Popen([str(BASE / "ctl"), action])

    def key(self, _, e):
        k = Gdk.keyval_name(e.keyval).lower()
        if self.guide:
            if k in ("escape", "return", "slash", "question", "space"):
                self.guide_toggle()
            return True
        if k in ("down", "j", "tab", "up", "k", "iso_left_tab"):
            self.selected = (self.selected + (-1 if k in ("up", "k", "iso_left_tab") else 1)) % len(
                ACTIONS
            )
        elif k in ("return", "kp_enter", "space"):
            self.run(ACTIONS[self.selected][3])
        elif k in ("slash", "question"):
            self.run("keys")
        elif k == "c":
            self.run("color")
        else:
            for i, (_, _, letter, a) in enumerate(ACTIONS):
                if k == letter.lower():
                    self.selected = i
                    self.run(a)
        self.queue_draw()
        return True

    def scroll(self, _, e):
        if not self.guide:
            self.selected = (
                self.selected + (-1 if e.direction == Gdk.ScrollDirection.UP else 1)
            ) % len(ACTIONS)
            self.queue_draw()

    def hit(self, e):
        x, y = (e.x - self.dx) / self.scale, (e.y - self.dy) / self.scale
        return next((a for l, t, w, h, a in self.bounds if l <= x < l + w and t <= y < t + h), None)

    def hover(self, _, e):
        a = self.hit(e)
        if isinstance(a, int) and self.selected != a:
            self.selected = a
            self.queue_draw()

    def click(self, _, e):
        if e.button != 1:
            return
        a = self.hit(e)
        if isinstance(a, int):
            self.selected = a
            self.run(ACTIONS[a][3])
        elif a:
            self.run(a)

    def draw(self, _, c):
        w, h = self.get_allocated_width(), self.get_allocated_height()
        self.scale = min(w / 1280, h / 670)
        self.dx = (w - 1280 * self.scale) / 2
        self.dy = (h - 670 * self.scale) / 2
        ink(c, BG)
        c.paint()
        c.translate(self.dx, self.dy)
        c.scale(self.scale, self.scale)
        self.bounds = []
        name, accent = PALETTE[self.index]
        if self.guide:
            self.draw_guide(c, accent)
        else:
            self.draw_launcher(c, accent)
            self.draw_dashboard(c, accent)
            self.draw_footer(c, name, accent)
        return True

    def draw_guide(self, c, accent):
        txt(c, 47, 65, "Keyboard shortcuts", 36, FG, True, SANS)
        txt(c, 1234, 61, "Esc   Close  ×", 22, accent, True, align="right")
        self.bounds.append((1020, 10, 250, 70, "keys"))
        for col, group in enumerate(KEYS):
            x = 48 + col * 608
            for i, (key, what) in enumerate(group):
                y = 126 + i * 53
                rect(c, x, y - 34, 568, 1, EDGE)
                txt(c, x, y, key, 21, accent, True)
                txt(c, x + 233, y, what, 22, FG, False, SANS)
        txt(
            c,
            48,
            635,
            "Home    ↑ ↓  Navigate     Enter  Open     C  Change accent     ?  Keys",
            21,
            DIM,
        )

    def draw_launcher(self, c, accent):
        txt(c, 36, 55, "Launch", 30, FG, True, SANS)
        txt(c, 394, 53, f"{self.selected + 1:02} / {len(ACTIONS):02}", 18, DIM, align="right")
        for i, (icon, label, key, action) in enumerate(ACTIONS):
            y = 76 + i * 57
            active = i == self.selected
            color = BG if active else FG
            if active:
                rect(c, 26, y, 380, 53, accent, 8)
            txt(c, 59, y + 35, icon, 25, color if active else DIM, font=ICON, align="center")
            txt(c, 93, y + 35, label, 24, color, True, SANS)
            txt(c, 369, y + 34, key, 21, color if active else DIM, True, align="center")
            self.bounds.append((26, y, 380, 56, i))
        rect(c, 430, 23, 1, 554, EDGE)

    def draw_dashboard(self, c, accent):
        c.set_source_surface(self.banner, 454, 24)
        c.paint()
        txt(c, 482, 73, "CLOCKWORKPI   /   CM4", 20, accent, True)
        txt(c, 478, 140, "uConsole", 54, FG, True)
        uptime = self.uptime
        txt(c, 482, 200, f"UP  {uptime // 60:02}h {uptime % 60:02}m", 20, DIM)
        # Keep the same columns across power, resources and network.
        txt(c, 460, 280, "BATTERY", 19, DIM, True)
        if self.bat:
            pct, v, a, watts, status, _ = self.bat
            txt(c, 458, 338, f"{pct}%", 42, FG, True)
            txt(c, 605, 332, status, 22, MINT if a > 0 else FG, True, SANS)
            if self.estimate:
                txt(c, 810, 332, self.estimate, 20, DIM)
            txt(c, 1246, 279, f"{v:.2f} V     {a:+.2f} A", 21, DIM, align="right")
            txt(c, 1246, 336, f"{watts:+.1f} W", 33, FG, True, align="right")
            for i in range(49):
                rect(
                    c,
                    461 + i * 16,
                    358,
                    13,
                    12,
                    (MINT if pct > 15 else "ff877a") if i < round(pct * 0.49) else EDGE,
                    2,
                )
        else:
            txt(c, 460, 338, "No battery detected", 27, FG, True, SANS)
        for i, (title, value, pc) in enumerate(
            [
                ("CPU", f"{self.cpu:.0f}%", self.cpu),
                ("MEMORY", f"{self.mem.used / 2**30:.1f} GiB", self.mem.percent),
                ("STORAGE", f"{self.disk.used / 2**30:.1f} GiB", self.disk.percent),
            ]
        ):
            x = 460 + 269 * i
            txt(c, x, 418, title, 18, DIM, True)
            txt(c, x, 460, value, 30, FG, True)
            rect(c, x, 477, 244, 6, EDGE, 3)
            rect(c, x, 477, max(6, 244 * pc / 100), 6, accent, 3)
        rect(c, 460, 513, 786, 1, EDGE)
        txt(c, 462, 561, "", 28, accent, font=ICON)
        txt(c, 512, 561, self.ssid, 24, FG, True, limit=330)
        txt(c, 1246, 560, "   ".join(filter(None, [self.band, self.ip])), 22, DIM, align="right")
        self.bounds.append((454, 517, 794, 66, "network"))
        self.bounds.append((452, 390, 800, 108, "monitor"))

    def draw_footer(self, c, name, accent):
        rect(c, 28, 596, 1224, 1, EDGE)
        for x, key, label in [
            (36, "↑↓", "Select"),
            (223, "Enter", "Open"),
            (425, "?", "Keys"),
            (590, "Alt Space", "All apps"),
        ]:
            txt(c, x, 642, key, 20, accent, True)
            txt(c, x + len(key) * 12 + 14, 642, label, 20, DIM)
        self.bounds.extend(
            [(410, 600, 154, 66, "keys"), (580, 600, 272, 66, "apps"), (945, 600, 315, 66, "color")]
        )
        txt(c, 978, 642, "C", 21, accent, True)
        txt(c, 1007, 642, name, 20, FG)
        for i, (_, color) in enumerate(PALETTE):
            x = 1127 + i * 32
            if self.index == i:
                rect(c, x - 3, 620, 26, 26, FG, 6)
            rect(c, x, 623, 20, 20, color, 4)


if __name__ == "__main__":
    Home()
    Gtk.main()
