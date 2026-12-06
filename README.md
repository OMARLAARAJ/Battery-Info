# Battery Info

A small Linux program that shows laptop battery and hardware information
and can set a charge limit to help preserve the battery. It has a terminal
version and a Tkinter window.

## Features
- Battery table in the terminal: capacity, level, status, time left,
  health, cycles, voltage, power, technology, manufacturer, model
- Tkinter window with live values and two charts (charge level and power
  draw over the last 5 minutes)
- Charge limit control: an ON/OFF switch and a slider (60 to 90%).
  Turning it OFF returns to full charge (100 %)
- Hardware tab: processor, memory, motherboard, graphics
- The program never runs as root. The password is requested only when the
  charge limit is changed
- No serial numbers are read or shown

## Requirements
- Linux, with a battery under `/sys/class/power_supply/` (BAT0 or BAT1)
- Python 3 with Tkinter: `sudo apt install python3-tk`
- `pciutils` (the `lspci` command) for the graphics row
- `pkexec` (polkit) for the charge limit
- A laptop that exposes `charge_control_end_threshold` for the charge limit

No pip packages are needed.

## Usage
```
python3 battery.py            # battery table in the terminal
python3 charge_limit.py       # show the current charge limit
python3 charge_limit.py 80    # set the limit to 80 % (asks for the password)
python3 gui.py                # open the window
```

## How the charge limit works
The program validates the value (60 to 100) and writes it to
`/sys/class/power_supply/BATx/charge_control_end_threshold` through
`pkexec tee`. Only that write runs as root. When the battery reaches the
limit it stops charging and the laptop runs from the charger. On some
laptops the value may return to 100 after a reboot (not tested here).

## Project structure
- `battery.py`: reads and formats the battery information
- `charge_limit.py`: `RootRunner` (the only place that calls `pkexec`) and
  `ChargeLimit`
- `history.py`, `chart.py`: data history and charts drawn on a Tkinter Canvas
- `hardware.py`, `hardware_tab.py`: hardware information and its tab
- `gui.py`: the window
- `test_*.py`: tests
- `intent.md`, `spec*.md`, `plan*.md`: the documents written before each
  version (intent, specification, plan)

## Limitations
- Linux only; tested on an ASUS VivoBook with KDE
- The charge limit depends on laptop support
- The time left is an estimate based on the current power draw
