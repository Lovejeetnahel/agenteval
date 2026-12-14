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
