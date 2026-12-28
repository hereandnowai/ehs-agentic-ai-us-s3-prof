"""Trainer tool: builds the fictional sample invoices and the sample AP log used in class.

Run from solution/backend:  uv run --with fpdf2 python ../make_samples.py
Writes to starter/data/ and solution/backend/data/. All vendors and numbers are invented.
"""

import random
import shutil
from datetime import datetime
from pathlib import Path

from fpdf import FPDF
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from pillow_heif import register_heif_opener

register_heif_opener()
random.seed(7)

ROOT = Path(__file__).resolve().parent.parent  # agent-a-day/01-invoice-reader
STARTER = ROOT / "starter" / "data"
BACKEND = ROOT / "solution" / "backend" / "data"
INBOX = STARTER / "samples"
FONT_DIR = Path("/System/Library/Fonts/Supplemental")
BILL_TO = ["Training Plant - Implant Machining", "100 Example Way", "Memphis, TN 38101, USA"]
FOOTER = "SAMPLE INVOICE - FICTIONAL, FOR TRAINING USE ONLY"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    name = "Arial Bold.ttf" if bold else "Arial.ttf"
    try:
        return ImageFont.truetype(str(FONT_DIR / name), size)
    except OSError:
        return ImageFont.load_default(size)


# ---------- invoice content (each one tests something different) ----------

INVOICES = [
    {   # 1. clean digital PDF (text layer), USD
        "file": "kestrel_carbide_INV-58213.pdf", "kind": "digital_pdf",
        "vendor": "Kestrel Carbide Tools Inc.", "addr": ["2210 Foundry Road", "Dayton, OH 45402"],
        "labels": "en", "number": "INV-58213", "date": "Nov 3, 2026", "po": "PO-44817",
        "due": "Dec 3, 2026", "currency": "USD", "terms": "Net 30",
        "lines": [("6 mm TiAlN ball end mill", 20, 48.50), ("10 mm TiAlN end mill", 10, 62.00),
                  ("3 mm carbide drill", 25, 18.40)],
        "tax_rate": 0.07, "shipping": 0.0,
    },
    {   # 2. scanned PDF (image only, slightly crooked), US date format
        "file": "northgate_coolant_scan.pdf", "kind": "scanned_pdf",
        "vendor": "Northgate Coolant & Fluids LLC", "addr": ["88 Harbor Industrial Park", "Toledo, OH 43604"],
        "labels": "en", "number": "NCF-2026-1187", "date": "11/06/2026", "po": "44902",
        "due": "12/06/2026", "currency": "USD", "terms": "Net 30",
        "lines": [("Synthetic coolant concentrate, 55 gal drum", 2, 845.00), ("Coolant refractometer", 1, 129.00)],
        "tax_rate": 0.07, "shipping": 0.0,
    },
    {   # 3. German PNG: EUR, dd.mm.yyyy dates, 1.234,56 number format
        "file": "optimark_laser_RE-2026-0412.png", "kind": "png",
        "vendor": "OptiMark Lasertechnik GmbH", "addr": ["Industriestrasse 14", "70565 Stuttgart, Germany"],
        "labels": "de", "number": "RE-2026-0412", "date": "05.11.2026", "po": "PO-44731",
        "due": "05.12.2026", "currency": "EUR", "terms": "30 Tage netto",
        "lines": [("F160 Fokuslinse / focus lens", 2, 310.00), ("Schutzglas / protective window", 10, 24.50),
                  ("Servicetechniker vor Ort / on-site service", 1, 450.00)],
        "tax_rate": 0.19, "shipping": 0.0,
    },
    {   # 4. phone photo, and the printed TOTAL is wrong by 100.00 (math trap)
        "file": "ridgeline_photo.jpg", "kind": "photo_jpg",
        "vendor": "Ridgeline Workholding Co.", "addr": ["415 Quarry Lane", "Grand Rapids, MI 49503"],
        "labels": "en", "number": "RW-30977", "date": "Nov 9, 2026", "po": "PO-44950",
        "due": "Dec 9, 2026", "currency": "USD", "terms": "Net 30",
        "lines": [("5-axis vise jaw set", 2, 385.00), ("Zero-point clamping pin", 10, 47.00)],
        "tax_rate": 0.07, "shipping": 0.0, "total_error": 100.00,
    },
    {   # 5. iPhone HEIC photo; this invoice is ALREADY in the sample AP log (duplicate trap)
        "file": "IMG_4471.HEIC", "kind": "photo_heic",
        "vendor": "Summit Metrology Services", "addr": ["9 Gauge Street", "Knoxville, TN 37902"],
        "labels": "en", "number": "SMS-7741", "date": "Oct 28, 2026", "po": "PO-44655",
        "due": "Nov 27, 2026", "currency": "USD", "terms": "Net 30",
        "lines": [("CMM annual calibration (ISO 17025)", 1, 2400.00), ("Touch probe recalibration", 2, 175.00)],
        "tax_rate": 0.0, "shipping": 0.0,
    },
    {   # 6. JPEG scan with shipping and NO PO number (must stay blank, not invented)
        "file": "scan_0007.jpeg", "kind": "scan_jpeg",
        "vendor": "Bluepeak Industrial Supply", "addr": ["1200 Commerce Blvd", "Nashville, TN 37203"],
        "labels": "en", "number": "BP-11024", "date": "2026-11-10", "po": "",
        "due": "2026-12-10", "currency": "USD", "terms": "Net 30",
        "lines": [("Nitrile gloves, case of 1000", 4, 38.00), ("Deburring tool set", 3, 64.00)],
        "tax_rate": 0.07, "shipping": 25.00,
    },
]

