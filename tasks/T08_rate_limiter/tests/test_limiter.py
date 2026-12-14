import pytest
from limiter import RateLimiter

class Clock:
    def __init__(self): self.t = 0.0
    def __call__(self): return self.t

def test_burst_then_block():
    c = Clock(); rl = RateLimiter(rate=1, burst=3, clock=c)
    assert [rl.allow("k") for _ in range(4)] == [True, True, True, False]

def test_refill_over_time():
    c = Clock(); rl = RateLimiter(rate=2, burst=2, clock=c)
    rl.allow("k"); rl.allow("k")
    assert not rl.allow("k")
    c.t += 0.5
    assert rl.allow("k") and not rl.allow("k")

def test_never_above_burst():
    c = Clock(); rl = RateLimiter(rate=10, burst=2, clock=c)
    c.t += 100
    assert [rl.allow("k") for _ in range(3)] == [True, True, False]

def test_keys_are_independent():
    c = Clock(); rl = RateLimiter(rate=1, burst=1, clock=c)
    assert rl.allow("a") and rl.allow("b") and not rl.allow("a")

def test_failed_call_spends_nothing():
    c = Clock(); rl = RateLimiter(rate=1, burst=3, clock=c)
    rl.allow("k", 2)
    assert not rl.allow("k", 2)
    assert rl.allow("k", 1)

def test_retry_after():
    c = Clock(); rl = RateLimiter(rate=2, burst=2, clock=c)
    assert rl.retry_after("k") == 0.0
    rl.allow("k", 2)
    assert rl.retry_after("k") == pytest.approx(0.5)
    assert rl.retry_after("k", 2) == pytest.approx(1.0)

@pytest.mark.parametrize("args", [(0, 1), (1, 0), (-1, 5)])
def test_bad_config(args):
    with pytest.raises(ValueError):
        RateLimiter(*args)

def test_cost_above_burst():
    with pytest.raises(ValueError):
        RateLimiter(1, 2).allow("k", 3)
