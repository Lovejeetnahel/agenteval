DEFAULTS = {"db": {"host": "localhost", "port": 5432, "pool": {"min": 1, "max": 10}},
            "features": ["search"], "debug": False}


def merge(defaults, override):
    result = defaults
    for key, value in override.items():
        result[key] = value
    return result
