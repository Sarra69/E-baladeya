"""
Authentic Tunisian document renderers for the E-Baladiya local test pack,
faithfully matching real-world official Tunisian administrative templates:
  1. Extrait RNE (white page, 2D-DOC QR, teal verification box, RNE logo, checkboxes)
  2. Facture STEG (iconic sky-blue & red Tunisian bill + CCP payment coupon)
  3. Certificat de Propriete ONPF (tan geometric diamond border, Art. 387 clause, 7-col table)
  4. Diplome National (landscape parchment + double brown/gold frame + watermarked copy)
  5. Scanned CIN Copy Sheets (actual embedded front+back Tunisian CIN card images!)
  6. Quitus Municipal (Recette des Finances)
  7. Ministry of Health Medical Certificates (Premarital / Birth / Death)
  8. Architectural / Subdivision / Sidewalk CAD Blueprint Plans
  9. Police Loss Declaration, Formal Procuration/Letters & Supporting Civil Extracts

Every document preserves its machine-readable verification marker & discreet specimen footer.
"""

import io
from pathlib import Path

from arabic_reshaper import reshape
from bidi.algorithm import get_display
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from .certificate_generation import (
    _draw_authentic_tunisian_civil_extract,
    _register_arabic_font,
    build_verification_qr_png,
)

AR_REG = "EBaladiyaMockAr"
AR_BOLD = "EBaladiyaMockArBold"
COAT_OF_ARMS_PATH = Path(__file__).resolve().parent / "assets" / "tunisian_coat_of_arms.png"


def _draw_coat_of_arms(pdf, cx, cy, height=44):
    if COAT_OF_ARMS_PATH.is_file():
        img = ImageReader(str(COAT_OF_ARMS_PATH))
        iw, ih = img.getSize()
        width = height * (iw / ih)
        pdf.drawImage(
            img,
            cx - width / 2,
            cy - height / 2,
            width=width,
            height=height,
            preserveAspectRatio=True,
            mask="auto",
        )
    else:
        pdf.setStrokeColor(colors.HexColor("#5C4018"))
        pdf.circle(cx, cy, height / 2.2, stroke=1, fill=0)


def _ensure_fonts():
    _register_arabic_font()
    reg = pdfmetrics.getRegisteredFontNames()
    if AR_REG not in reg:
        pdfmetrics.registerFont(TTFont(AR_REG, "C:/Windows/Fonts/arial.ttf"))
    if AR_BOLD not in reg:
        pdfmetrics.registerFont(TTFont(AR_BOLD, "C:/Windows/Fonts/arialbd.ttf"))


def _ar(text):
    val = str(text or "")
    if any("\u0600" <= ch <= "\u06ff" for ch in val):
        return get_display(reshape(val))
    return val


def _draw_checkbox(pdf, x, y, size=10, checked=False, stroke_hex="#1E2D3D"):
    pdf.saveState()
    pdf.setStrokeColor(colors.HexColor(stroke_hex))
    pdf.setLineWidth(0.8)
    pdf.setFillColor(colors.white)
    pdf.rect(x, y, size, size, stroke=1, fill=1)
    if checked:
        pdf.setStrokeColor(colors.HexColor("#111111"))
        pdf.setLineWidth(1.5)
        pdf.line(x + 2, y + size * 0.45, x + size * 0.42, y + 2)
        pdf.line(x + size * 0.42, y + 2, x + size - 1.8, y + size - 2)
    pdf.restoreState()


def _draw_round_stamp(pdf, cx, cy, r, top_ar, center_ar, bottom_ar, hex_color="#1D4E89"):
    c = colors.HexColor(hex_color)
    pdf.saveState()
    pdf.setStrokeColor(c)
    pdf.setFillColor(c)
    pdf.setLineWidth(1.4)
    pdf.circle(cx, cy, r, stroke=1, fill=0)
    pdf.setLineWidth(0.6)
    pdf.circle(cx, cy, r - 4, stroke=1, fill=0)
    pdf.setFont(AR_BOLD, 6.8)
    pdf.drawCentredString(cx, cy + r * 0.42, _ar(top_ar))
    pdf.setFont(AR_BOLD, 7.5)
    pdf.drawCentredString(cx, cy - 2, _ar(center_ar))
    pdf.setFont(AR_REG, 6.5)
    pdf.drawCentredString(cx, cy - r * 0.52, _ar(bottom_ar))
    pdf.restoreState()


def _draw_oval_doctor_stamp(pdf, cx, cy, rx, ry, lines, hex_color="#1B4F72"):
    c = colors.HexColor(hex_color)
    pdf.saveState()
    pdf.setStrokeColor(c)
    pdf.setFillColor(c)
    pdf.setLineWidth(1.2)
    pdf.ellipse(cx - rx, cy - ry, cx + rx, cy + ry, stroke=1, fill=0)
    pdf.setLineWidth(0.5)
    pdf.ellipse(cx - rx + 3, cy - ry + 3, cx + rx - 3, cy + ry - 3, stroke=1, fill=0)
    y = cy + (len(lines) - 1) * 5.5
    for idx, line in enumerate(lines):
        pdf.setFont(AR_BOLD if idx == 0 else AR_REG, 7.2 if idx == 0 else 6.4)
        pdf.drawCentredString(cx, y - idx * 10.5, _ar(line))
    pdf.restoreState()


def _draw_footer_specimen(pdf, w, reference, cin):
    pdf.setFillColor(colors.HexColor("#777777"))
    pdf.setFont("Helvetica", 6.2)
    pdf.drawString(26, 12, f"EBALADIYA-TN-TEMPLATE | REF: {reference} | CIN: {cin}")
    pdf.setFillColor(colors.HexColor("#8B2C2C"))
    pdf.setFont("Helvetica-Bold", 6.2)
    pdf.drawRightString(w - 26, 12, "E-BALADIYA TEST SPECIMEN — NON OFFICIEL")


def _draw_qr(pdf, x, y, size, payload):
    qr_img = ImageReader(io.BytesIO(build_verification_qr_png(payload)))
    pdf.drawImage(qr_img, x, y, width=size, height=size, preserveAspectRatio=True, mask="auto")


def _draw_barcode(pdf, x, y, width, height, seed=17):
    pdf.saveState()
    pdf.setFillColor(colors.HexColor("#111111"))
    cx = x
    idx = 0
    while cx < x + width:
        bw = 2.1 if ((idx * seed + 5) % 4 == 0) else (1.4 if (idx % 3 == 0) else 0.9)
        if cx + bw > x + width:
            break
        pdf.rect(cx, y, bw, height, stroke=0, fill=1)
        cx += bw + (1.5 if (idx % 2 == 0) else 0.9)
        idx += 1
    pdf.restoreState()


