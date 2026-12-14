import pytest
from paginate import paginate

DATA = list(range(1, 24))  # 23 items

def test_first_page():
    assert paginate(DATA, 1, 10)["items"] == list(range(1, 11))

def test_second_page_has_no_overlap():
    assert paginate(DATA, 2, 10)["items"] == list(range(11, 21))

def test_last_partial_page():
    r = paginate(DATA, 3, 10)
    assert r["items"] == [21, 22, 23]
    assert r["pages"] == 3 and r["total"] == 23

def test_pages_union_is_exact():
    seen = []
    for p in range(1, paginate(DATA, 1, 7)["pages"] + 1):
        seen += paginate(DATA, p, 7)["items"]
    assert seen == DATA

def test_past_end_is_empty():
    assert paginate(DATA, 9, 10)["items"] == []

def test_empty_input():
    r = paginate([], 1, 5)
    assert r["items"] == [] and r["pages"] == 0

@pytest.mark.parametrize("page,per", [(0, 10), (1, 0), (-1, 5)])
def test_invalid_args(page, per):
    with pytest.raises(ValueError):
        paginate(DATA, page, per)
