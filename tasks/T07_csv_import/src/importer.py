def parse_contacts(text):
    lines = text.split("\n")
    header = lines[0].split(",")
    out = []
    for line in lines[1:]:
        values = line.split(",")
        out.append(dict(zip(header, values)))
    return out
