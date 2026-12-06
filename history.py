from collections import deque


class ReadingHistory:
    """Keep the latest battery readings in memory."""

    def __init__(self, max_points):
        """Store at most max_points samples."""
        self.samples = deque(maxlen=max_points)

    def add(self, capacity, power):
        """Add a sample; skip it if either value is missing."""
        if capacity is None or power is None:
            return
        self.samples.append((capacity, power))

    def capacities(self):
        """Return the stored capacity values, oldest first."""
        return [capacity for capacity, _power in self.samples]

    def powers(self):
        """Return the stored power values, oldest first."""
        return [power for _capacity, power in self.samples]

    def __len__(self):
        """Return the number of stored samples."""
        return len(self.samples)
