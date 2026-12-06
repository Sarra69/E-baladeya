import io
import logging
import secrets
from pathlib import Path
from uuid import uuid4

import qrcode
from arabic_reshaper import reshape
from bidi.algorithm import get_display
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.files.base import ContentFile
from django.db import DatabaseError, transaction
from django.db.models import Q
from django.db.utils import IntegrityError
from django.urls import reverse
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from .models import (
    Application,
    Citizen,
    CivilStatusRecord,
    FamilyRelationship,
    GeneratedDocument,
)
from .municipal_registry import (
    ARABIC_CITIZEN_PROFILES,
    get_arabic_citizen_profile,
)

logger = logging.getLogger(__name__)

PROTOTYPE_NOTICE = "DOCUMENT DE DÉMONSTRATION — NON OFFICIEL"
PROTOTYPE_NOTICE_AR = "نموذج تجريبي لمنصة إي-بلدية — غير مخصّص للاستعمال الرسمي"
UNAVAILABLE_VALUE = "غير متوفر في السجل التجريبي"
ARABIC_FONT_NAME = "EBaladiyaArabic"
ARABIC_FONT_BOLD_NAME = "EBaladiyaArabicBold"
ARABIC_FONT_CANDIDATES = (
    "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf",
)
ARABIC_BOLD_CANDIDATES = (
    "C:/Windows/Fonts/arialbd.ttf",
    "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
)

TUNISIAN_MONTHS_AR = {
    1: "جانفي",
    2: "فيفري",
    3: "مارس",
    4: "أفريل",
    5: "ماي",
    6: "جوان",
    7: "جويلية",
    8: "أوت",
    9: "سبتمبر",
    10: "أكتوبر",
    11: "نوفمبر",
    12: "ديسمبر",
}


ARABIC_DAY_WORDS = {
    1: "غُرّة", 2: "الثاني", 3: "الثالث", 4: "الرابع", 5: "الخامس",
    6: "السادس", 7: "السابع", 8: "الثامن", 9: "التاسع", 10: "العاشر",
    11: "الحادي عشر", 12: "الثاني عشر", 13: "الثالث عشر", 14: "الرابع عشر",
    15: "الخامس عشر", 16: "السادس عشر", 17: "السابع عشر", 18: "الثامن عشر",
    19: "التاسع عشر", 20: "العشرين", 21: "الواحد والعشرين", 22: "الثاني والعشرين",
    23: "الثالث والعشرين", 24: "الرابع والعشرين", 25: "الخامس والعشرين",
    26: "السادس والعشرين", 27: "السابع والعشرين", 28: "الثامن والعشرين",
    29: "التاسع والعشرين", 30: "الثلاثين", 31: "الواحد والثلاثين",
}

ARABIC_UNITS = {
    1: "واحد", 2: "اثنين", 3: "ثلاثة", 4: "أربعة", 5: "خمسة",
    6: "ستة", 7: "سبعة", 8: "ثمانية", 9: "تسعة",
}
ARABIC_TEENS = {
    10: "عشرة", 11: "أحد عشر", 12: "اثني عشر", 13: "ثلاثة عشر",
    14: "أربعة عشر", 15: "خمسة عشر", 16: "ستة عشر", 17: "سبعة عشر",
    18: "ثمانية عشر", 19: "تسعة عشر",
}
ARABIC_TENS = {
    2: "عشرين", 3: "ثلاثين", 4: "أربعين", 5: "خمسين",
    6: "ستين", 7: "سبعين", 8: "ثمانين", 9: "تسعين",
}


def _year_in_arabic_words(year):
    """Convert a Gregorian year (e.g. 1992 or 2016) into formal Tunisian Arabic words."""
    if year < 1900 or year > 2099:
        return str(year)
    rem = year % 100
    if rem == 0:
        rem_text = ""
    elif rem < 10:
        rem_text = ARABIC_UNITS[rem]
    elif rem < 20:
        rem_text = ARABIC_TEENS[rem]
    else:
        u = rem % 10
        t = rem // 10
        rem_text = f"{ARABIC_UNITS[u]} و{ARABIC_TENS[t]}" if u else ARABIC_TENS[t]

    if year >= 2000:
        return f"ألفين و{rem_text}" if rem_text else "ألفين"
    return f"ألف وتسعمائة و{rem_text}" if rem_text else "ألف وتسعمائة"


def _tunisian_date_ar(dt):
    month_name = TUNISIAN_MONTHS_AR.get(dt.month, str(dt.month))
    return f"{dt.day:02d} {month_name} {dt.year}"


def _tunisian_date_in_words_ar(dt):
    """Authentic Tunisian بلسان القلم date wording."""
    month_name = TUNISIAN_MONTHS_AR.get(dt.month, str(dt.month))
    day_word = ARABIC_DAY_WORDS.get(dt.day, str(dt.day))
    year_word = _year_in_arabic_words(dt.year)
    if dt.day == 1:
        return f"غُرّة {month_name} سنة {year_word}"
    return f"{day_word} من شهر {month_name} سنة {year_word}"


def _clean_act_number(reference_number):
    digits = "".join(ch for ch in str(reference_number or "") if ch.isdigit())
    return digits.zfill(4) if digits else str(reference_number or "0001")


