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
