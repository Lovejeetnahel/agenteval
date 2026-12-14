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