def _arabic_font_path():
    candidates = [
        settings.ARABIC_FONT_PATH,
        *ARABIC_FONT_CANDIDATES,
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return candidate
    raise ImproperlyConfigured(
        "An Arabic-capable TTF font is required. Set ARABIC_FONT_PATH."
    )


def _register_arabic_font():
    registered = pdfmetrics.getRegisteredFontNames()
    regular_path = _arabic_font_path()
    if ARABIC_FONT_NAME not in registered:
        pdfmetrics.registerFont(TTFont(ARABIC_FONT_NAME, regular_path))
    if ARABIC_FONT_BOLD_NAME not in registered:
        bold_path = next(
            (p for p in ARABIC_BOLD_CANDIDATES if Path(p).is_file()),
            regular_path,
        )
        pdfmetrics.registerFont(TTFont(ARABIC_FONT_BOLD_NAME, bold_path))


def _visual_text(value):
    value = str(value)
    if any("\u0600" <= character <= "\u06ff" for character in value):
        return get_display(reshape(value))
    return value


def _wrapped_lines(value, font_name, font_size, max_width):
    words = str(value).split() or [""]
    lines = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        if (
            pdfmetrics.stringWidth(_visual_text(candidate), font_name, font_size)
            <= max_width
        ):
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def _parent_values(citizen):
    relationships = FamilyRelationship.objects.filter(
        related_person=citizen,
        relationship_type__in=[
            FamilyRelationship.RelationshipType.FATHER,
            FamilyRelationship.RelationshipType.MOTHER,
        ],
    ).select_related("person")
    parents = {
        relationship.relationship_type: relationship.person
        for relationship in relationships
    }

    def parent_value(relationship_type):
        parent = parents.get(relationship_type)
        if parent is None:
            return UNAVAILABLE_VALUE
        nat = (
            "تونسي"
            if relationship_type == FamilyRelationship.RelationshipType.FATHER
            else "تونسية"
        )
        ar_profile = get_arabic_citizen_profile(parent)
        if ar_profile:
            name = f"{ar_profile['first_name_ar']} {ar_profile['last_name_ar']}"
            occupation = ar_profile.get("profession_ar") or UNAVAILABLE_VALUE
            return f"{name} — {occupation} — {nat}"
        name = f"{parent.first_name} {parent.last_name}".strip()
        occupation = parent.occupation
        if not occupation or "DEVTEST" in occupation.upper():
            occupation = UNAVAILABLE_VALUE
        return f"{name} — {occupation} — {nat}"

    return (
        parent_value(FamilyRelationship.RelationshipType.FATHER),
        parent_value(FamilyRelationship.RelationshipType.MOTHER),
    )


def _declarant_value(citizen):
    father_rel = (
        FamilyRelationship.objects.filter(
            related_person=citizen,
            relationship_type=FamilyRelationship.RelationshipType.FATHER,
        )
        .select_related("person")
        .first()
    )
    if father_rel and father_rel.person:
        father = father_rel.person
        ar_profile = get_arabic_citizen_profile(father)
        if ar_profile:
            name = f"{ar_profile['first_name_ar']} {ar_profile['last_name_ar']}"
            prof = ar_profile.get("profession_ar") or ""
            return f"الأب: {name} — {prof}" if prof else f"الأب: {name}"
        name = f"{father.first_name} {father.last_name}".strip()
        return f"الأب: {name}"
    return "الأب / المصرّح القانوني"


def _birth_fields(citizen, record):
    father, mother = _parent_values(citizen)
    if citizen.gender == Citizen.Gender.MALE:
        gender = "ذكر"
    elif citizen.gender == Citizen.Gender.FEMALE:
        gender = "أنثى"
    else:
        gender = UNAVAILABLE_VALUE

    ar_profile = get_arabic_citizen_profile(citizen)
    full_name = (
        f"{ar_profile['first_name_ar']} {ar_profile['last_name_ar']}"
        if ar_profile
        else f"{citizen.first_name} {citizen.last_name}".strip()
    )
    place = ar_profile.get("pob_ar") or citizen.place_of_birth or UNAVAILABLE_VALUE

    return [
        ("الاسم واللقب", full_name),
        ("تاريخ الولادة", record.event_date.strftime("%d/%m/%Y")),
        ("مكان الولادة", place),
        ("جنس المولود (ذكر أو أنثى)", gender),
        ("اسم الأب ولقبه وحرفته وجنسيته", father),
        ("اسم الأم ولقبها وحرفتها وجنسيتها", mother),
        ("تاريخ الإعلام", record.event_date.strftime("%d/%m/%Y")),
        ("اسم من قام بالإعلام ولقبه وحرفته والمحكمة", _declarant_value(citizen)),
        ("اسم ضابط الحالة المدنية وصفته", "بوابة إي-بلدية الرسمية (بلدية تونس) — إصدار إلكتروني آلي"),
    ]


def _marginal_marriage_note(citizen):
    death = (
        CivilStatusRecord.objects.filter(
            citizen=citizen,
            record_type=CivilStatusRecord.RecordType.DEATH,
            status=CivilStatusRecord.Status.REGISTERED,
        ).first()
    )
    marriage = (
        CivilStatusRecord.objects.filter(
            record_type=CivilStatusRecord.RecordType.MARRIAGE,
            status=CivilStatusRecord.Status.REGISTERED,
        )
        .filter(Q(citizen=citizen) | Q(related_citizen=citizen))
        .select_related("citizen", "related_citizen")
        .first()
    )
    notes = []
    is_female = (
        citizen.gender == Citizen.Gender.FEMALE
        or get_arabic_citizen_profile(citizen).get("gender") == "female"
    )
    if marriage is not None:
        spouse = (
            marriage.related_citizen
            if marriage.citizen_id == citizen.pk
            else marriage.citizen
        )
        spouse_ar = get_arabic_citizen_profile(spouse)
        spouse_name = (
            f"{spouse_ar['first_name_ar']} {spouse_ar['last_name_ar']}"
            if spouse_ar
            else f"{spouse.first_name} {spouse.last_name}"
        )
        verb = "تزوّجت" if is_female else "تزوّج"
        notes.append(
            f"{verb} بـ {spouse_name} بمقتضى عقد الزواج عدد {_clean_act_number(marriage.reference_number)} "
            f"المبرم بتاريخ {_tunisian_date_in_words_ar(marriage.event_date)} "
            f"ببلدية تونس (نظام التفرقة في الأملاك)."
        )
    if death is not None:
        verb_d = "توفيت" if is_female else "توفي"
        notes.append(
            f"{verb_d} بتاريخ {_tunisian_date_in_words_ar(death.event_date)} "
            f"(رسم وفاة عدد {_clean_act_number(death.reference_number)})."
        )
    return " ".join(notes) if notes else "لا شيء"


def build_verification_qr_png(verification_url):
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=12,
        border=4,
    )
    qr.add_data(verification_url)
    qr.make(fit=True)
    image = qr.make_image(fill_color="black", back_color="white")
    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def _draw_authentic_tunisian_civil_extract(
    pdf,
    page_width,
    page_height,
    section_title_ar,
    governorate_ar,
    delegation_ar,
    municipality_ar,
    district_ar,
    imada_ar,
    civil_id_number,
    act_year,
    act_number,
    rows,
    marginal_notes_ar,
    verification_url,
    public_reference,
    row_heights=None,
    header_line1_ar="مضمون",
    header_line2_ar="من دفاتر الحالة المدنية",
    id_label_ar="رقم الحالة المدنية",
):
    """
    Exact layout matching the official Tunisian civil-status extract
    (مضمون من دفاتر الحالة المدنية — الولادات / الزواج / الوفيات):
    - Pure white A4 page
    - Top-right: الجمهورية التونسية / وزارة الداخلية + ولاية / معتمدية / بلدية / الدائرة البلدية / عمادة
    - Top-center: مضمون / من دفاتر الحالة المدنية / [الولادات | الزواج | الوفيات]
    - Top-left: رقم الحالة المدنية + rounded box (سنة / عدد الرسم / تصريح / حكم)
    - Body: 9 crisp rounded-corner white boxes (2 columns: wide left value + right label)
    - Bottom: Left QR verification box + Right الملاحظات rounded box
    """
    margin = 26
    content_width = page_width - 2 * margin
    top_y = page_height - 34

    # 1. Top-Right Header (الجمهورية التونسية / وزارة الداخلية + administrative hierarchy)
    right_x = page_width - margin
    pdf.setFillColor(colors.HexColor("#111111"))
    pdf.setFont(ARABIC_FONT_BOLD_NAME, 10.5)
    pdf.drawCentredString(right_x - 52, top_y, _visual_text("الجمهورية التونسية"))
    pdf.setStrokeColor(colors.HexColor("#555555"))
    pdf.setLineWidth(0.5)
    pdf.line(right_x - 86, top_y - 6, right_x - 18, top_y - 6)
    pdf.setFont(ARABIC_FONT_BOLD_NAME, 10)
    pdf.drawCentredString(right_x - 52, top_y - 18, _visual_text("وزارة الداخلية"))

    admin_lines = [
        ("ولاية:", governorate_ar),
        ("معتمدية:", delegation_ar),
        ("بلدية:", municipality_ar),
        ("الدائرة البلدية:", district_ar),
        ("عمادة:", imada_ar),
    ]
    admin_y = top_y - 46
    for lbl, val in admin_lines:
        pdf.setFont(ARABIC_FONT_NAME, 8.5)
        pdf.drawRightString(right_x, admin_y, _visual_text(f"{lbl} {val}"))
        admin_y -= 14

    # 2. Top-Center Official Stacked Title
    pdf.setFont(ARABIC_FONT_BOLD_NAME, 14)
    pdf.drawCentredString(page_width / 2, top_y - 52, _visual_text(header_line1_ar))
    pdf.setFont(ARABIC_FONT_BOLD_NAME, 12.5)
    pdf.drawCentredString(page_width / 2, top_y - 72, _visual_text(header_line2_ar))
    pdf.setStrokeColor(colors.HexColor("#333333"))
    pdf.setLineWidth(0.6)
    pdf.line(page_width / 2 - 42, top_y - 80, page_width / 2 + 42, top_y - 80)
    pdf.setFont(ARABIC_FONT_BOLD_NAME, 13.5)
    pdf.drawCentredString(page_width / 2, top_y - 98, _visual_text(section_title_ar))

    # 3. Top-Left Civil Status ID + Rounded Metadata Box (سنة / عدد الرسم / تصريح / حكم)
    left_box_w = 132
    pdf.setFont(ARABIC_FONT_NAME, 9)
    pdf.drawCentredString(margin + left_box_w / 2, top_y, _visual_text(id_label_ar))
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawCentredString(margin + left_box_w / 2, top_y - 14, str(civil_id_number))

    meta_box_y = top_y - 104
    meta_box_h = 64
    pdf.setStrokeColor(colors.HexColor("#666666"))
    pdf.setLineWidth(0.65)
    pdf.roundRect(margin, meta_box_y, left_box_w, meta_box_h, 3, stroke=1, fill=0)

    meta_rows = [
        ("سنة", str(act_year)),
        ("عدد الرسم", str(act_number)),
        ("تصريح", "نعم"),
        ("حكم", "—"),
    ]
    my = meta_box_y + meta_box_h - 14
    for lbl, val in meta_rows:
        pdf.setFont(ARABIC_FONT_NAME, 8)
        pdf.setFillColor(colors.HexColor("#333333"))
        pdf.drawRightString(margin + left_box_w - 7, my, _visual_text(lbl))
        pdf.setFillColor(colors.HexColor("#111111"))
        pdf.drawString(margin + 8, my, _visual_text(val))
        my -= 14

    # 4. Main Body — Rounded White Two-Column Boxes (Exact Tunisian Layout)
    label_w = 138
    gap_x = 5
    value_w = content_width - label_w - gap_x
    value_x = margin
    label_x = value_x + value_w + gap_x
    row_y = meta_box_y - 16

    for idx, (label_lines_spec, value_lines_spec) in enumerate(rows):
        default_h = row_heights[idx] if row_heights and idx < len(row_heights) else 44
        label_list = label_lines_spec if isinstance(label_lines_spec, (list, tuple)) else [label_lines_spec]
        value_list = value_lines_spec if isinstance(value_lines_spec, (list, tuple)) else [value_lines_spec]

        # Wrap each text entry nicely
        rendered_labels = []
        for l_text in label_list:
            rendered_labels.extend(_wrapped_lines(l_text, ARABIC_FONT_NAME, 8.5, label_w - 14))
        rendered_values = []
        for v_text in value_list:
            rendered_values.extend(_wrapped_lines(v_text, ARABIC_FONT_BOLD_NAME, 9.5, value_w - 18))

        row_h = max(default_h, 14 + max(len(rendered_labels), len(rendered_values)) * 13)
        if row_y - row_h < 205:
            break

        pdf.setStrokeColor(colors.HexColor("#666666"))
        pdf.setLineWidth(0.65)
        pdf.setFillColor(colors.white)
        pdf.roundRect(value_x, row_y - row_h, value_w, row_h, 3, stroke=1, fill=1)
        pdf.roundRect(label_x, row_y - row_h, label_w, row_h, 3, stroke=1, fill=1)

        # Draw right-column official label
        pdf.setFillColor(colors.HexColor("#1A1A1A"))
        pdf.setFont(ARABIC_FONT_NAME, 8.5)
        l_step = 13
        l_start = row_y - (row_h - len(rendered_labels) * l_step) / 2 - 9
        for li, line in enumerate(rendered_labels):
            pdf.drawRightString(label_x + label_w - 8, l_start - li * l_step, _visual_text(line))

        # Draw left-column value (right-aligned for natural Arabic reading)
        pdf.setFillColor(colors.HexColor("#111111"))
        pdf.setFont(ARABIC_FONT_BOLD_NAME, 9.5)
        v_step = 13.5
        v_start = row_y - (row_h - len(rendered_values) * v_step) / 2 - 9.5
        for vi, line in enumerate(rendered_values):
            pdf.drawRightString(value_x + value_w - 10, v_start - vi * v_step, _visual_text(line))

        row_y -= row_h + 4

    # 5. Bottom Section — Left QR Verification Box + Right الملاحظات Rounded Box
    bottom_y = 32
    bottom_h = 158
    qr_box_w = 198
    notes_x = margin + qr_box_w + 6
    notes_w = content_width - qr_box_w - 6

    pdf.setStrokeColor(colors.HexColor("#666666"))
    pdf.setLineWidth(0.65)
    pdf.setFillColor(colors.white)
    pdf.roundRect(margin, bottom_y, qr_box_w, bottom_h, 3, stroke=1, fill=1)
    pdf.roundRect(notes_x, bottom_y, notes_w, bottom_h, 3, stroke=1, fill=1)

    # QR code inside left box
    pdf.setFillColor(colors.HexColor("#111111"))
    pdf.setFont("Helvetica-Bold", 9.5)
    pdf.drawCentredString(margin + qr_box_w / 2, bottom_y + bottom_h - 17, "E-BALADIYA QR")
    qr_img = ImageReader(io.BytesIO(build_verification_qr_png(verification_url)))
    qr_size = 114
    pdf.drawImage(
        qr_img,
        margin + (qr_box_w - qr_size) / 2,
        bottom_y + 20,
        width=qr_size,
        height=qr_size,
        preserveAspectRatio=True,
        mask="auto",
    )
    pdf.setFont("Helvetica", 6.5)
    pdf.setFillColor(colors.HexColor("#444444"))
    pdf.drawCentredString(margin + qr_box_w / 2, bottom_y + 8, public_reference)

    # Notes inside right box (الملاحظات)
    pdf.setFillColor(colors.HexColor("#111111"))
    pdf.setFont(ARABIC_FONT_BOLD_NAME, 12)
    pdf.drawCentredString(notes_x + notes_w / 2, bottom_y + bottom_h - 20, _visual_text("الملاحظات"))

    pdf.setFont(ARABIC_FONT_NAME, 9.5)
    note_lines = _wrapped_lines(marginal_notes_ar, ARABIC_FONT_NAME, 9.5, notes_w - 24)
    for idx, line in enumerate(note_lines[:5]):
        pdf.drawRightString(
            notes_x + notes_w - 12,
            bottom_y + bottom_h - 46 - idx * 15,
            _visual_text(line),
        )

    pdf.setFont(ARABIC_FONT_NAME, 8.5)
    pdf.setFillColor(colors.HexColor("#333333"))
    pdf.drawRightString(
        notes_x + notes_w - 12,
        bottom_y + 26,
        _visual_text(f"حُرّر ببلدية {municipality_ar} في {_tunisian_date_ar(timezone.localdate())}"),
    )

    # Discreet prototype disclaimer below the official form
    pdf.setFillColor(colors.HexColor("#8B2C2C"))
    pdf.setFont("Helvetica-Bold", 6.5)
    pdf.drawString(margin, 15, PROTOTYPE_NOTICE)
    pdf.setFont(ARABIC_FONT_NAME, 7)
    pdf.drawRightString(page_width - margin, 15, _visual_text(PROTOTYPE_NOTICE_AR))


