<h1 align="center">uConsole Cyberdeck</h1>

<p align="center">
  A keyboard-first Sway desktop for the <a href="https://www.clockworkpi.com/uconsole">ClockworkPi uConsole</a> CM4.
</p>

[![Deck Home in Amber with the Silicon artwork, keyboard shortcuts and sample system readings](docs/home.png)](docs/home.png)

<p align="center">
  <a href="docs/controls.md">Keyboard shortcuts</a> &nbsp;·&nbsp;
  <a href="docs/setup.md">Setup &amp; recovery</a> &nbsp;·&nbsp;
  <a href="LICENSE">MIT license</a>
</p>


## Quick start

You’ll need **64-bit Raspberry Pi OS Trixie Desktop**, LightDM and [working uConsole hardware support](docs/setup.md#before-installing), the vanilla Raspberry Pi OS setup. Run these commands as your regular desktop user.

```sh
sudo apt update && sudo apt install -y git
git clone https://github.com/ndom91/uconsole-cyberdeck.git
cd uconsole-cyberdeck
./setup.sh
```

Setup uses a [community build of Ghostty](docs/setup.md#downloads) by default for better arm64 support. For Foot, use `./setup.sh --foot` on the last line.

Choose **uConsole Deck** at the next login. If your Pi signs in automatically, run `sudo /usr/local/sbin/deck-session deck` after setup and reboot when ready. You can [switch back](docs/setup.md#switching-desktops) at any time.

On Home, press <kbd>T</kbd> for a terminal, <kbd>E</kbd> for Neovim or <kbd>?</kbd> for shortcuts. Press <kbd>Alt</kbd> + <kbd>1</kbd> from anywhere to return Home.

## License

MIT
