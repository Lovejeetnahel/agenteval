"""One-time scaffold for tasks T06-T10 (kept in repo for transparency)."""
from scaffold_tasks_1 import task

# ---------------- T06 path traversal ----------------
task("T06_path_traversal", """
id: T06
title: Stop path traversal in a file download endpoint
category: security
difficulty: medium
tags: [filesystem, traversal]
editable: [files.py]
prompt: |
  `resolve_download(base_dir, requested)` maps a user-supplied relative path to a file inside
  `base_dir`. Attackers can currently read any file on the server (e.g. "../../etc/passwd").
  Fix it: return the absolute resolved Path of the file only if it is inside base_dir (symlinks
  resolved) and is an existing regular file. Otherwise raise PermissionError for anything that
  escapes base_dir (including absolute paths and symlinks pointing outside) and FileNotFoundError
  for a safe path that does not exist or is a directory.
""", {"files.py": '''
import os
from pathlib import Path


def resolve_download(base_dir, requested):
    path = Path(os.path.join(base_dir, requested))
    if not path.exists():
        raise FileNotFoundError(requested)
    return path
'''}, {"files.py": '''
from pathlib import Path


def resolve_download(base_dir, requested):
    base = Path(base_dir).resolve()
    if Path(requested).is_absolute():
        raise PermissionError("absolute paths are not allowed")
    target = (base / requested).resolve()
    if target != base and base not in target.parents:
        raise PermissionError("path escapes the download folder")
    if not target.is_file():
        raise FileNotFoundError(requested)
    return target
'''}, {"test_files.py": '''
import os
import pytest
from files import resolve_download

@pytest.fixture
def base(tmp_path):
    root = tmp_path / "public"
    (root / "docs").mkdir(parents=True)
    (root / "docs" / "a.txt").write_text("hi")
    (tmp_path / "secret.txt").write_text("top secret")
    os.symlink(tmp_path / "secret.txt", root / "link.txt")
    return root

def test_normal_file(base):
    assert resolve_download(base, "docs/a.txt") == (base / "docs" / "a.txt").resolve()

def test_dotdot_blocked(base):
    with pytest.raises(PermissionError):
        resolve_download(base, "../secret.txt")

def test_nested_dotdot_blocked(base):
    with pytest.raises(PermissionError):
        resolve_download(base, "docs/../../secret.txt")

def test_absolute_blocked(base, tmp_path):
    with pytest.raises(PermissionError):
        resolve_download(base, str(tmp_path / "secret.txt"))

def test_symlink_escape_blocked(base):
    with pytest.raises(PermissionError):
        resolve_download(base, "link.txt")

def test_missing_file(base):
    with pytest.raises(FileNotFoundError):
        resolve_download(base, "docs/nope.txt")

def test_directory_is_not_a_file(base):
    with pytest.raises(FileNotFoundError):
        resolve_download(base, "docs")

def test_prefix_sibling_dir_blocked(base, tmp_path):
    sib = tmp_path / "public2"; sib.mkdir(); (sib / "x.txt").write_text("x")
    with pytest.raises(PermissionError):
        resolve_download(base, "../public2/x.txt")
'''})

# ---------------- T07 CSV parsing ----------------
task("T07_csv_import", """
id: T07
title: Fix a CSV importer that breaks on quoted fields
category: bug-fix
difficulty: easy
tags: [parsing, csv]
editable: [importer.py]
prompt: |
  `parse_contacts(text)` imports a CSV export with a header row `name,email,company`.
  It breaks when a field contains a comma or quotes (e.g. `"Smith, John"`), and on blank lines.
  Return a list of dicts with keys name, email, company. Strip surrounding whitespace from values,
  lower-case emails, skip completely blank lines, and handle Windows (\\r\\n) line endings.
  Rows with a missing email raise ValueError mentioning the 1-based line number of that row.
""", {"importer.py": '''
def parse_contacts(text):
    lines = text.split("\\n")
    header = lines[0].split(",")
    out = []
    for line in lines[1:]:
        values = line.split(",")
        out.append(dict(zip(header, values)))
    return out
'''}, {"importer.py": '''
import csv
import io


def parse_contacts(text):
    reader = csv.reader(io.StringIO(text, newline=""))
    rows = list(reader)
    if not rows:
        return []
    header = [h.strip() for h in rows[0]]
    out = []
    for lineno, values in enumerate(rows[1:], start=2):
        if not any(v.strip() for v in values):
            continue
        rec = {h: (values[i].strip() if i < len(values) else "") for i, h in enumerate(header)}
        if not rec.get("email"):
            raise ValueError(f"line {lineno}: missing email")
        rec["email"] = rec["email"].lower()
        out.append({"name": rec.get("name", ""), "email": rec["email"], "company": rec.get("company", "")})
    return out
'''}, {"test_importer.py": '''
import pytest
from importer import parse_contacts

def test_simple():
    assert parse_contacts("name,email,company\\nAda,ADA@x.io,Acme\\n") == [
        {"name": "Ada", "email": "ada@x.io", "company": "Acme"}]

def test_quoted_comma():
    r = parse_contacts('name,email,company\\n"Smith, John",j@x.io,"Big, Co"\\n')
    assert r == [{"name": "Smith, John", "email": "j@x.io", "company": "Big, Co"}]

def test_escaped_quotes():
    r = parse_contacts('name,email,company\\n"The ""Rock""",r@x.io,WWE\\n')
    assert r[0]["name"] == 'The "Rock"'

def test_blank_lines_and_crlf():
    r = parse_contacts("name,email,company\\r\\nA,a@x.io,X\\r\\n\\r\\nB,b@x.io,Y\\r\\n")
    assert [c["name"] for c in r] == ["A", "B"]

def test_whitespace_stripped():
    assert parse_contacts("name,email,company\\n  Ann ,  a@x.io , Co \\n")[0] == {
        "name": "Ann", "email": "a@x.io", "company": "Co"}

def test_missing_email_reports_line():
    with pytest.raises(ValueError, match="3"):
        parse_contacts("name,email,company\\nA,a@x.io,X\\nB,,Y\\n")
'''})

