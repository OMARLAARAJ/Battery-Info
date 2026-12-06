# Intent: Battery Info (Linux)

## Problem
There is no single tool on Linux that shows all laptop battery
information clearly and lets me protect the battery. I have to read
separate files by hand.

## Users
Me first, then any Linux laptop user.

## Goal
A Python program that shows everything about the laptop battery and the
hardware, and helps preserve the battery, built in small versions.

## Versions

### V0.1 (done)
Battery information in the terminal, read-only, as a table.

### V0.2 (done)
Read and set the charge limit from the terminal (`charge_limit.py`).
- Classes: RootRunner (only place that calls pkexec) and ChargeLimit
- The program never runs as root; root is requested only when the user
  asks to set a limit

### V0.3 (done)
Tkinter UI (`gui.py`): live battery information. The password dialog runs
in a worker thread, so the window never freezes.
Two live charts (charge level, power draw) drawn with Tkinter Canvas, last
5 minutes, newest sample always at the right edge. Shown next to the
battery information in the same window.
Charge limit control: a stepped slider and an ON/OFF switch. ON applies the
slider value, OFF returns to full charge (100%).

### V0.5 (current)
Hardware information in a separate tab: CPU, RAM, motherboard, GPU.
- The window uses ttk.Notebook with two tabs: "Battery" and "Hardware"
- No root needed; no serial numbers shown
- See spec-v3.md

## Non-goals (for now)
- Windows and macOS support
- Notifications and alerts
- Tray icon, autostart
- Saving history to disk
- Keeping the charge limit after a reboot (to be tested)
- Temperatures, CPU usage, disk and network info

## Constraints
- Python, Linux only, Tkinter for the UI
- Battery data comes from /sys/class/power_supply/ (BAT0, then BAT1)
- Never run the whole program as root
- Only the charge limit write needs root

## Success criteria
- V0.1 to V0.3: all acceptance criteria passed (done)
- V0.5: see spec.md
