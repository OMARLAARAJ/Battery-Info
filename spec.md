# Spec: Battery Info V1

## Output (terminal table)
| Field        | Value        |
|--------------|--------------|
| Capacity     | 85 %         |
| Level        | Normal       |
| Status       | Discharging  |
| Time         | 3h 20m left  |
| Health       | 91 %         |
| Cycles       | 212          |
| Voltage      | 12.3 V       |
| Power        | 8.5 W        |
| Technology   | Li-ion       |
| Manufacturer | ...          |
| Model        | ...          |

## Data sources (/sys/class/power_supply/BAT0/)
- Capacity     <- capacity
- Level        <- capacity_level
- Status       <- status
- Health       <- energy_full / energy_full_design * 100
- Cycles       <- cycle_count
- Voltage      <- voltage_now / 1,000,000
- Power        <- power_now / 1,000,000
- Technology   <- technology
- Manufacturer <- manufacturer
- Model        <- model_name

## Time remaining
- Discharging: energy_now / power_now (hours -> "Xh Ym left")
- Charging:    (energy_full - energy_now) / power_now ("Xh Ym to full")
- Otherwise (e.g. "Not charging", "Full"), or power_now == 0: "N/A"

## Edge cases
- Missing file: show "N/A" on that row and continue
- No battery folder: clear message, exit without crashing
- power_now == 0: show 0 W, never divide by zero

## Out of scope (V1)
- serial_number (private)
- Any write to /sys (V2)

## Acceptance criteria
- `python battery.py` prints the full table on my laptop
- Values match `cat` of the files