# ==============================================================================
# 1. EXTRAIT RNE — EXACT OFFICIAL WHITE + 2D-DOC QR + CHECKBOXES LAYOUT
# ==============================================================================
def render_rne_extract_pdf(
    out_path: Path,
    reference: str,
    cin: str,
    company_ar: str,
    company_fr: str,
    manager_ar: str,
    address_ar: str,
):
    _ensure_fonts()
    pdf = canvas.Canvas(str(out_path), pagesize=A4)
    w, h = A4
    navy = colors.HexColor("#1D3354")
    teal = colors.HexColor("#2196A6")
    border_c = colors.HexColor("#555555")

    # Top tiny meta bar
    pdf.setFillColor(colors.HexColor("#333333"))
    pdf.setFont("Helvetica", 7.2)
    pdf.drawString(26, h - 22, "05/12/2026 10:14")
    pdf.drawCentredString(w / 2, h - 22, "RNE Public")

    # Top-Left: 2D-DOC QR code
    pdf.setFont("Helvetica-Bold", 7.5)
    pdf.drawCentredString(66, h - 38, "2D-DOC")
    _draw_qr(pdf, 32, h - 114, 68, f"https://registre-entreprises.tn/rne-public/#/qr-code/validation/{reference}")

    # Top-Center: Teal verification box
    pdf.setStrokeColor(teal)
    pdf.setLineWidth(1.0)
    pdf.rect(145, h - 104, 265, 58, stroke=1, fill=0)
    pdf.setFillColor(colors.HexColor("#1A1A1A"))
    pdf.setFont(AR_REG, 9)
    pdf.drawRightString(402, h - 62, _ar(f"رقم التثبت من السجل : {reference}"))
    pdf.drawRightString(402, h - 77, _ar("الرابط للتثبت :"))
    pdf.setFillColor(teal)
    pdf.setFont("Helvetica", 8)
    pdf.drawString(154, h - 94, "registre-entreprises.tn/rne-public/#/qr-code/validation")

    # Top-Right: Republic + Presidency + Iconic RNE Logo
    pdf.setFillColor(colors.HexColor("#333333"))
    pdf.setFont(AR_REG, 8.5)
    pdf.drawRightString(w - 28, h - 36, _ar("الجمهورية التونسية"))
    pdf.setFont("Helvetica", 5.8)
    pdf.drawRightString(w - 28, h - 44, "REPUBLIQUE TUNISIENNE")
    pdf.setFont(AR_REG, 8)
    pdf.drawRightString(w - 28, h - 55, _ar("رئاسة الحكومة"))
    pdf.setFont("Helvetica", 5.5)
    pdf.drawRightString(w - 28, h - 62, "PRESIDENCE DU GOUVERNEMENT")

    # Stylized RNE emblem (matching official teal pixels + navy letters)
    pdf.setFillColor(teal)
    pdf.rect(w - 134, h - 82, 8, 8, stroke=0, fill=1)
    pdf.rect(w - 144, h - 72, 6, 6, stroke=0, fill=1)
    pdf.setFillColor(navy)
    pdf.setFont("Helvetica-Bold", 32)
    pdf.drawRightString(w - 28, h - 96, "RNE")
    pdf.setFillColor(teal)
    pdf.rect(w - 50, h - 86, 20, 4, stroke=0, fill=1)
    pdf.setFillColor(colors.HexColor("#444444"))
    pdf.setFont(AR_REG, 7)
    pdf.drawRightString(w - 28, h - 106, _ar("السجل الوطني للمؤسسات"))
    pdf.setFont("Helvetica", 5.2)
    pdf.drawRightString(w - 28, h - 113, "REGISTRE NATIONAL DES ENTREPRISES")

    # Bold full-width navy divider
    pdf.setStrokeColor(navy)
    pdf.setLineWidth(2.4)
    pdf.line(26, h - 130, w - 26, h - 130)

    # Main Title
    pdf.setFillColor(colors.HexColor("#111111"))
    pdf.setFont(AR_BOLD, 17)
    pdf.drawCentredString(w / 2, h - 160, _ar("مضمون من السجل الوطني للمؤسسات"))
    pdf.setFont(AR_BOLD, 13.5)
    pdf.drawCentredString(w / 2, h - 182, _ar("(شخص معنوي — شركة)"))

    # Box 1: Unique ID + Registration Info + Type checkboxes
    y = h - 202
    pdf.setStrokeColor(border_c)
    pdf.setLineWidth(0.7)
    pdf.rect(26, y - 76, w - 52, 76, stroke=1, fill=0)
    pdf.setFont(AR_REG, 9)
    pdf.setFillColor(colors.HexColor("#444444"))
    pdf.drawRightString(w - 36, y - 18, _ar("المعرف الوحيد :"))
    pdf.drawRightString(w - 270, y - 18, _ar("عدد السجل التجاري القديم :"))
    pdf.drawRightString(w - 36, y - 40, _ar("تاريخ إستخراج المضمون :"))
    pdf.drawRightString(w - 36, y - 62, _ar("نوع السجل :"))

    pdf.setFillColor(colors.HexColor("#111111"))
    pdf.setFont("Helvetica-Bold", 9.5)
    pdf.drawRightString(w - 140, y - 18, "1656014G")
    pdf.drawString(52, y - 18, f"B012418{cin[-4:]}")
    pdf.setFont("Helvetica", 9)
    pdf.drawRightString(w - 155, y - 40, "2026/12/05")

    # Checkboxes row
    _draw_checkbox(pdf, w - 162, y - 66, 11, checked=True)
    pdf.setFont(AR_REG, 9)
    pdf.drawRightString(w - 170, y - 62, _ar("شركة تجارية"))
    _draw_checkbox(pdf, w - 290, y - 66, 11, checked=False)
    pdf.drawRightString(w - 298, y - 62, _ar("حرفي"))
    _draw_checkbox(pdf, w - 410, y - 66, 11, checked=False)
    pdf.drawRightString(w - 418, y - 62, _ar("مهني"))

    # Section: حالة السجل
    y -= 94
    pdf.setFont(AR_BOLD, 11)
    pdf.drawCentredString(w / 2, y, _ar("حالة السجل"))
    y -= 10
    pdf.rect(26, y - 28, w - 52, 28, stroke=1, fill=0)
    _draw_checkbox(pdf, w - 52, y - 20, 11, checked=True)
    pdf.setFont(AR_REG, 9.5)
    pdf.drawRightString(w - 60, y - 17, _ar("مباشر"))
    _draw_checkbox(pdf, w / 2 + 12, y - 20, 11, checked=False)
    pdf.drawRightString(w / 2 + 4, y - 17, _ar("توقف وقتي"))
    _draw_checkbox(pdf, 128, y - 20, 11, checked=False)
    pdf.drawRightString(120, y - 17, _ar("سجل مشطب عليه"))

    # Section: معلومات تخص المؤسسة
    y -= 48
    pdf.setFont(AR_BOLD, 11)
    pdf.drawCentredString(w / 2, y, _ar("معلومات تخص المؤسسة"))
    y -= 10
    info_rows = [
        ("التسمية الإجتماعية :", company_ar),
        ("الإسم التجاري باللاتينية :", company_fr),
        ("الشكل القانوني :", "شركة ذات مسؤولية محدودة (SARL) — رأس المال 25.000 د.ت"),
        ("المسيّر / رقم ب.ت.و :", f"{manager_ar} — {cin}"),
        ("عنوان المقر الإجتماعي :", address_ar),
        ("عدد الفروع :", "0"),
    ]
    bh = len(info_rows) * 23 + 14
    pdf.rect(26, y - bh, w - 52, bh, stroke=1, fill=0)
    ry = y - 18
    for lbl, val in info_rows:
        pdf.setFillColor(colors.HexColor("#555555"))
        pdf.setFont(AR_REG, 9)
        pdf.drawRightString(w - 36, ry, _ar(lbl))
        pdf.setFillColor(colors.HexColor("#111111"))
        if any("\u0600" <= c <= "\u06ff" for c in val):
            pdf.setFont(AR_BOLD, 9.5)
            pdf.drawCentredString(w / 2 - 20, ry, _ar(val))
        else:
            pdf.setFont("Helvetica-Bold", 9)
            pdf.drawCentredString(w / 2 - 20, ry, val)
        ry -= 23

    # Section: الرهون والوضعية الجبائية
    y = y - bh - 16
    pdf.rect(26, y - 78, w - 52, 78, stroke=1, fill=0)
    pdf.setFillColor(colors.HexColor("#444444"))
    pdf.setFont(AR_REG, 9)
    pdf.drawRightString(w - 36, y - 18, _ar("الرهون :"))
    _draw_checkbox(pdf, w - 138, y - 22, 11, checked=False)
    pdf.drawRightString(w - 146, y - 18, _ar("نعم"))
    _draw_checkbox(pdf, w - 210, y - 22, 11, checked=True)
    pdf.drawRightString(w - 218, y - 18, _ar("لا"))

    pdf.drawRightString(w - 280, y - 18, _ar("الإجار :"))
    _draw_checkbox(pdf, w - 342, y - 22, 11, checked=False)
    pdf.drawRightString(w - 350, y - 18, _ar("نعم"))
    _draw_checkbox(pdf, w - 415, y - 22, 11, checked=True)
    pdf.drawRightString(w - 423, y - 18, _ar("لا"))

    pdf.drawRightString(w - 36, y - 44, _ar("الوضعية الجبائية :"))
    _draw_checkbox(pdf, w - 138, y - 48, 11, checked=False)
    pdf.drawRightString(w - 146, y - 44, _ar("غير مسواة لمدة تفوق 12 شهرا و أقل من 24 شهرا"))
    _draw_checkbox(pdf, w - 138, y - 68, 11, checked=False)
    pdf.drawRightString(w - 146, y - 64, _ar("غير مسواة لمدة تفوق 24 شهرا"))

    # Section: معلومات تخص النشاط
    y -= 96
    pdf.setFont(AR_BOLD, 11)
    pdf.setFillColor(colors.HexColor("#111111"))
    pdf.drawCentredString(w / 2, y, _ar("معلومات تخص النشاط"))
    y -= 10
    pdf.rect(26, y - 84, w - 52, 84, stroke=1, fill=0)
    act_rows = [
        ("النشاط الرئيسي :", "الدراسات والاستشارات الهندسية والتقنية", "رمز النشاط : 7112"),
        ("النشاط الثانوي :", "خدمات تقنية ومعمارية مساندة", "رمز النشاط : 7111"),
        ("تاريخ بداية النشاط :", "2020/01/18", ""),
        ("تاريخ الإشهار :", "2020/02/27", ""),
    ]
    ry = y - 18
    for lbl, val, code in act_rows:
        pdf.setFillColor(colors.HexColor("#555555"))
        pdf.setFont(AR_REG, 9)
        pdf.drawRightString(w - 36, ry, _ar(lbl))
        pdf.setFillColor(colors.HexColor("#111111"))
        pdf.setFont(AR_REG, 9)
        pdf.drawCentredString(w / 2 - 10, ry, _ar(val))
        if code:
            pdf.drawString(42, ry, _ar(code))
        ry -= 20

    # Bottom URL
    pdf.setFillColor(colors.HexColor("#444444"))
    pdf.setFont("Helvetica", 6.8)
    pdf.drawString(26, 26, f"https://www.registre-entreprises.tn/rne-public/#/extrait-registre/pm-template/{reference}")
    pdf.drawRightString(w - 26, 26, "1/1")
    _draw_footer_specimen(pdf, w, reference, cin)
    pdf.showPage()
    pdf.save()