def render_birth_certificate_pdf(
    citizen,
    record,
    verification_url,
    public_reference,
):
    if (
        record.record_type != CivilStatusRecord.RecordType.BIRTH
        or record.status != CivilStatusRecord.Status.REGISTERED
        or record.citizen_id != citizen.pk
    ):
        raise ValueError(
            "A registered birth record for the selected citizen is required."
        )

    _register_arabic_font()
    page_width, page_height = A4
    output = io.BytesIO()
    pdf = canvas.Canvas(output, pagesize=A4, pageCompression=1)
    pdf.setTitle("مضمون من دفاتر الحالة المدنية — الولادات")
    pdf.setAuthor("E-Baladiya Municipal Civil Registry")

    ar_profile = get_arabic_citizen_profile(citizen)
    father, mother = _parent_values(citizen)
    gender = (
        "ذكر"
        if citizen.gender == Citizen.Gender.MALE
        else "أنثى"
        if citizen.gender == Citizen.Gender.FEMALE
        else UNAVAILABLE_VALUE
    )
    first_ar = ar_profile.get("first_name_ar") or citizen.first_name
    last_ar = ar_profile.get("last_name_ar") or citizen.last_name
    place_ar = ar_profile.get("pob_ar") or citizen.place_of_birth or "تونس"
    gov = (ar_profile.get("governorate_ar") or "تونس").replace("ولاية ", "")
    muni = (ar_profile.get("municipality_ar") or "تونس").replace("بلدية ", "")
    delegation = ar_profile.get("delegation_ar") or muni
    district = (ar_profile.get("district_ar") or muni).replace("الدائرة البلدية ", "")
    imada = ar_profile.get("imada_ar") or muni

    rows = [
        (["الاسم", "اللقب"], [first_ar, last_ar]),
        (["تاريخ الولادة", "اليوم - الشهر والسنة (بلسان القلم)"], _tunisian_date_in_words_ar(record.event_date)),
        ("مكان الولادة", place_ar),
        ("جنس المولود (ذكر أو أنثى)", gender),
        (["اسم الأب ولقبه وحرفته", "وجنسيته"], father),
        (["اسم الأم ولقبها وحرفتها", "وجنسيتها"], mother),
        (["تاريخ الإعلام", "اليوم - الشهر - السنة"], _tunisian_date_in_words_ar(record.event_date)),
        (["اسم من قام بالإعلام ولقبه", "وحرفته أو المحكمة"], _declarant_value(citizen)),
        (["اسم ضابط الحالة المدنية", "وصفته"], f"بوابة إي-بلدية الرسمية (بلدية {muni}) — إصدار إلكتروني آلي"),
    ]

    _draw_authentic_tunisian_civil_extract(
        pdf=pdf,
        page_width=page_width,
        page_height=page_height,
        section_title_ar="الولادات",
        governorate_ar=gov,
        delegation_ar=delegation,
        municipality_ar=muni,
        district_ar=district,
        imada_ar=imada,
        civil_id_number=f"00{citizen.cin or f'{citizen.pk:08d}'}",
        act_year=record.event_date.year,
        act_number=_clean_act_number(record.reference_number),
        rows=rows,
        marginal_notes_ar=_marginal_marriage_note(citizen),
        verification_url=verification_url,
        public_reference=public_reference,
        row_heights=(44, 44, 34, 34, 46, 46, 42, 44, 42),
    )

    pdf.showPage()
    pdf.save()
    return output.getvalue()