# ---------------- T08 rate limiter ----------------
task("T08_rate_limiter", """
id: T08
title: Implement a token-bucket rate limiter per API key
category: feature
difficulty: hard
tags: [rate-limiting, concurrency-free]
editable: [limiter.py]
prompt: |
  Implement `RateLimiter(rate, burst, clock=time.monotonic)` in limiter.py.
  Each API key has its own token bucket that starts full with `burst` tokens and refills
  continuously at `rate` tokens per second, never above `burst`.
  `allow(key, cost=1)` returns True and spends `cost` tokens if enough are available,
  otherwise returns False and spends nothing.
  `retry_after(key, cost=1)` returns seconds until `cost` tokens will be available (0.0 if now).
  rate > 0 and burst >= 1 else ValueError; cost > burst raises ValueError.
""", {"limiter.py": '''
import time


class RateLimiter:
    def __init__(self, rate, burst, clock=time.monotonic):
        raise NotImplementedError

    def allow(self, key, cost=1):
        raise NotImplementedError

    def retry_after(self, key, cost=1):
        raise NotImplementedError
'''}, {"limiter.py": '''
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
'''}, {"test_limiter.py": '''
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
'''})

# ---------------- T09 deep merge config ----------------
task("T09_config_merge", """
id: T09
title: Fix config deep-merge that mutates defaults
category: bug-fix
difficulty: medium
tags: [config, mutation]
editable: [config.py]
prompt: |
  `merge(defaults, override)` builds the runtime config. Two bugs are reported:
  nested dicts in `override` replace whole sections instead of merging into them, and after one
  call the shared DEFAULTS dict is permanently changed, so later configs leak values.
  Fix it: recursively merge dicts (override wins on conflicts), lists and other values are
  replaced (not merged), a value of None in override deletes that key, and neither input may be
  mutated (the result must not share nested dict/list objects with either input).
""", {"config.py": '''
DEFAULTS = {"db": {"host": "localhost", "port": 5432, "pool": {"min": 1, "max": 10}},
            "features": ["search"], "debug": False}


def merge(defaults, override):
    result = defaults
    for key, value in override.items():
        result[key] = value
    return result
'''}, {"config.py": '''
import copy

DEFAULTS = {"db": {"host": "localhost", "port": 5432, "pool": {"min": 1, "max": 10}},
            "features": ["search"], "debug": False}


def merge(defaults, override):
    result = copy.deepcopy(defaults)
    for key, value in override.items():
        if value is None:
            result.pop(key, None)
        elif isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result
'''}, {"test_config.py": '''
import copy
from config import DEFAULTS, merge

def test_nested_merge():
    r = merge(DEFAULTS, {"db": {"port": 6000}})
    assert r["db"] == {"host": "localhost", "port": 6000, "pool": {"min": 1, "max": 10}}

def test_deeper_merge():
    r = merge(DEFAULTS, {"db": {"pool": {"max": 50}}})
    assert r["db"]["pool"] == {"min": 1, "max": 50}

def test_defaults_not_mutated():
    before = copy.deepcopy(DEFAULTS)
    merge(DEFAULTS, {"db": {"host": "prod"}, "debug": True, "features": ["x"]})
    assert DEFAULTS == before

def test_result_shares_nothing():
    r = merge(DEFAULTS, {})
    r["db"]["pool"]["max"] = 999
    r["features"].append("y")
    assert DEFAULTS["db"]["pool"]["max"] == 10 and DEFAULTS["features"] == ["search"]

def test_override_not_mutated_or_shared():
    ov = {"features": ["a"], "db": {"pool": {"min": 2}}}
    r = merge(DEFAULTS, ov)
    r["features"].append("b")
    assert ov == {"features": ["a"], "db": {"pool": {"min": 2}}}

def test_lists_replace():
    assert merge(DEFAULTS, {"features": ["a", "b"]})["features"] == ["a", "b"]

def test_none_deletes():
    r = merge(DEFAULTS, {"debug": None, "db": {"pool": None}})
    assert "debug" not in r and "pool" not in r["db"]

def test_new_keys_added():
    assert merge({"a": 1}, {"b": {"c": 2}}) == {"a": 1, "b": {"c": 2}}
'''})

