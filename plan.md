# Plan: Battery Info V1 (single file: battery.py)

## Functions
1. find_battery_path() -> path or None   (tries BAT0, BAT1)
2. read_value(path, name) -> str or None (None if file missing)
3. read_int(path, name) -> int or None
4. calc_health(energy_full, energy_design) -> float or None
5. calc_time_left(status, energy_now, energy_full, power_now) -> str
6. collect_info(path) -> dict
7. print_table(info)
8. main()

## Build order (test after each step)
1. find_battery_path + read_value: print capacity only
2. read_int: print voltage and power in V and W
3. calc_health + calc_time_left (pure functions, test with fake numbers)
4. collect_info: dict with all fields
5. print_table: aligned columns
6. Edge cases: missing file, no battery, power_now == 0

## Notes
- calc_health and calc_time_left are pure (no file access), so they can
  be tested with fake numbers: calc_health(50, 100) must return 50.0
- Units in /sys are micro (uV, uW, uWh): divide by 1,000,000

## Done when
All acceptance criteria in spec.md pass.