# ==============================================================================
# 2. FACTURE STEG — EXACT ICONIC TUNISIAN SKY-BLUE & RED STEG BILL + CCP COUPON
# ==============================================================================
def render_steg_bill_pdf(
    out_path: Path,
    reference: str,
    cin: str,
    holder_ar: str,
    address_ar: str,
    district: str = "EL MENZAH",
):
    _ensure_fonts()
    pdf = canvas.Canvas(str(out_path), pagesize=A4)
    w, h = A4
    steg_blue = colors.HexColor("#0077B6")
    steg_light = colors.HexColor("#E8F4FA")
    steg_red = colors.HexColor("#C8102E")
    border_b = colors.HexColor("#89B8D4")

    # Soft blue tint header band
    pdf.setFillColor(colors.HexColor("#F4FAFD"))
    pdf.rect(0, h - 196, w, 196, stroke=0, fill=1)

    # Top Center STEG Emblem + Bilingual Name
    pdf.setFillColor(steg_blue)
    pdf.circle(w / 2, h - 42, 17, stroke=0, fill=1)
    pdf.setFillColor(colors.white)
    pdf.circle(w / 2 + 3, h - 40, 12, stroke=0, fill=1)
    pdf.setFillColor(steg_red)
    pdf.setFont("Helvetica-Bold", 15)
    pdf.drawCentredString(w / 2 + 3, h - 46, "S")

    pdf.setFillColor(steg_blue)
    pdf.setFont("Helvetica-Bold", 10.5)
    pdf.drawRightString(w / 2 - 24, h - 38, "Societe Tunisienne")
    pdf.drawRightString(w / 2 - 24, h - 51, "de l'Electricite et du Gaz")
    pdf.setFont(AR_BOLD, 11.5)
    pdf.drawString(w / 2 + 24, h - 38, _ar("الشركة التونسية"))
    pdf.drawString(w / 2 + 24, h - 53, _ar("للكهرباء والغاز"))

    # Left Block: Reference, Customer, Barcode, Compteur
    pdf.setFillColor(steg_red)
    pdf.setFont("Helvetica-Bold", 8.5)
    pdf.drawString(26, h - 88, "Reference")
    pdf.setFont(AR_BOLD, 9)
    pdf.drawRightString(275, h - 88, _ar("المرجع"))
    pdf.setFillColor(colors.HexColor("#111111"))
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawCentredString(160, h - 88, "92575 180 0")

    pdf.setFont(AR_BOLD, 9.5)
    pdf.drawCentredString(155, h - 108, _ar(holder_ar))
    pdf.setFont(AR_REG, 8.8)
    pdf.drawCentredString(155, h - 123, _ar(address_ar))
    pdf.setFont("Helvetica-Bold", 8.2)
    pdf.drawCentredString(155, h - 138, f"DOMESTIQUE  |  CIN: {cin}")

    pdf.setFont("Helvetica", 7.8)
    pdf.drawString(26, h - 156, "POS : 95 3 170 19")
    pdf.drawString(26, h - 168, "USAGE : 11")
    _draw_barcode(pdf, 108, h - 168, 105, 22, seed=13)
    pdf.setFont("Helvetica", 7)
    pdf.drawCentredString(160, h - 178, f"260211 11 95 483 {reference[-4:]}")
    pdf.setFont("Helvetica-Bold", 7.5)
    pdf.drawRightString(275, h - 155, "N.Compteur")
    pdf.setFont("Helvetica", 8)
    pdf.drawRightString(275, h - 167, "473950")

    # Right Block: FACTURE / فاتورة + District + Period
    pdf.setFillColor(steg_blue)
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(305, h - 90, "FACTURE")
    pdf.setFont("Helvetica", 6.5)
    pdf.drawString(305, h - 100, "Basse Tension / Basse Pression")
    pdf.setFont(AR_BOLD, 18)
    pdf.drawRightString(w - 26, h - 90, _ar("فاتورة"))
    pdf.setFont(AR_REG, 7)
    pdf.drawRightString(w - 26, h - 101, _ar("جهد منخفض / ضغط منخفض"))

    meta_steg = [
        ("N° Depannage", "71.239.222 / 76.224.800", "رقم التدخل"),
        ("District", f"{district} — 71.285.756", "الإقليم"),
        ("Type de Facture", "فاتورة حقيقية", "نوع الفاتورة"),
        ("Du  2026.09.01", "Au  2026.10.31", "من / إلى"),
    ]
    my = h - 120
    for fr_l, val, ar_l in meta_steg:
        pdf.setFillColor(steg_blue)
        pdf.setFont("Helvetica", 7.5)
        pdf.drawString(305, my, fr_l)
        pdf.setFont(AR_REG, 8)
        pdf.drawRightString(w - 26, my, _ar(ar_l))
        pdf.setFillColor(colors.HexColor("#111111"))
        if any("\u0600" <= c <= "\u06ff" for c in val):
            pdf.setFont(AR_BOLD, 8.2)
            pdf.drawCentredString(438, my, _ar(val))
        else:
            pdf.setFont("Helvetica-Bold", 8)
            pdf.drawCentredString(438, my, val)
        my -= 16

    # Main Blue Section Bar: CONSOMMATION & SERVICES / الإستهلاك و الخدمات
    y = h - 200
    pdf.setFillColor(steg_blue)
    pdf.rect(22, y - 18, w - 44, 18, stroke=0, fill=1)
    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica-Bold", 9)
    pdf.drawString(30, y - 13, "CONSOMMATION & SERVICES")
    pdf.setFont(AR_BOLD, 10)
    pdf.drawRightString(w - 30, y - 13, _ar("الإستهلاك و الخدمات"))

    # Column Headers (Authentic STEG RTL columns!)
    y -= 18
    pdf.setFillColor(steg_light)
    pdf.rect(22, y - 34, w - 44, 34, stroke=0, fill=1)
    pdf.setFillColor(steg_blue)
    col_defs = [
        (38, "TVA %", "نسبة الأداء"),
        (92, "Mt HT", "المبلغ باستثناء"),
        (145, "Prix U.", "سعر الوحدة"),
        (195, "Moy/m", "المعدل الشهري"),
        (242, "Qte", "الكمية"),
        (292, "Nouveau", "الجديد"),
        (340, "Ancien", "القديم"),
        (386, "Mois", "الأشهر"),
        (434, "Puiss.", "القوة"),
        (522, "Libelles", "البيانات"),
    ]
    for cx, fr_h, ar_h in col_defs:
        pdf.setFont(AR_BOLD, 7)
        pdf.drawCentredString(cx, y - 13, _ar(ar_h))
        pdf.setFont("Helvetica-Bold", 6.8)
        pdf.drawCentredString(cx, y - 25, fr_h)

    # Electricite Sub-banner
    y -= 34
    pdf.setFillColor(colors.HexColor("#4DA6D6"))
    pdf.rect(418, y - 15, w - 440, 15, stroke=0, fill=1)
    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica-Bold", 8)
    pdf.drawString(424, y - 11, "Electricite")
    pdf.setFont(AR_BOLD, 8.5)
    pdf.drawRightString(w - 28, y - 11, _ar("كهرباء"))

    y -= 15
    elec_rows = [
        ("7", "106.200", "221", "240", "480", "42794", "42314", "002", "2-30A", "إضاءة — منزلي"),
        ("19", "4.800", "700", "", "", "", "", "002", "2-30A", "المعاليم القارة (Redevances)"),
    ]
    for row in elec_rows:
        pdf.setFillColor(colors.HexColor("#111111"))
        for (cx, _, _), val in zip(col_defs, row):
            if any("\u0600" <= c <= "\u06ff" for c in val):
                pdf.setFont(AR_REG, 8)
                pdf.drawRightString(w - 28, y - 16, _ar(val))
            else:
                pdf.setFont("Helvetica", 8)
                pdf.drawCentredString(cx, y - 16, val)
        y -= 24

    # TOTAL ELECTRICITE bar
    pdf.setStrokeColor(steg_blue)
    pdf.line(22, y, w - 22, y)
    pdf.setFillColor(colors.HexColor("#111111"))
    pdf.setFont("Helvetica-Bold", 8.5)
    pdf.drawCentredString(92, y - 14, "111.000")
    pdf.setFillColor(steg_red)
    pdf.setFont("Helvetica-Bold", 7.8)
    pdf.drawRightString(475, y - 14, "TOTAL ELECTRICITE")
    pdf.setFont(AR_BOLD, 8.5)
    pdf.drawRightString(w - 28, y - 14, _ar("(11) مجموع الكهرباء"))
    y -= 22

    # Gaz Sub-banner
    pdf.setFillColor(colors.HexColor("#4DA6D6"))
    pdf.rect(418, y - 15, w - 440, 15, stroke=0, fill=1)
    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica-Bold", 8)
    pdf.drawString(424, y - 11, "Gaz")
    pdf.setFont(AR_BOLD, 8.5)
    pdf.drawRightString(w - 28, y - 11, _ar("غاز"))
    y -= 15
    gaz_row = ("7", "13.020", "310", "21", "42", "2150", "2108", "002", "G4", "غاز طبيعي")
    pdf.setFillColor(colors.HexColor("#111111"))
    for (cx, _, _), val in zip(col_defs, gaz_row):
        if any("\u0600" <= c <= "\u06ff" for c in val):
            pdf.setFont(AR_REG, 8)
            pdf.drawRightString(w - 28, y - 16, _ar(val))
        else:
            pdf.setFont("Helvetica", 8)
            pdf.drawCentredString(cx, y - 16, val)
    y -= 24

    # TOTAL GAZ + TOTAL CONSOMMATION
    pdf.setStrokeColor(steg_blue)
    pdf.line(22, y, w - 22, y)
    pdf.setFillColor(colors.HexColor("#111111"))
    pdf.setFont("Helvetica-Bold", 8.5)
    pdf.drawCentredString(92, y - 14, "13.020")
    pdf.setFillColor(steg_red)
    pdf.setFont("Helvetica-Bold", 7.8)
    pdf.drawRightString(475, y - 14, "TOTAL GAZ")
    pdf.setFont(AR_BOLD, 8.5)
    pdf.drawRightString(w - 28, y - 14, _ar("(12) مجموع الغاز"))
    y -= 24

    pdf.setFillColor(steg_light)
    pdf.rect(22, y - 18, w - 44, 18, stroke=1, fill=1)
    pdf.setFillColor(colors.HexColor("#111111"))
    pdf.setFont("Helvetica-Bold", 9)
    pdf.drawCentredString(92, y - 13, "124.020")
    pdf.setFillColor(steg_red)
    pdf.setFont("Helvetica-Bold", 8)
    pdf.drawCentredString(w / 2 + 40, y - 13, "TOTAL CONSOMMATION ET SERVICES")
    pdf.setFont(AR_BOLD, 8.5)
    pdf.drawRightString(w - 28, y - 13, _ar("(14) مجموع الإستهلاك والخدمات"))
    y -= 28

    # Bottom Split: Left = Red MONTANT TOTAL & A PAYER | Right = Blue TAXES / الأداءات
    box_h = 112
    # Right Taxes Box
    tx = 290
    tw = w - 22 - tx
    pdf.setFillColor(steg_blue)
    pdf.rect(tx, y - 18, tw, 18, stroke=0, fill=1)
    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica-Bold", 8.5)
    pdf.drawString(tx + 8, y - 13, "TAXES")
    pdf.setFont(AR_BOLD, 9)
    pdf.drawRightString(w - 28, y - 13, _ar("الأداءات"))
    pdf.setStrokeColor(border_b)
    pdf.rect(tx, y - box_h, tw, box_h - 18, stroke=1, fill=0)

    tax_lines = [
        ("4.800", "Contribution CL", "(6) مساهمة الجماعات المحلية"),
        ("6.010", "Contribution RTT", "(7) معلوم الإذاعة والتلفزة"),
        ("2.400", "FTE (Elect/Gaz)", "(8) صندوق الإنتقال الطاقي"),
        ("11.420", "TVA", "(10) الأداء على القيمة المضافة"),
    ]
    ty = y - 34
    for amt, fr_t, ar_t in tax_lines:
        pdf.setFillColor(colors.HexColor("#111111"))
        pdf.setFont("Helvetica-Bold", 8)
        pdf.drawString(tx + 8, ty, amt)
        pdf.setFillColor(steg_blue)
        pdf.setFont("Helvetica", 7.2)
        pdf.drawString(tx + 54, ty, fr_t)
        pdf.setFont(AR_REG, 7.8)
        pdf.drawRightString(w - 28, ty, _ar(ar_t))
        ty -= 16
    pdf.setFillColor(steg_red)
    pdf.setFont("Helvetica-Bold", 8.5)
    pdf.drawString(tx + 8, y - box_h + 6, "24.630")
    pdf.drawString(tx + 54, y - box_h + 6, "TOTAL TAXES")
    pdf.setFont(AR_BOLD, 8)
    pdf.drawRightString(w - 28, y - box_h + 6, _ar("(15) مجموع الأداءات"))

    # Left Montant Total Box (Red Frame)
    pdf.setStrokeColor(steg_red)
    pdf.setLineWidth(1.2)
    pdf.rect(22, y - box_h, 258, box_h, stroke=1, fill=0)
    pdf.setFillColor(colors.HexColor("#FDECEC"))
    pdf.rect(22, y - 22, 258, 22, stroke=0, fill=1)
    pdf.setFillColor(colors.HexColor("#111111"))
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(30, y - 16, "148.650")
    pdf.setFillColor(steg_red)
    pdf.setFont("Helvetica-Bold", 8.5)
    pdf.drawCentredString(145, y - 16, "MONTANT TOTAL")
    pdf.setFont(AR_BOLD, 8.8)
    pdf.drawRightString(272, y - 16, _ar("(16) المبلغ الجملي"))

    pdf.setFillColor(colors.HexColor("#222222"))
    pdf.setFont("Helvetica", 8)
    pdf.drawString(30, y - 40, "+   0.000   Arrieres")
    pdf.setFont(AR_REG, 8)
    pdf.drawRightString(272, y - 40, _ar("(17) دين غير مسدد"))
    pdf.setFont("Helvetica", 8)
    pdf.drawString(30, y - 58, "-   0.000   Paiements precedents")
    pdf.setFont(AR_REG, 8)
    pdf.drawRightString(272, y - 58, _ar("(18) دفوعات سابقة"))

    # Bold Red Bottom Montant a Payer Strip
    y_pay = y - box_h - 34
    pdf.setStrokeColor(steg_red)
    pdf.setLineWidth(1.6)
    pdf.rect(22, y_pay, w - 44, 30, stroke=1, fill=0)
    pdf.setFillColor(colors.HexColor("#111111"))
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(34, y_pay + 10, "148.650 DT")
    pdf.setFillColor(steg_red)
    pdf.setFont(AR_BOLD, 9)
    pdf.drawString(124, y_pay + 16, _ar("(19) المبلغ المطلوب"))
    pdf.setFont("Helvetica-Bold", 7.8)
    pdf.drawString(124, y_pay + 5, "Montant a payer")
    pdf.setFillColor(colors.HexColor("#111111"))
    pdf.setFont(AR_BOLD, 9.5)
    pdf.drawCentredString(322, y_pay + 10, _ar("مائة وثمانية وأربعون دينار و 650 ملّيم"))
    pdf.setFillColor(steg_blue)
    pdf.setFont(AR_REG, 7.2)
    pdf.drawRightString(w - 28, y_pay + 18, _ar("الرجاء الدفع قبل: 2026.12.25"))
    pdf.drawRightString(w - 28, y_pay + 6, _ar("القراءة المقبلة: 2027.01.05"))

    # Perforated Bottom CCP Postal Payment Coupon
    pdf.setStrokeColor(steg_blue)
    pdf.setLineWidth(0.8)
    pdf.setDash(4, 3)
    pdf.line(18, 160, w - 18, 160)
    pdf.setDash()
    pdf.setFillColor(colors.HexColor("#F2F9FC"))
    pdf.rect(22, 28, w - 44, 128, stroke=0, fill=1)

    pdf.setFillColor(steg_blue)
    pdf.setFont(AR_BOLD, 10)
    pdf.drawCentredString(w / 2, 138, _ar("بطاقة إيداع بحساب جاري"))
    pdf.setFont("Helvetica-Bold", 9)
    pdf.drawCentredString(w / 2, 124, "Bulletin de versement CCP")
    pdf.setFont(AR_BOLD, 9.5)
    pdf.drawString(145, 134, _ar("البريد"))
    pdf.setFont("Helvetica-Bold", 8.5)
    pdf.drawString(145, 122, "Poste")

    _draw_barcode(pdf, 50, 74, 145, 22, seed=19)
    pdf.setFillColor(colors.white)
    pdf.setStrokeColor(border_b)
    pdf.rect(220, 44, 330, 34, stroke=1, fill=1)
    pdf.setFillColor(steg_blue)
    pdf.setFont("Helvetica-Bold", 7.5)
    pdf.drawCentredString(248, 66, "Code")
    pdf.drawCentredString(315, 66, "Montant")
    pdf.drawCentredString(425, 66, "Reference")
    pdf.drawCentredString(522, 66, "Cle")
    pdf.setFillColor(colors.HexColor("#111111"))
    pdf.setFont("Helvetica-Bold", 8.8)
    pdf.drawCentredString(248, 51, "0701")
    pdf.drawCentredString(315, 51, "148.650")
    pdf.drawCentredString(425, 51, f"0000095925751800")
    pdf.drawCentredString(522, 51, "8 E")

    _draw_footer_specimen(pdf, w, reference, cin)
    pdf.showPage()
    pdf.save()


