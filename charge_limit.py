from pathlib import Path
import subprocess
import sys

from battery import find_battery_path

THRESHOLD_FILE = "charge_control_end_threshold"
MIN_LIMIT = 60
MAX_LIMIT = 100
MISSING_MESSAGE = "Charge limit is not supported on this laptop"
USAGE = "Usage: python3 charge_limit.py [60-100]"


class RootRunner:
    """Run one command as root through pkexec."""

    def run_as_root(self, command, stdin_text):
        """Run a command through pkexec and return (ok, message)."""
        if not isinstance(command, list):
            raise TypeError("command must be a list")
        full_command = ["pkexec", *command]
        try:
            result = subprocess.run(
                full_command,
                input=stdin_text,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
        except FileNotFoundError:
            return False, "pkexec is not installed"

        if result.returncode == 0:
            return True, result.stdout.strip()

        if result.returncode == 127:
            return False, "Authorization failed or cancelled"

        stderr = result.stderr.strip()
        if stderr:
            return False, stderr
        return False, f"pkexec failed with exit code {result.returncode}"


class ChargeLimit:
    """Read and set the battery charge limit."""

    def __init__(self, battery_path, runner):
        """Store the battery directory and root runner."""
        self.battery_path = Path(battery_path)
        self.limit_file = self.battery_path / THRESHOLD_FILE
        self.runner = runner

    @staticmethod
    def validate(value):
        """Return a validated integer limit or raise ValueError."""
        if isinstance(value, bool):
            raise ValueError("Charge limit must be a whole number between 60 and 100")
        if isinstance(value, int):
            limit = value
        elif isinstance(value, str) and value.isdecimal():
            limit = int(value)
        else:
            raise ValueError("Charge limit must be a whole number between 60 and 100")
        if not MIN_LIMIT <= limit <= MAX_LIMIT:
            raise ValueError("Charge limit must be between 60 and 100")
        return limit

    def read(self):
        """Read the current charge limit, or None if unavailable."""
        try:
            value = self.limit_file.read_text().strip()
        except (OSError, UnicodeDecodeError):
            return None
        try:
            return int(value)
        except ValueError:
            return None

    def set(self, value):
        """Validate and set the charge limit."""
        try:
            limit = self.validate(value)
        except ValueError as error:
            return False, str(error)

        if not self.limit_file.exists():
            return False, MISSING_MESSAGE

        command = ["tee", str(self.limit_file)]
        ok, message = self.runner.run_as_root(command, f"{limit}\n")
        if not ok:
            return False, message

        current = self.read()
        if current != limit:
            shown = MISSING_MESSAGE if current is None else f"{current} %"
            return False, f"Write reported success but read-back is {shown}"
        return True, f"Charge limit set to {limit} %"


def main():
    """Run the charge limit command-line interface."""
    if len(sys.argv) > 2:
        print(USAGE, file=sys.stderr)
        raise SystemExit(2)

    if len(sys.argv) == 2:
        try:
            value = ChargeLimit.validate(sys.argv[1])
        except ValueError as error:
            print(error, file=sys.stderr)
            raise SystemExit(2)

    battery_path = find_battery_path()
    if battery_path is None:
        print(MISSING_MESSAGE, file=sys.stderr)
        raise SystemExit(1)

    limit = ChargeLimit(battery_path, RootRunner())

    if len(sys.argv) == 1:
        current = limit.read()
        if current is None:
            print(MISSING_MESSAGE, file=sys.stderr)
            raise SystemExit(1)
        print(f"Charge limit: {current} %")
        return

    ok, message = limit.set(value)
    print(message)
    if not ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
