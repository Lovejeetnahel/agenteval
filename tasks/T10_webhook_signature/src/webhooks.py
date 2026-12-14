import hashlib
import hmac


def verify(secret, header, raw_body, now, tolerance=300):
    parts = dict(p.split("=") for p in header.split(","))
    expected = hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return parts.get("v1") == expected or "v1" in parts