# ==============================================================================
# 3. ONPF PROPERTY TITLE — EXACT TAN GEOMETRIC BORDER + ART. 387 + 7-COL TABLE
# ==============================================================================
def render_onpf_property_title_pdf(
    out_path: Path,
    reference: str,
    cin: str,
    owner_ar: str,
    parcel_no: str,
    address_ar: str,
    area_str: str,
):
    _ensure_fonts()
    pdf = canvas.Canvas(str(out_path), pagesize=A4)
    w, h = A4
    tan = colors.HexColor("#B59E78")
    tan_light = colors.HexColor("#E8DEC8")
    ink = colors.HexColor("#1A1A1A")

    # Iconic Tan Geometric Diamond Frame around the entire A4 page (matching real ONPF!)
    pdf.setStrokeColor(tan)
    pdf.setFillColor(tan_light)
    margin = 20
    step = 11
    # Top & Bottom diamond strips
    for x in range(margin, int(w - margin - step), step):
        for by in (h - margin - 26, margin + 22):
            for row in range(2):
                dy = by + row * step
                p = pdf.beginPath()
                p.moveTo(x + step / 2, dy)
                p.lineTo(x + step, dy + step / 2)
                p.lineTo(x + step / 2, dy + step)
                p.lineTo(x, dy + step / 2)
                p.close()
                pdf.drawPath(p, stroke=1, fill=1)
    # Left & Right diamond strips
    for y_pos in range(margin + 44, int(h - margin - 26), step):
        for bx in (margin, w - margin - 22):
            for col in range(2):
                dx = bx + col * step
                p = pdf.beginPath()
                p.moveTo(dx + step / 2, y_pos)
                p.lineTo(dx + step, y_pos + step / 2)
                p.lineTo(dx + step / 2, y_pos + step)
                p.lineTo(dx, y_pos + step / 2)
                p.close()
                pdf.drawPath(p, stroke=1, fill=1)

    # Inner clean white sheet
    ix, iy, iw, ih = margin + 26, margin + 48, w - 2 * (margin + 26), h - 2 * margin - 78
    pdf.setFillColor(colors.white)
    pdf.setStrokeColor(tan)
    pdf.setLineWidth(0.8)
    pdf.rect(ix, iy, iw, ih, stroke=1, fill=1)

    # Top-Right Official Ministry + ONPF Hierarchy
    pdf.setFillColor(ink)
    pdf.setFont(AR_BOLD, 10)
    pdf.drawCentredString(ix + iw - 92, h - 68, _ar("الجمهورية التونسية"))
    pdf.drawCentredString(ix + iw - 92, h - 82, _ar("وزارة أملاك الدولة والشؤون العقارية"))
    pdf.drawCentredString(ix + iw - 92, h - 96, _ar("إدارة الملكية العقارية"))
    pdf.drawCentredString(ix + iw - 92, h - 110, _ar("الإدارة الجهوية للملكية العقارية"))
    pdf.drawCentredString(ix + iw - 92, h - 124, _ar("بتونس"))

    # Top-Center Official Tunisian Coat of Arms + Shadowed Box "شهادة ملكية"
    _draw_coat_of_arms(pdf, w / 2, h - 66, height=40)

    # Shadowed Title Box (exactly like Image 4!)
    tx, ty, tw, th = ix + 34, h - 114, 240, 32
    pdf.setFillColor(colors.HexColor("#333333"))
    pdf.rect(tx + 3, ty - 3, tw, th, stroke=0, fill=1)
    pdf.setFillColor(colors.white)
    pdf.setStrokeColor(ink)
    pdf.rect(tx, ty, tw, th, stroke=1, fill=1)
    pdf.setFillColor(ink)
    pdf.setFont(AR_BOLD, 17)
    pdf.drawCentredString(tx + tw / 2, ty + 9, _ar("شهادة ملكية"))

    # ONPF QR square under top-right
    _draw_qr(pdf, ix + iw - 116, h - 186, 48, f"https://cpf.gov.tn/verify/{reference}")

    # Centered Property Title Identifier
    pdf.setFont(AR_BOLD, 14)
    pdf.drawCentredString(w / 2 - 20, h - 148, _ar(f"معرف الرسم العقاري: {parcel_no}"))

    # Legal Article 387 Citation
    pdf.setFont(AR_REG, 8.8)
    pdf.drawRightString(ix + iw - 140, h - 174, _ar("عملا بالفصل 387 من مجلة الحقوق العينية وبعد الاطلاع على مضمون"))
    pdf.drawRightString(ix + iw - 140, h - 188, _ar("السجل العقاري في حالته الحاضرة، يشهد حافظ الملكية العقارية أن وضعية السجل العقاري"))
    pdf.drawRightString(ix + iw - 140, h - 202, _ar("بعنوان الرسم المذكور هي التالية:"))

    # Right-aligned Property Metadata Block (exact fields from real ONPF!)
    y = h - 230
    prop_fields = [
        ("اسم العقار:", "عقار المنزه السكني", f"المساحة: {area_str}    التجزئة: 1000 جزء"),
        ("محتوى العقار:", "أرض صالحة للبناء وبناية سكنية", ""),
        ("صبغة العقار:", "سكنية حضرية", ""),
        ("مجموع القطع:", "1   القطعة عدد: 01 من المثال", ""),
        ("موقع العقار:", address_ar, ""),
        ("طبيعة الإحداث:", "استخراج — ترسيم عقاري", f"المرجع: {reference}"),
        ("الرسم الأصلي:", f"{parcel_no}", "تاريخ التحيين: 2026/12/05"),
    ]
    for lbl, val, extra in prop_fields:
        pdf.setFont(AR_BOLD, 9)
        pdf.drawRightString(ix + iw - 14, y, _ar(f"{lbl} {val}"))
        if extra:
            pdf.setFont(AR_REG, 8.5)
            pdf.drawString(ix + 18, y, _ar(extra))
        y -= 19

    # Owner & Registration Table (exact 7-column layout from Image 4!)
    y -= 10
    pdf.setFont(AR_BOLD, 11)
    pdf.drawCentredString(w / 2, y, _ar("هوية المالك(ين) وموضوع الملكية ومراجع ترسيمها"))
    y -= 14

    tbl_x = ix + 10
    tbl_w = iw - 20
    # Columns from left to right (RTL reading order)
    # [عدد السند | العدد | المجلد | الإيداع | التاريخ | موضوع الملكية | الهوية | العدد الرتبي]
    col_x = [tbl_x, tbl_x + 48, tbl_x + 86, tbl_x + 124, tbl_x + 168, tbl_x + 222, tbl_x + 292, tbl_x + tbl_w - 34, tbl_x + tbl_w]
    hdr_h = 44
    row_h = 68

    pdf.setStrokeColor(ink)
    pdf.setLineWidth(0.7)
    pdf.rect(tbl_x, y - hdr_h - row_h, tbl_w, hdr_h + row_h, stroke=1, fill=0)
    pdf.line(tbl_x, y - hdr_h, tbl_x + tbl_w, y - hdr_h)
    for idx_c, cx in enumerate(col_x[1:-1], start=1):
        top_line_y = y - 20 if idx_c in {2, 3, 4} else y
        pdf.line(cx, y - hdr_h - row_h, cx, top_line_y)

    # Sub-header line for مراجع الترسيم
    pdf.line(col_x[1], y - 20, col_x[5], y - 20)
    pdf.setFont(AR_BOLD, 7.8)
    pdf.drawCentredString((col_x[1] + col_x[5]) / 2, y - 14, _ar("مراجع الترسيم"))
    sub_hdrs = [
        ((col_x[0] + col_x[1]) / 2, "عدد السند"),
        ((col_x[1] + col_x[2]) / 2, "العدد"),
        ((col_x[2] + col_x[3]) / 2, "المجلد"),
        ((col_x[3] + col_x[4]) / 2, "الإيداع"),
        ((col_x[4] + col_x[5]) / 2, "التاريخ"),
        ((col_x[5] + col_x[6]) / 2, "موضوع الملكية"),
        ((col_x[6] + col_x[7]) / 2, "الهوية - الجنسية - العنوان"),
        ((col_x[7] + col_x[8]) / 2, "الرتبي"),
    ]
    for cx, txt in sub_hdrs:
        pdf.drawCentredString(cx, y - 34, _ar(txt))

    # Table Row Data
    ry = y - hdr_h - 22
    pdf.setFont("Helvetica", 8)
    pdf.drawCentredString((col_x[1] + col_x[2]) / 2, ry, "426")
    pdf.drawCentredString((col_x[2] + col_x[3]) / 2, ry, "14")
    pdf.setFont(AR_REG, 8)
    pdf.drawCentredString((col_x[3] + col_x[4]) / 2, ry, _ar("تونس"))
    pdf.setFont("Helvetica", 7.8)
    pdf.drawCentredString((col_x[4] + col_x[5]) / 2, ry, "2018/05/14")
    pdf.setFont(AR_BOLD, 8.2)
    pdf.drawCentredString((col_x[5] + col_x[6]) / 2, ry, _ar("1000 جزء"))
    pdf.drawCentredString((col_x[5] + col_x[6]) / 2, ry - 14, _ar("(ملكية خالصة)"))
    pdf.setFont(AR_BOLD, 8.5)
    pdf.drawRightString(col_x[7] - 6, ry, _ar(f"{owner_ar} — تونسي"))
    pdf.setFont(AR_REG, 7.8)
    pdf.drawRightString(col_x[7] - 6, ry - 14, _ar(f"ب.ت.و عدد: {cin}"))
    pdf.drawRightString(col_x[7] - 6, ry - 28, _ar(address_ar))
    pdf.setFont("Helvetica-Bold", 8.5)
    pdf.drawCentredString((col_x[7] + col_x[8]) / 2, ry, "1/1")

    # المجموع bar
    y_tot = y - hdr_h - row_h - 26
    pdf.rect(tbl_x, y_tot, tbl_w, 20, stroke=1, fill=0)
    pdf.setFont(AR_BOLD, 9)
    pdf.drawCentredString(w / 2, y_tot + 6, _ar("المجموع : 1000 جزء  —  لا يوجد أي تقييد أو رهن أو عقلة"))

    # Bottom ONPF page footer bar + legal notice
    pdf.rect(tbl_x, iy + 18, tbl_w, 18, stroke=1, fill=0)
    pdf.setFont(AR_REG, 8)
    pdf.drawString(tbl_x + 8, iy + 23, _ar("صفحة 1 من 1"))
    pdf.drawCentredString(w / 2, iy + 23, _ar("تاريخ آخر تحيين: 2026/12/05"))
    pdf.drawRightString(tbl_x + tbl_w - 8, iy + 23, _ar(f"معرف الرسم العقاري: {parcel_no}"))

    # Serial number & legal caution below diamond border
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(margin + 4, 24, "0509953")
    pdf.rect(175, 22, w - 200, 16, stroke=1, fill=0)
    pdf.setFont(AR_REG, 7.2)
    pdf.drawCentredString(175 + (w - 200) / 2, 27, _ar("ملاحظة: لا تقبل النسخ أو الصور الشمسية من هذه الوثيقة من قبل السلط الإدارية والقضائية"))
    _draw_footer_specimen(pdf, w, reference, cin)
    pdf.showPage()
    pdf.save()


