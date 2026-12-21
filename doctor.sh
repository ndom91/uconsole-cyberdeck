#!/usr/bin/env bash
# Read-only checks for the installed desktop. Never print network names or addresses.
set -u
base=$HOME/.config/deck
errors=0
check() {
    local label=$1
    shift
    if "$@" >/dev/null 2>&1; then
        printf 'OK    %s\n' "$label"
    else
        printf 'FAIL  %s\n' "$label"
        errors=$((errors + 1))
    fi
}
sensor() {
    if [[ -r $1 ]]; then printf 'OK    %s\n' "$2"; else printf 'WARN  %s unavailable\n' "$2"; fi
}
if (( EUID == 0 )); then echo 'Run as the desktop account without sudo.' >&2; exit 2; fi
check '64-bit ARM' grep -qx aarch64 < <(uname -m)
check 'Trixie' grep -q '^VERSION_CODENAME=trixie$' /etc/os-release
check 'LightDM' test -x /usr/sbin/lightdm
check 'Deck session entry' grep -Fxq 'Exec=/usr/local/bin/deck-start' /usr/share/wayland-sessions/deck.desktop
check 'Session launcher' test -x /usr/local/bin/deck-start
check 'Session switcher' test -x /usr/local/sbin/deck-session
for cmd in sway swayidle swaylock waybar mako notify-send fuzzel foot btop nvim zsh grim wpctl; do
    check "$cmd" command -v "$cmd"
done
for file in start ctl home.py metrics.py workspaces.py backlight theme.py; do
    check "$file" test -x "$base/$file"
done
for file in sway.conf colors.conf waybar.css mako.conf fuzzel.ini foot.ini silicon.svg; do
    check "$file" test -s "$base/$file"
done
check 'Waybar configuration' /usr/bin/python3 -B -m json.tool "$base/waybar.json"
check 'GTK, Cairo, Python modules and artwork' /usr/bin/python3 -B - "$base" <<'PY'
import sys, gi, cairo, psutil, i3ipc, PIL
gi.require_version("Gtk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gtk, GdkPixbuf
GdkPixbuf.Pixbuf.new_from_file(sys.argv[1] + "/silicon.svg")
PY
check 'Symbol font' grep -qi 'Symbols Nerd Font' < <(fc-match 'Symbols Nerd Font')
case "$(cat "$base/terminal" 2>/dev/null)" in
    ghostty)
        check 'Ghostty wrapper' test -x "$base/bin/ghostty"
        check 'Ghostty' test -x /usr/bin/ghostty ;;
    foot) ;;
    *) echo 'FAIL  Unknown or missing terminal preference'; errors=$((errors + 1)) ;;
esac
if [[ -x $base/clipboard ]]; then
    for cmd in cliphist wl-paste wl-copy; do check "$cmd" command -v "$cmd"; done
fi
if [[ -f $base/auto-lock ]]; then
    check 'Local password configured for automatic locking' grep -q ' P ' < <(passwd -S)
fi
sensor /sys/class/power_supply/axp20x-battery/uevent 'Battery controller'
sensor /sys/class/backlight/backlight@0/brightness 'Backlight'
sensor /sys/class/net/wlan0/operstate 'Wi-Fi interface'
if [[ -n ${SWAYSOCK:-} ]]; then
    check 'Sway IPC' swaymsg -rt get_version
    check 'Home window' grep -q '"app_id": *"deck-home"' < <(swaymsg -rt get_tree)
fi
printf '%d required check(s) failed.\n' "$errors"
(( errors == 0 ))