def render_death_certificate_pdf(citizen, record, verification_url, public_reference):
    if (
        record.record_type != CivilStatusRecord.RecordType.DEATH
        or record.status != CivilStatusRecord.Status.REGISTERED
        or record.citizen_id != citizen.pk
    ):
        raise ValueError("A registered death record for the selected citizen is required.")

    _register_arabic_font()
    page_width, page_height = A4
    output = io.BytesIO()
    pdf = canvas.Canvas(output, pagesize=A4, pageCompression=1)
    pdf.setTitle("مضمون من دفاتر الحالة المدنية — الوفيات")
    pdf.setAuthor("E-Baladiya Municipal Civil Registry")

    ar_profile = get_arabic_citizen_profile(citizen)
    father, mother = _parent_values(citizen)
    first_ar = ar_profile.get("first_name_ar") or citizen.first_name
    last_ar = ar_profile.get("last_name_ar") or citizen.last_name
    place_ar = ar_profile.get("pob_ar") or citizen.place_of_birth or "تونس"
    prof_ar = ar_profile.get("profession_ar") or citizen.occupation or "—"
    gov = (ar_profile.get("governorate_ar") or "تونس").replace("ولاية ", "")
    muni = (ar_profile.get("municipality_ar") or "تونس").replace("بلدية ", "")
    delegation = ar_profile.get("delegation_ar") or muni
    district = (ar_profile.get("district_ar") or muni).replace("الدائرة البلدية ", "")
    imada = ar_profile.get("imada_ar") or muni

    rows = [
        (["اسم المتوفى", "واللقب"], [first_ar, last_ar]),
        (["تاريخ الوفاة", "اليوم - الشهر والسنة (بلسان القلم)"], _tunisian_date_in_words_ar(record.event_date)),
        ("مكان الوفاة", place_ar),
        (["تاريخ ومكان الولادة"], f"{_tunisian_date_ar(citizen.date_of_birth)} — {place_ar}"),
        ("الحرفة", prof_ar),
        (["اسم الأب ولقبه وحرفته", "وجنسيته"], father),
        (["اسم الأم ولقبها وحرفتها", "وجنسيتها"], mother),
        (["تاريخ الإعلام"], _tunisian_date_in_words_ar(record.event_date)),
        (["اسم ضابط الحالة المدنية", "وصفته"], f"بوابة إي-بلدية الرسمية (بلدية {muni}) — إصدار إلكتروني آلي"),
    ]

    _draw_authentic_tunisian_civil_extract(
        pdf=pdf,
        page_width=page_width,
        page_height=page_height,
        section_title_ar="الوفيات",
        governorate_ar=gov,
        delegation_ar=delegation,
        municipality_ar=muni,
        district_ar=district,
        imada_ar=imada,
        civil_id_number=f"00{citizen.cin or f'{citizen.pk:08d}'}",
        act_year=record.event_date.year,
        act_number=_clean_act_number(record.reference_number),
        rows=rows,
        marginal_notes_ar="لا شيء",
        verification_url=verification_url,
        public_reference=public_reference,
        row_heights=(44, 44, 34, 40, 34, 44, 44, 40, 42),
    )

    pdf.showPage()
    pdf.save()
    return output.getvalue()