# ==============================================================================
# 4. DIPLOME NATIONAL — EXACT LANDSCAPE PARCHMENT + BROWN/GOLD DOUBLE FRAME
# ==============================================================================
def render_diploma_pdf(out_path: Path, reference: str, cin: str, holder_ar: str, holder_fr: str = "MARIEM BEN SALEM", is_copy: bool = False):
    _ensure_fonts()
    page_size = landscape(A4)
    pdf = canvas.Canvas(str(out_path), pagesize=page_size)
    w, h = page_size
    brown = colors.HexColor("#5C4018")
    gold = colors.HexColor("#B8964C")
    parchment = colors.HexColor("#F8F2E2")
    ink = colors.HexColor("#1A1A1A")

    # Warm parchment backdrop + subtle marble accent bands
    pdf.setFillColor(parchment)
    pdf.rect(0, 0, w, h, stroke=0, fill=1)
    pdf.setFillColor(colors.HexColor("#F2E8CF"))
    pdf.ellipse(-60, h * 0.35, w * 0.55, h * 0.95, stroke=0, fill=1)
    pdf.ellipse(w * 0.48, -40, w + 80, h * 0.58, stroke=0, fill=1)

    # Thick dark-brown outer frame + thin inner gold border (matching Image 5!)
    pdf.setStrokeColor(brown)
    pdf.setLineWidth(8)
    pdf.rect(24, 24, w - 48, h - 48, stroke=1, fill=0)
    pdf.setStrokeColor(gold)
    pdf.setLineWidth(1.2)
    pdf.rect(34, 34, w - 68, h - 68, stroke=1, fill=0)

    # Top-Left French Header
    pdf.setFillColor(ink)
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawCentredString(165, h - 64, "REPUBLIQUE TUNISIENNE")
    pdf.setFont("Helvetica-Bold", 9.5)
    pdf.drawCentredString(165, h - 79, "MINISTERE DE L'ENSEIGNEMENT SUPERIEUR")
    pdf.drawCentredString(165, h - 92, "UNIVERSITE DE TUNIS — ESSTED")
    pdf.setFont("Helvetica", 8)
    pdf.drawCentredString(165, h - 106, f"Ref : {reference}")

    # Top-Right Arabic Header
    pdf.setFont(AR_BOLD, 12)
    pdf.drawCentredString(w - 165, h - 64, _ar("الجمهورية التونسية"))
    pdf.setFont(AR_BOLD, 10)
    pdf.drawCentredString(w - 165, h - 81, _ar("وزارة التعليم العالي والبحث العلمي"))
    pdf.drawCentredString(w - 165, h - 96, _ar("جامعة تونس — المدرسة العليا لعلوم وتكنولوجيات التصميم"))

    # Top-Center Official Tunisian Coat of Arms + Giant Classic DIPLOME
    _draw_coat_of_arms(pdf, w / 2, h - 76, height=62)

    pdf.setFillColor(ink)
    pdf.setFont("Times-Bold", 42)
    pdf.drawCentredString(w / 2, h - 148, "DIPLÔME")

    # Legal Decree Preamble
    pdf.setFont("Helvetica", 7.6)
    preamble = [
        "- Vu la loi n° 2008-19 du 25 fevrier 2008 relative a l'enseignement superieur et les textes qui l'ont modifiee et completee,",
        "- Vu le decret n° 2008-3123 du 22 septembre 2008 fixant le cadre general du regime des etudes et les conditions d'obtention du diplome national de licence,",
        "- Vu le proces-verbal des deliberations du jury en date du 21/06/2015 attestant que l'interesse(e) remplit les conditions requises pour l'attribution du diplome :",
    ]
    py = h - 170
    for line in preamble:
        pdf.drawString(62, py, line)
        py -= 13

    # Main Recipient & Degree Fields
    y = h - 232
    pdf.setFont("Helvetica", 11)
    pdf.drawString(68, y, "Il est decerne le :")
    pdf.setFont("Helvetica-Bold", 15)
    pdf.drawString(190, y, "DIPLÔME NATIONAL DE LICENCE EN DESIGN")

    y -= 30
    pdf.setFont("Helvetica", 11)
    pdf.drawString(68, y, "Specialite :")
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(190, y, "Design Espace & Communication Visuelle")

    y -= 28
    pdf.setFont("Helvetica", 11)
    pdf.drawString(68, y, "Mention :")
    pdf.setFont("Helvetica-Bold", 12.5)
    pdf.drawString(190, y, "Tres Bien")
    pdf.setFont("Helvetica", 11)
    pdf.drawString(490, y, "Session :")
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(552, y, "Juin 2015")

    y -= 28
    pdf.setFont("Helvetica", 11)
    pdf.drawString(68, y, "a Mr, Melle, Mme :")
    pdf.setFont("Helvetica-Bold", 13.5)
    pdf.drawString(190, y, f"{holder_fr}")
    pdf.setFont(AR_BOLD, 13)
    pdf.drawRightString(w - 72, y, _ar(holder_ar))

    y -= 28
    pdf.setFont("Helvetica", 11)
    pdf.drawString(68, y, "Ne(e) le :")
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(190, y, "11/04/1992")
    pdf.setFont("Helvetica", 11)
    pdf.drawString(360, y, "a :")
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(388, y, "TUNIS")

    y -= 28
    pdf.setFont("Helvetica", 11)
    pdf.drawString(68, y, "CIN n° :")
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(190, y, cin)
    pdf.setFont("Helvetica", 11)
    pdf.drawString(360, y, "Nationalite :")
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(442, y, "Tunisienne")

    # Bottom Left Serial & Notice + Bottom Right Director Stamp
    pdf.setFont("Helvetica-Bold", 8.5)
    pdf.drawString(58, 76, "N° : LIC.D 15/042")
    pdf.setFont("Helvetica", 7.8)
    pdf.drawString(58, 62, "NB : Ce Diplome n'est delivre qu'une seule fois")

    pdf.setFont("Helvetica", 9.5)
    pdf.drawRightString(w - 76, 128, "Fait a Tunis le 05/07/2015")
    pdf.setFont("Helvetica-Bold", 9.5)
    pdf.drawRightString(w - 76, 112, "LE DIRECTEUR DE L'ETABLISSEMENT")
    _draw_round_stamp(pdf, w - 155, 76, 32, "وزارة التعليم العالي", "جامعة تونس", "المدير", "#1D4E89")

    if is_copy:
        pdf.saveState()
        pdf.translate(w / 2, h / 2)
        pdf.rotate(26)
        pdf.setFillColor(colors.Color(0.65, 0.12, 0.12, alpha=0.18))
        pdf.setFont("Helvetica-Bold", 54)
        pdf.drawCentredString(0, 0, "COPIE A CERTIFIER")
        pdf.restoreState()

    _draw_footer_specimen(pdf, w, reference, cin)
    pdf.showPage()
    pdf.save()


