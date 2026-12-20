# Setup and recovery

[Quick start](../README.md#quick-start) · [Controls](controls.md) · [Switch desktops](#switching-desktops) · [Updates and backups](#updates-and-backups) · [Troubleshooting](#troubleshooting)

## Before installing

Deck adds a session to an existing **64-bit Raspberry Pi OS Trixie desktop with LightDM**. On a uConsole, start with a [ClockworkPi-compatible image](https://github.com/clockworkpi/uConsole). The reference device runs the CM4 v3.1 image. Check that the built-in screen, keyboard and trackball work in the stock desktop first. A generic Pi image may need additional drivers.

Confirm that `dpkg --print-architecture` prints `arm64` and `/etc/os-release` contains `VERSION_CODENAME=trixie`. Raspberry Pi OS Lite and other display managers are outside the installer target. Setup leaves firmware, kernel, device overlays, charging settings, SSH and Wi-Fi credentials alone.

## Install options

Follow the [quick start](../README.md#quick-start) with internet access and a desktop account that can use sudo. Run [setup.sh](../setup.sh) as that user. It requests sudo for packages, shared session files and any login changes you choose. You can combine these options on the last line of the quick start.

| Option | Effect |
| --- | --- |
| `--dry-run` | Print the selected options without checking the system or changing files. |
| `--activate` | Select Deck for your existing LightDM autologin account at the next login. |
| `--foot` | Use Foot and skip the community Ghostty package. Foot uses less CPU on the CM4. |
| `--login-shell` | Set Zsh as your account’s login shell, including over SSH. Deck terminals already start Zsh. |

For example, use `./setup.sh --activate --foot` to start Deck with Foot at the next automatic login. Setup never restarts LightDM or reboots the machine.

## What gets installed

| Location | Purpose |
| --- | --- |
| `~/.config/deck/` | Sway config, GTK Home, scripts, artwork, generated themes and terminal profile |
| `~/.local/share/applications/` | btop launcher and, in Ghostty mode, the Ghostty launcher |
| `~/.config/xdg-terminals.list` | Terminal preference if absent or previously managed by Deck |
| `~/.local/share/fonts/uconsole-deck/` | Symbols Nerd Font for icons |
| `~/.zshenv` and `~/.zshrc` | Starter defaults created only if each file is absent |
| `/usr/local/bin/deck-start` | Starts Sway for the signed-in user |
| `/usr/share/wayland-sessions/deck.desktop` | LightDM session menu entry |
| `/usr/local/sbin/deck-session` | Switches or restores an existing autologin session |

Each user who wants Deck should install it from their own account. The login menu entry is shared. Only accounts with a populated `~/.config/deck` can start it.

The session sets `EDITOR` and `VISUAL` to `nvim` and `TERMINAL` to the selected emulator. The starter `~/.zshenv` also sets these variables outside Deck. Existing Zsh files stay untouched.

The [optional headphone jack helper](../extras/jack/README.md) has separate instructions for compatible boards. The desktop installer skips it.

### Downloads

The installer uses APT for the desktop and checks SHA-256 digests for the two pinned external downloads. It adds no APT repositories.

- [Symbols Nerd Font v3.4.0](https://github.com/ryanoasis/nerd-fonts/tree/v3.4.0/patched-fonts/NerdFontsSymbolsOnly) provides the status and launcher icons.
- [Ghostty 1.4.0, community ARM64 Trixie build](https://github.com/mkasberg/ghostty-ubuntu/releases/tag/1.4.0-0-ppa2) is installed only if `/usr/bin/ghostty` is missing and `--foot` was omitted. A local package does not receive automatic updates from this release page. Review new versions and checksums before updating.

The CM4's V3D stack exposes desktop OpenGL 3.1. [Ghostty 1.4 requires a newer context](https://github.com/ghostty-org/ghostty/blob/v1.4.0/src/renderer/OpenGL.zig). The Deck wrapper enables software rendering only for Ghostty and its profile re-enables hardware rendering in child applications. Sway remains hardware accelerated on the CM4. Foot is also installed and can be launched directly with `foot -c ~/.config/deck/foot.ini`.

## Switching desktops

**Manual login.** Log out and choose **uConsole Deck** in the login screen’s session menu. To switch back, log out and select the original Raspberry Pi desktop.

**Automatic login.** If Raspberry Pi OS already signs you in automatically, choose one of the following commands as your desktop user. The change takes effect at the next automatic login. If you installed with `--activate`, Deck is already selected.

```sh
# Use Deck
sudo /usr/local/sbin/deck-session deck

# Return to the previous session
sudo /usr/local/sbin/deck-session restore
```

The helper edits only `autologin-session` under `[Seat:*]` in `/etc/lightdm/lightdm.conf`. It saves the previous line in a comment beside the new setting and restores it on request. It refuses to enable autologin, switch another user's session, or restore a value it didn't manage. It checks LightDM's effective configuration and rolls back if validation fails. If your installation uses a different seat or config layout, keep the default setup and select Deck in the greeter.

### If Deck fails to start

Use a text console or an existing SSH connection. Check `~/.local/state/deck/session.log` in the desktop account. For Deck-managed autologin, run `sudo /usr/local/sbin/deck-session restore`, save any work and reboot. When connected as root, pass the desktop username as the last argument to `deck-session restore`.

## Updates and backups

Run `git pull --ff-only` in the checkout, review changes and rerun `./setup.sh` with the same options. Log out and back in to load the new code. Rerunning replaces the **entire** `~/.config/deck` directory and keeps the selected accent. Maintain customizations in your checkout.

The installer prints a private backup path in `~/.local/state/deck/backup-*`. Existing user files it replaces are stored under that path, relative to your home. Previous copies of the three shared session files are under `/var/backups/uconsole-deck/` with the same backup name. To undo a local customization, copy the corresponding backed-up file back after logging out of Deck. Backups can contain personal data. Keep them out of Git.

To revert the shell change, run `chsh -s /bin/bash` if Bash was your previous shell. Each install with `--login-shell` records the shell it found in `login-shell` in that backup. Desktop switching leaves installed packages in place.

## Troubleshooting

- **Check the installed session.** From the checkout, run `./tests/smoke.sh` as your desktop user. It tests the installed files in a private headless Sway session, checks Home and Waybar, moves test windows and verifies that btop fits.
- **Home opens on the wrong screen.** The default assumes the uConsole's portrait DSI panel mounted sideways. Adjust the two `output DSI-… transform 90` lines in [sway.conf](../deck/sway.conf) to match `swaymsg -t get_outputs`.
- **No icons.** Run `fc-match 'Symbols Nerd Font'`, then `fc-cache -f` and sign in again.
- **Monitor needs more rows.** Use Alt+M or the btop app entry to apply the dedicated profile. Running `btop` in an existing shell inherits that terminal's grid.
- **No network or battery data.** Check `/proc/net/wireless` and `/sys/class/power_supply/`. Alternative Wi-Fi names and battery controllers need changes in [metrics.py](../deck/metrics.py), [home.py](../deck/home.py) and [backlight](../deck/backlight).
- **Sharing screenshots.** Use `./tests/smoke.sh --screenshot /tmp/deck-home.png` to render sample data. Review the result before publishing. Screenshots from the physical desktop show real network details.

## License

The [MIT license](../LICENSE) covers the code, configuration and original artwork in this repository. Third-party software and fonts retain their respective licenses.
