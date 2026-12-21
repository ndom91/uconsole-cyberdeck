#!/usr/bin/env bash
# Run as the desktop user. Only packages, the login entry and explicit system
# choices require sudo. No service is restarted by this installer.
set -euo pipefail
cd "$(dirname "$(realpath "$0")")"

usage() {
    cat <<'HELP'
Usage: ./setup.sh [--activate] [--login-shell] [--foot] [--lock] [--clipboard] [--dry-run]
Install uConsole Deck for the current desktop user on 64-bit Trixie.
  --activate     Switch existing LightDM autologin to Deck on the next login
  --login-shell  Make Zsh this account's login shell (Deck already uses Zsh)
  --foot         Use Foot only and skip the third-party Ghostty package
  --lock         Lock after 10 minutes idle (requires a working account password)
  --clipboard    Keep the last 30 copied texts in memory for this Sway session
  --dry-run      Print the plan without installing or changing anything
HELP
}
fail() { echo "setup: $*" >&2; exit 1; }

terminal=ghostty
activate=no
login_shell=no
lock=no
clipboard=no
dry=no
for arg in "$@"; do
    case "$arg" in
        --activate) activate=yes ;;
        --login-shell) login_shell=yes ;;
        --foot) terminal=foot ;;
        --lock) lock=yes ;;
        --clipboard) clipboard=yes ;;
        --dry-run) dry=yes ;;
        -h|--help) usage; exit 0 ;;
        *) usage >&2; exit 2 ;;
    esac
done

printf 'Desktop files: %s/.config/deck\nTerminal: %s\nSwitch existing autologin: %s\nChange login shell: %s\n' \
    "$HOME" "$terminal" "$activate" "$login_shell"
echo "Idle lock: $lock. Clipboard history: $clipboard."
echo 'Install APT dependencies, Symbols Nerd Font and the LightDM session. No reboot.'
if [[ $dry == yes ]]; then exit 0; fi
(( EUID != 0 )) || fail "Run as your desktop user, without sudo."
[[ -r /etc/os-release ]] || fail "Expected Raspberry Pi OS Trixie."
# shellcheck source=/dev/null
. /etc/os-release
[[ ${VERSION_CODENAME:-} == trixie && $(dpkg --print-architecture) == arm64 ]] ||
    fail "This installer targets 64-bit Raspberry Pi OS Trixie."
user=$(id -un)
[[ $HOME == "$(getent passwd "$user" | cut -d: -f6)" && $HOME =~ ^/[a-zA-Z0-9._/-]+$ ]] ||
    fail "Use the desktop account's normal home directory without spaces."
command -v lightdm >/dev/null || [[ -x /usr/sbin/lightdm ]] ||
    fail "Start with the desktop edition using LightDM."
command -v sudo >/dev/null || fail "The desktop account needs sudo."
if [[ $lock == yes && $(passwd -S | awk '{print $2}') != P ]]; then
    fail "Set a local account password before using --lock."
fi

sudo apt-get update
if [[ $activate == yes ]]; then
    if [[ ! -x /usr/bin/python3 ]]; then
        sudo apt-get install -y --no-install-recommends --no-remove python3
    fi
    sudo /usr/bin/python3 -I session/deck-session check "$user"
fi
packages=(
    sway swaybg swayidle swaylock waybar fuzzel mako-notifier grim brightnessctl
    xwayland xdg-desktop-portal-wlr xdg-desktop-portal-gtk dbus-user-session dbus-bin
    libnotify-bin mate-polkit pavucontrol wireplumber pipewire-pulse libgl1-mesa-dri
    foot btop zsh neovim iw network-manager curl ca-certificates desktop-file-utils
    python3-gi python3-gi-cairo python3-cairo python3-psutil python3-pil python3-i3ipc
    gir1.2-gtk-3.0 librsvg2-common fonts-jetbrains-mono fontconfig
)
# Keep Raspberry Pi OS variants when they already provide the application.
if [[ $clipboard == yes ]]; then packages+=(cliphist wl-clipboard); fi
if ! command -v pcmanfm >/dev/null; then packages+=(pcmanfm); fi
if ! command -v firefox >/dev/null && ! command -v firefox-esr >/dev/null; then
    packages+=(firefox-esr)
