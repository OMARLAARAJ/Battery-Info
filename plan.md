# Plan: Battery Info (complete project, V0.1 to V0.5, then packaging)

## Overview
A Linux program that shows everything about the laptop battery and the
hardware, and protects the battery with a charge limit. Built in small
versions, each one following the same flow:
intent.md -> spec.md -> plan.md -> code -> tests -> review -> commit.

The program never runs as root. Only the charge limit write asks for
the password, at the moment the user asks for it.

## Final structure (single folder for now)
| File               | Contains                                                    |
|--------------------|-------------------------------------------------------------|
| battery.py         | V0.1: find_battery_path, read_value, read_int, calc_health,   |
|                    | calc_time_left, collect_info, print_table                   |
| charge_limit.py    | V0.2: RootRunner (only place that calls pkexec), ChargeLimit |
| history.py         | ReadingHistory (last N samples, deque)                 |
| chart.py           | v0.3value_to_pixel, index_to_x, LineChart (Canvas)         |
| hardware.py        | V0.5: HardwareInfo and the parsers (text in, values out)      |
| hardware_tab.py    | HardwareTab (Tkinter tab)                               |
| gui.py             | V0.3: BatteryApp, snap, Notebook with 2 tabs              |
| test_*.py          | Tests written step by step (FakeRunner, parsers, snap...)   |
| intent.md, spec*.md, plan*.md | The documents of each version                    |

## Versions and build order

### V0.1: terminal table (done)
1. find_battery_path + read_value (print capacity only)
2. read_int, units in micro (uV, uW, uWh): divide by 1,000,000
3. calc_health = energy_full / energy_full_design (pure, tested with 50/100)
4. calc_time_left: discharging = energy_now / power_now;
   charging = (energy_full - energy_now) / power_now; else N/A
5. collect_info -> dict, print_table, edge cases (missing file, no battery)

### V0.2: charge limit in the terminal (done)
1. validate (60-100) and read, no root needed
2. RootRunner: pkexec added inside the runner, command is a list, value
   goes through stdin
3. ChargeLimit.set: validate, write through the runner, read back
4. Tests: FakeRunner proves invalid values never reach root and that the
   read-back check works

### V0.3: Tkinter window (done)
1. Window with the same fields as V1, refreshed with `after`
2. Apply runs in a worker thread, result goes through a queue.Queue,
   the UI polls the queue (Tkinter is not thread-safe)
3. Window stays responsive while the password dialog is open
### charts (done)
1. ReadingHistory: 150 samples (5 minutes at 2 s), None values skipped
2. value_to_pixel and index_to_x as pure functions
3. LineChart on Canvas; newest sample always at the right edge
4. Charts placed next to the battery information in the same tab
### slider + switch (done)
1. snap(value) to the nearest step, clamped to the range
2. Switch ON applies the slider value, OFF applies 100
3. Dragging shows no dialog; release applies only if the switch is ON
4. After every result, controls are synced with the real file value

### V0.5: hardware tab (done)
1. parse_meminfo, parse_cpuinfo, parse_lspci tested with real samples
2. HardwareInfo reads files and runs lspci once (list command, timeout)
3. Notebook with "Battery" and "Hardware"; memory refreshed every 2 s
4. No serial numbers, no root

## Findings worth remembering
- This laptop exposes energy_* files (not charge_*), cycle_count and
  charge_control_end_threshold
- pkexec returns 127 for both a wrong password and Cancel, and 0 on success:
  one message for both ("Authorization failed or cancelled")
- ttk.Scale calls its command when changed from code: use a guard flag
- With the limit reached, Status becomes "Not charging" and power is 0 W
- Chart x position uses max_points, not the number of samples
- Health of this battery is about 62 percent after ~275 cycles (about 5 years)

## Remaining before closing V1-V3
- Edge-case tests of V3 (missing file, lspci missing, memory changes)
- Optional: clean the Graphics row (remove slot address and "(rev ..)")
- Commit everything; README.md; push to GitHub

## V1: make it an installable application

Goal: `pip`-style install with one command, a launcher in the application
menu, and a clean uninstall.

### Recommended path (Kubuntu / Ubuntu)
1. Package layout
   ```
   battery-info/
     pyproject.toml
     README.md
     LICENSE
     src/battery_info/   (__init__.py + all the .py modules)
     tests/
     packaging/battery-info.desktop
   ```
   Imports become relative (`from .battery import ...`) so the modules do
   not pollute the global names (`battery`, `chart`, `history`, `gui`).
2. pyproject.toml (minimal)
   ```toml
   [build-system]
   requires = ["setuptools>=61"]
   build-backend = "setuptools.build_meta"

   [project]
   name = "battery-info"
   version = "1.0.0"
   description = "Battery and hardware information with a charge limit"
   requires-python = ">=3.9"
   dependencies = []

   [project.gui-scripts]
   battery-info = "battery_info.gui:main"

   [tool.setuptools.packages.find]
   where = ["src"]
   ```
3. System packages (not installable with pip): `python3-tk`, `pciutils`,
   and the package that provides `pkexec` (name depends on the Ubuntu
   version, check with `apt search pkexec`)
4. Install and test: `pipx install .` then run `battery-info` from another
   folder; remove with `pipx uninstall battery-info`
5. Launcher: copy `packaging/battery-info.desktop` to
   `~/.local/share/applications/`
   ```
   [Desktop Entry]
   Type=Application
   Name=Battery Info
   Comment=Battery and hardware information with a charge limit
   Exec=battery-info
   Icon=battery
   Terminal=false
   Categories=Utility;System;
   ```
   If the menu cannot find the command, write the full path in Exec
   (for example /home/USER/.local/bin/battery-info)

### Optional later
- A .deb package (dpkg-deb with a small tree: /usr/lib/battery-info,
  /usr/bin/battery-info, the .desktop file, DEBIAN/control with the
  dependencies listed above)
- A polkit policy plus a small helper script that can only write a
  validated 60-100 value, so the dialog says exactly what it does
  (requires a system-wide install, so it fits the .deb, not pipx)
- Flatpak, Snap and AppImage are not a good first choice: the sandbox is
  likely to block pkexec and the write to /sys (to be checked before
  trying)

### Acceptance criteria for V1
- On a clean user session: install with one command, `battery-info` opens
- The launcher appears in the application menu and opens the window
- Charge limit still works after installation (pkexec dialog, read-back)
- Hardware and battery tabs behave as in the folder version
- Uninstall removes the command and the launcher
- Tests still pass after the move to the package layout
