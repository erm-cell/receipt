import streamlit as st
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from datetime import datetime
from zoneinfo import ZoneInfo
from io import BytesIO
import re
import html

st.set_page_config(page_title="[T]Guild Documents", page_icon="🧾", layout="centered")

# Private access gate. Change the password here if needed.
APP_PASSWORD = "tguildtguild"

# USD and IDR are separate price lists, not exchange-rate conversions.
# Update the IDR values and renewal amounts to your latest official prices.
PRODUCTS = {
    "GuildPack 1": {"USD": 1050, "IDR": 1.150.000},
    "GuildPack 2": {"USD": 1350, "IDR": 1.550.000},
    "GuildPack 3": {"USD": 1650, "IDR": 2.000.000},
    "PersonalGuild Beginner": {"USD": 150, "IDR": 650.000},
    "PersonalGuild Intermediate": {"USD": 550, "IDR": 950.000},
    "PersonalGuild Advanced": {"USD": 1400, "IDR": 1.350.000},
    "GuildPack Renewal": {"USD": 375, "IDR": 850.000},
    "PersonalGuild Renewal": {"USD": 0, "IDR": 0},
}

BLUE = colors.HexColor("#173B73")
YELLOW = colors.HexColor("#F4C542")
PALE = colors.HexColor("#EEF3FA")

def money(amount, currency):
    if currency == "IDR":
        return "Rp " + f"{amount:,.0f}".replace(",", ".")
    return f"${amount:,.2f}"

def clean_filename(value):
    value = re.sub(r"[^A-Za-z0-9._ -]", "", value).strip()
    value = re.sub(r"\s+", "_", value)
    value = value or "TGuild_Document"
    return value if value.lower().endswith(".pdf") else value + ".pdf"

def para(value, style):
    return Paragraph(html.escape(str(value)).replace("\n", "<br/>"), style)

