# Invoice Data Extractor

Invoice-to-JSON extraction tool with rule-based validation that flags inconsistent totals.
**Result: XX% field-level accuracy across 15 invoices / 5 layouts** (fill in from `python evaluate.py`).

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
python generate_samples.py   # creates 15 sample invoices + ground truth
python evaluate.py           # field-level accuracy
streamlit run app.py
```

## Evaluation
15 generated invoices, 5 layouts (classic table, colour header, plain text, thermal receipt, bill) and 5 date formats; 3 have deliberately wrong totals.

| Field | Accuracy |
|---|---|
| vendor | XX% |
| invoice_number | XX% |
| date | XX% |
| line_items | XX% |
| tax | XX% |
| total | XX% |

Wrong totals caught: X/3. False alarms: X.

## Limitations
- Synthetic invoices, so real-world scans may score lower.
- Single currency, single-page focus.
- Accuracy depends on the LLM; the validator only catches arithmetic and format errors, not a wrong vendor name.

## Deployment
Streamlit Community Cloud: add `GOOGLE_API_KEY` under Secrets. Live link: <paste here>
