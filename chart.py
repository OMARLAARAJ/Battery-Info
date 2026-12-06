import tkinter as tk

MARGIN = 30
LEFT = 52
RIGHT = 16
MAX_POINTS = 150
LINE_COLOR = "#0094fe"
GRID_COLOR = "#013F5C"
TEXT_COLOR = "#FFFFFF"


def value_to_pixel(value, y_min, y_max, height, margin):
    """Map a value to a Canvas y coordinate, clamped to the chart area."""
    span = y_max - y_min
    if span <= 0:
        return height / 2
    fraction = (value - y_min) / span
    fraction = min(max(fraction, 0.0), 1.0)
    return height - margin - fraction * (height - 2 * margin)


def _format_axis(value):
    """Format a grid value without needless decimals."""
    if value == int(value):
        return str(int(value))
    return f"{value:.1f}"


def index_to_x(index, count, max_points, left, right):
    """Newest sample is always at the right edge."""
    slot = max_points - count + index
    return left + slot * (right - left) / (max_points - 1)


class LineChart(tk.Canvas):
    """Draw one line chart on a Tkinter Canvas."""

    def __init__(self, parent, width, height, max_points=MAX_POINTS):
        """Create an empty chart of the requested size."""
        super().__init__(
            parent,
            width=width,
            height=height,
            background="Black",
            highlightthickness=0,
        )
        self.chart_width = width
        self.chart_height = height
        self.max_points = max_points

    def draw(self, values, y_min, y_max, title, unit):
        """Redraw the chart from values, or show a placeholder message."""
        self.delete("all")
        left = LEFT
        right = self.chart_width - RIGHT
        top = MARGIN
        bottom = self.chart_height - MARGIN
        center_x = (left + right) / 2

        heading = f"{title} ({unit})" if unit else title
        self.create_text(
            center_x, 14, text=heading, fill=TEXT_COLOR, anchor="center"
        )

        if values is None:
            self.create_text(
                center_x,
                (top + bottom) / 2,
                text="No data",
                fill=TEXT_COLOR,
                anchor="center",
            )
            return

        if len(values) < 2:
            self.create_text(
                center_x,
                (top + bottom) / 2,
                text="Collecting data...",
                fill=TEXT_COLOR,
                anchor="center",
            )
            return

        for step in range(5):
            fraction = step / 4
            value = y_min + (y_max - y_min) * fraction
            y = value_to_pixel(value, y_min, y_max, self.chart_height, MARGIN)
            self.create_line(left, y, right, y, fill=GRID_COLOR)
            self.create_text(
                left - 6, y, text=_format_axis(value), fill=TEXT_COLOR, anchor="e"
            )

        self.create_text(
            left, self.chart_height - 14, text="5 min ago",
            fill=TEXT_COLOR, anchor="w",
        )
        self.create_text(
            right, self.chart_height - 14, text="now",
            fill=TEXT_COLOR, anchor="e",
        )

        values = values[-self.max_points:]
        points = []
        for index, value in enumerate(values):
            x = index_to_x(index, len(values), self.max_points, left, right)
            y = value_to_pixel(value, y_min, y_max, self.chart_height, MARGIN)
            points.extend((x, y))
        self.create_line(*points, fill=LINE_COLOR, width=2)
