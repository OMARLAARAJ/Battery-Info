# Intent: Battery Info (Linux)

## Problem
There is no single command on Linux that shows all laptop battery
information clearly. I have to read separate files by hand.

## Users
Me first, then any Linux laptop user.

## Goal
A Python program that shows everything about the laptop battery,
built in three versions.

### V1 (current)
Battery information in the terminal, read-only, one field per row
(table format):
- Capacity and status (Charging / Discharging)
- Battery health (%)
- Charge cycle count
- Voltage and power draw
- Manufacturer and model
- Estimated time remaining

### V2
- Simple UI
- Charts for easier reading (charge level, power draw)
- Button to stop charging at a chosen level (e.g. 70%), so the laptop
  runs from the charger and the battery is preserved
  - My laptop supports it: `charge_control_end_threshold` exists
  - Writing to it requires root

### V3
- Separate tab for hardware info: RAM, CPU, motherboard, GPU

## Non-goals (V1)
- Graphical interface and charts
- Windows and macOS support
- Notifications and alerts
- Any write to /sys

## Constraints
- Python, Linux only
- V1 reads only from /sys/class/power_supply/
- Must work with BAT0 and BAT1

## Success criteria (V1)
- Runs with one command and shows all the information
- Does not crash on a missing file or a missing battery
- Works on my laptop
