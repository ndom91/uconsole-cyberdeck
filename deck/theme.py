#!/usr/bin/python3
import os
from pathlib import Path

BASE = Path(__file__).resolve().parent
PALETTE = [("Amber", "ffbd65"), ("Mint", "69e4b7"), ("Ice", "77caff"), ("Orchid", "ec92ef")]
TERMINAL = (
    "Foot"
    if (BASE / "terminal").is_file() and (BASE / "terminal").read_text().strip() == "foot"
    else "Ghostty"
)


def current():
    try:
        return int((BASE / "accent").read_text()) % len(PALETTE)
    except (ValueError, OSError):
        return 0


def save(name, value):
    tmp = BASE / ("." + name + ".tmp")
    tmp.write_text(value)
    os.replace(tmp, BASE / name)


def apply(index):
    a = PALETTE[index][1]
    save(
        "colors.conf",
        f"""client.focused #{a} #{a} #080c10 #{a} #{a}
client.focused_inactive #27323c #18202a #c8d1d8 #27323c #27323c
client.unfocused #202933 #10161d #9dabb8 #202933 #202933
client.urgent #ff7868 #ff7868 #080c10 #ff7868 #ff7868
""",
    )
    save(
        "fuzzel.ini",
        f"""[main]
font=JetBrains Mono:size=17
dpi-aware=no
lines=8
width=40
horizontal-pad=22
vertical-pad=16
inner-pad=10
line-height=44
prompt="❯  "
placeholder=Search applications
icons-enabled=no
terminal={Path.home()}/.config/deck/ctl open-terminal -e
layer=overlay
[colors]
background=0d1219ff
text=edf2f7ff
match={a}ff
selection={a}ff
selection-text=080c10ff
selection-match=183346ff
prompt={a}ff
input=edf2f7ff
border={a}ff
[border]
width=2
radius=9
""",
    )
    save(
        "foot.ini",
        f"""[main]
shell=/usr/bin/zsh
font=JetBrains Mono:size=15,Symbols Nerd Font:size=15
dpi-aware=no
pad=12x8
term=xterm-256color
[scrollback]
lines=10000
[cursor]
color=090c10 {a}
[colors]
foreground=e7ecf2
background=090c10
regular0=38444e
regular1=ff8077
regular2=77dfaa
regular3=ffc16c
regular4=82bbff
regular5=e899f4
regular6=66d5db
regular7=dae3ec
bright0=8797a8
bright1=ffa097
bright2=93f5c2
bright3=ffd38f
bright4=9acaef
bright5=f8b7ff
bright6=90ecee
bright7=ffffff
selection-foreground=090c10
selection-background={a}
""",
    )
    save(
        "mako.conf",
        f"""font=JetBrains Mono 14
background-color=#111820
text-color=#f2f5f8
border-color=#{a}
border-size=2
border-radius=6
margin=12
padding=14
default-timeout=3500
width=415
max-visible=2
""",
    )
    save("waybar.css", (BASE / "bar.css.in").read_text().replace("ACCENT", "#" + a))
    from PIL import Image, ImageDraw, ImageFont

    pic = Image.new("RGB", (1280, 720), "#090c10")
    pen = ImageDraw.Draw(pic)

    def label(x, y, msg, color, size=22):
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf", size
        )
        pen.text((x, y), msg, font=font, fill=color, anchor="mm")

    label(640, 312, ">_", "#" + a, 64)
    label(640, 404, f"Alt 1   Home       Alt Enter   {TERMINAL}       Alt Space   Apps", "#a6b5c3")
    pic.save(BASE / "idle.png")
    save("accent", str(index) + "\n")


if __name__ == "__main__":
    apply(current())
