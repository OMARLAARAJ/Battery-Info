# Spec: Battery Info (complete project, V0.1 to V0.5)

A Linux program that shows laptop battery and hardware information and can
set a charge limit. It has a terminal part and a Tkinter window.
This document replaces the per-version specs.

## 1. General rules
- Linux only; Python 3; no pip packages (Tkinter, `lspci` and `pkexec`
  come from the system)
- The program never runs as root; only the charge limit write asks for the
  password, at the moment the user asks for it
- No serial number, UUID or other private identifier is read or shown
- A missing file, a missing command or a missing battery never crashes the
  program: the field shows "N/A" or a clear message
- Battery folder: `/sys/class/power_supply/BAT0`, then `BAT1`

## 2. Battery table in the terminal (`battery.py`)
Command: `python3 battery.py` prints a table with these fields:

| Field        | Source (in the battery folder)                              |
|--------------|-------------------------------------------------------------|
| Capacity     | `capacity` (shown as "80 %")                                |
| Level        | `capacity_level`                                            |
| Status       | `status` (Charging, Discharging, Not charging, Full)        |
| Time         | see "Time remaining"                                        |
| Health       | `energy_full / energy_full_design * 100`                    |
| Cycles       | `cycle_count`                                               |
| Voltage      | `voltage_now / 1,000,000` (V, one decimal)                  |
| Power        | `power_now / 1,000,000` (W, one decimal)                    |
| Technology   | `technology`                                                |
| Manufacturer | `manufacturer`                                              |
| Model        | `model_name`                                                |

### Time remaining
- Discharging: `energy_now / power_now` as "Xh Ym left"
- Charging: `(energy_full - energy_now) / power_now` as "Xh Ym to full"
- Anything else ("Not charging", "Full") or `power_now` missing or 0: "N/A"
- Never divide by zero

### Edge cases
- Missing file: "N/A" on that row, the others still show
- No battery folder: message "No battery found." on stderr, exit code 1
- `serial_number` is never shown

## 3. Charge limit (`charge_limit.py`)
- Allowed values: whole numbers from 60 to 100
- Command line:
  - `python3 charge_limit.py` prints the current limit ("Charge limit: 80 %")
  - `python3 charge_limit.py 80` sets it and prints the result
- Invalid input (text, decimals, below 60, above 100): clear message on
  stderr, exit code 2, no password dialog
- Failure (no battery, not supported, cancelled, error): exit code 1

### Classes
- `RootRunner.run_as_root(command, stdin_text) -> (ok, message)`
  - Only place that calls `pkexec`; the command is a list (never a shell
    string)
  - Exit code 0: success. Exit code 127 (wrong password or Cancel on this
    laptop): "Authorization failed or cancelled"
  - `pkexec` missing: clear message, no crash
- `ChargeLimit(battery_path, runner)`
  - `read() -> int or None`
  - `validate(value) -> int` (static; raises ValueError)
  - `set(value) -> (ok, message)`: validate, write `tee <fixed path>` with
    the value through stdin, read it back, and report a mismatch instead of
    claiming success

### Security rules
- The file path is fixed in the code, never taken from user input
- The value goes through stdin, never inside a shell command
- No `shell=True`, no f-string commands
- Invalid values never reach `pkexec`

### Messages
- File missing: "Charge limit is not supported on this laptop"

## 4. Window (`gui.py`)
Command: `python3 gui.py`. A `ttk.Notebook` with two tabs: "Battery" and
"Hardware". The window is shown even if no battery is found.

### Tab "Battery"
- Left column
  - "Battery information": the same fields and formatting as the terminal
    table, refreshed every 2 seconds with `after` (no sleep, no loop)
  - "Charge limit" (see below)
- Right column: two charts (see below)

### Charge limit control
- A label "Current limit: N %" with the real value read from the file
- A switch (ON/OFF) and a stepped slider from 60 to 90, every 5
  (constants STEP_MIN, STEP_MAX, STEP), tick labels under the slider and a
  label with the chosen value
- Switch ON: apply the slider value. Switch OFF: apply 100 (full charge)
- Dragging the slider updates the label only; no password dialog while
  dragging
- Releasing the slider: it snaps to the nearest step; if the switch is ON
  the new value is applied