# ==============================================================================
# 5. SCANNED CIN COPY SHEET PDF (ACTUAL EMBEDDED TUNISIAN CIN FRONT + BACK!)
# ==============================================================================
def render_cin_copies_sheet_pdf(
    out_path: Path,
    reference: str,
    primary_cin: str,
    title_ar: str,
    card_entries: list,
):
    """
    Renders an authentic scanned photocopy sheet of real specimen Tunisian CIN cards
    (front + back pairs side by side on A4 pages, just like Tunisian citizens scan
    their IDs onto A4 paper for Birth Registration or Marriage Contract dossiers!).
    card_entries: list of (role_label_ar, front_png_path, back_png_path)
    """
    _ensure_fonts()
    pdf = canvas.Canvas(str(out_path), pagesize=A4)
    w, h = A4

    # Up to 2 people (4 card images: 2 rows x 2 cols) per A4 page
    chunks = [card_entries[i : i + 2] for i in range(0, len(card_entries), 2)]
    for page_idx, chunk in enumerate(chunks, start=1):
        # Clean subtle paper header (Arabic title on top right, French ref cleanly below on left)
        pdf.setFillColor(colors.HexColor("#1A1A1A"))
        pdf.setFont(AR_BOLD, 12)
        pdf.drawRightString(w - 30, h - 34, _ar(title_ar))
        pdf.setFont("Helvetica", 7.6)
        pdf.setFillColor(colors.HexColor("#555555"))
        pdf.drawString(30, h - 49, f"REPUBLIQUE TUNISIENNE — COPIES CIN  |  REF: {reference}  (Page {page_idx}/{len(chunks)})")
        pdf.setStrokeColor(colors.HexColor("#CCCCCC"))
        pdf.line(30, h - 56, w - 30, h - 56)

        card_w = 250
        card_h = 158
        y_positions = [h - 245, h - 475]
        for row_idx, (role_ar, front_path, back_path) in enumerate(chunk):
            ry = y_positions[row_idx]
            pdf.setFillColor(colors.HexColor("#222222"))
            pdf.setFont(AR_BOLD, 10)
            pdf.drawRightString(w - 34, ry + card_h + 10, _ar(role_ar))

            # Draw subtle photocopy border + ACTUAL Front CIN on right & Back CIN on left
            pdf.setStrokeColor(colors.HexColor("#B8B8B8"))
            pdf.setLineWidth(0.6)
            # Front card (right)
            fx = w - 34 - card_w
            pdf.drawImage(str(front_path), fx, ry, width=card_w, height=card_h, preserveAspectRatio=False)
            pdf.rect(fx, ry, card_w, card_h, stroke=1, fill=0)
            # Back card (left)
            bx = 34
            pdf.drawImage(str(back_path), bx, ry, width=card_w, height=card_h, preserveAspectRatio=False)
            pdf.rect(bx, ry, card_w, card_h, stroke=1, fill=0)

            pdf.setFillColor(colors.HexColor("#666666"))
            pdf.setFont(AR_REG, 8)
            pdf.drawCentredString(fx + card_w / 2, ry - 12, _ar("الوجه الأمامي (Recto)"))
            pdf.drawCentredString(bx + card_w / 2, ry - 12, _ar("الوجه الخلفي (Verso)"))

        _draw_footer_specimen(pdf, w, reference, primary_cin)
        pdf.showPage()
    pdf.save()


# ==============================================================================
# 6. QUITUS MUNICIPAL — RECETTE DES FINANCES (شهادة إبراء المعاليم البلدية)
# ==============================================================================
def render_tax_quitus_pdf(out_path: Path, reference: str, cin: str, taxpayer_ar: str, address_ar: str):
    _ensure_fonts()
    pdf = canvas.Canvas(str(out_path), pagesize=A4)
    w, h = A4
    green = colors.HexColor("#1B4D3E")

    pdf.setFillColor(green)
    pdf.rect(25, h - 94, w - 50, 68, stroke=0, fill=1)
    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica-Bold", 9.5)
    pdf.drawString(36, h - 46, "REPUBLIQUE TUNISIENNE — MINISTERE DES FINANCES")
    pdf.setFont("Helvetica", 8.5)
    pdf.drawString(36, h - 62, "Recette des Finances — Tunis Centre")
    pdf.drawString(36, h - 78, f"QUITUS MUNICIPAL N° {reference}")

    pdf.setFont(AR_BOLD, 11.5)
    pdf.drawRightString(w - 36, h - 46, _ar("الجمهورية التونسية — وزارة المالية"))
    pdf.setFont(AR_REG, 9.5)
    pdf.drawRightString(w - 36, h - 64, _ar("الإدارة العامة للمحاسبة العمومية والاستخلاص — القباضة المالية"))
    pdf.setFont(AR_BOLD, 9.5)
    pdf.drawRightString(w - 36, h - 80, _ar("شهادة إبراء في خلاص المعاليم البلدية"))

    pdf.setFillColor(green)
    pdf.setFont(AR_BOLD, 16)
    pdf.drawCentredString(w / 2, h - 134, _ar("شهادة إبراء في خلاص المعاليم الراجعة للجماعات المحلية"))
    pdf.setFont("Helvetica-Bold", 10)
    pdf.setFillColor(colors.HexColor("#333333"))
    pdf.drawCentredString(w / 2, h - 152, "QUITUS DE PAIEMENT DES TAXES MUNICIPALES (TIB / TCL)")

    pdf.setStrokeColor(green)
    pdf.roundRect(35, h - 252, w - 70, 84, 4, stroke=1, fill=0)
    pdf.setFillColor(colors.HexColor("#111111"))
    pdf.setFont(AR_BOLD, 10)
    pdf.drawRightString(w - 48, h - 190, _ar(f"المطالب بالأداء: {taxpayer_ar}"))
    pdf.setFont(AR_REG, 9.5)
    pdf.drawRightString(w - 48, h - 212, _ar(f"رقم بطاقة التعريف الوطنية: {cin}    |    الفصل البلدي: 2026 / 4118"))
    pdf.drawRightString(w - 48, h - 234, _ar(f"عنوان العقار / النشاط: {address_ar}"))

    y = h - 280
    pdf.setFillColor(green)
    pdf.rect(35, y - 24, w - 70, 24, stroke=0, fill=1)
    pdf.setFillColor(colors.white)
    pdf.setFont(AR_BOLD, 9)
    pdf.drawRightString(w - 48, y - 16, _ar("السنة الجبائية"))
    pdf.drawRightString(w - 145, y - 16, _ar("نوع المعلوم البلدي"))
    pdf.drawRightString(w - 340, y - 16, _ar("رقم الوصل (Quittance)"))
    pdf.drawString(50, y - 16, "Montant / Statut")

    tax_rows = [
        ("2024", "المعلوم على العقارات المبنية (TIB)", "QT-2024-88214", "185.000 DT — PAYE"),
        ("2025", "المعلوم على العقارات المبنية (TIB)", "QT-2025-91402", "185.000 DT — PAYE"),
        ("2026", "المعلوم على العقارات المبنية (TIB)", "QT-2026-04118", "190.000 DT — PAYE"),
    ]
    y -= 24
    for yr, kind, qn, amt in tax_rows:
        pdf.setStrokeColor(colors.HexColor("#BFD4CC"))
        pdf.rect(35, y - 28, w - 70, 28, stroke=1, fill=0)
        pdf.setFillColor(colors.HexColor("#111111"))
        pdf.setFont(AR_BOLD, 9.5)
        pdf.drawRightString(w - 58, y - 18, yr)
        pdf.setFont(AR_REG, 9)
        pdf.drawRightString(w - 145, y - 18, _ar(kind))
        pdf.setFont("Helvetica", 8.5)
        pdf.drawRightString(w - 340, y - 18, qn)
        pdf.setFillColor(green)
        pdf.setFont("Helvetica-Bold", 8.5)
        pdf.drawString(50, y - 18, amt)
        y -= 28

    pdf.setFillColor(colors.HexColor("#222222"))
    pdf.setFont(AR_REG, 10)
    pdf.drawRightString(w - 42, y - 34, _ar("يشهد قابض المالية بتونس المركز أن المعني بالأمر قد سدّد كامل المعاليم البلدية المستوجبة إلى غاية سنة 2026."))
    pdf.drawRightString(w - 42, y - 54, _ar("سُلّمت هذه الشهادة للاستظهار بها لدى مصالح البلدية (رخصة بناء / إشغال رصيف / تقسيم)."))

    pdf.setFont(AR_BOLD, 10)
    pdf.drawRightString(w - 60, 140, _ar("قابض المالية بتونس المركز"))
    _draw_round_stamp(pdf, 125, 128, 40, "وزارة المالية", "القباضة المالية", "تونس المركز", "#1B4D3E")
    _draw_footer_specimen(pdf, w, reference, cin)
    pdf.showPage()
    pdf.save()


