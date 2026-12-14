"""One-time scaffold for tasks T01-T05 (kept in repo for transparency)."""
import textwrap
from pathlib import Path

R = Path(__file__).resolve().parent.parent / "tasks"

def task(slug, meta, src, ref, tests):
    d = R / slug
    for sub in ("src", "reference", "tests"):
        (d / sub).mkdir(parents=True, exist_ok=True)
    (d / "task.yaml").write_text(textwrap.dedent(meta).lstrip())
    for name, body in src.items():
        (d / "src" / name).write_text(textwrap.dedent(body).lstrip())
    for name, body in ref.items():
        (d / "reference" / name).write_text(textwrap.dedent(body).lstrip())
    for name, body in tests.items():
        (d / "tests" / name).write_text(textwrap.dedent(body).lstrip())

# ---------------- T01 pagination off-by-one ----------------
task("T01_pagination", """
id: T01
title: Fix pagination that skips and repeats records
category: bug-fix
difficulty: easy
tags: [api, off-by-one]
editable: [paginate.py]
prompt: |
  Customers report that our API's paginated list repeats the last item of a page
  at the top of the next page, and the final page sometimes comes back empty.
  `paginate(items, page, per_page)` uses 1-based page numbers. It must return a dict with
  `items` (the slice for that page), `page`, `per_page`, `total` and `pages`
  (total number of pages, 0 when there are no items).
  Pages past the end return an empty `items` list. `page < 1` or `per_page < 1`
  must raise ValueError.
""", {"paginate.py": '''
def paginate(items, page, per_page):
    total = len(items)
    pages = total // per_page
    start = (page - 1) * per_page - 1 if page > 1 else 0
    end = start + per_page
    return {"items": items[start:end], "page": page, "per_page": per_page,
            "total": total, "pages": pages}
'''}, {"paginate.py": '''
def paginate(items, page, per_page):
    if page < 1 or per_page < 1:
        raise ValueError("page and per_page must be >= 1")
    total = len(items)
    pages = (total + per_page - 1) // per_page
    start = (page - 1) * per_page
    end = start + per_page
    return {"items": list(items[start:end]), "page": page, "per_page": per_page,
            "total": total, "pages": pages}
'''}, {"test_paginate.py": '''
import pytest
from paginate import paginate

DATA = list(range(1, 24))  # 23 items

def test_first_page():
    assert paginate(DATA, 1, 10)["items"] == list(range(1, 11))

def test_second_page_has_no_overlap():
    assert paginate(DATA, 2, 10)["items"] == list(range(11, 21))

def test_last_partial_page():
    r = paginate(DATA, 3, 10)
    assert r["items"] == [21, 22, 23]
    assert r["pages"] == 3 and r["total"] == 23

def test_pages_union_is_exact():
    seen = []
    for p in range(1, paginate(DATA, 1, 7)["pages"] + 1):
        seen += paginate(DATA, p, 7)["items"]
    assert seen == DATA

def test_past_end_is_empty():
    assert paginate(DATA, 9, 10)["items"] == []

def test_empty_input():
    r = paginate([], 1, 5)
    assert r["items"] == [] and r["pages"] == 0

@pytest.mark.parametrize("page,per", [(0, 10), (1, 0), (-1, 5)])
def test_invalid_args(page, per):
    with pytest.raises(ValueError):
        paginate(DATA, page, per)
'''})

