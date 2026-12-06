from pathlib import Path
import subprocess

CPUINFO = Path("/proc/cpuinfo")
MEMINFO = Path("/proc/meminfo")
DMI = Path("/sys/class/dmi/id")
MISSING = "N/A"
GPU_CLASSES = ("vga compatible controller", "3d controller", "display controller")


def parse_meminfo(text):
    """Return MemTotal and MemAvailable in KiB, or None if either is missing."""
    values = {}
    for line in text.splitlines():
        key, separator, rest = line.partition(":")
        if not separator or key not in ("MemTotal", "MemAvailable"):
            continue
        parts = rest.split()
        if not parts:
            continue
        try:
            values[key] = int(parts[0])
        except ValueError:
            return None
    if "MemTotal" not in values or "MemAvailable" not in values:
        return None
    return {"total": values["MemTotal"], "available": values["MemAvailable"]}


def parse_cpuinfo(text):
    """Return the first model name and the logical CPU count, or None."""
    model = None
    threads = 0
    for line in text.splitlines():
        key, separator, value = line.partition(":")
        if not separator:
            continue
        key = key.strip()
        if key == "processor":
            threads += 1
        elif key == "model name" and model is None:
            model = value.strip()
    if threads == 0:
        return None
    return {"model": model, "threads": threads}


def parse_lspci(text):
    """Return the lines describing graphics devices."""
    devices = []
    for line in text.splitlines():
        lower = line.lower()
        if any(name in lower for name in GPU_CLASSES):
            devices.append(line.strip())
    return devices


def _read_text(path):
    """Read a text file, returning None when it is missing or unreadable."""
    try:
        return Path(path).read_text()
    except (OSError, UnicodeDecodeError):
        return None


class HardwareInfo:
    """Read CPU, memory, motherboard and graphics information."""

    def _read(self, path):
        """Read one file, returning None when it is missing or unreadable."""
        return _read_text(path)

    def cpu(self):
        """Return the processor model and logical CPU count."""
        text = self._read(CPUINFO)
        data = parse_cpuinfo(text) if text is not None else None
        if data is None:
            return {"Model": MISSING, "Threads": MISSING}
        return {
            "Model": data["model"] or MISSING,
            "Threads": str(data["threads"]),
        }

    def memory(self):
        """Return total, available and used memory as display strings."""
        text = self._read(MEMINFO)
        data = parse_meminfo(text) if text is not None else None
        if data is None or data["total"] <= 0:
            return {"Total": MISSING, "Available": MISSING, "Used": MISSING}

        total = data["total"]
        available = data["available"]
        used = (total - available) / total * 100
        return {
            "Total": f"{total / 1024 / 1024:.1f} GB",
            "Available": f"{available / 1024 / 1024:.1f} GB",
            "Used": f"{used:.0f} %",
        }

    def board(self):
        """Return motherboard vendor, name, product and BIOS version."""
        fields = {
            "Vendor": "board_vendor",
            "Name": "board_name",
            "Product": "product_name",
            "BIOS": "bios_version",
        }
        result = {}
        for label, name in fields.items():
            value = self._read(DMI / name)
            result[label] = value.strip() if value and value.strip() else MISSING
        return result

    def gpus(self):
        """Return one description per graphics device, or an empty list."""
        try:
            result = subprocess.run(
                ["lspci"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=5,
            )
        except (OSError, subprocess.SubprocessError):
            return []
        if result.returncode != 0:
            return []
        return parse_lspci(result.stdout)