def create_document(kind, number, client, email, currency, date_text, items,
                    notes, business_name, business_email, payment_status=""):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=20*mm, leftMargin=20*mm,
                            topMargin=18*mm, bottomMargin=18*mm)
    styles = getSampleStyleSheet()
    brand_style = ParagraphStyle("BrandTG", parent=styles["Title"], textColor=BLUE,
                                 fontSize=24, alignment=0, spaceAfter=2)
    title_style = ParagraphStyle("DocTitleTG", parent=styles["Heading1"], textColor=BLUE,
                                 fontSize=18, alignment=2)
    small_style = ParagraphStyle("SmallTG", parent=styles["Normal"], fontSize=9,
                                 textColor=colors.HexColor("#555555"))
    right_style = ParagraphStyle("RightTG", parent=styles["Normal"], alignment=2)
    story = []

    doc_title = "INVOICE" if kind == "Invoice" else "PAYMENT RECEIPT"
    header = Table([
        [Paragraph("[T]Guild", brand_style), Paragraph(doc_title, title_style)],
        [Paragraph("Digital services", small_style),
         Paragraph(f"<b>{'Invoice' if kind == 'Invoice' else 'Receipt'} No.:</b> {html.escape(number)}", right_style)]
    ], colWidths=[85*mm, 85*mm])
    header.setStyle(TableStyle([
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("LINEBELOW", (0,1), (-1,1), 2, YELLOW),
        ("BOTTOMPADDING", (0,1), (-1,1), 10)
    ]))
    story += [header, Spacer(1, 15)]

    left_label = "FROM" if kind == "Invoice" else "PAID TO"
    right_label = "BILL TO" if kind == "Invoice" else "RECEIVED FROM"
    rows = [
        [Paragraph(f"<b>{left_label}</b>", styles["Normal"]),
         Paragraph(f"<b>{right_label}</b>", styles["Normal"])],
        [para(f"{business_name}\n{business_email}\ntguild.tech", styles["Normal"]),
         para(f"{client}\n{email}", styles["Normal"])],
        [Paragraph("<b>Date and time</b>", styles["Normal"]), para(date_text, styles["Normal"])],
        [Paragraph("<b>Currency</b>", styles["Normal"]), para(currency, styles["Normal"])]
    ]
    if kind == "Receipt":
        rows.append([Paragraph("<b>Payment status</b>", styles["Normal"]),
                     Paragraph("<b>PAID</b>", styles["Normal"])])
    else:
        rows.append([Paragraph("<b>Invoice status</b>", styles["Normal"]),
                     para(payment_status, styles["Normal"])])
    info = Table(rows, colWidths=[85*mm, 85*mm])
    info.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), PALE),
        ("BOX", (0,0), (-1,-1), 0.5, colors.HexColor("#D5DCE8")),
        ("INNERGRID", (0,0), (-1,-1), 0.4, colors.HexColor("#D5DCE8")),
        ("PADDING", (0,0), (-1,-1), 8),
        ("VALIGN", (0,0), (-1,-1), "TOP")
    ]))
    story += [info, Spacer(1, 19)]

    data = [["Product / service", "Qty", "Unit price", "Amount"]]
    total = 0
    for item in items:
        line_total = item["qty"] * item["price"]
        total += line_total
        data.append([item["name"], str(item["qty"]),
                     money(item["price"], currency), money(line_total, currency)])
    data.append(["", "", "TOTAL", money(total, currency)])
    table = Table(data, colWidths=[78*mm, 18*mm, 35*mm, 39*mm], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), BLUE),
        ("TEXTCOLOR", (0,0), (-1,0), colors.white),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
        ("ALIGN", (1,1), (-1,-1), "RIGHT"),
        ("ROWBACKGROUNDS", (0,1), (-1,-2), [colors.white, colors.HexColor("#F6F8FB")]),
        ("LINEABOVE", (0,-1), (-1,-1), 1.5, YELLOW),
        ("FONTNAME", (2,-1), (-1,-1), "Helvetica-Bold"),
        ("PADDING", (0,0), (-1,-1), 9),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE")
    ]))
    story += [table, Spacer(1, 16)]
    if notes.strip():
        story += [Paragraph("<b>Notes</b>", styles["Normal"]),
                  para(notes, styles["Normal"]), Spacer(1, 10)]
    if kind == "Receipt":
        closing = "Payment received. Thank you for choosing [T]Guild."
    else:
        closing = "Thank you for choosing [T]Guild."
    story.append(Paragraph(html.escape(closing),
                           ParagraphStyle("ClosingTG", parent=styles["Normal"],
                                          textColor=BLUE, fontSize=10)))
    doc.build(story)
    return buffer.getvalue(), total

def login():
    st.markdown("<h1 style='color:#173B73'>[T]Guild</h1>", unsafe_allow_html=True)
    st.subheader("Invoice & Receipt Studio")
    st.write("Enter your password to access your document maker.")
    with st.form("login_form"):
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in", type="primary", use_container_width=True)
    if submitted:
        if password == APP_PASSWORD:
            st.session_state["logged_in"] = True
            st.rerun()
        else:
            st.error("Incorrect password.")

if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False

if not st.session_state["logged_in"]:
    login()
    st.stop()

st.markdown("<h1 style='color:#173B73'>[T]Guild Documents</h1>", unsafe_allow_html=True)
st.caption("Create a client invoice or a payment receipt.")

with st.sidebar:
    st.subheader("Business details")
    business_name = st.text_input("Business name", "[T]Guild")
    business_email = st.text_input("Business email", "cs@tguild.tech")
    timezone = st.selectbox("Timezone", ["Asia/Jakarta", "Asia/Makassar", "Asia/Jayapura"])
    st.caption("Date and time are generated automatically.")
    if st.button("Log out", use_container_width=True):
        st.session_state["logged_in"] = False
        st.rerun()

tab_invoice, tab_receipt = st.tabs(["🧾  Design invoice", "💳  Design receipt"])

