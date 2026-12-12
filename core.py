"""Extraction (Gemini) + Pydantic schema + rule-based validation."""
import io, json, os, re
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
TOL = 0.01


class LineItem(BaseModel):
    description: str
    quantity: Optional[float] = None
    unit_price: Optional[float] = None
    amount: float


class Invoice(BaseModel):
    vendor: Optional[str] = None
    invoice_number: Optional[str] = None
    date: Optional[str] = None  # YYYY-MM-DD
    line_items: list[LineItem] = Field(default_factory=list)
    tax: Optional[float] = None
    total: Optional[float] = None


PROMPT = (
    "You extract structured data from invoices and receipts.\n"
    "Return ONLY a JSON object (no markdown) matching this JSON schema:\n"
    + json.dumps(Invoice.model_json_schema())
    + "\nRules:\n"
    "- date must be ISO format YYYY-MM-DD, whatever format the document uses.\n"
    "- All amounts are plain numbers: no currency symbols, no thousands separators.\n"
    "- line_items: one entry per purchased item; amount is the line total. Do NOT include tax, subtotal or total as items.\n"
    "- tax is the total tax/VAT amount. total is the final amount due EXACTLY as printed; never recompute or correct it.\n"
    "- If a field is not present, use null (empty list for line_items).\n"
)


def pdf_text(data: bytes) -> str:
    import pdfplumber
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        return "\n".join((p.extract_text() or "") for p in pdf.pages)


def extract(data: bytes = None, mime: str = None, text: str = None) -> Invoice:
    from google import genai
    from google.genai import types

    key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    client = genai.Client(api_key=key)
    parts = [PROMPT]
    if text:
        parts.append("INVOICE TEXT:\n" + text)
    elif mime == "application/pdf":
        t = pdf_text(data)  # parsed locally first
        if len(t.strip()) > 30:
            parts.append("INVOICE TEXT:\n" + t)
        else:  # scanned PDF -> let Gemini read it visually
            parts.append(types.Part.from_bytes(data=data, mime_type=mime))
    else:
        parts.append(types.Part.from_bytes(data=data, mime_type=mime))
    resp = client.models.generate_content(
        model=MODEL,
        contents=parts,
        config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0),
    )
    raw = re.sub(r"^```(?:json)?|```$", "", resp.text.strip()).strip()
    return Invoice.model_validate_json(raw)  # Pydantic validation


def validate(inv: Invoice):
    """Returns (critical_issues, warnings, confidence)."""
    crit, warn = [], []
    for f in ("vendor", "invoice_number", "date", "total"):
        if not getattr(inv, f):
            crit.append(f"Missing field: {f}")
    if not inv.line_items:
        crit.append("No line items found")
    if inv.date:
        try:
            datetime.strptime(inv.date, "%Y-%m-%d")
        except ValueError:
            crit.append(f"Date '{inv.date}' is not YYYY-MM-DD")
    if inv.tax is None:
        warn.append("Tax not found (assumed 0)")
    if inv.total is not None and inv.line_items:
        s = round(sum(i.amount for i in inv.line_items), 2)
        calc = s + (inv.tax or 0)
        if abs(calc - inv.total) > TOL:
            crit.append(f"Mismatch: items plus tax = {calc:.2f}, total reads {inv.total:.2f}")
    for i in inv.line_items:
        if i.quantity is not None and i.unit_price is not None and abs(i.quantity * i.unit_price - i.amount) > TOL:
            warn.append(f"Line '{i.description}': qty x price = {i.quantity * i.unit_price:.2f}, amount reads {i.amount:.2f}")
    conf = "low" if crit else ("medium" if warn else "high")
    return crit, warn, conf


def to_rows(inv: Invoice):
    """Flat rows for CSV: one row per line item, header fields repeated."""
    base = dict(vendor=inv.vendor, invoice_number=inv.invoice_number, date=inv.date)
    tail = dict(tax=inv.tax, total=inv.total)
    items = inv.line_items or [None]
    return [
        {**base,
         "description": i.description if i else None,
         "quantity": i.quantity if i else None,
         "unit_price": i.unit_price if i else None,
         "amount": i.amount if i else None, **tail}
        for i in items
    ]
