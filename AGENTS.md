# Working on uConsole Cyberdeck

Deck is a Sway session for the ClockworkPi uConsole CM4 running 64-bit Raspberry Pi OS Trixie with LightDM. Start with [Home](docs/home.png) for the visual target, [controls](docs/controls.md) for behavior and [setup](docs/setup.md) for deployment and recovery.

## Find the right file

LightDM reads `session/deck.desktop` and runs `session/deck-start`. That sets the environment and launches Sway with `deck/sway.conf`. Sway runs `deck/start` once to bring up Home, Waybar, the workspace listener and idle handling. Session output goes to `~/.local/state/deck/session.log`.

| Task | Start here |
| --- | --- |
| Home layout, input or shortcut guide | `deck/home.py` (GTK 3 and Cairo), `deck/silicon.svg` |
| Launchers, keybindings and window routing | `deck/ctl`, `deck/sway.conf`, `deck/workspaces.py` |
| Accents, bar and menus | `deck/theme.py`, `deck/bar.css.in`, `deck/waybar.json`. Edit the generator and templates. It writes generated files beside itself. |
| Sensors and idle power | Waybar runs `deck/metrics.py` for alerts and runtime estimates. Home queries Wi-Fi off the GTK thread. See `deck/start` and `deck/backlight` for dimming and locking. |
| Optional clipboard | `deck/clipboard` and `deck/clipboard.conf`. Keep history opt-in and confined to the Sway session’s runtime directory. |
| Terminal, editor and shell | `terminal/`, `deck/monitor.ghostty`, `deck/ctl`, `shell/` and `session/deck-start` |
| Installation and login | `setup.sh` stages and validates files. Keep its file list in sync with `doctor.sh` and `uninstall.sh`. `session/deck-session` handles reversible LightDM autologin changes. |

**Edit the checkout first.** Setup replaces `~/.config/deck` with a copy and backs up the old directory. Add new runtime files to the explicit install lists in `setup.sh` and preserve executable modes. Keep generated themes, local settings, backups, logs, credentials and OS images out of Git.

## Preserve these behaviors

- Desktop 1 belongs to `deck-home`. Sway handles new windows and the IPC listener repairs later moves. Stray windows go to 2. Alt+1 recovers Home even if it moved or exited. Keep launcher targets, bindings, the on-screen guide, bar actions and [controls](docs/controls.md) in sync.
- Design for a 5-inch 1280 × 720 landscape screen, keyboard and trackball. The 46 px bar leaves 674 px for Home. Check text, hit areas and guide layout at that size. Keep the fine lines, restrained accents and cached Silicon drawing.
- Scope software rendering to Ghostty on the CM4. Preserve hardware acceleration for Sway and child apps, and test the Foot alternative. Keep Monitor’s smaller font and padding local to btop so it fits at least 80 × 24 cells in the tabbed layout.
- Let Home stop sampling while hidden. Treat a missing battery as unavailable. Use voltage × signed current for battery power, positive when charging. Keep the board-specific [jack helper](extras/jack/README.md) opt-in.
- Keep external downloads versioned and SHA-256 checked. Preserve backups, existing shell files and explicit opt-ins for login changes. Leave live hardware, SSH and running desktop sessions alone unless the task calls for changing them.

## Check changes

From the repository root, these checks need no Pi or running compositor. The Python tests cover LightDM edits and sensor parsing. The dry run only prints installer choices.

```sh
python3 -B tests/test_config.py
./setup.sh --dry-run
git diff --check
git diff --cached --check
```

For script changes, run the relevant linters with ShellCheck and uv installed.

```sh
shellcheck setup.sh doctor.sh uninstall.sh deck/start deck/ctl deck/clipboard deck/backlight session/deck-start terminal/ghostty tests/smoke.sh
actionlint .github/workflows/checks.yml
uvx ruff check deck/*.py tests/*.py extras/jack/*.py session/deck-session
uvx ruff format --check --line-length 100 deck/*.py tests/*.py extras/jack/*.py session/deck-session
```

**The smoke test uses the installed copy.** In a disposable ARM64 Trixie environment with LightDM, run `./setup.sh` from this checkout as a non-root desktop user with sudo, then `./tests/smoke.sh` as that user. It runs headless Sway on a private D-Bus and checks Home, Waybar, workspace moves and btop sizing. For terminal or installer changes, repeat with `./setup.sh --foot`. Test activation and restore only with a disposable autologin account.

For the README hero, use the default Ghostty install and Amber accent. Run `./tests/smoke.sh --screenshot /tmp/deck-home.png` separately. This mode uses `tests/preview.py` with sample readings and exits before the routing checks. Inspect the PNG before replacing `docs/home.png`. A live capture exposes the Wi-Fi name and IP address.