fi
if [[ ! -e /usr/share/fonts/truetype/noto/NotoSans-SemiCondensed.ttf ]]; then
    packages+=(fonts-noto-core)
fi
sudo apt-get install -y --no-install-recommends --no-remove "${packages[@]}"

mkdir -p "$HOME/.config"
stage=$(mktemp -d "$HOME/.config/.deck-install.XXXXXXXX")
trap 'rm -rf -- "$stage"' EXIT
base=$HOME/.config/deck
dest=$stage/.config/deck
mkdir -p "$dest/bin" "$stage/runtime"
chmod 700 "$stage/runtime"

download() {
    local url=$1 checksum=$2 out=$3
    curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 "$url" -o "$out"
    printf '%s  %s\n' "$checksum" "$out" | sha256sum --check -
}

font=SymbolsNerdFont-Regular.ttf
download "https://raw.githubusercontent.com/ryanoasis/nerd-fonts/v3.4.0/patched-fonts/NerdFontsSymbolsOnly/$font" \
    71db104aa66567d0efe0b98758f9dfc1895573a453fe85fb53d1c38544a55106 "$stage/$font"

if [[ $terminal == ghostty && ! -x /usr/bin/ghostty ]]; then
    download 'https://github.com/mkasberg/ghostty-ubuntu/releases/download/1.4.0-0-ppa2/ghostty_1.4.0-0.ppa2_arm64_trixie.deb' \
        ceaf126fb1714427e910dddb2a5bc4062128415092da7b0a50cd7610d04e8ec3 "$stage/ghostty.deb"
    sudo apt-get install -y --no-install-recommends --no-remove "$stage/ghostty.deb"
fi
if [[ $terminal == ghostty ]]; then
    # Ghostty can truncate a redirected log when given a regular file as stdout.
    /usr/bin/ghostty +validate-config --config-file="$PWD/terminal/ghostty.config" \
        --config-file="$PWD/deck/monitor.ghostty" 2>&1 | sed 's/^/Ghostty: /'
fi

# Stage a complete session before replacing an older copy. Keep the accent.
install -m 755 deck/{backlight,ctl,home.py,metrics.py,start,theme.py,workspaces.py} "$dest/"
install -m 755 doctor.sh "$dest/doctor"
install -m 644 deck/{bar.css.in,monitor.ghostty,silicon.svg,sway.conf,waybar.json} "$dest/"
touch "$dest/optional.conf"
if [[ $lock == yes ]]; then touch "$dest/auto-lock"; fi
if [[ $clipboard == yes ]]; then
    install -m 755 deck/clipboard "$dest/"
    install -m 644 deck/clipboard.conf "$dest/optional.conf"
fi
if [[ -f $base/accent ]]; then cp "$base/accent" "$dest/"; fi
printf '%s\n' "$terminal" > "$dest/terminal"
if [[ $terminal == ghostty ]]; then
    install -m 755 terminal/ghostty "$dest/bin/"
    install -m 644 terminal/ghostty.config "$dest/"
fi
/usr/bin/python3 -B "$dest/theme.py"
# Validate the actual generated Sway include without connecting to a running seat.
HOME=$stage XDG_RUNTIME_DIR=$stage/runtime WLR_BACKENDS=headless WLR_RENDERER=pixman \
    sway --validate --config "$dest/sway.conf"
for entry in terminal/*.desktop; do
    sed "s|@DECK@|$base|g" "$entry" > "$stage/${entry##*/}"
    desktop-file-validate "$stage/${entry##*/}"
done
desktop-file-validate session/deck.desktop
/usr/bin/python3 -B - "$dest" <<'PY'
import json, sys, gi, cairo, i3ipc, psutil
from pathlib import Path
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf
root = Path(sys.argv[1])
json.loads((root / 'waybar.json').read_text())
assert GdkPixbuf.Pixbuf.new_from_file(str(root / 'silicon.svg')).get_width() == 800
PY

