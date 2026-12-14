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