LABELS = {
    "en": {"title": "INVOICE", "no": "Invoice No.", "date": "Invoice Date", "po": "PO Number", "due": "Due Date",
           "terms": "Terms", "bill": "Bill To", "desc": "Description", "qty": "Qty", "unit": "Unit Price",
           "amt": "Amount", "sub": "Subtotal", "tax": "Sales Tax", "ship": "Shipping", "total": "TOTAL DUE"},
    "de": {"title": "RECHNUNG / INVOICE", "no": "Rechnungsnr.", "date": "Datum", "po": "Ihre Bestellung (PO)",
           "due": "Zahlbar bis", "terms": "Zahlungsziel", "bill": "Rechnungsempfaenger", "desc": "Beschreibung",
           "qty": "Menge", "unit": "Einzelpreis", "amt": "Betrag", "sub": "Netto", "tax": "MwSt.",
           "ship": "Versand", "total": "GESAMT"},
}


def money(v: float, inv: dict) -> str:
    s = f"{v:,.2f}"
    if inv["labels"] == "de":  # 1,234.56 -> 1.234,56
        s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    sym = {"USD": "$", "EUR": "EUR "}[inv["currency"]]
    return f"{sym}{s}"


def totals(inv: dict) -> tuple[float, float, float, float]:
    sub = round(sum(q * p for _, q, p in inv["lines"]), 2)
    tax = round(sub * inv["tax_rate"], 2)
    total = round(sub + tax + inv["shipping"] + inv.get("total_error", 0.0), 2)
    return sub, tax, inv["shipping"], total


# ---------- draw one invoice page as an image ----------

