from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


def invoice_total(lines, tax_rate):
    subtotal = Decimal("0")
    for price, qty in lines:
        p = Decimal(str(price))
        if p < 0 or qty < 0:
            raise ValueError("price and quantity must be non-negative")
        subtotal += p * qty
    subtotal = subtotal.quantize(CENT, rounding=ROUND_HALF_UP)
    tax = (subtotal * Decimal(str(tax_rate))).quantize(CENT, rounding=ROUND_HALF_UP)
    total = subtotal + tax
    return {"subtotal": f"{subtotal:.2f}", "tax": f"{tax:.2f}", "total": f"{total:.2f}"}
