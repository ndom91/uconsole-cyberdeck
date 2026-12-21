#!/usr/bin/env bash
# Run as the desktop user after setup. Isolate the compositor from the live seat.
set -euo pipefail
if [[ ${1:-} != --inside ]]; then
    unset CAPTURE
    root=$(mktemp -d)
    trap 'rm -rf --one-file-system -- "$root"' EXIT
    mkdir -p "$root/.config" "$root/.local/share" "$root/runtime"
    chmod 700 "$root/runtime"
    cp -R "$HOME/.config/deck/." "$root/.config/deck"
    ln -s "$HOME/.local/share/fonts" "$root/.local/share/fonts"
    if [[ ${1:-} == --screenshot ]]; then
        export CAPTURE
        CAPTURE=$(realpath -m "${2:?provide a PNG path}")
        cp "$(dirname "$0")/preview.py" "$root/.config/deck/"
        python3 "$root/.config/deck/preview.py" --prepare
    fi
    unset SWAYSOCK WAYLAND_DISPLAY DISPLAY XDG_CONFIG_HOME XDG_DATA_HOME DBUS_SESSION_BUS_ADDRESS
    export HOME="$root" XDG_RUNTIME_DIR="$root/runtime" DECK_TEST=1
    export WLR_BACKENDS=headless WLR_RENDERER=pixman NO_AT_BRIDGE=1 GIO_USE_VFS=local LANG=C.UTF-8
    export MESA_SHADER_CACHE_DISABLE=true
    # A private bus without service activation keeps the host's document
    # portal and its FUSE mount out of this disposable runtime directory.
    cat > "$root/bus.conf" <<'BUS'
<busconfig>
  <type>session</type>
  <listen>unix:tmpdir=/tmp</listen>
  <policy context="default">
    <allow own="*"/><allow send_destination="*"/><allow receive_sender="*"/>
  </policy>
</busconfig>
BUS
    dbus-run-session --config-file="$root/bus.conf" -- "$0" --inside
    exit
fi
cd "$HOME"
[[ $XDG_RUNTIME_DIR == "$HOME/runtime" && $DECK_TEST == 1 ]]
# The test compositor is always 1280x720, with no X server or physical inputs.
printf '\noutput HEADLESS-1 mode 1280x720\nxwayland disable\n' >> .config/deck/sway.conf
"${DECK_START:-/usr/local/bin/deck-start}" &
pid=$!
log="$HOME/.local/state/deck/session.log"
cleanup() {
    if [[ $? != 0 ]]; then tail -40 "$log" >&2 || true; fi
    kill "$pid" 2>/dev/null || true
    wait "$pid" || true
}
trap cleanup EXIT
export SWAYSOCK="$XDG_RUNTIME_DIR/sway-ipc.$UID.$pid.sock"
for _ in {1..100}; do [[ -S $SWAYSOCK ]] && break; sleep .1; done
[[ -S $SWAYSOCK ]]
grep -q HEADLESS-1 <<<"$(swaymsg -rt get_outputs)"
export WAYLAND_DISPLAY
WAYLAND_DISPLAY=$(basename "$(find "$XDG_RUNTIME_DIR" -type s -name 'wayland-*' -print -quit)")
[[ $WAYLAND_DISPLAY == wayland-* ]]
python3 - <<'PY'
import i3ipc, os, time
ipc = i3ipc.Connection()
def check(app, number):
    for _ in range(100):
        for ws in ipc.get_tree().workspaces():
            for con in ws.descendants():
                if con.app_id == app and ws.num == number:
                    return con
        time.sleep(.1)
    raise RuntimeError(f'{app} did not reach desktop {number}')
check("deck-home", 1)
time.sleep(1)
home = check("deck-home", 1)
if home.rect.height != 674:
    raise RuntimeError("Expected a 46-pixel Waybar above Home")
if "CAPTURE" in os.environ and home.name != "Deck sample data":
    raise RuntimeError("Refusing to capture Home without sample data")
PY
if [[ -n ${CAPTURE:-} ]]; then
    grim -o HEADLESS-1 "$CAPTURE"
    exit
fi
if [[ -x .config/deck/clipboard ]]; then
    (
        export XDG_CACHE_HOME="$XDG_RUNTIME_DIR/deck-clipboard-${SWAYSOCK##*/}"
        printf 'Deck clipboard probe' | wl-copy --type text/plain
        for _ in {1..40}; do
            [[ -f $XDG_CACHE_HOME/cliphist/db ]] && break
            sleep .1
        done
        [[ $(cliphist list | cliphist decode) == 'Deck clipboard probe' ]]
        printf 'ignore me' | CLIPBOARD_STATE=sensitive .config/deck/clipboard store
        [[ $(cliphist list | wc -l) == 1 ]]
        cliphist wipe
        [[ -z $(cliphist list) ]]
    )
fi
swaymsg -q 'exec foot --app-id=deck-probe -e sleep 60'
python3 - <<'PY'
import i3ipc, time
ipc = i3ipc.Connection()
def where():
    return {v.app_id: w.num for w in ipc.get_tree().workspaces() for v in w.descendants() if v.app_id}
expected = {'deck-home':1, 'deck-probe':2}
for _ in range(100):
    if where() == expected: break
    time.sleep(.1)
assert where() == expected, where()
ipc.command('[app_id="^deck-home$"] move container to workspace number 3')
time.sleep(1)
assert where() == expected, where()
ipc.command('[app_id="^deck-probe$"] floating enable, move container to workspace number 1')
time.sleep(1)
assert where() == expected, where()
# Exercise the same focused-window criterion used by Alt+Shift+Q.
close = '[con_id=__focused__ workspace="^(?!1$)"] kill'
ipc.command("workspace number 1")
assert ipc.get_tree().find_focused().app_id == 'deck-home'
ipc.command(close)
ipc.command('[app_id="^deck-probe$"] focus')
assert ipc.get_tree().find_focused().app_id == 'deck-probe'
ipc.command(close)
for _ in range(50):
    if where() == {'deck-home': 1}: break
    time.sleep(.1)
assert where() == {'deck-home': 1}, where()
PY
.config/deck/ctl home
.config/deck/ctl monitor
for _ in {1..100}; do
    if grep -q '"name": "Monitor"' <<<"$(swaymsg -rt get_tree)"; then break; fi
    sleep .15
done
python3 - <<'PY'
import i3ipc, os, psutil, time
for _ in range(50):
    m = [v for w in i3ipc.Connection().get_tree().workspaces() if w.num == 5
         for v in w.descendants() if v.pid and v.name == 'Monitor']
    if m:
        for p in psutil.Process(m[0].pid).children(recursive=True):
            if p.name() != "btop": continue
            with open(f'/proc/{p.pid}/fd/0', 'rb', buffering=0) as tty:
                size = os.get_terminal_size(tty.fileno())
            if size.lines >= 24 and size.columns >= 80:
                print(f'Monitor fits at {size.columns} x {size.lines}')
                raise SystemExit(0)
    time.sleep(.1)
raise RuntimeError('Monitor did not fit on desktop 5')
PY
echo 'Home, Waybar, desktop routing and Monitor passed.'
