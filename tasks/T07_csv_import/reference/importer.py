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