def document_editor(kind, business_name, business_email, timezone):
    currency = st.radio("Currency", ["USD", "IDR"], horizontal=True, key=f"{kind}_currency")
    now = datetime.now(ZoneInfo(timezone))
    st.info(f"Automatic date and time: {now.strftime('%d %B %Y, %H:%M:%S')} ({timezone})")

    a, b = st.columns(2)
    with a:
        client = st.text_input("Client name", key=f"{kind}_client", placeholder="Client's full name")
    with b:
        client_email = st.text_input("Client email (optional)", key=f"{kind}_email")
    default_prefix = "TG-I" if kind == "Invoice" else "TG-R"
    number = st.text_input(f"{kind} number", value=f"{default_prefix}-{now.strftime('%Y%m%d-%H%M%S')}",
                           key=f"{kind}_number")
    if kind == "Invoice":
        status = st.selectbox("Invoice status", ["Paid", "Unpaid", "Partially paid"], key="invoice_status")
    else:
        status = "Paid"
        st.caption("Receipts are marked as PAID.")

    st.subheader("Add products")
    st.caption("Click a product to add it. Prices are fixed for the selected currency.")
    cart_key = f"{kind}_cart"
    if cart_key not in st.session_state:
        st.session_state[cart_key] = []

    product_names = list(PRODUCTS.keys())
    cols = st.columns(2)
    for index, product in enumerate(product_names):
        price = PRODUCTS[product][currency]
        label_price = money(price, currency) if price > 0 else "Price not set"
        with cols[index % 2]:
            if st.button(f"{product}\n{label_price}", key=f"{kind}_add_{index}_{currency}",
                         use_container_width=True):
                st.session_state[cart_key].append({"name": product, "qty": 1, "price": float(price)})
                st.rerun()

    if st.session_state[cart_key]:
        st.markdown("**Selected products**")
        edited = []
        for index, item in enumerate(st.session_state[cart_key]):
            c1, c2, c3, c4 = st.columns([3, 1, 2, 1])
            c1.write(item["name"])
            qty = c2.number_input("Qty", min_value=1, value=int(item["qty"]), step=1,
                                  key=f"{kind}_qty_{index}")
            c3.write(money(item["price"], currency))
            if c4.button("✕", key=f"{kind}_remove_{index}", help="Remove item"):
                st.session_state[cart_key].pop(index)
                st.rerun()
            edited.append({"name": item["name"], "qty": qty, "price": item["price"]})
        st.session_state[cart_key] = edited
        total = sum(x["qty"] * x["price"] for x in edited)
        st.markdown(f"### Total: {money(total, currency)}")
        if st.button("Clear all products", key=f"{kind}_clear"):
            st.session_state[cart_key] = []
            st.rerun()
    else:
        st.write("No products selected yet.")

    notes_label = "Payment details / notes" if kind == "Receipt" else "Payment terms / notes"
    notes = st.text_area(notes_label, key=f"{kind}_notes",
                         placeholder="Add payment method, reference, or other details.")
    suggested = f"TGUILD_{kind}_{client or 'Client'}_{now.strftime('%Y%m%d')}"
    filename = st.text_input("PDF filename", value=suggested, key=f"{kind}_filename")

    if st.button(f"Generate {kind.lower()} PDF", type="primary",
                 use_container_width=True, key=f"{kind}_generate"):
        current_cart = st.session_state[cart_key]
        if not client.strip():
            st.error("Please enter the client's name.")
        elif not current_cart:
            st.error("Please select at least one product.")
        elif any(item["price"] <= 0 for item in current_cart):
            st.error("At least one selected product has no price configured for this currency. Update PRODUCTS near the top of app.py.")
        else:
            pdf_data, total = create_document(
                kind, number, client, client_email, currency,
                now.strftime("%d %B %Y, %H:%M:%S %Z"),
                current_cart, notes, business_name, business_email, status
            )
            st.success(f"{kind} created. Total: {money(total, currency)}")
            st.download_button(
                f"Download {kind.lower()} PDF",
                data=pdf_data,
                file_name=clean_filename(filename),
                mime="application/pdf",
                use_container_width=True,
                key=f"{kind}_download"
            )

with tab_invoice:
    st.subheader("Invoice designer")
    st.write("Prepare an invoice showing what the client is being charged for.")
    document_editor("Invoice", business_name, business_email, timezone)

with tab_receipt:
    st.subheader("Receipt designer")
    st.write("Create a receipt confirming payment has been received.")
    document_editor("Receipt", business_name, business_email, timezone)

st.divider()
st.caption("Note: USD and IDR prices are maintained independently. Replace the placeholder IDR and renewal values in PRODUCTS with your current TGuild prices before using those items.")
