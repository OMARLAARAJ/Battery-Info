import tkinter as tk

MARGIN = 30
LEFT = 52
RIGHT = 16
MAX_POINTS = 150
BACKGROUND = "#161c24"
BORDER_COLOR = "#2c3847"
LINE_COLOR = "#4da3ff"
GRID_COLOR = "#263241"
TEXT_COLOR = "#e6edf3"
MUTED_COLOR = "#8b98a8"
FONT_FAMILY = "DejaVu Sans"
TITLE_FONT = (FONT_FAMILY, 10, "bold")
LABEL_FONT = (FONT_FAMILY, 8)
MESSAGE_FONT = (FONT_FAMILY, 10)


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
            background=BACKGROUND,
            highlightthickness=1,
            highlightbackground=BORDER_COLOR,
            highlightcolor=BORDER_COLOR,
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
            center_x,
            14,
            text=heading,
            fill=TEXT_COLOR,
            anchor="center",
            font=TITLE_FONT,
        )

        if values is None:
            self.create_text(
                center_x,
                (top + bottom) / 2,
                text="No data",
                fill=MUTED_COLOR,
                anchor="center",
                font=MESSAGE_FONT,
            )
            return

        if len(values) < 2:
            self.create_text(
                center_x,
                (top + bottom) / 2,
                text="Collecting data...",
                fill=MUTED_COLOR,
                anchor="center",
                font=MESSAGE_FONT,
            )
            return

        for step in range(5):
            fraction = step / 4
            value = y_min + (y_max - y_min) * fraction
            y = value_to_pixel(value, y_min, y_max, self.chart_height, MARGIN)
            self.create_line(left, y, right, y, fill=GRID_COLOR)
            self.create_text(
                left - 6,
                y,
                text=_format_axis(value),
                fill=MUTED_COLOR,
                anchor="e",
                font=LABEL_FONT,
            )

        self.create_text(
            left, self.chart_height - 14, text="5 min ago",
            fill=MUTED_COLOR, anchor="w", font=LABEL_FONT,
        )
        self.create_text(
            right, self.chart_height - 14, text="now",
            fill=MUTED_COLOR, anchor="e", font=LABEL_FONT,
        )

        values = values[-self.max_points:]
        points = []
        for index, value in enumerate(values):
            x = index_to_x(index, len(values), self.max_points, left, right)
            y = value_to_pixel(value, y_min, y_max, self.chart_height, MARGIN)
            points.extend((x, y))
        self.create_line(*points, fill=LINE_COLOR, width=2)
