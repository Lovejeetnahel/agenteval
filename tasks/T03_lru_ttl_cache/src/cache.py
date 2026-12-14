import time


class TTLCache:
    def __init__(self, capacity, ttl_seconds, clock=time.monotonic):
        raise NotImplementedError

    def set(self, key, value):
        raise NotImplementedError

    def get(self, key, default=None):
        raise NotImplementedError

    def __len__(self):
        raise NotImplementedError
