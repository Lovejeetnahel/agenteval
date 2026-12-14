def invoice_total(lines, tax_rate):
    subtotal = sum(float(price) * qty for price, qty in lines)
    tax = round(subtotal * float(tax_rate), 2)
    total = subtotal + tax
    return {"subtotal": f"{subtotal:.2f}", "tax": f"{tax:.2f}", "total": f"{total:.2f}"}
