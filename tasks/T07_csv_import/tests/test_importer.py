import pytest
from importer import parse_contacts

def test_simple():
    assert parse_contacts("name,email,company\nAda,ADA@x.io,Acme\n") == [
        {"name": "Ada", "email": "ada@x.io", "company": "Acme"}]

def test_quoted_comma():
    r = parse_contacts('name,email,company\n"Smith, John",j@x.io,"Big, Co"\n')
    assert r == [{"name": "Smith, John", "email": "j@x.io", "company": "Big, Co"}]

def test_escaped_quotes():
    r = parse_contacts('name,email,company\n"The ""Rock""",r@x.io,WWE\n')
    assert r[0]["name"] == 'The "Rock"'

def test_blank_lines_and_crlf():
    r = parse_contacts("name,email,company\r\nA,a@x.io,X\r\n\r\nB,b@x.io,Y\r\n")
    assert [c["name"] for c in r] == ["A", "B"]

def test_whitespace_stripped():
    assert parse_contacts("name,email,company\n  Ann ,  a@x.io , Co \n")[0] == {
        "name": "Ann", "email": "a@x.io", "company": "Co"}

def test_missing_email_reports_line():
    with pytest.raises(ValueError, match="3"):
        parse_contacts("name,email,company\nA,a@x.io,X\nB,,Y\n")
