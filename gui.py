import queue
import threading
import tkinter as tk
from tkinter import ttk

from battery import collect_info, find_battery_path, read_int
from charge_limit import ChargeLimit, RootRunner
from chart import LineChart
from hardware import HardwareInfo
from hardware_tab import HardwareTab
from history import ReadingHistory

REFRESH_MS = 2000
POLL_MS = 100
HISTORY_POINTS = 150
CHART_WIDTH = 500
CHART_HEIGHT = 200
UNSUPPORTED = "Charge limit is not supported on this laptop"
STEP_MIN = 70
STEP_MAX = 90
STEP = 5
DEFAULT_STEP = 80
FULL_LIMIT = 100

BG = "#0f1419"
SURFACE = "#161c24"
SURFACE_ALT = "#1e2732"
BORDER = "#2c3847"
TEXT = "#e6edf3"
MUTED = "#8b98a8"
ACCENT = "#4da3ff"
ACCENT_HOVER = "#6fb6ff"
FONT_FAMILY = "DejaVu Sans"
FONT_BODY = (FONT_FAMILY, 10)
FONT_BOLD = (FONT_FAMILY, 10, "bold")
FONT_TITLE = (FONT_FAMILY, 11, "bold")
FONT_SMALL = (FONT_FAMILY, 10)


def apply_theme(root):
    """Apply the dark clam-based ttk theme and palette."""
    root.configure(background=BG)
    style = ttk.Style(root)
    style.theme_use("clam")

    style.configure(
        ".",
        background=BG,
        foreground=TEXT,
        font=FONT_BODY,
        bordercolor=BORDER,
        lightcolor=BORDER,
        darkcolor=BORDER,
        troughcolor=SURFACE_ALT,
        focuscolor=SURFACE_ALT,
        selectbackground=ACCENT,
        selectforeground=BG,
    )
    style.configure("TFrame", background=BG)
    style.configure("TLabel", background=BG, foreground=TEXT)
    style.configure("Muted.TLabel", background=BG, foreground=MUTED)
    style.configure("Value.TLabel", background=BG, foreground=TEXT, font=FONT_BOLD)
    style.configure("Accent.TLabel", background=BG, foreground=ACCENT, font=FONT_BOLD)
    style.configure("Title.TLabel", background=BG, foreground=TEXT, font=FONT_TITLE)
    style.configure("Status.TLabel", background=BG, foreground=MUTED)
    style.configure("Ticks.TLabel", background=BG, foreground=MUTED, font=FONT_SMALL)

    style.configure(
        "TLabelframe",
        background=BG,
        bordercolor=BORDER,
        lightcolor=BORDER,
        darkcolor=BORDER,
        relief="solid",
        borderwidth=1,
    )
    style.configure(
        "TLabelframe.Label",
        background=BG,
        foreground=ACCENT,
        font=FONT_BOLD,
    )

    style.configure(
        "TNotebook",
        background=BG,
        borderwidth=0,
        tabmargins=(0, 0, 0, 0),
    )
    style.configure(
        "TNotebook.Tab",
        background=SURFACE_ALT,
        foreground=MUTED,
        padding=(16, 8),
        font=FONT_BOLD,
        bordercolor=BORDER,
        lightcolor=SURFACE_ALT,
        darkcolor=SURFACE_ALT,
    )
    style.map(
        "TNotebook.Tab",
        background=[("selected", SURFACE), ("active", SURFACE_ALT)],
        foreground=[("selected", TEXT), ("active", TEXT)],
        lightcolor=[("selected", ACCENT)],
    )

    style.configure(
        "TCheckbutton",
        background=BG,
        foreground=TEXT,
        font=FONT_BODY,
        focuscolor=BG,
        indicatorbackground=SURFACE_ALT,
        indicatorforeground=ACCENT,
        bordercolor=BORDER,
        lightcolor=BORDER,
        darkcolor=BORDER,
        padding=(0, 4),
    )
    style.map(
        "TCheckbutton",
        background=[("active", BG)],
        foreground=[("disabled", MUTED), ("active", TEXT)],
        indicatorbackground=[("selected", SURFACE_ALT), ("disabled", BG)],
    )

    style.configure(
        "Horizontal.TScale",
        background=BG,
        troughcolor=SURFACE_ALT,
        bordercolor=BORDER,
        lightcolor=ACCENT,
        darkcolor=ACCENT,
        sliderlength=18,
    )
    style.map(
        "Horizontal.TScale",
        background=[("active", ACCENT_HOVER), ("disabled", BORDER)],
        lightcolor=[("active", ACCENT_HOVER), ("disabled", BORDER)],
        darkcolor=[("active", ACCENT_HOVER), ("disabled", BORDER)],
    )


