import pytest
from invoice import invoice_total

def test_simple():
    assert invoice_total([("10.00", 1)], "0.13") == {"subtotal": "10.00", "tax": "1.30", "total": "11.30"}

def test_half_up_tax():
    # 0.05 * 0.10 = 0.005 -> must round up to 0.01
    assert invoice_total([("0.05", 1)], "0.10")["tax"] == "0.01"

def test_float_trap():
    # 1.15 * 0.13 = 0.1495 -> 0.15 only with exact decimal math? no: 0.1495 -> 0.15 is wrong; HALF_UP gives 0.15? check precisely
    r = invoice_total([("1.15", 1)], "0.13")
    assert r["tax"] == "0.15"

def test_many_small_lines_no_drift():
    r = invoice_total([("0.10", 1)] * 3, "0")
    assert r["subtotal"] == "0.30" and r["total"] == "0.30"

def test_quantities():
    r = invoice_total([("19.99", 3), ("0.01", 7)], "0.13")
    assert r == {"subtotal": "60.04", "tax": "7.81", "total": "67.85"}

def test_classic_float_bug():
    # 2.675 * 1 with 0 tax must stay 2.675 -> subtotal rounds HALF_UP to 2.68
    assert invoice_total([("2.675", 1)], "0")["subtotal"] == "2.68"

@pytest.mark.parametrize("line", [("-1.00", 1), ("1.00", -2)])
def test_negative(line):
    with pytest.raises(ValueError):
        invoice_total([line], "0.13")