def render_marriage_certificate_pdf(record, verification_url, public_reference):
    if (
        record.record_type != CivilStatusRecord.RecordType.MARRIAGE
        or record.status != CivilStatusRecord.Status.REGISTERED
        or record.related_citizen_id is None
    ):
        raise ValueError("A registered marriage record with both spouses is required.")

    _register_arabic_font()
    page_width, page_height = A4
    output = io.BytesIO()
    pdf = canvas.Canvas(output, pagesize=A4, pageCompression=1)
    pdf.setTitle("مضمون من دفاتر الحالة المدنية — الزواج")
    pdf.setAuthor("E-Baladiya Municipal Civil Registry")

    c1, c2 = record.citizen, record.related_citizen
    if c1.gender == Citizen.Gender.FEMALE and c2.gender == Citizen.Gender.MALE:
        husband, wife = c2, c1
    else:
        husband, wife = c1, c2

    h_ar = get_arabic_citizen_profile(husband)
    w_ar = get_arabic_citizen_profile(wife)
    h_name = (
        f"{h_ar['first_name_ar']} {h_ar['last_name_ar']}"
        if h_ar
        else f"{husband.first_name} {husband.last_name}"
    )
    w_name = (
        f"{w_ar['first_name_ar']} {w_ar['last_name_ar']}"
        if w_ar
        else f"{wife.first_name} {wife.last_name}"
    )
    h_pob = h_ar.get("pob_ar") or husband.place_of_birth or "تونس"
    w_pob = w_ar.get("pob_ar") or wife.place_of_birth or "تونس"
    gov = (h_ar.get("governorate_ar") or "تونس").replace("ولاية ", "")
    muni = (h_ar.get("municipality_ar") or "تونس").replace("بلدية ", "")
    delegation = h_ar.get("delegation_ar") or muni
    district = (h_ar.get("district_ar") or muni).replace("الدائرة البلدية ", "")
    imada = h_ar.get("imada_ar") or muni

    rows = [
        (["اسم الزوج ولقبه", "وجنسيته"], f"{h_name} — تونسي"),
        (["تاريخ ومكان ولادة الزوج"], f"{_tunisian_date_ar(husband.date_of_birth)} — {h_pob}"),
        (["اسم الزوجة ولقبها", "وجنسيتها"], f"{w_name} — تونسية"),
        (["تاريخ ومكان ولادة الزوجة"], f"{_tunisian_date_ar(wife.date_of_birth)} — {w_pob}"),
        (["تاريخ إبرام عقد الزواج", "اليوم - الشهر والسنة (بلسان القلم)"], _tunisian_date_in_words_ar(record.event_date)),
        ("مكان إبرام العقد", f"مقر بلدية {muni}"),
        ("الجهة المحرّرة للعقد", "ضابط الحالة المدنية"),
        ("نظام الأملاك بين الزوجين", "نظام التفرقة في الأملاك"),
        (["اسم ضابط الحالة المدنية", "وصفته"], f"بوابة إي-بلدية الرسمية (بلدية {muni}) — إصدار إلكتروني آلي"),
    ]

    _draw_authentic_tunisian_civil_extract(
        pdf=pdf,
        page_width=page_width,
        page_height=page_height,
        section_title_ar="الزواج",
        governorate_ar=gov,
        delegation_ar=delegation,
        municipality_ar=muni,
        district_ar=district,
        imada_ar=imada,
        civil_id_number=f"00{husband.cin or f'{husband.pk:08d}'}",
        act_year=record.event_date.year,
        act_number=_clean_act_number(record.reference_number),
        rows=rows,
        marginal_notes_ar="لا شيء",
        verification_url=verification_url,
        public_reference=public_reference,
        row_heights=(42, 38, 42, 38, 44, 34, 34, 34, 42),
    )

    pdf.showPage()
    pdf.save()
    return output.getvalue()