def snap(value, low=STEP_MIN, high=STEP_MAX, step=STEP):
    """Return the nearest allowed step, clamped to the given range."""
    clamped = min(max(value, low), high)
    steps = int((clamped - low) / step + 0.5)
    return int(low + steps * step)


class BatteryApp:
    """Tkinter window showing battery information and the charge limit."""

    def __init__(self, battery_path, charge_limit):
        """Store the data sources and build the window."""
        self.battery_path = battery_path
        self.charge_limit = charge_limit
        self.queue = queue.Queue()
        self.waiting = False
        self.info_vars = {}
        self.limit_supported = False
        self.limit_on_var = None
        self.limit_scale = None
        self.limit_switch = None
        self.limit_value_var = None
        self.syncing = False
        self.refresh_job = None
        self.poll_job = None
        self.history = ReadingHistory(HISTORY_POINTS)
        self.hardware = HardwareInfo()
        self.hardware_tab = None
        self.no_data = battery_path is None

        self.root = tk.Tk()
        self.root.title("Battery Info")
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        apply_theme(self.root)
        self.current_limit_var = tk.StringVar()
        self.status_var = tk.StringVar()

        self._build_widgets()
        self._refresh()
        self._poll_queue()

    def _build_widgets(self):
        """Create the Battery and Hardware tabs."""
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill="both", expand=True, padx=10, pady=10)

        battery_tab = ttk.Frame(notebook, padding=14)
        notebook.add(battery_tab, text="Battery")

        self.hardware_tab = HardwareTab(notebook, self.hardware)
        notebook.add(self.hardware_tab, text="Hardware")

        container = ttk.Frame(battery_tab)
        container.pack(fill="both", expand=True)

        battery_panel = ttk.Frame(container)
        battery_panel.pack(side="left", fill="both", expand=True)
        charts_panel = ttk.Frame(container)
        charts_panel.pack(side="right", fill="y", padx=(18, 0))

        info_frame = ttk.LabelFrame(
            battery_panel, text="Battery information", padding=14
        )
        info_frame.pack(fill="both", expand=True)

        if self.battery_path is None:
            ttk.Label(
                info_frame, text="No battery found.", style="Muted.TLabel"
            ).grid(row=0, column=0, sticky="w")
        else:
            info = collect_info(self.battery_path)
            for row, (field, value) in enumerate(info.items()):
                ttk.Label(
                    info_frame, text=field, style="Muted.TLabel"
                ).grid(
                    row=row,
                    column=0,
                    sticky="w",
                    padx=(0, 20),
                    pady=3,
                )
                var = tk.StringVar(value=value)
                self.info_vars[field] = var
                ttk.Label(
                    info_frame, textvariable=var, style="Value.TLabel"
                ).grid(row=row, column=1, sticky="w", pady=3)

        limit_frame = ttk.LabelFrame(battery_panel, text="Charge limit", padding=14)
        limit_frame.pack(fill="x", pady=(14, 0))
        self._build_limit_section(limit_frame)

        self.charge_chart = LineChart(charts_panel, CHART_WIDTH, CHART_HEIGHT)
        self.charge_chart.pack(pady=(0, 12))
        self.power_chart = LineChart(charts_panel, CHART_WIDTH, CHART_HEIGHT)
        self.power_chart.pack()
        self._redraw_charts()
        
    def _build_limit_section(self, parent):
        """Create the switch, slider, tick labels and status labels."""
        current = self.charge_limit.read() if self.charge_limit is not None else None
        if current is None:
            self.current_limit_var.set(UNSUPPORTED)
            ttk.Label(
                parent, textvariable=self.current_limit_var, style="Muted.TLabel"
            ).grid(row=0, column=0, sticky="w")
            return

        self.limit_supported = True
        self.current_limit_var.set(f"Current limit: {current} %")
        ttk.Label(
            parent, textvariable=self.current_limit_var, style="Accent.TLabel"
        ).grid(row=0, column=0, columnspan=2, sticky="w")

        self.limit_on_var = tk.BooleanVar(value=False)
        self.limit_switch = ttk.Checkbutton(
            parent,
            text="Charge limit",
            variable=self.limit_on_var,
            command=self._on_switch,
        )
        self.limit_switch.grid(row=1, column=0, sticky="w", pady=(12, 0))

        self.limit_value_var = tk.StringVar()
        ttk.Label(
            parent, textvariable=self.limit_value_var, style="Accent.TLabel"
        ).grid(row=1, column=1, sticky="e", pady=(12, 0))

        self.limit_scale = ttk.Scale(
            parent,
            from_=STEP_MIN,
            to=STEP_MAX,
            command=self._on_slider_move,
        )
        self.limit_scale.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self.limit_scale.bind("<ButtonRelease-1>", self._on_slider_release)

        ticks = ttk.Frame(parent)
        ticks.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(2, 0))
        for index, value in enumerate(range(STEP_MIN, STEP_MAX + 1, STEP)):
            ticks.columnconfigure(index, weight=1)
            ttk.Label(
                ticks, text=str(value), style="Ticks.TLabel"
            ).grid(row=0, column=index, sticky="ew")

        ttk.Label(
            parent, textvariable=self.status_var, style="Status.TLabel"
        ).grid(row=4, column=0, columnspan=2, sticky="w", pady=(10, 0))
        parent.columnconfigure(0, weight=1)

        self._sync_controls()

    def _refresh(self):
        """Re-read the information and schedule the next refresh."""
        if self.battery_path is not None:
            info = collect_info(self.battery_path)
            for field, value in info.items():
                var = self.info_vars.get(field)
                if var is not None:
                    var.set(value)
            self._update_current_limit()
            self._sample()
            self._redraw_charts()
        self.hardware_tab.refresh()
        self.refresh_job = self.root.after(REFRESH_MS, self._refresh)

    def _sample(self):
        """Read numeric values and add them to the history."""
        if self.battery_path is None:
            self.no_data = True
            return
        capacity = read_int(self.battery_path, "capacity")
        power_now = read_int(self.battery_path, "power_now")
        power = power_now / 1_000_000 if power_now is not None else None
        self.no_data = capacity is None and power is None
        self.history.add(capacity, power)

    def _redraw_charts(self):
        """Redraw both charts from the stored history."""
        if self.battery_path is None:
            self.charge_chart.draw(None, 0, 100, "Charge level", "%")
            self.power_chart.draw(None, 0, 10, "Power draw", "W")
            return

        capacities = self.history.capacities()
        powers = self.history.powers()
        if not capacities and self.no_data:
            capacities = None
        if not powers and self.no_data:
            powers = None

        self.charge_chart.draw(capacities, 0, 100, "Charge level", "%")
        power_max = max(10, 1.2 * max(powers)) if powers else 10
        self.power_chart.draw(powers, 0, power_max, "Power draw", "W")

    def _update_current_limit(self):
        """Read the charge limit file again and update the label."""
        if self.charge_limit is None:
            return
        current = self.charge_limit.read()
        if current is None:
            self.current_limit_var.set(UNSUPPORTED)
        elif self.limit_supported:
            self.current_limit_var.set(f"Current limit: {current} %")

    def _sync_controls(self):
        """Match the switch and slider to the limit read from the file."""
        if not self.limit_supported or self.charge_limit is None:
            return
        current = self.charge_limit.read()
        if current is None:
            self.current_limit_var.set(UNSUPPORTED)
            return

        self.current_limit_var.set(f"Current limit: {current} %")
        on = current < FULL_LIMIT
        value = snap(current if on else DEFAULT_STEP)
        self.syncing = True
        try:
            self.limit_on_var.set(on)
            self.limit_scale.set(value)
        finally:
            self.syncing = False
        self._set_value_label(value)

    def _set_value_label(self, value):
        """Show the chosen limit in the value label."""
        self.limit_value_var.set(f"Limit: {int(value)} %")

    def _on_slider_move(self, value):
        """Show the snapped value while the slider is being dragged."""
        if self.syncing or self.limit_value_var is None:
            return
        self._set_value_label(snap(float(value)))

    def _on_slider_release(self, _event):
        """Snap the slider on release and apply it if the switch is ON."""
        if not self.limit_supported or self.waiting or self.syncing:
            return
        value = snap(self.limit_scale.get())
        self.syncing = True
        try:
            self.limit_scale.set(value)
        finally:
            self.syncing = False
        self._set_value_label(value)
        if self.limit_on_var.get():
            self._apply(value)

    def _on_switch(self):
        """Apply the slider value when ON, or full charge when OFF."""
        if not self.limit_supported or self.waiting or self.syncing:
            return
        if self.limit_on_var.get():
            value = snap(self.limit_scale.get())
            self._set_value_label(value)
        else:
            value = FULL_LIMIT
        self._apply(value)

    def _set_controls_enabled(self, enabled):
        """Enable or disable the switch and the slider together."""
        state = ["!disabled"] if enabled else ["disabled"]
        for widget in (self.limit_switch, self.limit_scale):
            if widget is not None:
                widget.state(state)

    def _apply(self, value):
        """Validate the chosen value and start the worker thread."""
        if self.waiting or self.charge_limit is None:
            return
        try:
            value = self.charge_limit.validate(value)
        except ValueError as error:
            self.status_var.set(str(error))
            return

        self.waiting = True
        self._set_controls_enabled(False)
        self.status_var.set("Waiting for authorization...")

        worker = threading.Thread(target=self._worker, args=(value,), daemon=True)
        worker.start()

    def _worker(self, value):
        """Run the blocking charge limit write away from the UI thread."""
        try:
            ok, message = self.charge_limit.set(value)
        except Exception as error:
            ok, message = False, str(error)
        self.queue.put((ok, message))

    def _poll_queue(self):
        """Deliver worker results to the UI and poll again."""
        try:
            while True:
                _ok, message = self.queue.get_nowait()
                self.waiting = False
                self._set_controls_enabled(True)
                self.status_var.set(message)
                self._sync_controls()
        except queue.Empty:
            pass
        self.poll_job = self.root.after(POLL_MS, self._poll_queue)

    def _on_close(self):
        """Cancel pending callbacks and close the window."""
        for job in (self.refresh_job, self.poll_job):
            if job is not None:
                try:
                    self.root.after_cancel(job)
                except tk.TclError:
                    pass
        self.root.destroy()

    def run(self):
        """Start the Tkinter event loop."""
        self.root.mainloop()


def main():
    """Find the battery and show the window."""
    battery_path = find_battery_path()
    if battery_path is None:
        app = BatteryApp(None, None)
    else:
        app = BatteryApp(battery_path, ChargeLimit(battery_path, RootRunner()))
    app.run()


if __name__ == "__main__":
    main()