mkdir -p "$HOME/.local/state/deck"
backup=$(mktemp -d "$HOME/.local/state/deck/backup-$(date +%Y%m%d-%H%M%S)-XXXX")
echo "Backup: $backup"
undo=$HOME/.local/state/deck/installed
mkdir -p "$undo"
chmod 700 "$undo"
save_user_file() {
    local rel=$1
    if [[ -e $HOME/$rel || -L $HOME/$rel ]]; then
        mkdir -p "$backup/$(dirname "$rel")"
        cp -a -- "$HOME/$rel" "$backup/$rel"
    fi
    # Keep the first pre-Deck copy across reinstalls, including a later terminal switch.
    mkdir -p "$undo/managed/$(dirname "$rel")"
    if [[ ! -f $undo/managed/$rel ]]; then
        printf '%s\n' "${backup##*/}" > "$undo/managed/$rel"
    fi
}
put_user_file() {
    local src=$1 rel=$2
    save_user_file "$rel"
    install -Dm644 "$src" "$HOME/$rel"
    sha256sum "$HOME/$rel" > "$undo/managed/$rel.sha256"
}
put_system_file() {
    local src=$1 target=$2 mode=$3
    if sudo test -e "$target"; then
        sudo install -D -m "$mode" "$target" "/var/backups/uconsole-deck/${backup##*/}$target"
    fi
    sudo install -D -m "$mode" "$src" "$target"
}

put_user_file "$stage/$font" ".local/share/fonts/uconsole-deck/$font"
fc-cache -f "$HOME/.local/share/fonts/uconsole-deck"
put_user_file "$stage/btop.desktop" .local/share/applications/btop.desktop
ghost_entry=.local/share/applications/com.mitchellh.ghostty.desktop
if [[ $terminal == ghostty ]]; then
    put_user_file "$stage/com.mitchellh.ghostty.desktop" "$ghost_entry"
elif grep -Fqx "Exec=$base/bin/ghostty" "$HOME/$ghost_entry" 2>/dev/null; then
    save_user_file "$ghost_entry"
    rm "$HOME/$ghost_entry"
    rm -f "$undo/managed/$ghost_entry.sha256"
fi
# Respect an existing terminal preference. Update only a file installed by Deck.
list=$HOME/.config/xdg-terminals.list
if [[ ! -e $list && ! -L $list ]] || grep -Fqx '# uConsole Deck' "$list" 2>/dev/null; then
    entry=foot.desktop
    if [[ $terminal == ghostty ]]; then entry=com.mitchellh.ghostty.desktop; fi
    printf '# uConsole Deck\n%s\n' "$entry" > "$stage/xdg-terminals.list"
    put_user_file "$stage/xdg-terminals.list" .config/xdg-terminals.list
fi
for file in zshenv zshrc; do
    if [[ ! -e $HOME/.$file && ! -L $HOME/.$file ]]; then
        put_user_file "shell/$file" ".$file"
    fi
done
put_system_file session/deck-start /usr/local/bin/deck-start 755
put_system_file session/deck-session /usr/local/sbin/deck-session 755
put_system_file session/deck.desktop /usr/share/wayland-sessions/deck.desktop 644

if [[ -e $base || -L $base ]]; then
    mkdir -p "$backup/.config"
    mv "$base" "$backup/.config/deck"
fi
if ! mv "$dest" "$base"; then
    if [[ -e $backup/.config/deck ]]; then mv "$backup/.config/deck" "$base"; fi
    fail "Could not install Deck."
fi
if [[ ! -f $undo/first ]]; then printf '%s\n' "${backup##*/}" > "$undo/first"; fi
if [[ $login_shell == yes ]]; then
    getent passwd "$user" | cut -d: -f7 > "$backup/login-shell"
    if [[ ! -f $undo/login-shell ]]; then cp "$backup/login-shell" "$undo/"; fi
    sudo chsh -s /usr/bin/zsh "$user"
fi
if [[ $activate == yes ]]; then
    sudo /usr/local/sbin/deck-session deck "$user"
else
    echo 'Choose uConsole Deck at login, or run sudo /usr/local/sbin/deck-session deck.'
fi
echo 'Installed. Save your work before logging out or rebooting.'
