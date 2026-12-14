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