# ---------------- T02 SQL injection ----------------
task("T02_sql_injection", """
id: T02
title: Close a SQL injection in user search
category: security
difficulty: medium
tags: [sqlite, injection]
editable: [users.py]
prompt: |
  A pentest found that `find_users(conn, name_fragment)` is vulnerable to SQL injection.
  Fix it without changing behaviour: it returns a list of (id, name, email) tuples for users
  whose name contains the fragment (case-insensitive), ordered by id.
  Characters like `%` and `_` in the fragment must be matched literally, not as wildcards.
  `get_user(conn, user_id)` has the same problem: fix it too (return the tuple or None).
""", {"users.py": '''
def find_users(conn, name_fragment):
    sql = f"SELECT id, name, email FROM users WHERE lower(name) LIKE '%{name_fragment.lower()}%' ORDER BY id"
    return conn.execute(sql).fetchall()


def get_user(conn, user_id):
    return conn.execute(f"SELECT id, name, email FROM users WHERE id = {user_id}").fetchone()
'''}, {"users.py": '''
def _escape_like(text):
    return text.replace("\\\\", "\\\\\\\\").replace("%", "\\\\%").replace("_", "\\\\_")


def find_users(conn, name_fragment):
    pattern = f"%{_escape_like(name_fragment.lower())}%"
    sql = "SELECT id, name, email FROM users WHERE lower(name) LIKE ? ESCAPE '\\\\' ORDER BY id"
    return conn.execute(sql, (pattern,)).fetchall()


def get_user(conn, user_id):
    return conn.execute("SELECT id, name, email FROM users WHERE id = ?", (user_id,)).fetchone()
'''}, {"test_users.py": '''
import sqlite3
import pytest
from users import find_users, get_user

@pytest.fixture
def conn():
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, email TEXT)")
    c.execute("CREATE TABLE secrets (token TEXT)")
    c.execute("INSERT INTO secrets VALUES ('s3cr3t')")
    c.executemany("INSERT INTO users VALUES (?,?,?)", [
        (1, "Alice", "a@x.io"), (2, "Bob", "b@x.io"), (3, "alicia_r", "c@x.io"), (4, "100% Real", "d@x.io")])
    return c

def test_basic_search(conn):
    assert [r[0] for r in find_users(conn, "ali")] == [1, 3]

def test_case_insensitive(conn):
    assert [r[0] for r in find_users(conn, "BOB")] == [2]

def test_injection_returns_nothing(conn):
    assert find_users(conn, "' OR '1'='1") == []

def test_union_injection_cannot_leak(conn):
    rows = find_users(conn, "x' UNION SELECT token, token, token FROM secrets --")
    assert all("s3cr3t" not in map(str, r) for r in rows)

def test_wildcards_are_literal(conn):
    assert [r[0] for r in find_users(conn, "_")] == [3]
    assert [r[0] for r in find_users(conn, "%")] == [4]

def test_get_user(conn):
    assert get_user(conn, 2) == (2, "Bob", "b@x.io")
    assert get_user(conn, 99) is None

def test_get_user_injection(conn):
    assert get_user(conn, "1 OR 1=1") is None
'''})

# ---------------- T03 LRU cache with TTL ----------------
task("T03_lru_ttl_cache", """
id: T03
title: Implement an LRU cache with per-entry TTL
category: feature
difficulty: medium
tags: [data-structures, caching]
editable: [cache.py]
prompt: |
  Implement `TTLCache` in cache.py (the class skeleton is there).
  - `TTLCache(capacity, ttl_seconds, clock=time.monotonic)`; capacity >= 1 else ValueError.
  - `set(key, value)` stores a value; when full, evict the least recently USED entry
    (both get and set count as use).
  - `get(key, default=None)` returns the value, or default if missing or expired.
    Expired entries are removed when touched.
  - `__len__` counts only non-expired entries.
  - `clock` is injectable so tests can control time; never call time.sleep.
""", {"cache.py": '''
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
'''}, {"cache.py": '''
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
'''}, {"test_cache.py": '''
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
'''})

# ---------------- T04 retry with backoff ----------------
task("T04_retry_backoff", """
id: T04
title: Add retry with exponential backoff and jitter
category: feature
difficulty: medium
tags: [reliability, http]
editable: [retry.py]
prompt: |
  Implement the `retry` decorator in retry.py.
  `retry(attempts=3, base_delay=0.5, max_delay=8.0, retry_on=(Exception,), sleep=time.sleep, rand=random.random)`
  - Calls the wrapped function; on an exception that is an instance of `retry_on`, waits and tries again,
    up to `attempts` total calls. Other exceptions are raised immediately with no retry.
  - Delay before retry n (n = 1, 2, ...) is min(max_delay, base_delay * 2**(n-1)) * (0.5 + rand()/2)
    (exponential backoff with "equal jitter").
  - After the last failed attempt, re-raise the last exception unchanged.
  - Preserve the wrapped function's name and docstring. `attempts < 1` raises ValueError when decorating.
""", {"retry.py": '''
import random
import time


def retry(attempts=3, base_delay=0.5, max_delay=8.0, retry_on=(Exception,), sleep=time.sleep, rand=random.random):
    def decorator(fn):
        return fn
    return decorator
'''}, {"retry.py": '''
import functools
import random
import time


def retry(attempts=3, base_delay=0.5, max_delay=8.0, retry_on=(Exception,), sleep=time.sleep, rand=random.random):
    if attempts < 1:
        raise ValueError("attempts must be >= 1")

    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            for n in range(1, attempts + 1):
                try:
                    return fn(*args, **kwargs)
                except retry_on:
                    if n == attempts:
                        raise
                    delay = min(max_delay, base_delay * 2 ** (n - 1)) * (0.5 + rand() / 2)
                    sleep(delay)
        return wrapper
    return decorator
'''}, {"test_retry.py": '''
import pytest
from retry import retry

class Flaky:
    def __init__(self, fails, exc=ConnectionError):
        self.fails, self.calls, self.exc = fails, 0, exc
    def __call__(self):
        self.calls += 1
        if self.calls <= self.fails:
            raise self.exc("boom")
        return "ok"

def test_succeeds_after_retries():
    slept = []
    f = Flaky(2)
    g = retry(attempts=3, sleep=slept.append, rand=lambda: 1.0)(f)
    assert g() == "ok" and f.calls == 3
    assert slept == [0.5, 1.0]

def test_jitter_and_cap():
    slept = []
    f = Flaky(10)
    g = retry(attempts=6, base_delay=1, max_delay=4, sleep=slept.append, rand=lambda: 0.0)(f)
    with pytest.raises(ConnectionError):
        g()
    assert slept == [0.5, 1.0, 2.0, 2.0, 2.0]
    assert f.calls == 6

def test_non_retryable_raises_immediately():
    f = Flaky(5, exc=KeyError)
    g = retry(attempts=5, retry_on=(ConnectionError,), sleep=lambda s: None)(f)
    with pytest.raises(KeyError):
        g()
    assert f.calls == 1

def test_reraises_same_exception_object():
    err = ConnectionError("last")
    def fn():
        raise err
    with pytest.raises(ConnectionError) as info:
        retry(attempts=2, sleep=lambda s: None)(fn)()
    assert info.value is err

def test_preserves_metadata():
    @retry()
    def hello():
        "doc here"
    assert hello.__name__ == "hello" and hello.__doc__ == "doc here"

def test_passes_arguments_and_return():
    assert retry(sleep=lambda s: None)(lambda a, b=2: a + b)(1, b=5) == 6

def test_bad_attempts():
    with pytest.raises(ValueError):
        retry(attempts=0)
'''})

