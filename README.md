# Invoice Data Extractor

Invoice-to-JSON extraction tool with rule-based validation that flags inconsistent totals.
**Result: 100% field-level accuracy across 15 invoices / 5 layouts; 3/3 deliberately wrong totals flagged, 0 false alarms.**

Live app: https://invoice-extractor-bmoipjy2jgxnzjsnshthcp.streamlit.app

## Problem
Accounts-payable teams still key in invoice data by hand. This tool turns messy PDFs, images or pasted text into validated structured data and flags suspicious invoices for human review.

## How it works
1. **Input:** PDF / PNG / JPG upload or pasted text. PDFs are parsed locally with `pdfplumber`; scanned PDFs and images go to Gemini directly.
2. **Extraction:** Gemini with a fixed JSON schema in the prompt; the output is validated with Pydantic (`Invoice`, `LineItem`).
3. **Validation (`core.py`):** items + tax = total, date is YYYY-MM-DD, missing fields, qty x price = amount. Confidence = HIGH / MEDIUM / LOW depending on failed checks.
4. **Frontend (Streamlit):** original beside extracted fields, editable fields and line items, live re-validation, CSV export.

## Run locally
```
pip install -r requirements.txt
export GOOGLE_API_KEY=your_key
python generate_samples.py
python evaluate.py
streamlit run app.py
```

## Evaluation
15 generated invoices, 5 layouts (classic table, colour header, plain text, thermal receipt, bill) and 5 date formats; 3 have deliberately wrong totals.

| Field | Accuracy |
|---|---|
| vendor | 100% |
| invoice_number | 100% |
| date | 100% |
| line_items | 100% |
| tax | 100% |
| total | 100% |

Overall: 100% (90/90 fields). Wrong totals caught: 3/3. False alarms: 0.

## Limitations
- Evaluated on synthetic, clean, text-based invoices, so real-world scans and photos will likely score lower.
- Single currency; the validator catches arithmetic and format errors, not a wrong vendor name.
- Depends on the Gemini model (gemini-3.5-flash-lite).