def _new_public_reference():
    return f"EBAL-BC-{timezone.localdate().year}-{uuid4().hex[:16].upper()}"


def create_or_reuse_birth_certificate(
    application,
    citizen,
    record,
    document_type,
    public_base_url,
):
    with transaction.atomic():
        Application.objects.select_for_update().get(pk=application.pk)
        existing = (
            GeneratedDocument.objects.select_for_update()
            .filter(
                application=application,
                citizen=citizen,
                civil_status_record=record,
                revoked_at__isnull=True,
                delivery_status=GeneratedDocument.DeliveryStatus.AVAILABLE,
            )
            .first()
        )
        if existing and existing.file and existing.file.storage.exists(existing.file.name):
            return existing
        if existing:
            existing.delivery_status = GeneratedDocument.DeliveryStatus.FAILED
            existing.save(update_fields=["delivery_status"])

        reference = _new_public_reference()
        token = secrets.token_urlsafe(32)
        verification_path = reverse(
            "public_certificate_verification",
            kwargs={"token": token},
        )
        verification_url = f"{public_base_url.rstrip('/')}{verification_path}"
        pdf_bytes = render_birth_certificate_pdf(
            citizen,
            record,
            verification_url,
            reference,
        )

        document = GeneratedDocument(
            application=application,
            citizen=citizen,
            civil_status_record=record,
            document_type=document_type,
            public_reference=reference,
            verification_token=token,
            delivery_status=GeneratedDocument.DeliveryStatus.AVAILABLE,
        )
        document.file.save(f"{reference}.pdf", ContentFile(pdf_bytes), save=False)
        try:
            with transaction.atomic():
                document.save()
        except IntegrityError:
            document.file.delete(save=False)
            existing = (
                GeneratedDocument.objects.filter(
                    application=application,
                    citizen=citizen,
                    civil_status_record=record,
                    revoked_at__isnull=True,
                    delivery_status=GeneratedDocument.DeliveryStatus.AVAILABLE,
                )
                .order_by("-generated_at")
                .first()
            )
            if existing and existing.file and existing.file.storage.exists(existing.file.name):
                return existing
            raise
        return document


