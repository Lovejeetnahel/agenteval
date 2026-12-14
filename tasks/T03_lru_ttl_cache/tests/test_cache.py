import pytest
from cache import TTLCache

class Clock:
    def __init__(self): self.t = 1000.0
    def __call__(self): return self.t

def test_basic_get_set():
    c = TTLCache(2, 10, Clock())
    c.set("a", 1)
    assert c.get("a") == 1 and c.get("zz", "d") == "d"

def test_lru_eviction_respects_reads():
    c = TTLCache(2, 100, Clock())
    c.set("a", 1); c.set("b", 2)
    c.get("a")
    c.set("c", 3)
    assert c.get("b") is None and c.get("a") == 1 and c.get("c") == 3

def test_overwrite_counts_as_use():
    c = TTLCache(2, 100, Clock())
    c.set("a", 1); c.set("b", 2); c.set("a", 9); c.set("c", 3)
    assert c.get("a") == 9 and c.get("b") is None

def test_ttl_expiry():
    clk = Clock(); c = TTLCache(5, 10, clk)
    c.set("a", 1)
    clk.t += 9.9
    assert c.get("a") == 1
    clk.t += 0.2
    assert c.get("a") is None

def test_len_ignores_expired():
    clk = Clock(); c = TTLCache(5, 10, clk)
    c.set("a", 1); clk.t += 5; c.set("b", 2); clk.t += 6
    assert len(c) == 1

def test_set_refreshes_ttl():
    clk = Clock(); c = TTLCache(5, 10, clk)
    c.set("a", 1); clk.t += 8; c.set("a", 2); clk.t += 8
    assert c.get("a") == 2

def test_bad_capacity():
    with pytest.raises(ValueError):
        TTLCache(0, 10)
