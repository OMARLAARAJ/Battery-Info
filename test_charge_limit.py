from charge_limit import ChargeLimit

class FakeRunner:
    def __init__(self):
        self.calls = []
    def run_as_root(self, command, stdin_text):
        self.calls.append((command, stdin_text))
        return True, ""

fake = FakeRunner()
cl = ChargeLimit("/sys/class/power_supply/BAT0", fake)
print(cl.set(150), fake.calls)   # (False, ...) []
current = cl.read()
other = 70 if current != 70 else 80   # قيمة مختلفة عن الحد الحالي
print(cl.set(other), fake.calls)