def upgrade_legacy_birth_certificate(
    document,
    citizen,
    record,
    public_base_url,
):
    if document.public_reference or document.verification_token:
        return document
    if (
        record.record_type != CivilStatusRecord.RecordType.BIRTH
        or record.status != CivilStatusRecord.Status.REGISTERED
        or record.citizen_id != citizen.pk
    ):
        raise ValueError(
            "A registered birth record for the selected citizen is required."
        )

    reference = _new_public_reference()
    token = secrets.token_urlsafe(32)
    verification_path = reverse(
        "public_certificate_verification",
        kwargs={"token": token},
    )
    verification_url = f"{public_base_url.rstrip('/')}{verification_path}"
    pdf_bytes = render_birth_certificate_pdf(
        citizen,
        record,
        verification_url,
        reference,
    )

    storage = document.file.storage
    old_file_name = document.file.name
    document.file.save(f"{reference}.pdf", ContentFile(pdf_bytes), save=False)
    new_file_name = document.file.name
    document.citizen = citizen
    document.civil_status_record = record
    document.public_reference = reference
    document.verification_token = token
    document.delivery_status = GeneratedDocument.DeliveryStatus.AVAILABLE
    try:
        with transaction.atomic():
            document.save(update_fields=[
                "file",
                "citizen",
                "civil_status_record",
                "public_reference",
                "verification_token",
                "delivery_status",
            ])
    except DatabaseError:
        try:
            storage.delete(new_file_name)
        except OSError:
            logger.warning("Could not remove a failed replacement certificate file.")
        raise
    if old_file_name and old_file_name != new_file_name:
        try:
            storage.delete(old_file_name)
        except OSError:
            logger.warning("Could not remove the replaced legacy certificate file.")
    return document


def create_or_reuse_civil_certificate(
    application,
    citizen,
    record,
    document_type,
    public_base_url,
):
    if record.record_type == CivilStatusRecord.RecordType.BIRTH:
        return create_or_reuse_birth_certificate(
            application=application,
            citizen=citizen,
            record=record,
            document_type=document_type,
            public_base_url=public_base_url,
        )

    prefix = "DC" if record.record_type == CivilStatusRecord.RecordType.DEATH else "MC"
    with transaction.atomic():
        Application.objects.select_for_update().get(pk=application.pk)
        existing = (
            GeneratedDocument.objects.select_for_update()
            .filter(
                application=application,
                citizen=citizen,
                civil_status_record=record,
                revoked_at__isnull=True,
                delivery_status=GeneratedDocument.DeliveryStatus.AVAILABLE,
            )
            .first()
        )
        if existing and existing.file and existing.file.storage.exists(existing.file.name):
            return existing

        reference = f"EBAL-{prefix}-{timezone.localdate().year}-{uuid4().hex[:16].upper()}"
        token = secrets.token_urlsafe(32)
        verification_path = reverse("public_certificate_verification", kwargs={"token": token})
        verification_url = f"{public_base_url.rstrip('/')}{verification_path}"

        if record.record_type == CivilStatusRecord.RecordType.DEATH:
            pdf_bytes = render_death_certificate_pdf(citizen, record, verification_url, reference)
        else:
            pdf_bytes = render_marriage_certificate_pdf(record, verification_url, reference)

        document = GeneratedDocument(
            application=application,
            citizen=citizen,
            civil_status_record=record,
            document_type=document_type,
            public_reference=reference,
            verification_token=token,
            delivery_status=GeneratedDocument.DeliveryStatus.AVAILABLE,
        )
        document.file.save(f"{reference}.pdf", ContentFile(pdf_bytes), save=False)
        document.save()
        return document


