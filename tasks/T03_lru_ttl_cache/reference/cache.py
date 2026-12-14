import time
from collections import OrderedDict


class TTLCache:
    def __init__(self, capacity, ttl_seconds, clock=time.monotonic):
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        self.capacity = capacity
        self.ttl = ttl_seconds
        self.clock = clock
        self._data = OrderedDict()

    def _expired(self, key):
        return self._data[key][1] <= self.clock()

    def set(self, key, value):
        if key in self._data:
            self._data.move_to_end(key)
        self._data[key] = (value, self.clock() + self.ttl)
        self._purge()
        while len(self._data) > self.capacity:
            self._data.popitem(last=False)

    def get(self, key, default=None):
        if key not in self._data:
            return default
        if self._expired(key):
            del self._data[key]
            return default
        self._data.move_to_end(key)
        return self._data[key][0]

    def _purge(self):
        for k in [k for k in self._data if self._expired(k)]:
            del self._data[k]

    def __len__(self):
        self._purge()
        return len(self._data)