# ==============================================================================
# 7. MINISTRY OF HEALTH MEDICAL CERTIFICATES (PREMARITAL / BIRTH / DEATH)
# ==============================================================================
def render_medical_certificate_pdf(out_path: Path, kind: str, reference: str, cin: str, person_ar: str, details_lines: list):
    _ensure_fonts()
    pdf = canvas.Canvas(str(out_path), pagesize=A4)
    w, h = A4
    med_teal = colors.HexColor("#0E6251")

    pdf.setStrokeColor(med_teal)
    pdf.setLineWidth(1.5)
    pdf.rect(28, 36, w - 56, h - 72, stroke=1, fill=0)

    pdf.setFillColor(med_teal)
    pdf.setFont(AR_BOLD, 11.5)
    pdf.drawRightString(w - 42, h - 58, _ar("الجمهورية التونسية"))
    pdf.setFont(AR_BOLD, 10.5)
    pdf.drawRightString(w - 42, h - 76, _ar("وزارة الصحة"))
    pdf.setFont("Helvetica-Bold", 8.5)
    pdf.drawString(42, h - 58, "REPUBLIQUE TUNISIENNE")
    pdf.drawString(42, h - 72, "MINISTERE DE LA SANTE")
    pdf.setFont("Helvetica", 8)
    pdf.drawString(42, h - 88, f"REF: {reference}")

    if kind == "premarital":
        title_ar = "الشهادة الطبية السابقة للزواج"
        subtitle_ar = "طبقا للقانون عدد 46 لسنة 1964 والمنشور عدد 58 لسنة 1996"
        hospital_ar = "مركز الصحة الأساسية بالمنزه — تونس"
    elif kind == "birth":
        title_ar = "شهادة ولادة طبية"
        subtitle_ar = "مسلّمة من قسم طبّ التوليد وأمراض النساء"
        hospital_ar = "المستشفى الجامعي شارل نيكول — تونس"
    else:
        title_ar = "شهادة طبية تثبت الوفاة"
        subtitle_ar = "شهادة طبية رسمية لترسيم الوفاة ورخصة الدفن"
        hospital_ar = "المستشفى الجامعي الرابطة — تونس"

    pdf.setFont(AR_REG, 9.5)
    pdf.drawRightString(w - 42, h - 94, _ar(hospital_ar))

    pdf.setFillColor(med_teal)
    pdf.setFont(AR_BOLD, 17)
    pdf.drawCentredString(w / 2, h - 138, _ar(title_ar))
    pdf.setFont(AR_REG, 9.5)
    pdf.setFillColor(colors.HexColor("#444444"))
    pdf.drawCentredString(w / 2, h - 158, _ar(subtitle_ar))
    pdf.line(90, h - 168, w - 90, h - 168)

    y = h - 196
    pdf.setFillColor(colors.HexColor("#111111"))
    pdf.setFont(AR_BOLD, 10)
    pdf.drawRightString(w - 48, y, _ar("إني الممضي أسفله، الدكتور: طارق بن عمار — طبيب مرسّم بعمادة الأطباء التونسيين تحت عدد 18422"))
    y -= 26
    pdf.setFont(AR_BOLD, 10)
    pdf.drawRightString(w - 48, y, _ar(f"أشهد أنني قمت بفحص المعني(ة) بالأمر: {person_ar} (ب.ت.و: {cin})"))
    y -= 28

    pdf.setFillColor(colors.HexColor("#F2F9F7"))
    box_h = 26 * len(details_lines) + 20
    pdf.roundRect(45, y - box_h, w - 90, box_h, 4, stroke=1, fill=1)
    ly = y - 22
    pdf.setFillColor(colors.HexColor("#111111"))
    for lbl, val in details_lines:
        pdf.setFont(AR_BOLD, 9.5)
        pdf.drawRightString(w - 58, ly, _ar(f"• {lbl}:"))
        pdf.setFont(AR_REG, 9.5)
        pdf.drawRightString(w - 235, ly, _ar(val))
        ly -= 26

    y = y - box_h - 24
    if kind == "premarital":
        pdf.setFont(AR_BOLD, 10)
        pdf.setFillColor(med_teal)
        pdf.drawRightString(w - 48, y, _ar("التنصيصات الطبية والفحوصات الإجبارية:"))
        y -= 22
        pdf.setFillColor(colors.HexColor("#111111"))
        pdf.setFont(AR_REG, 9.2)
        for chk in (
            "فصيلة الدم وعامل الريزوس (ABO / Rhésus) — تم الاطلاع على النتيجة وإعلام المعني بالأمر.",
            "الفحص السريري الكامل والفحوصات المخبرية والتهاب الكبد الفيروسي (HBsAg).",
            "تقديم الإرشادات الوقائية والطبية حول الحمل والتلقيح والعوامل الوراثية.",
        ):
            _draw_checkbox(pdf, w - 62, y - 2, 10, checked=True, stroke_hex="#0E6251")
            pdf.drawRightString(w - 70, y, _ar(chk))
            y -= 22

    y -= 16
    pdf.setFont(AR_BOLD, 9.8)
    pdf.drawRightString(w - 48, y, _ar("وبناءً على ذلك، سُلّمت هذه الشهادة الطبية للمعني(ة) بالأمر للاستظهار بها لدى مصالح البلدية."))
    pdf.setFont(AR_REG, 9.5)
    pdf.drawRightString(w - 48, y - 26, _ar("حُرّر بتونس في 05 ديسمبر 2026"))

    _draw_oval_doctor_stamp(
        pdf, 130, 122, 62, 30,
        ["الدكتور طارق بن عمار", "عمادة الأطباء عدد 18422", "وزارة الصحة — تونس"],
        "#0E6251",
    )
    _draw_footer_specimen(pdf, w, reference, cin)
    pdf.showPage()
    pdf.save()


# ==============================================================================
# 8. ARCHITECTURAL / SUBDIVISION / SIDEWALK CAD BLUEPRINT PLAN
# ==============================================================================
def render_cad_plan_pdf(out_path: Path, kind: str, reference: str, cin: str, owner_ar: str, title_ar: str, subtitle_fr: str, location_ar: str):
    _ensure_fonts()
    pdf = canvas.Canvas(str(out_path), pagesize=A4)
    w, h = A4
    bp_blue = colors.HexColor("#1B365D")
    grid_c = colors.HexColor("#DCE6F2")

    pdf.setStrokeColor(grid_c)
    pdf.setLineWidth(0.35)
    for gx in range(36, int(w - 30), 20):
        pdf.line(gx, 40, gx, h - 40)
    for gy in range(40, int(h - 36), 20):
        pdf.line(36, gy, w - 36, gy)

    pdf.setStrokeColor(bp_blue)
    pdf.setLineWidth(1.8)
    pdf.rect(24, 34, w - 48, h - 68, stroke=1, fill=0)
    pdf.setLineWidth(0.6)
    pdf.rect(30, 40, w - 60, h - 80, stroke=1, fill=0)

    pdf.setFillColor(bp_blue)
    pdf.setFont("Helvetica-Bold", 9)
    pdf.drawString(42, h - 58, "REPUBLIQUE TUNISIENNE — ORDRE DES ARCHITECTES DE TUNISIE")
    pdf.setFont("Helvetica", 8)
    pdf.drawString(42, h - 72, f"{subtitle_fr}  |  REF: {reference}")
    pdf.setFont(AR_BOLD, 12)
    pdf.drawRightString(w - 42, h - 60, _ar(title_ar))
    pdf.setFont(AR_REG, 9)
    pdf.drawRightString(w - 42, h - 76, _ar("هيئة المهندسين المعماريين بالبلاد التونسية"))

    nx, ny = 82, h - 135
    pdf.setStrokeColor(bp_blue)
    pdf.setFillColor(bp_blue)
    pdf.setLineWidth(1.2)
    pdf.circle(nx, ny, 16, stroke=1, fill=0)
    pdf.line(nx, ny - 12, nx, ny + 12)
    pdf.setFont("Helvetica-Bold", 9)
    pdf.drawCentredString(nx, ny + 20, "N")

    dx, dy, dw, dh = 75, 260, w - 150, 390
    pdf.setStrokeColor(bp_blue)
    pdf.setFillColor(colors.white)
    pdf.setLineWidth(2.2)

    if kind == "architectural":
        pdf.rect(dx, dy, dw, dh, stroke=1, fill=1)
        pdf.setLineWidth(1.4)
        pdf.line(dx + dw * 0.48, dy, dx + dw * 0.48, dy + dh)
        pdf.line(dx, dy + dh * 0.55, dx + dw, dy + dh * 0.55)
        pdf.line(dx + dw * 0.48, dy + dh * 0.25, dx + dw, dy + dh * 0.25)
        pdf.setLineWidth(0.7)
        pdf.arc(dx + 80, dy - 18, dx + 120, dy + 22, 0, 90)
        pdf.arc(dx + dw * 0.48 - 18, dy + dh * 0.65, dx + dw * 0.48 + 18, dy + dh * 0.65 + 36, 90, 90)
        pdf.setFillColor(bp_blue)
        pdf.setFont(AR_BOLD, 10)
        pdf.drawCentredString(dx + dw * 0.24, dy + dh * 0.76, _ar("قاعة استقبال (38 م²)"))
        pdf.drawCentredString(dx + dw * 0.74, dy + dh * 0.76, _ar("غرفة نوم رئيسية (24 م²)"))
        pdf.drawCentredString(dx + dw * 0.24, dy + dh * 0.28, _ar("مطبخ وقاعة أكل (28 م²)"))
        pdf.drawCentredString(dx + dw * 0.74, dy + dh * 0.40, _ar("غرفة نوم 2 (16 م²)"))
        pdf.drawCentredString(dx + dw * 0.74, dy + dh * 0.12, _ar("حمام + بهو (14 م²)"))
        pdf.setFont("Helvetica-Bold", 8.5)
        pdf.drawCentredString(dx + dw / 2, dy + dh + 14, "14.50 m")
        pdf.drawCentredString(dx + dw / 2, dy - 18, "FACADE PRINCIPALE — 14.50 m (ECHELLE 1:100)")
        pdf.drawString(dx + dw + 10, dy + dh / 2, "11.20 m")
    elif kind == "subdivision":
        pdf.rect(dx, dy, dw, dh, stroke=1, fill=1)
        pdf.setFillColor(colors.HexColor("#EAECEE"))
        pdf.rect(dx, dy + dh * 0.42, dw, dh * 0.16, stroke=1, fill=1)
        pdf.setFillColor(bp_blue)
        pdf.setFont(AR_BOLD, 10)
        pdf.drawCentredString(dx + dw / 2, dy + dh * 0.48, _ar("طريق عمومي مبرمج — عرض 12.00 م"))
        lot_w = dw / 3
        for col in range(3):
            lx = dx + col * lot_w
            pdf.setLineWidth(1.2)
            pdf.rect(lx, dy + dh * 0.58, lot_w, dh * 0.42, stroke=1, fill=0)
            pdf.rect(lx, dy, lot_w, dh * 0.42, stroke=1, fill=0)
            pdf.setFont(AR_BOLD, 9.5)
            pdf.drawCentredString(lx + lot_w / 2, dy + dh * 0.78, _ar(f"مقسم {col + 1}"))
            pdf.drawCentredString(lx + lot_w / 2, dy + dh * 0.20, _ar(f"مقسم {col + 4}"))
            pdf.setFont("Helvetica", 8)
            pdf.drawCentredString(lx + lot_w / 2, dy + dh * 0.70, "400 m2")
            pdf.drawCentredString(lx + lot_w / 2, dy + dh * 0.12, "400 m2")
    else:
        pdf.rect(dx, dy, dw, dh, stroke=1, fill=1)
        pdf.setFillColor(colors.HexColor("#E5E8E8"))
        pdf.rect(dx, dy, dw, dh * 0.35, stroke=1, fill=1)
        pdf.setFillColor(colors.HexColor("#F4F6F7"))
        pdf.rect(dx, dy + dh * 0.35, dw, dh * 0.35, stroke=1, fill=1)
        pdf.setFillColor(colors.HexColor("#FADBD8"))
        pdf.setStrokeColor(colors.HexColor("#B03A2E"))
        pdf.setLineWidth(1.6)
        pdf.rect(dx + 90, dy + dh * 0.42, dw - 180, dh * 0.22, stroke=1, fill=1)
        pdf.setFillColor(bp_blue)
        pdf.setFont(AR_BOLD, 10)
        pdf.drawCentredString(dx + dw / 2, dy + dh * 0.84, _ar("واجهة المحل التجاري"))
        pdf.drawCentredString(dx + dw / 2, dy + dh * 0.16, _ar("الطريق العام — شارع الحبيب بورقيبة"))
        pdf.setFillColor(colors.HexColor("#922B21"))
        pdf.drawCentredString(dx + dw / 2, dy + dh * 0.52, _ar("المساحة المطلوبة لإشغال الرصيف: 8.00 م² (4.00م × 2.00م)"))

    cx, cy, cw, ch = 220, 56, w - 258, 165
    pdf.setStrokeColor(bp_blue)
    pdf.setFillColor(colors.white)
    pdf.setLineWidth(1.4)
    pdf.rect(cx, cy, cw, ch, stroke=1, fill=1)
    pdf.setFillColor(bp_blue)
    pdf.rect(cx, cy + ch - 24, cw, 24, stroke=0, fill=1)
    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica-Bold", 8.5)
    pdf.drawString(cx + 8, cy + ch - 16, "CARTOUCHE TECHNIQUE / PROJET")
    pdf.setFont(AR_BOLD, 9)
    pdf.drawRightString(cx + cw - 8, cy + ch - 16, _ar("البطاقة الفنية للمثال"))

    c_rows = [
        ("المالك / صاحب المشروع", f"{owner_ar} (CIN {cin})"),
        ("الموقع", location_ar),
        ("المهندس المعماري", "مهدي العياري — مرسّم بهيئة المهندسين (ONAT)"),
        ("المرجع والسلم", f"{reference}  |  Echelle 1:100"),
    ]
    ry = cy + ch - 44
    pdf.setFillColor(colors.HexColor("#111111"))
    for lbl, val in c_rows:
        pdf.setFont(AR_BOLD, 8.2)
        pdf.drawRightString(cx + cw - 8, ry, _ar(f"{lbl}:"))
        pdf.setFont(AR_REG, 8.2)
        pdf.drawRightString(cx + cw - 110, ry, _ar(val))
        pdf.setStrokeColor(colors.HexColor("#D6DFEA"))
        pdf.line(cx, ry - 8, cx + cw, ry - 8)
        ry -= 30

    _draw_round_stamp(pdf, 118, 138, 40, "هيئة المهندسين", "معماري مرسّم", "ONAT — تونس", "#1B365D")
    _draw_footer_specimen(pdf, w, reference, cin)
    pdf.showPage()
    pdf.save()