def render_official_decision_pdf(
    application,
    verification_url,
    public_reference,
    approving_employee=None,
    decision_note="",
    is_automatic=False,
):
    from .i18n import SERVICE_TRANSLATIONS

    _register_arabic_font()
    page_width, page_height = A4
    output = io.BytesIO()
    pdf = canvas.Canvas(output, pagesize=A4, pageCompression=1)
    pdf.setTitle(f"{application.service.name} — E-Baladiya")
    pdf.setAuthor("E-Baladiya Municipal Platform")

    svc_tr = SERVICE_TRANSLATIONS.get(application.service.slug, {})
    title_ar = svc_tr.get("ar", (application.service.name,))[0]

    applicant = application.applicant
    profile = getattr(applicant, "profile", None)
    cin_val = profile.cin if profile and profile.cin else ""
    ar_profile = ARABIC_CITIZEN_PROFILES.get(cin_val, {})
    applicant_name = (
        f"{ar_profile['first_name_ar']} {ar_profile['last_name_ar']}"
        if ar_profile
        else (applicant.get_full_name() or applicant.email)
    )
    muni = (
        ar_profile.get("municipality_ar")
        or (profile.municipality if profile and profile.municipality else "تونس")
    ).replace("بلدية ", "")
    gov = (ar_profile.get("governorate_ar") or "تونس").replace("ولاية ", "")
    delegation = ar_profile.get("delegation_ar") or muni
    district = (ar_profile.get("district_ar") or muni).replace("الدائرة البلدية ", "")
    imada = ar_profile.get("imada_ar") or muni
    address = (
        ar_profile.get("address_ar")
        or (profile.address if profile and profile.address else f"{muni}، تونس")
    )

    FIELD_LABELS_AR = {
        "location": "الموقع / العنوان",
        "address": "العنوان",
        "subject": "الموضوع",
        "notes": "معطيات إضافية",
        "parcel_reference": "مرجع الرسم العقاري",
        "surface_area": "المساحة (م²)",
        "duration": "المدة المطلوبة",
        "ceremony_date": "تاريخ المناسبة",
        "document_title": "نوع الوثيقة",
        "company_name": "اسم المؤسسة",
        "rne_number": "المعرّف الوحيد (RNE)",
    }

    rows = [
        ("مرجع المطلب", application.reference_number),
        (["الاسم واللقب", "صاحب المطلب"], applicant_name),
        ("رقم بطاقة التعريف الوطنية", cin_val or "—"),
        ("العنوان", address),
    ]

    for field in application.fields.all()[:3]:
        if field.value.strip():
            key = field.field_name.strip().lower().replace("-", "_")
            label = FIELD_LABELS_AR.get(key, field.field_name.replace("_", " "))
            rows.append((label, field.value.strip()[:140]))

    if is_automatic:
        rows.append((["طريقة التسليم"], "إصدار إلكتروني بعد التثبّت الآلي"))
    else:
        agent_name = (
            approving_employee.get_full_name() or approving_employee.email
            if approving_employee
            else "العون البلدي المكلف"
        )
        rows.append((["المصادقة البلدية", "العون المكلف"], agent_name))

    note_text = decision_note or (
        f"وثيقة بلدية صادرة عن بلدية {muni} بخصوص المطلب عدد {application.reference_number}."
    )
    _draw_authentic_tunisian_civil_extract(
        pdf=pdf,
        page_width=page_width,
        page_height=page_height,
        section_title_ar=title_ar,
        governorate_ar=gov,
        delegation_ar=delegation,
        municipality_ar=muni,
        district_ar=district,
        imada_ar=imada,
        civil_id_number=application.reference_number,
        act_year=timezone.localdate().year,
        act_number=_clean_act_number(application.reference_number),
        rows=rows,
        marginal_notes_ar=note_text,
        verification_url=verification_url,
        public_reference=public_reference,
        header_line1_ar="وثيقة بلدية",
        header_line2_ar="صادرة عن المصلحة البلدية",
        id_label_ar="مرجع المطلب",
    )
    pdf.showPage()
    pdf.save()
    return output.getvalue()


def create_or_reuse_decision_document(
    application,
    approving_employee=None,
    decision_note="",
    public_base_url="http://127.0.0.1:8000",
    is_automatic=False,
):
    with transaction.atomic():
        Application.objects.select_for_update().get(pk=application.pk)
        existing = (
            GeneratedDocument.objects.select_for_update()
            .filter(
                application=application,
                revoked_at__isnull=True,
                delivery_status=GeneratedDocument.DeliveryStatus.AVAILABLE,
            )
            .first()
        )
        if existing and existing.file and existing.file.storage.exists(existing.file.name):
            return existing

        prefix = "AUTO" if is_automatic else "DOC"
        reference = f"EBAL-{prefix}-{timezone.localdate().year}-{uuid4().hex[:12].upper()}"
        token = secrets.token_urlsafe(32)
        verification_path = reverse("public_certificate_verification", kwargs={"token": token})
        verification_url = f"{public_base_url.rstrip('/')}{verification_path}"

        pdf_bytes = render_official_decision_pdf(
            application=application,
            verification_url=verification_url,
            public_reference=reference,
            approving_employee=approving_employee,
            decision_note=decision_note,
            is_automatic=is_automatic,
        )
        doc_type = (
            f"{application.service.name} (Automatic)"
            if is_automatic
            else f"{application.service.name} (Approved)"
        )
        document = GeneratedDocument(
            application=application,
            document_type=doc_type[:100],
            public_reference=reference,
            verification_token=token,
            delivery_status=GeneratedDocument.DeliveryStatus.AVAILABLE,
            delivered_at=timezone.now(),
        )
        document.file.save(f"{reference}.pdf", ContentFile(pdf_bytes), save=False)
        document.save()
        return document


def attach_uploaded_final_document(application, uploaded_file, document_type):
    reference = f"EBAL-AGT-{timezone.localdate().year}-{uuid4().hex[:12].upper()}"
    token = secrets.token_urlsafe(32)
    document = GeneratedDocument(
        application=application,
        document_type=document_type[:100],
        public_reference=reference,
        verification_token=token,
        delivery_status=GeneratedDocument.DeliveryStatus.AVAILABLE,
        delivered_at=timezone.now(),
    )
    document.file.save(f"{reference}.pdf", uploaded_file, save=False)
    document.save()
    return document