def draw_invoice(inv: dict) -> Image.Image:
    L = LABELS[inv["labels"]]
    W, H = 1700, 2200
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    accent = {"Kestrel": (20, 70, 120), "Northgate": (30, 100, 60), "OptiMark": (150, 30, 30),
              "Ridgeline": (90, 60, 30), "Summit": (60, 40, 110), "Bluepeak": (20, 90, 140)}
    color = next(v for k, v in accent.items() if inv["vendor"].startswith(k))
    d.rectangle([0, 0, W, 24], fill=color)
    d.text((110, 110), inv["vendor"], font=font(54, True), fill=color)
    for i, line in enumerate(inv["addr"]):
        d.text((110, 190 + i * 40), line, font=font(30), fill=(60, 60, 60))
    d.text((W - 110, 110), L["title"], font=font(60, True), fill=(30, 30, 30), anchor="ra")
    meta = [(L["no"], inv["number"]), (L["date"], inv["date"]), (L["po"], inv["po"] or "-"),
            (L["terms"], inv["terms"]), (L["due"], inv["due"])]
    for i, (k, v) in enumerate(meta):
        y = 220 + i * 46
        d.text((W - 560, y), k, font=font(30, True), fill=(80, 80, 80))
        d.text((W - 110, y), v, font=font(30), fill=(20, 20, 20), anchor="ra")
    d.text((110, 380), L["bill"], font=font(30, True), fill=(80, 80, 80))
    for i, line in enumerate(BILL_TO):
        d.text((110, 425 + i * 40), line, font=font(30), fill=(20, 20, 20))
    # line items table
    top = 640
    cols = [110, 1000, 1180, W - 110]
    d.rectangle([100, top, W - 100, top + 64], fill=color)
    d.text((cols[0] + 10, top + 16), L["desc"], font=font(30, True), fill="white")
    d.text((cols[1] + 60, top + 16), L["qty"], font=font(30, True), fill="white", anchor="ra")
    d.text((cols[2] + 200, top + 16), L["unit"], font=font(30, True), fill="white", anchor="ra")
    d.text((cols[3] - 10, top + 16), L["amt"], font=font(30, True), fill="white", anchor="ra")
    y = top + 90
    for desc, q, p in inv["lines"]:
        d.text((cols[0] + 10, y), desc, font=font(30), fill=(20, 20, 20))
        d.text((cols[1] + 60, y), str(q), font=font(30), fill=(20, 20, 20), anchor="ra")
        d.text((cols[2] + 200, y), money(p, inv), font=font(30), fill=(20, 20, 20), anchor="ra")
        d.text((cols[3] - 10, y), money(q * p, inv), font=font(30), fill=(20, 20, 20), anchor="ra")
        y += 62
        d.line([100, y - 14, W - 100, y - 14], fill=(210, 210, 210), width=2)
    sub, tax, ship, total = totals(inv)
    rows = [(L["sub"], sub), (f'{L["tax"]} ({inv["tax_rate"] * 100:.0f}%)', tax)]
    if ship:
        rows.append((L["ship"], ship))
    y += 40
    for k, v in rows:
        d.text((W - 560, y), k, font=font(32), fill=(60, 60, 60))
        d.text((W - 110, y), money(v, inv), font=font(32), fill=(20, 20, 20), anchor="ra")
        y += 54
    d.rectangle([W - 580, y, W - 100, y + 74], fill=(240, 240, 240))
    d.text((W - 560, y + 18), L["total"], font=font(36, True), fill=(20, 20, 20))
    d.text((W - 120, y + 18), money(total, inv), font=font(36, True), fill=(20, 20, 20), anchor="ra")
    d.text((W // 2, H - 90), FOOTER, font=font(24), fill=(150, 150, 150), anchor="ma")
    return img


# ---------- make it look scanned or photographed ----------

def scanned(img: Image.Image) -> Image.Image:
    g = img.convert("L").rotate(1.3, expand=True, fillcolor=255, resample=Image.BICUBIC)
    px = g.load()
    for _ in range(9000):  # dust specks
        x, y = random.randrange(g.width), random.randrange(g.height)
        px[x, y] = random.randint(40, 160)
    return g.filter(ImageFilter.GaussianBlur(0.7)).convert("RGB")


def photographed(img: Image.Image) -> Image.Image:
    page = img.resize((1275, 1650)).rotate(-4, expand=True, fillcolor=(0, 0, 0, 0), resample=Image.BICUBIC)
    mask = Image.new("L", img.size, 255).resize((1275, 1650)).rotate(-4, expand=True, fillcolor=0)
    desk = Image.new("RGB", (1600, 2050), (96, 82, 68))
    noise = Image.effect_noise((1600, 2050), 18).convert("RGB")
    desk = Image.blend(desk, noise, 0.12)
    desk.paste(page, (110, 150), mask)
    shade = Image.linear_gradient("L").rotate(90).resize(desk.size)  # light falls off to one side
    desk = Image.composite(desk, Image.new("RGB", desk.size, (30, 25, 20)), shade.point(lambda v: 150 + v * 105 // 255))
    w, h = desk.size  # slight perspective: phone held at an angle
    desk = desk.transform(desk.size, Image.QUAD, (40, 0, 0, h, w, h - 30, w - 60, 20), resample=Image.BICUBIC)
    return desk.filter(ImageFilter.GaussianBlur(1.0))


def digital_pdf(inv: dict, path: Path) -> None:
    L = LABELS[inv["labels"]]
    pdf = FPDF(format="Letter")
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 20)
    pdf.cell(110, 10, inv["vendor"])
    pdf.cell(0, 10, L["title"], align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    for line in inv["addr"]:
        pdf.cell(0, 5, line, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    for k, v in [(L["no"], inv["number"]), (L["date"], inv["date"]), (L["po"], inv["po"]),
                 (L["terms"], inv["terms"]), (L["due"], inv["due"])]:
        pdf.cell(130)
        pdf.cell(28, 6, k)
        pdf.cell(0, 6, v, align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, L["bill"], new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    for line in BILL_TO:
        pdf.cell(0, 5, line, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(8)
    pdf.set_font("Helvetica", "B", 10)
    for text, w, a in [(L["desc"], 100, "L"), (L["qty"], 20, "R"), (L["unit"], 35, "R"), (L["amt"], 35, "R")]:
        pdf.cell(w, 8, text, border="B", align=a)
    pdf.ln()
    pdf.set_font("Helvetica", "", 10)
    for desc, q, p in inv["lines"]:
        for text, w, a in [(desc, 100, "L"), (str(q), 20, "R"), (money(p, inv), 35, "R"), (money(q * p, inv), 35, "R")]:
            pdf.cell(w, 7, text, align=a)
        pdf.ln()
    sub, tax, ship, total = totals(inv)
    pdf.ln(4)
    for k, v, bold in [(L["sub"], sub, ""), (f'{L["tax"]} ({inv["tax_rate"] * 100:.0f}%)', tax, ""), (L["total"], total, "B")]:
        pdf.set_font("Helvetica", bold, 11)
        pdf.cell(120)
        pdf.cell(35, 7, k)
        pdf.cell(35, 7, money(v, inv), align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.set_y(-25)
    pdf.set_font("Helvetica", "", 8)
    pdf.cell(0, 5, FOOTER, align="C")
    pdf.output(str(path))


# ---------- the user's existing AP log (their own column names and formats) ----------

def ap_log(path: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "AP Log"
    headers = ["Supplier Name", "Inv #", "Inv Date", "PO", "Ccy", "Net Amount", "Tax", "Gross Amount",
               "Payment Due", "Source File", "Status", "Comments"]
    ws.append(headers)
    rows = [
        ["Kestrel Carbide Tools Inc.", "INV-58102", datetime(2026, 10, 20), "PO-44611", "USD", 1310.00, 91.70, 1401.70,
         datetime(2026, 11, 19), "kestrel_INV-58102.pdf", "Paid", ""],
        ["Northgate Coolant & Fluids LLC", "NCF-2026-1102", datetime(2026, 10, 22), "44590", "USD", 1690.00, 118.30,
         1808.30, datetime(2026, 11, 21), "northgate_1102.pdf", "Approved", ""],
        ["Summit Metrology Services", "SMS-7741", datetime(2026, 10, 28), "PO-44655", "USD", 2750.00, 0.00, 2750.00,
         datetime(2026, 11, 27), "email_2026-10-29.pdf", "Approved", "Annual CMM calibration"],
    ]
    for r in rows:
        ws.append(r)
    head_fill = PatternFill("solid", fgColor="1F5F7A")
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = head_fill
        c.alignment = Alignment(horizontal="center", vertical="center")
    for row in ws.iter_rows(min_row=2):
        for c in row:
            if c.column_letter in ("C", "I"):
                c.number_format = "DD/MM/YYYY"
            if c.column_letter in ("F", "G", "H"):
                c.number_format = "#,##0.00"
    widths = [32, 16, 12, 12, 7, 14, 11, 15, 13, 28, 14, 40]
    for i, w in enumerate(widths):
        ws.column_dimensions[chr(65 + i)].width = w
    ws.freeze_panes = "A2"
    wb.save(path)


def main() -> None:
    shutil.rmtree(INBOX, ignore_errors=True)
    INBOX.mkdir(parents=True)
    for inv in INVOICES:
        path = INBOX / inv["file"]
        kind = inv["kind"]
        if kind == "digital_pdf":
            digital_pdf(inv, path)
            continue
        page = draw_invoice(inv)
        if kind == "scanned_pdf":
            scanned(page).save(path, "PDF", resolution=150)
        elif kind == "png":
            page.save(path, "PNG")
        elif kind == "photo_jpg":
            photographed(page).save(path, "JPEG", quality=72)
        elif kind == "photo_heic":
            photographed(page).save(path, "HEIF", quality=70)
        elif kind == "scan_jpeg":
            scanned(page).save(path, "JPEG", quality=80)
        print("made", path.name)
    ap_log(STARTER / "AP_Invoice_Log.xlsx")
    print("made AP_Invoice_Log.xlsx")
    # the solution backend gets the same data
    for item in ["samples", "AP_Invoice_Log.xlsx"]:
        src, dst = STARTER / item, BACKEND / item
        if src.is_dir():
            shutil.rmtree(dst, ignore_errors=True)
            shutil.copytree(src, dst)
        else:
            BACKEND.mkdir(parents=True, exist_ok=True)
            shutil.copy(src, dst)


if __name__ == "__main__":
    main()
