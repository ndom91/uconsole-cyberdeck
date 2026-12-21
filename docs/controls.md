# Using Deck

[Quick start](../README.md#quick-start) · [Setup and recovery](setup.md)

## Home

Desktop 1 is reserved for Home. Press **Alt+1** or click **DECK** in the top bar to return. Use the trackball, **↑** and **↓** or **J** and **K** to select an app, then press **Enter** to open it. Each letter beside an app launches it directly.

| Desktop | Home shortcuts |
| --- | --- |
| 1 · Home | **?** shortcut guide, **C** change accent, **P** power menu |
| 2 · Terminal | **T** Ghostty or Foot, **E** Neovim |
| 3 · Web | **B** Firefox |
| 4 · Files | **F** PCManFM |
| 5 · Tools | **M** btop, **N** Wi-Fi settings, **V** audio settings, **A** search all apps |

Apps launched through search open on desktop 5. Other windows that land on Home move to desktop 2. Press **C** on Home to cycle through Amber, Mint, Ice and Orchid. Deck remembers the accent across logins and updates.

## Global shortcuts

| Keys | Action |
| --- | --- |
| **Alt+1** through **Alt+5** | Switch desktops |
| **Alt+Tab** / **Alt+Shift+Tab** | Next / previous active desktop |
| **Alt+Shift+2** through **Alt+Shift+5** | Send the focused window to another desktop |
| **Alt+Enter** | Open a terminal |
| **Alt+Space** or **Alt+D** | Search applications |
| **Alt+B** / **Alt+N** / **Alt+M** | Browser / Wi-Fi settings / system monitor |
| **Alt+arrow key** | Focus a neighboring window |
| **Alt+Shift+←** / **Alt+Shift+→** | Move a window left / right |
| **Alt+W** / **Alt+E** | Use tabs / toggle split direction |
| **Alt+F** / **Alt+Shift+Space** | Toggle fullscreen / floating |
| **Alt+Shift+Q** | Close the focused app |
| **Alt+[** / **Alt+]** | Lower / raise brightness |
| **Alt+L** / **Alt+P** | Lock the screen / open the power menu |
| **Alt+V** / **Alt+Shift+V** | Choose copied text / clear history when [clipboard history](setup.md#optional-lock-and-clipboard) is enabled |
| **Alt+/** | Show the shortcut guide on Home. Press **Esc** to close it. |
| **Alt+Shift+C** | Reload Sway |
| **Print** | Save a screenshot in `~/Pictures` |

## Reading the dashboard

The top bar shows CPU temperature, Wi-Fi signal, volume, battery and time. A Wi-Fi reading closer to zero means a stronger signal. Click the signal to open network settings or the temperature to open Monitor.

Battery watts show power flowing into the cells while charging (positive) or out while discharging (negative). Deck calculates this from battery voltage and current. A USB meter also measures the power used to run the computer.

After about 30 seconds on battery, Home and the battery tooltip show the approximate time left. Deck divides the controller’s remaining energy by the average power draw over the last three minutes. The estimate disappears when charging or when the controller lacks usable energy data. Older cells and a change in workload can make it optimistic.

Deck warns at **20%, 10% and 5%** on battery, even on other desktops. At 5% the warning stays until dismissed. Connect power or save your work and shut down. Deck never shuts down automatically. Each warning resets once the gauge recovers by three percentage points above its threshold.

On battery, Deck dims the panel after 90 seconds of inactivity. On either battery or USB power, the screen turns off after five minutes. The computer stays awake. Use the keyboard or trackball to bring the screen back.
