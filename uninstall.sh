#!/usr/bin/env bash
# Undo the account's installation. Other accounts may still use the shared session.
set -euo pipefail
fail() { echo "uninstall: $*" >&2; exit 1; }
(( EUID != 0 )) || fail "Run as your desktop user, without sudo."
[[ $# == 0 || ( $# == 1 && $1 == --dry-run ) ]] || fail "Usage: ./uninstall.sh [--dry-run]"
user=$(id -un)
[[ $HOME == "$(getent passwd "$user" | cut -d: -f6)" ]] || fail "Use your normal home directory."
state=$HOME/.local/state/deck
undo=$state/installed
[[ -f $undo/first ]] || fail "No install record. Use the manual recovery instructions in docs/setup.md."
original() {
    local id
    read -r id < "$1"
    [[ $id =~ ^backup-[0-9]+-[0-9]+-[a-zA-Z0-9]+$ && -d $state/$id ]] ||
        fail "Missing original backup. Keep the installation intact and inspect $state."
    printf '%s\n' "$state/$id"
}
first=$(original "$undo/first")
files=(.zshenv .zshrc .config/xdg-terminals.list
    .local/share/applications/{btop,com.mitchellh.ghostty}.desktop
    .local/share/fonts/uconsole-deck/SymbolsNerdFont-Regular.ttf)
restore=()
for rel in "${files[@]}"; do
    record=$undo/managed/$rel
    [[ -f $record ]] || continue
    original "$record" >/dev/null
    if [[ -L $HOME/$rel ]] || { [[ -e $HOME/$rel ]] &&
        { [[ ! -f $record.sha256 ]] || ! sha256sum --check --status "$record.sha256"; }; }; then
        echo "Keep modified file: $rel"
        continue
    fi
    echo "Undo managed file: $rel"
    restore+=("$rel")
done
echo "Archive ~/.config/deck and restore any previous copy from $first."
echo "Keep shared session files, packages and backups."
if [[ ${1:-} == --dry-run ]]; then exit 0; fi
if pgrep -u "$UID" -x sway >/dev/null; then
    fail "Log out of Sway first. For automatic login, use sudo /usr/local/sbin/deck-session restore before logging out."
fi
config=$(sudo /usr/sbin/lightdm --show-config 2>&1)
if grep -Eq '^[^ ]* +autologin-session=deck$' <<<"$config" &&
    grep -Eq "^[^ ]* +autologin-user=$user$" <<<"$config"; then
    sudo /usr/local/sbin/deck-session restore
fi
if [[ -f $undo/login-shell && $(getent passwd "$user" | cut -d: -f7) == /usr/bin/zsh ]]; then
    read -r shell < "$undo/login-shell"
    grep -Fxq "$shell" /etc/shells || fail "Previous shell is unavailable."
    sudo chsh -s "$shell" "$user"
fi
archive=$(mktemp -d "$state/removed-XXXXXXXX")
echo "Archive: $archive"
move_and_restore() {
    local rel=$1 from=$2
    if [[ -e $HOME/$rel || -L $HOME/$rel ]]; then
        mkdir -p "$archive/$(dirname "$rel")"
        mv -- "$HOME/$rel" "$archive/$rel"
    fi
    if [[ -e $from/$rel || -L $from/$rel ]]; then
        mkdir -p "$HOME/$(dirname "$rel")"
        cp -a -- "$from/$rel" "$HOME/$rel"
    fi
}
for rel in "${restore[@]}"; do
    move_and_restore "$rel" "$(original "$undo/managed/$rel")"
done
move_and_restore .config/deck "$first"
mv "$undo" "$archive/install-record"
echo "Deck removed for this account. Select the previous desktop at login."
