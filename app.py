import mimetypes
import pandas as pd
import streamlit as st
from core import Invoice, LineItem, extract, validate, to_rows, pdf_text

st.set_page_config(page_title="Invoice Data Extractor", layout="wide")
st.title("Invoice Data Extractor")

st.session_state.setdefault("inv", None)
st.session_state.setdefault("prev", None)
st.session_state.setdefault("ver", 0)

c1, c2 = st.columns(2)
up = c1.file_uploader("Upload a file (PDF, PNG or JPG)", type=["pdf", "png", "jpg", "jpeg"])
txt = c2.text_area("Or paste invoice text", height=180)
st.caption("The file is parsed locally first, then sent to the LLM.")

if st.button("Extract data", type="primary"):
    if not up and not txt.strip():
        st.warning("Upload a file or paste text first.")
    else:
        with st.spinner("Extracting..."):
            try:
                if up:
                    data = up.getvalue()
                    mime = up.type or mimetypes.guess_type(up.name)[0]
                    inv = extract(data=data, mime=mime)
                    prev = ("pdf" if mime == "application/pdf" else "img", data)
                else:
                    inv = extract(text=txt)
                    prev = ("text", txt)
                st.session_state.update(inv=inv, prev=prev, ver=st.session_state.ver + 1)
            except Exception as e:
                st.error(f"Extraction failed: {e}")

inv = st.session_state.inv
if inv:
    v = st.session_state.ver
    st.divider()
    left, right = st.columns(2)

    with left:
        st.subheader("Original invoice")
        kind, content = st.session_state.prev
        if kind == "img":
            st.image(content)
        elif kind == "pdf":
            import io, pdfplumber
            with pdfplumber.open(io.BytesIO(content)) as pdf:
                for p in pdf.pages[:3]:
                    st.image(p.to_image(resolution=90).original)
        else:
            st.text(content)

    with right:
        st.subheader("Extracted fields (editable)")
        vendor = st.text_input("Vendor", inv.vendor or "", key=f"vendor{v}")
        number = st.text_input("Invoice no.", inv.invoice_number or "", key=f"num{v}")
        date = st.text_input("Date (YYYY-MM-DD)", inv.date or "", key=f"date{v}")
        cols = ["description", "quantity", "unit_price", "amount"]
        df = pd.DataFrame([i.model_dump() for i in inv.line_items], columns=cols)
        edited = st.data_editor(df, num_rows="dynamic", key=f"items{v}")
        t1, t2 = st.columns(2)
        tax = t1.number_input("Tax", value=float(inv.tax or 0.0), step=0.01, key=f"tax{v}")
        total = t2.number_input("Total", value=float(inv.total or 0.0), step=0.01, key=f"total{v}")

        items = []
        for r in edited.to_dict("records"):
            r = {k: (None if pd.isna(x) else x) for k, x in r.items()}
            if r.get("amount") is None:
                continue
            r["description"] = r.get("description") or ""
            items.append(LineItem(**r))
        cur = Invoice(vendor=vendor or None, invoice_number=number or None, date=date or None,
                      line_items=items, tax=tax, total=total or None)

        crit, warn, conf = validate(cur)
        st.markdown(f"**Confidence:** {conf.upper()}")
        for m in crit:
            st.error(m + " | Flagged for human review before export")
        for m in warn:
            st.warning(m)
        if not crit and not warn:
            st.success("All validation checks passed.")

        st.download_button("Export CSV", pd.DataFrame(to_rows(cur)).to_csv(index=False),
                           file_name="invoice.csv", mime="text/csv")
