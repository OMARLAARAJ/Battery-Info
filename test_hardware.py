import unittest

from hardware import HardwareInfo, parse_cpuinfo, parse_lspci, parse_meminfo

MEMINFO = """MemTotal:        7814440 kB
MemFree:          640148 kB
MemAvailable:    2099120 kB
Buffers:          120000 kB
"""

CPUINFO = """processor\t: 0
vendor_id\t: GenuineIntel
model name\t: 11th Gen Intel(R) Core(TM) i5-1135G7 @ 2.40GHz
processor\t: 1
model name\t: 11th Gen Intel(R) Core(TM) i5-1135G7 @ 2.40GHz
"""

LSPCI = """00:00.0 Host bridge: Intel Corporation Device 9a14
00:02.0 VGA compatible controller: Intel Corporation Iris Xe Graphics
01:00.0 3D controller: NVIDIA Corporation GA107M [GeForce MX570]
00:1f.0 ISA bridge: Intel Corporation Device a082
"""


class ParseMeminfoTest(unittest.TestCase):
    def test_reads_total_and_available(self):
        data = parse_meminfo(MEMINFO)
        self.assertEqual(data, {"total": 7814440, "available": 2099120})

    def test_missing_available_returns_none(self):
        self.assertIsNone(parse_meminfo("MemTotal: 100 kB\n"))

    def test_broken_value_returns_none(self):
        self.assertIsNone(parse_meminfo("MemTotal: lots kB\nMemAvailable: 1 kB\n"))


class ParseCpuinfoTest(unittest.TestCase):
    def test_reads_first_model_and_thread_count(self):
        data = parse_cpuinfo(CPUINFO)
        self.assertEqual(data["model"], "11th Gen Intel(R) Core(TM) i5-1135G7 @ 2.40GHz")
        self.assertEqual(data["threads"], 2)

    def test_missing_model_keeps_threads(self):
        data = parse_cpuinfo("processor\t: 0\nprocessor\t: 1\n")
        self.assertIsNone(data["model"])
        self.assertEqual(data["threads"], 2)

    def test_no_processors_returns_none(self):
        self.assertIsNone(parse_cpuinfo(""))


class ParseLspciTest(unittest.TestCase):
    def test_finds_all_graphics_classes(self):
        devices = parse_lspci(LSPCI)
        self.assertEqual(len(devices), 2)
        self.assertIn("Iris Xe Graphics", devices[0])
        self.assertIn("3D controller", devices[1])

    def test_ignores_other_devices(self):
        self.assertEqual(parse_lspci("00:00.0 Host bridge: something"), [])


class HardwareInfoTest(unittest.TestCase):
    def test_missing_files_show_na(self):
        hardware = HardwareInfo()
        hardware._read = lambda path: None
        self.assertEqual(hardware.cpu(), {"Model": "N/A", "Threads": "N/A"})
        self.assertEqual(
            hardware.memory(),
            {"Total": "N/A", "Available": "N/A", "Used": "N/A"},
        )
        self.assertEqual(
            hardware.board(),
            {"Vendor": "N/A", "Name": "N/A", "Product": "N/A", "BIOS": "N/A"},
        )

    def test_memory_uses_gb_and_percent(self):
        hardware = HardwareInfo()
        hardware._read = lambda path: MEMINFO
        memory = hardware.memory()
        self.assertEqual(memory["Total"], "7.5 GB")
        self.assertEqual(memory["Available"], "2.0 GB")
        self.assertEqual(memory["Used"], "73 %")


if __name__ == "__main__":
    unittest.main()