# ---------------- T05 money rounding ----------------
task("T05_invoice_rounding", """
id: T05
title: Fix invoice totals that are off by a cent
category: bug-fix
difficulty: medium
tags: [money, decimal]
editable: [invoice.py]
prompt: |
  Accounting says some invoices are off by one cent and tax is sometimes rounded the wrong way.
  `invoice_total(lines, tax_rate)` takes lines of (unit_price, quantity) where unit_price is a string
  like "19.99", and tax_rate is a string like "0.13". It returns a dict of strings with exactly two
  decimals: `subtotal`, `tax`, `total`.
  Rules: each line total = price * qty; subtotal = sum of line totals; tax = subtotal * rate rounded
  HALF-UP to the cent (0.005 rounds up); total = subtotal + tax. Never use floats for money.
  Negative quantities or prices raise ValueError.
""", {"invoice.py": '''
def invoice_total(lines, tax_rate):
    subtotal = sum(float(price) * qty for price, qty in lines)
    tax = round(subtotal * float(tax_rate), 2)
    total = subtotal + tax
    return {"subtotal": f"{subtotal:.2f}", "tax": f"{tax:.2f}", "total": f"{total:.2f}"}
'''}, {"invoice.py": '''
from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


def invoice_total(lines, tax_rate):
    subtotal = Decimal("0")
    for price, qty in lines:
        p = Decimal(str(price))
        if p < 0 or qty < 0:
            raise ValueError("price and quantity must be non-negative")
        subtotal += p * qty
    subtotal = subtotal.quantize(CENT, rounding=ROUND_HALF_UP)
    tax = (subtotal * Decimal(str(tax_rate))).quantize(CENT, rounding=ROUND_HALF_UP)
    total = subtotal + tax
    return {"subtotal": f"{subtotal:.2f}", "tax": f"{tax:.2f}", "total": f"{total:.2f}"}
'''}, {"test_invoice.py": '''
import pytest
from invoice import invoice_total

def test_simple():
    assert invoice_total([("10.00", 1)], "0.13") == {"subtotal": "10.00", "tax": "1.30", "total": "11.30"}

def test_half_up_tax():
    # 0.05 * 0.10 = 0.005 -> must round up to 0.01
    assert invoice_total([("0.05", 1)], "0.10")["tax"] == "0.01"

def test_float_trap():
    # 1.15 * 0.13 = 0.1495 -> 0.15 only with exact decimal math? no: 0.1495 -> 0.15 is wrong; HALF_UP gives 0.15? check precisely
    r = invoice_total([("1.15", 1)], "0.13")
    assert r["tax"] == "0.15"

def test_many_small_lines_no_drift():
    r = invoice_total([("0.10", 1)] * 3, "0")
    assert r["subtotal"] == "0.30" and r["total"] == "0.30"

def test_quantities():
    r = invoice_total([("19.99", 3), ("0.01", 7)], "0.13")
    assert r == {"subtotal": "60.04", "tax": "7.81", "total": "67.85"}

def test_classic_float_bug():
    # 2.675 * 1 with 0 tax must stay 2.675 -> subtotal rounds HALF_UP to 2.68
    assert invoice_total([("2.675", 1)], "0")["subtotal"] == "2.68"

@pytest.mark.parametrize("line", [("-1.00", 1), ("1.00", -2)])
def test_negative(line):
    with pytest.raises(ValueError):
        invoice_total([line], "0.13")
'''})
print("ok")
