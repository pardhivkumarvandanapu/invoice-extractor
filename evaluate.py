"""Runs extraction on all samples and reports field-level accuracy."""
import json, re, time
from core import extract, validate

truth = json.load(open("samples/ground_truth.json"))
norm = lambda s: re.sub(r"\W", "", str(s or "")).lower()
FIELDS = ["vendor", "invoice_number", "date", "line_items", "tax", "total"]
hits = {f: 0 for f in FIELDS}
flag_ok = flag_false = 0
results = {}

for fn, gt in truth.items():
    try:
        inv = extract(data=open(f"samples/{fn}", "rb").read(), mime="application/pdf")
    except Exception as e:
        print(fn, "FAILED:", e); results[fn] = "failed"; time.sleep(5); continue
    ok = {
        "vendor": norm(inv.vendor) == norm(gt["vendor"]),
        "invoice_number": norm(inv.invoice_number) == norm(gt["invoice_number"]),
        "date": inv.date == gt["date"],
        "line_items": sorted(round(i.amount, 2) for i in inv.line_items) == sorted(i["amount"] for i in gt["line_items"]),
        "tax": inv.tax is not None and abs(inv.tax - gt["tax"]) < 0.01,
        "total": inv.total is not None and abs(inv.total - gt["total"]) < 0.01,
    }
    for f in FIELDS:
        hits[f] += ok[f]
    crit, _, conf = validate(inv)
    flagged = any(m.startswith("Mismatch") for m in crit)
    flag_ok += flagged and gt["has_error"]
    flag_false += flagged and not gt["has_error"]
    results[fn] = dict(ok=ok, flagged=flagged, has_error=gt["has_error"], confidence=conf)
    print(fn, "fields ok:", sum(ok.values()), "/6 | flagged:", flagged, "| truly wrong:", gt["has_error"])
    time.sleep(4)  # free-tier rate limit

n = len(truth)
print("\n=== RESULTS ===")
for f in FIELDS:
    print(f"{f:15s} {hits[f] / n:.0%}")
print(f"Overall field-level accuracy: {sum(hits.values()) / (n * len(FIELDS)):.1%} across {n} invoices / 5 layouts")
n_err = sum(g["has_error"] for g in truth.values())
print(f"Wrong totals caught: {flag_ok}/{n_err} | false alarms: {flag_false}")
json.dump(results, open("results.json", "w"), indent=1)
