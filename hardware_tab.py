import tkinter as tk
from tkinter import ttk

MISSING = "N/A"


class HardwareTab(ttk.Frame):
    """Tab showing CPU, memory, motherboard and graphics information."""

    def __init__(self, parent, hardware):
        """Store the data source and build the four sections."""
        super().__init__(parent, padding=8)
        self.hardware = hardware
        self.cpu_vars = {}
        self.memory_vars = {}
        self.board_vars = {}
        self._build()

    def _build(self):
        """Create the sections with the values read at startup."""
        cpu_frame = ttk.LabelFrame(self, text="Processor", padding=8)
        cpu_frame.pack(fill="x")
        self.cpu_vars = self._add_rows(cpu_frame, self.hardware.cpu())

        memory_frame = ttk.LabelFrame(self, text="Memory", padding=8)
        memory_frame.pack(fill="x", pady=(8, 0))
        self.memory_vars = self._add_rows(memory_frame, self.hardware.memory())

        board_frame = ttk.LabelFrame(self, text="Motherboard", padding=8)
        board_frame.pack(fill="x", pady=(8, 0))
        self.board_vars = self._add_rows(board_frame, self.hardware.board())

        gpu_frame = ttk.LabelFrame(self, text="Graphics", padding=8)
        gpu_frame.pack(fill="x", pady=(8, 0))
        gpus = self.hardware.gpus()
        if not gpus:
            ttk.Label(gpu_frame, text=MISSING).grid(row=0, column=0, sticky="w")
        else:
            for row, gpu in enumerate(gpus):
                ttk.Label(gpu_frame, text=gpu).grid(
                    row=row, column=0, sticky="w", pady=1
                )

    def _add_rows(self, parent, rows):
        """Add label/value rows and return their StringVars by field."""
        variables = {}
        for row, (field, value) in enumerate(rows.items()):
            ttk.Label(parent, text=field).grid(
                row=row, column=0, sticky="w", padx=(0, 16), pady=1
            )
            var = tk.StringVar(value=value)
            variables[field] = var
            ttk.Label(parent, textvariable=var).grid(
                row=row, column=1, sticky="w", pady=1
            )
        return variables

    def refresh(self):
        """Refresh the memory rows from the current system values."""
        for field, value in self.hardware.memory().items():
            var = self.memory_vars.get(field)
            if var is not None:
                var.set(value)