- Applying runs `ChargeLimit.set` in a worker thread; the worker never
  touches a widget, it puts `(ok, message)` in a `queue.Queue` and the UI
  polls the queue every 100 ms
- While waiting for the password dialog: switch and slider are disabled and
  the status label says "Waiting for authorization..."
- After every result (success, cancel, error), the switch and slider are
  synced with the real value read from the file
- Initial state: limit 100 means switch OFF with the slider on the default
  step (80); a limit from 60 to 95 means switch ON with the slider on the
  nearest step; file missing means the section shows the unsupported message
  and has no controls
- Moving the slider from code never triggers an apply (guard flag)

### Charts
1. Charge level (%), fixed scale 0 to 100
2. Power draw (W), scale 0 to max(10, 1.2 x highest value shown)
- History: the last 150 samples (5 minutes at 2 seconds), kept in memory
  only, empty at each launch
- The newest sample is always at the right edge; the line grows to the
  left as the history fills ("5 min ago" on the left, "now" on the right)
- Samples are numbers read with `read_int` (never parsed from the table
  text); if a value is missing, the whole sample is skipped
- Fewer than 2 samples: "Collecting data..."; no battery or no data:
  "No data"
- Each chart has a title, grid lines with value labels and one line
- Fixed chart size (no dynamic resizing)

### Tab "Hardware"
Four sections, no root needed:
- Processor: model name and number of logical CPUs (threads), from
  `/proc/cpuinfo`
- Memory: total, available and used percent, in GB with one decimal
  (1 GB = 1024 x 1024 KiB), from `/proc/meminfo`; refreshed every 2 seconds
- Motherboard: vendor, name, product name and BIOS version, from
  `/sys/class/dmi/id/` (`board_vendor`, `board_name`, `product_name`,
  `bios_version`)
- Graphics: one row per device found by `lspci` (classes "VGA compatible
  controller", "3D controller", "Display controller"); the row is shown as
  `lspci` reports it (cleaning the slot address and the revision is optional)
- Processor, motherboard and graphics are read once at startup; `lspci` is
  called once as a list command with a 5-second timeout
- Missing file, missing or failing `lspci`: "N/A"

## 5. Modules and classes (summary)
- `battery.py`: find_battery_path, read_value, read_int, calc_health,
  calc_time_left, collect_info, print_table
- `charge_limit.py`: RootRunner, ChargeLimit
- `history.py`: ReadingHistory (keeps the latest N samples)
- `chart.py`: value_to_pixel, index_to_x, LineChart
- `hardware.py`: HardwareInfo and the parsers (text in, values out)
- `hardware_tab.py`: HardwareTab
- `gui.py`: BatteryApp, snap

## 6. Out of scope
- Windows and macOS
- Notifications, alerts, tray icon, autostart
- Saving the history to a file
- Temperatures, CPU usage, disk, network, USB
- Remembering the slider position between runs
- Keyboard control of the slider
- Keeping the charge limit after a reboot (to be tested)

## 7. Acceptance criteria

### Terminal
- `python3 battery.py` prints the full table; values match `cat` of the files
- With a wrong battery name the program prints "No battery found." on stderr
  and exits with 1
- Time remaining is "N/A" when not charging or discharging, and never
  crashes when `power_now` is 0
- `python3 charge_limit.py abc`, `59` and `101` fail with a message and
  exit code 2, without a password dialog
- `python3 charge_limit.py 80` sets 80 and reading it back gives 80;
  setting 100 restores full charge
- Cancelling the password dialog prints "Authorization failed or cancelled"
  and leaves the limit unchanged

### Window
- Values in the window match the terminal table and refresh by themselves
  (unplug the charger and Status changes)
- The window keeps refreshing and stays movable while the password dialog
  is open; closing it during the dialog does not hang the program
- Switch ON applies the slider value; releasing the slider with the switch
  ON applies it; switch OFF applies 100; Cancel returns the controls to the
  real state
- After restarting the program, switch and slider match the file
- Charts show the history from the right edge, match the table values, and
  the history never grows beyond 150 samples
- Unplugging the charger makes the power line rise visibly

### Hardware tab
- Values are consistent with `lscpu`, `free -h` and `lspci`
- Memory values change when a heavy application is opened
- No serial number or UUID appears anywhere
- A missing file or missing `lspci` never crashes the program
