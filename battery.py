from pathlib import Path
import sys

POWER_SUPPLY = Path("/sys/class/power_supply")
MISSING = "N/A"


def find_battery_path():
    """Return the path of the first available battery, or None."""
    for name in ("BAT0", "BAT1"):
        path = POWER_SUPPLY / name
        if path.is_dir():
            return path
    return None


def read_value(path, name):
    """Read a sysfs attribute; return None if it is missing or unreadable."""
    try:
        return (Path(path) / name).read_text().strip()
    except (OSError, UnicodeDecodeError):
        return None


def read_int(path, name):
    """Read a sysfs attribute as an integer, or None if unavailable."""
    value = read_value(path, name)
    if value is None:
        return None
    try:
        return int(value)
    except ValueError:
        return None


def calc_health(energy_full, energy_design):
    """Return battery health as a percentage, or None if it cannot be computed."""
    if energy_full is None or energy_design is None or energy_design <= 0:
        return None
    return energy_full / energy_design * 100


def _format_duration(seconds):
    """Format a number of seconds as 'Xh Ym'."""
    hours, minutes = divmod(round(seconds / 60), 60)
    return f"{hours}h {minutes}m"


def calc_time_left(status, energy_now, energy_full, power_now):
    """Return a human-readable time estimate based on the battery status."""
    if power_now is None or power_now <= 0:
        return MISSING
    if status == "Discharging" and energy_now is not None:
        return f"{_format_duration(energy_now / power_now * 3600)} left"
    if status == "Charging" and energy_now is not None and energy_full is not None:
        remaining = max(energy_full - energy_now, 0)
        return f"{_format_duration(remaining / power_now * 3600)} to full"
    return MISSING


def collect_info(path):
    """Collect and format all supported battery fields from sysfs."""
    capacity = read_int(path, "capacity")
    energy_now = read_int(path, "energy_now")
    energy_full = read_int(path, "energy_full")
    energy_design = read_int(path, "energy_full_design")
    power_now = read_int(path, "power_now")
    voltage_now = read_int(path, "voltage_now")
    cycles = read_int(path, "cycle_count")
    status = read_value(path, "status")
    health = calc_health(energy_full, energy_design)

    return {
        "Capacity": f"{capacity} %" if capacity is not None else MISSING,
        "Level": read_value(path, "capacity_level") or MISSING,
        "Status": status or MISSING,
        "Time": calc_time_left(status, energy_now, energy_full, power_now),
        "Health": f"{health:.0f} %" if health is not None else MISSING,
        "Cycles": str(cycles) if cycles is not None else MISSING,
        "Voltage": f"{voltage_now / 1_000_000:.1f} V" if voltage_now is not None else MISSING,
        "Power": f"{power_now / 1_000_000:.1f} W" if power_now is not None else MISSING,
        "Technology": read_value(path, "technology") or MISSING,
        "Manufacturer": read_value(path, "manufacturer") or MISSING,
        "Model": read_value(path, "model_name") or MISSING,
    }


def print_table(info):
    """Print the battery information as a terminal table."""
    field_width = max(len("Field"), *(len(field) for field in info))
    value_width = max(len("Value"), *(len(value) for value in info.values()))
    border = f"|{'-' * (field_width + 2)}|{'-' * (value_width + 2)}|"

    print(f"| {'Field':<{field_width}} | {'Value':<{value_width}} |")
    print(border)
    for field, value in info.items():
        print(f"| {field:<{field_width}} | {value:<{value_width}} |")


def main():
    """Locate the battery and print its information."""
    path = find_battery_path()
    if path is None:
        print("No battery found.", file=sys.stderr)
        raise SystemExit(1)
    print_table(collect_info(path))


if __name__ == "__main__":
    main()