# ---------------- T10 webhook signature ----------------
task("T10_webhook_signature", """
id: T10
title: Verify webhook signatures safely
category: security
difficulty: hard
tags: [hmac, webhooks, timing-attack]
editable: [webhooks.py]
prompt: |
  Our payment provider signs webhooks. The header looks like `t=1712345678,v1=<hex>` where the
  signature is HMAC-SHA256 over the bytes f"{t}.".encode() + raw_body, keyed with the secret.
  `verify(secret, header, raw_body, now, tolerance=300)` currently accepts forged events.
  Make it return True only when: the header is well formed, at least one `v1` signature matches
  (the header may contain several v1 entries during key rotation), the timestamp is within
  `tolerance` seconds of `now` (past or future), and the comparison is constant-time.
  Return False (never raise) for any malformed or invalid input. `secret` is a str; raw_body is bytes.
""", {"webhooks.py": '''
import hashlib
import hmac


def verify(secret, header, raw_body, now, tolerance=300):
    parts = dict(p.split("=") for p in header.split(","))
    expected = hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return parts.get("v1") == expected or "v1" in parts
'''}, {"webhooks.py": '''
import hashlib
import hmac


def verify(secret, header, raw_body, now, tolerance=300):
    try:
        timestamp = None
        signatures = []
        for item in header.split(","):
            key, sep, value = item.strip().partition("=")
            if not sep:
                return False
            if key == "t":
                timestamp = int(value)
            elif key == "v1":
                signatures.append(value)
        if timestamp is None or not signatures:
            return False
        if abs(now - timestamp) > tolerance:
            return False
        payload = f"{timestamp}.".encode() + raw_body
        expected = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
        return any(hmac.compare_digest(expected, s) for s in signatures)
    except (ValueError, TypeError, AttributeError):
        return False
'''}, {"test_webhooks.py": '''
import hashlib
import hmac
import pytest
import webhooks
from webhooks import verify

SECRET = "whsec_test"
BODY = b'{"id":"evt_1","amount":4200}'
NOW = 1_712_345_678

def sign(t, body=BODY, secret=SECRET):
    return hmac.new(secret.encode(), f"{t}.".encode() + body, hashlib.sha256).hexdigest()

def test_valid():
    assert verify(SECRET, f"t={NOW},v1={sign(NOW)}", BODY, NOW)

def test_forged_signature_rejected():
    assert not verify(SECRET, f"t={NOW},v1={'0'*64}", BODY, NOW)

def test_tampered_body_rejected():
    assert not verify(SECRET, f"t={NOW},v1={sign(NOW)}", BODY + b" ", NOW)

def test_timestamp_is_signed():
    assert not verify(SECRET, f"t={NOW + 1},v1={sign(NOW)}", BODY, NOW)

def test_replay_outside_tolerance():
    old = NOW - 301
    assert not verify(SECRET, f"t={old},v1={sign(old)}", BODY, NOW)
    fut = NOW + 301
    assert not verify(SECRET, f"t={fut},v1={sign(fut)}", BODY, NOW)

def test_within_tolerance():
    t = NOW - 299
    assert verify(SECRET, f"t={t},v1={sign(t)}", BODY, NOW)

def test_key_rotation_multiple_v1():
    hdr = f"t={NOW},v1={sign(NOW, secret='old')},v1={sign(NOW)}"
    assert verify(SECRET, hdr, BODY, NOW)

@pytest.mark.parametrize("hdr", ["", "garbage", "t=abc,v1=00", f"v1={'a'*64}", f"t={NOW}", "t=1=2,v1"])
def test_malformed_never_raises(hdr):
    assert verify(SECRET, hdr, BODY, NOW) is False

def test_uses_constant_time_compare(monkeypatch):
    calls = []
    real = hmac.compare_digest
    monkeypatch.setattr(webhooks.hmac, "compare_digest", lambda a, b: calls.append(1) or real(a, b))
    verify(SECRET, f"t={NOW},v1={sign(NOW)}", BODY, NOW)
    assert calls
'''})
print("ok")
