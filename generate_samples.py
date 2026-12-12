"""Generates 15 sample invoice PDFs (5 layouts, mixed date formats) + ground_truth.json.
3 invoices have deliberately wrong totals."""
import json, os, random
from datetime import date
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

random.seed(7)
os.makedirs("samples", exist_ok=True)
VENDORS = ["ACME Supplies", "Northwind Traders", "Globex Corp", "Initech Ltd", "Umbrella Logistics",
           "Stark Components", "Wayne Hardware", "Hooli Office Goods", "Soylent Foods", "Vandelay Imports",
           "Wonka Confections", "Pied Piper Cloud", "Cyberdyne Parts", "Oscorp Labs", "Tyrell Electronics"]
ITEMS = [("Widgets", 10.0), ("Cables", 7.5), ("Printer paper", 4.25), ("USB hubs", 18.9), ("Toner cartridge", 62.0),
         ("Desk lamp", 24.5), ("Notebook", 3.2), ("Keyboard", 35.0), ("Monitor stand", 41.75), ("Labels", 5.4)]
NUMBERS = ["INV-{}", "{}", "2026/{}", "#A-{}", "BL{}"]
DATE_FMTS = ["%Y-%m-%d", "%d %b %Y", "%m/%d/%Y", "%B %d, %Y", "%d.%m.%Y"]
ERR = {4, 9, 13}
f2 = lambda x: f"{x:,.2f}"


def L_classic(c, inv, d):
    W, H = A4
    c.setFont("Helvetica-Bold", 22); c.drawString(50, H - 60, inv["vendor"])
    c.setFont("Helvetica", 10)
    c.drawString(50, H - 85, f"Invoice No: {inv['invoice_number']}"); c.drawString(50, H - 100, f"Date: {d}")
    y = H - 150; c.setFont("Helvetica-Bold", 10)
    for x, t in ((50, "Description"), (300, "Qty"), (370, "Unit Price"), (480, "Amount")):
        c.drawString(x, y, t)
    c.line(50, y - 4, 540, y - 4); c.setFont("Helvetica", 10); y -= 22
    for r in inv["line_items"]:
        c.drawString(50, y, r["description"]); c.drawString(300, y, str(r["quantity"]))
        c.drawString(370, y, f2(r["unit_price"])); c.drawRightString(540, y, f2(r["amount"])); y -= 18
    y -= 10; c.drawRightString(440, y, "Tax:"); c.drawRightString(540, y, f2(inv["tax"])); y -= 18
    c.setFont("Helvetica-Bold", 11); c.drawRightString(440, y, "Total:"); c.drawRightString(540, y, f2(inv["total"]))


def L_bar(c, inv, d):
    W, H = A4
    c.setFillColorRGB(0.1, 0.25, 0.55); c.rect(0, H - 90, W, 90, fill=1, stroke=0)
    c.setFillColorRGB(1, 1, 1); c.setFont("Helvetica-Bold", 20); c.drawString(40, H - 55, inv["vendor"])
    c.setFont("Helvetica", 16); c.drawRightString(W - 40, H - 55, "INVOICE")
    c.setFillColorRGB(0, 0, 0); c.setFont("Helvetica", 10)
    c.drawRightString(W - 40, H - 115, f"Ref # {inv['invoice_number']}"); c.drawRightString(W - 40, H - 130, f"Issued: {d}")
    y = H - 180; c.setFont("Helvetica-Bold", 10)
    for x, t in ((40, "Qty"), (90, "Item"), (380, "Rate"), (500, "Total")):
        c.drawString(x, y, t)
    c.setFont("Helvetica", 10); y -= 20
    for r in inv["line_items"]:
        c.drawString(40, y, str(r["quantity"])); c.drawString(90, y, r["description"])
        c.drawString(380, y, "$" + f2(r["unit_price"])); c.drawString(500, y, "$" + f2(r["amount"])); y -= 18
    y -= 15; c.drawString(380, y, "Sales tax"); c.drawString(500, y, "$" + f2(inv["tax"])); y -= 20
    c.setFont("Helvetica-Bold", 12); c.drawString(380, y, "TOTAL"); c.drawString(500, y, "$" + f2(inv["total"]))


