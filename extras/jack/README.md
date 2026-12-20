# Optional CM4 headphone detection

This helper is specific to the ClockworkPi uConsole CM4 with the stock `clockworkpi-audio` service. The main installer skips it. Only use it if the vendor script already uses GPIO 10 for jack detection and GPIO 11 for the speaker on your board. Other carriers may use these pins for unrelated hardware.

The original helper runs external commands every second. This version waits for either edge on the jack input and updates the speaker only when necessary. It keeps the vendor shutdown hook and falls back to the original script on GPIO errors.

Inspect the vendor service and script first.

```sh
systemctl cat clockworkpi-audio-patch.service
cat /usr/local/bin/audio_3.5_patch.py
command -v pinctrl
```

From the repository root on a matching board, install the override.

```sh
sudo apt install python3-libgpiod
sudo install -m 755 extras/jack/deck-jack.py /usr/local/sbin/deck-jack.py
sudo install -Dm644 extras/jack/deck-jack.conf /etc/systemd/system/clockworkpi-audio-patch.service.d/deck-jack.conf
sudo systemctl daemon-reload
sudo systemctl restart clockworkpi-audio-patch.service
systemctl status clockworkpi-audio-patch.service
```

Check speaker and headphone routing at a low volume. To restore vendor behavior, remove only this override.

```sh
sudo rm /etc/systemd/system/clockworkpi-audio-patch.service.d/deck-jack.conf
sudo systemctl daemon-reload
sudo systemctl restart clockworkpi-audio-patch.service
```
