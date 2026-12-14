import time


class RateLimiter:
    def __init__(self, rate, burst, clock=time.monotonic):
        if rate <= 0 or burst < 1:
            raise ValueError("rate must be > 0 and burst >= 1")
        self.rate, self.burst, self.clock = float(rate), float(burst), clock
        self._buckets = {}

    def _refill(self, key):
        now = self.clock()
        tokens, last = self._buckets.get(key, (self.burst, now))
        tokens = min(self.burst, tokens + (now - last) * self.rate)
        self._buckets[key] = (tokens, now)
        return tokens

    def _check(self, cost):
        if cost > self.burst:
            raise ValueError("cost exceeds burst size")

    def allow(self, key, cost=1):
        self._check(cost)
        tokens = self._refill(key)
        if tokens + 1e-9 >= cost:
            self._buckets[key] = (tokens - cost, self._buckets[key][1])
            return True
        return False

    def retry_after(self, key, cost=1):
        self._check(cost)
        tokens = self._refill(key)
        return 0.0 if tokens + 1e-9 >= cost else (cost - tokens) / self.rate