def L_text(c, inv, d):
    W, H = A4
    c.setFont("Helvetica-Bold", 14); c.drawString(60, H - 70, inv["vendor"])
    c.setFont("Helvetica", 11); y = H - 95
    for line in (f"Invoice {inv['invoice_number']}", f"Date {d}"):
        c.drawString(60, y, line); y -= 16
    y -= 20
    for r in inv["line_items"]:
        c.drawString(60, y, f"{r['description']} x {r['quantity']}"); c.drawRightString(400, y, f2(r["amount"])); y -= 16
    y -= 10; c.drawString(60, y, "Tax"); c.drawRightString(400, y, f2(inv["tax"])); y -= 24
    c.setFont("Helvetica-Bold", 11); c.drawString(60, y, "Total"); c.drawRightString(400, y, f2(inv["total"]))


def L_receipt(c, inv, d):
    W, H = 226, 500
    c.setFont("Courier-Bold", 11); c.drawCentredString(W / 2, H - 30, inv["vendor"].upper())
    c.setFont("Courier", 8); c.drawCentredString(W / 2, H - 46, f"Receipt {inv['invoice_number']}"); c.drawCentredString(W / 2, H - 58, d)
    y = H - 85
    for r in inv["line_items"]:
        c.drawString(10, y, f"{r['description'][:14]} {r['quantity']}x{f2(r['unit_price'])}"); c.drawRightString(W - 10, y, f2(r["amount"])); y -= 13
    c.line(10, y, W - 10, y); y -= 14
    c.drawString(10, y, "TAX"); c.drawRightString(W - 10, y, f2(inv["tax"])); y -= 14
    c.setFont("Courier-Bold", 10); c.drawString(10, y, "TOTAL DUE"); c.drawRightString(W - 10, y, f2(inv["total"]))


def L_bill(c, inv, d):
    W, H = A4
    c.setFont("Helvetica-Bold", 18); c.drawString(50, H - 60, "BILL")
    c.setFont("Helvetica", 10); c.rect(50, H - 140, 220, 55)
    c.drawString(58, H - 98, "BILL FROM"); c.setFont("Helvetica-Bold", 11); c.drawString(58, H - 116, inv["vendor"])
    c.setFont("Helvetica", 10); c.drawString(330, H - 95, f"Bill No.: {inv['invoice_number']}"); c.drawString(330, H - 110, f"Invoice Date: {d}")
    y = H - 190; c.setFont("Helvetica-Bold", 10); c.drawString(50, y, "Details"); c.drawRightString(540, y, "Price")
    c.setFont("Helvetica", 10); y -= 20
    for r in inv["line_items"]:
        c.drawString(50, y, f"{r['description']} ({r['quantity']} @ {f2(r['unit_price'])})"); c.drawRightString(540, y, f2(r["amount"])); y -= 18
    sub = round(sum(r["amount"] for r in inv["line_items"]), 2)
    y -= 10; c.drawString(380, y, "Subtotal"); c.drawRightString(540, y, f2(sub)); y -= 16
    c.drawString(380, y, "VAT"); c.drawRightString(540, y, f2(inv["tax"])); y -= 20
    c.setFont("Helvetica-Bold", 12); c.drawString(380, y, "Amount Due"); c.drawRightString(540, y, f2(inv["total"]))


LAYOUTS = [(L_classic, A4), (L_bar, A4), (L_text, A4), (L_receipt, (226, 500)), (L_bill, A4)]
truth = {}
for i in range(15):
    items = []
    for name, price in random.sample(ITEMS, random.randint(2, 5)):
        q = random.randint(1, 6)
        items.append(dict(description=name, quantity=q, unit_price=price, amount=round(q * price, 2)))
    sub = round(sum(x["amount"] for x in items), 2)
    tax = round(sub * random.choice([0.05, 0.08, 0.1, 0.18]), 2)
    total = round(sub + tax, 2)
    has_err = i in ERR
    if has_err:
        total = round(total + random.choice([-12.5, 8.0, 25.75]), 2)
    d = date(2026, random.randint(1, 11), random.randint(13, 28))
    inv = dict(vendor=VENDORS[i], invoice_number=random.choice(NUMBERS).format(random.randint(1000, 9999)),
               date=d.isoformat(), line_items=items, tax=tax, total=total, has_error=has_err)
    fn = f"invoice_{i + 1:02d}.pdf"
    func, size = LAYOUTS[i % 5]
    c = canvas.Canvas(f"samples/{fn}", pagesize=size)
    func(c, inv, d.strftime(DATE_FMTS[i % 5])); c.save()
    truth[fn] = inv
json.dump(truth, open("samples/ground_truth.json", "w"), indent=1)
print("Generated 15 invoices;", len(ERR), "with wrong totals")