# ==============================================================================
# 9. POLICE LOSS DECLARATION, FORMAL LETTERS & SUPPORTING CIVIL EXTRACTS
# ==============================================================================
def render_police_loss_declaration_pdf(out_path: Path, reference: str, cin: str, holder_ar: str, address_ar: str):
    _ensure_fonts()
    pdf = canvas.Canvas(str(out_path), pagesize=A4)
    w, h = A4
    navy = colors.HexColor("#1C2833")

    pdf.setStrokeColor(navy)
    pdf.setLineWidth(1.2)
    pdf.rect(28, 36, w - 56, h - 72, stroke=1, fill=0)

    pdf.setFillColor(navy)
    pdf.setFont(AR_BOLD, 11)
    pdf.drawRightString(w - 44, h - 58, _ar("الجمهورية التونسية"))
    pdf.setFont(AR_BOLD, 10)
    pdf.drawRightString(w - 44, h - 75, _ar("وزارة الداخلية — الإدارة العامة للأمن الوطني"))
    pdf.setFont(AR_REG, 9.5)
    pdf.drawRightString(w - 44, h - 92, _ar("منطقة الأمن الوطني بتونس المدينة — مركز باب البحر"))

    pdf.setFont("Helvetica-Bold", 8.5)
    pdf.drawString(44, h - 58, "REPUBLIQUE TUNISIENNE")
    pdf.setFont("Helvetica", 8)
    pdf.drawString(44, h - 72, "Declaration de Perte — Police Nationale")
    pdf.drawString(44, h - 86, f"PV N° {reference}")

    pdf.setFont(AR_BOLD, 17)
    pdf.drawCentredString(w / 2, h - 144, _ar("شهادة في التصريح بالضياع"))
    pdf.line(150, h - 154, w - 150, h - 154)

    lines = [
        "بتاريخ اليوم الخامس من شهر ديسمبر سنة ألفين وستة وعشرين (05/12/2026)،",
        f"حضر لدينا بمركز الأمن الوطني بباب البحر المواطن: {holder_ar}،",
        f"صاحب بطاقة التعريف الوطنية عدد: {cin}، القاطن بـ: {address_ar}،",
        "وصرّح على شرفه وبكامل مسؤوليته القانونية بضياع الدفتر العائلي الأصلي المسجّل ببلدية تونس.",
        "",
        "وقد تمّ ترسيم هذا التصريح بدفتر الضياعات تحت عدد 2026/1148،",
        "وسُلّمت له هذه الشهادة للاستظهار بها لدى مصالح بلدية تونس قصد استخراج نظير من الدفتر العائلي.",
    ]
    y = h - 205
    pdf.setFont(AR_REG, 11)
    for line in lines:
        if line:
            pdf.drawRightString(w - 48, y, _ar(line))
        y -= 28

    pdf.setFont(AR_BOLD, 10)
    pdf.drawRightString(w - 58, 175, _ar("إمضاء المصرح"))
    pdf.drawString(82, 175, _ar("رئيس مركز الأمن الوطني بباب البحر"))
    _draw_round_stamp(pdf, 145, 118, 40, "وزارة الداخلية", "الأمن الوطني", "مركز باب البحر", "#1C2833")
    _draw_footer_specimen(pdf, w, reference, cin)
    pdf.showPage()
    pdf.save()


def render_formal_letter_pdf(out_path: Path, reference: str, cin: str, header_ar: str, title_ar: str, body_lines: list, show_legalization_box: bool = False):
    _ensure_fonts()
    pdf = canvas.Canvas(str(out_path), pagesize=A4)
    w, h = A4
    ink = colors.HexColor("#1A1A1A")

    pdf.setFillColor(ink)
    pdf.setFont(AR_BOLD, 11)
    pdf.drawRightString(w - 44, h - 56, _ar("الجمهورية التونسية"))
    pdf.setFont(AR_REG, 9.5)
    pdf.drawRightString(w - 44, h - 74, _ar(header_ar))
    pdf.setFont("Helvetica", 8)
    pdf.drawString(44, h - 56, "REPUBLIQUE TUNISIENNE — MUNICIPALITE DE TUNIS")
    pdf.drawString(44, h - 70, f"REF: {reference}  |  Date: 05/12/2026")

    pdf.setFont(AR_BOLD, 16)
    pdf.drawCentredString(w / 2, h - 126, _ar(title_ar))
    pdf.line(140, h - 136, w - 140, h - 136)

    y = h - 184
    pdf.setFont(AR_REG, 11)
    for line in body_lines:
        if line:
            pdf.drawRightString(w - 48, y, _ar(line))
        y -= 28

    pdf.setFont(AR_BOLD, 10.5)
    pdf.drawRightString(w - 64, 178, _ar("إمضاء المعني(ة) بالأمر"))
    pdf.rect(w - 200, 115, 145, 52, stroke=1, fill=0)

    if show_legalization_box:
        pdf.setStrokeColor(colors.HexColor("#777777"))
        pdf.setDash(3, 3)
        pdf.rect(52, 115, 175, 68, stroke=1, fill=0)
        pdf.setDash()
        pdf.setFont(AR_REG, 8.5)
        pdf.setFillColor(colors.HexColor("#555555"))
        pdf.drawCentredString(139, 154, _ar("فضاء مخصّص للتعريف بالإمضاء"))
        pdf.drawCentredString(139, 136, _ar("بلدية تونس"))

    _draw_footer_specimen(pdf, w, reference, cin)
    pdf.showPage()
    pdf.save()


def render_supporting_civil_extract_pdf(out_path: Path, section_title_ar: str, reference: str, cin: str, act_year: int, act_number: str, rows: list, marginal_notes_ar: str = "لا شيء"):
    _ensure_fonts()
    pdf = canvas.Canvas(str(out_path), pagesize=A4)
    w, h = A4
    _draw_authentic_tunisian_civil_extract(
        pdf=pdf,
        page_width=w,
        page_height=h,
        section_title_ar=section_title_ar,
        governorate_ar="تونس",
        delegation_ar="باب البحر",
        municipality_ar="تونس",
        district_ar="باب البحر",
        imada_ar="لافاييت",
        civil_id_number=f"00{cin}",
        act_year=act_year,
        act_number=act_number,
        rows=rows,
        marginal_notes_ar=marginal_notes_ar,
        verification_url=f"http://127.0.0.1:8000/verify/{reference}/",
        public_reference=reference,
    )
    pdf.setFillColor(colors.HexColor("#777777"))
    pdf.setFont("Helvetica", 6)
    pdf.drawCentredString(w / 2, 7, f"EBALADIYA-TN-TEMPLATE | {reference} | CIN {cin}")
    pdf.showPage()
    pdf.save()
