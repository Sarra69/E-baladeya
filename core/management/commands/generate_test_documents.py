import shutil
from datetime import date
from pathlib import Path

from arabic_reshaper import reshape
from bidi.algorithm import get_display
from django.conf import settings
from django.core.management.base import BaseCommand
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from core.models import Citizen, CivilStatusRecord
from core.municipal_registry import ARABIC_CITIZEN_PROFILES
from core.tunisian_mock_templates import (
    render_cad_plan_pdf,
    render_cin_copies_sheet_pdf,
    render_diploma_pdf,
    render_formal_letter_pdf,
    render_medical_certificate_pdf,
    render_onpf_property_title_pdf,
    render_police_loss_declaration_pdf,
    render_rne_extract_pdf,
    render_steg_bill_pdf,
    render_supporting_civil_extract_pdf,
    render_tax_quitus_pdf,
)

TEMPLATE_DIR = Path(settings.BASE_DIR) / "core" / "assets" / "cin_templates"
FONT_REGULAR = "C:/Windows/Fonts/arial.ttf"
FONT_BOLD = "C:/Windows/Fonts/arialbd.ttf"
FONT_SERIF_BOLD = "C:/Windows/Fonts/timesbd.ttf"

CITIZEN_SLUGS = {
    "10000001": "hedi_ben_salem_DECEASED",
    "10000002": "najet_ben_salem_DECEASED",
    "10000003": "sami_ben_salem",
    "10000004": "leila_ben_salem",
    "10000005": "amel_trabelsi",
    "10000006": "youssef_ben_salem",
    "10000007": "mariem_ben_salem",
    "10000008": "karim_mansour",
    "10000010": "nabil_kallel",
    "10000011": "walid_kallel",
    "10000012": "ines_kallel",
    "10000013": "hana_jaziri",
    "10000017": "rim_gharbi",
    "10000019": "mehdi_ayari",
    "10000021": "amine_gharbi_SINGLE",
    "10000022": "sarra_trabelsi_SINGLE",
}


def _ar(text):
    return get_display(reshape(str(text)))


def _font(size, bold=False, serif=False):
    if serif and Path(FONT_SERIF_BOLD).is_file():
        return ImageFont.truetype(FONT_SERIF_BOLD, size)
    path = FONT_BOLD if bold and Path(FONT_BOLD).is_file() else FONT_REGULAR
    return ImageFont.truetype(path, size)


def _draw_specimen_cin_front(cin, profile, output_path):
    """Build authentic Tunisian-layout SPECIMEN front CIN passing Step 1 (ORB+RANSAC) & Step 2 (OCR)."""
    blank_bg = TEMPLATE_DIR / "specimen_front_bg.jpg"
    if blank_bg.is_file():
        base = Image.open(blank_bg).convert("RGB").resize((499, 310), Image.Resampling.LANCZOS)
    else:
        base = Image.open(TEMPLATE_DIR / "tunisian_cin_front_template.png").convert("RGB")
    draw = ImageDraw.Draw(base)

    draw.rounded_rectangle([14, 108, 134, 272], radius=4, fill=(215, 206, 214), outline=(176, 165, 176), width=1)
    draw.ellipse([48, 128, 100, 182], fill=(116, 114, 122))
    draw.pieslice([24, 184, 124, 286], start=180, end=360, fill=(96, 94, 102))
    draw.text((28, 254), "SPECIMEN", fill=(155, 44, 44), font=_font(11, bold=True))

    if cin == "10000012" and Path("C:/Windows/Fonts/verdanab.ttf").is_file():
        cin_font = ImageFont.truetype("C:/Windows/Fonts/verdanab.ttf", 27)
        draw.text((175, 96), cin, fill=(18, 20, 26), font=cin_font)
    elif cin[-1] in {"1", "2", "8"}:
        draw.text((182, 95), cin, fill=(18, 20, 26), font=_font(30, bold=True))
    else:
        draw.text((182, 95), cin, fill=(18, 20, 26), font=_font(31, serif=True))

    val_font = _font(19, bold=True)
    small_font = _font(17, bold=True)
    draw.text((442, 148), _ar(profile["last_name_ar"]), fill=(20, 20, 24), font=val_font, anchor="ra")
    draw.text((442, 178), _ar(profile["first_name_ar"]), fill=(20, 20, 24), font=val_font, anchor="ra")
    draw.text((488, 209), _ar(profile["father_lineage_ar"]), fill=(20, 20, 24), font=small_font, anchor="ra")
    draw.text((412, 239), _ar(profile["dob_ar"]), fill=(20, 20, 24), font=small_font, anchor="ra")
    draw.text((452, 268), _ar(profile["pob_ar"]), fill=(20, 20, 24), font=small_font, anchor="ra")
    draw.text((14, 292), "E-BALADIYA TEST SPECIMEN", fill=(155, 44, 44), font=_font(9, bold=True))
    base.save(output_path, format="PNG")


def _draw_specimen_cin_back(cin, profile, output_path):
    """Build smooth Tunisian-layout SPECIMEN back CIN card (530x330)."""
    import numpy as np

    w, h = 530, 330
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = 236.0 - 8.0 * (yy / h) - 6.0 * ((xx - w * 0.48) / w) ** 2 * 4.0
    g = 225.0 - 9.0 * (yy / h) - 6.0 * ((xx - w * 0.48) / w) ** 2 * 4.0
    b = 234.0 - 6.0 * (yy / h) - 5.0 * ((xx - w * 0.48) / w) ** 2 * 4.0
    card_np = np.stack([r, g, b], axis=-1).clip(0, 255).astype(np.uint8)
    base = Image.fromarray(card_np, mode="RGB")

    ref = Image.open(TEMPLATE_DIR / "tunisian_cin_back_template.png").convert("RGB")
    ref_np = np.asarray(ref, dtype=np.float32)
    base_np = np.asarray(base, dtype=np.float32)

    sy, sx = np.ogrid[0:h, 0:w]
    dist_seal = np.sqrt(((sx - 304.0) / 44.0) ** 2 + ((sy - 208.0) / 42.0) ** 2)
    seal_mask = np.clip((1.0 - dist_seal) * 6.0, 0.0, 1.0)
    seal_ink = np.clip((ref_np - 5.0) * (255.0 / 150.0), 0.0, 255.0) / 255.0
    for c in range(3):
        blended = base_np[:, :, c] * seal_ink[:, :, c]
        base_np[:, :, c] = base_np[:, :, c] * (1.0 - seal_mask) + blended * seal_mask

    base = Image.fromarray(base_np.clip(0, 255).astype(np.uint8), mode="RGB")
    draw = ImageDraw.Draw(base)

    label_font = _font(14, bold=True)
    value_font = _font(18, bold=True)
    purple = (78, 62, 134)
    ink = (22, 22, 26)

    draw.text((514, 28), _ar("اسم ولقب الأم"), fill=purple, font=label_font, anchor="ra")
    draw.text((414, 24), _ar(profile["mother_ar"]), fill=ink, font=value_font, anchor="ra")
    draw.text((346, 62), _ar("المهنة"), fill=purple, font=label_font, anchor="ra")
    draw.text((296, 58), _ar(profile["profession_ar"]), fill=ink, font=value_font, anchor="ra")
    draw.text((346, 98), _ar("العنوان"), fill=purple, font=label_font, anchor="ra")
    draw.text((284, 94), _ar(profile["address_ar"]), fill=ink, font=value_font, anchor="ra")
    draw.text((346, 130), _ar(profile["municipality_ar"]), fill=ink, font=value_font, anchor="ra")
    draw.text((236, 174), _ar("تونس في"), fill=purple, font=label_font, anchor="ra")
    draw.text((174, 171), _ar(profile["issue_date_ar"]), fill=ink, font=_font(16, bold=True), anchor="ra")
    draw.text((64, 212), "GS", fill=purple, font=_font(12, bold=True))
    draw.text((136, 212), "Rh", fill=purple, font=_font(12, bold=True))

    fp_np = np.asarray(base, dtype=np.float32)
    fx, fy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    dx = (fx - 442.0) / 62.0
    dy = (fy - 152.0) / 72.0
    ell_dist = np.sqrt(dx * dx + dy * dy)
    angle = np.arctan2(dy, dx)
    warp = 0.25 * np.sin(fy * 0.045) + 0.18 * np.cos(fx * 0.05)
    ridge = np.sin((ell_dist + warp) * 92.0 + 1.8 * np.sin(angle * 2.0))
    rng = np.random.default_rng(int(cin) % 100000)
    grain = rng.uniform(0.72, 1.0, size=(h, w)).astype(np.float32)
    fp_alpha = (
        np.clip((1.0 - ell_dist) * 4.0, 0.0, 1.0)
        * np.clip((0.15 - ridge) * 1.8, 0.0, 0.72)
        * grain
    )
    for c in range(3):
        fp_np[:, :, c] = fp_np[:, :, c] * (1.0 - fp_alpha) + 28.0 * fp_alpha
    base = Image.fromarray(fp_np.clip(0, 255).astype(np.uint8), mode="RGB")
    draw = ImageDraw.Draw(base)

    draw.rectangle([0, 256, w, h], fill=(246, 245, 247))
    pattern = "10110010111010011010110100101101100101101011100101101001101011010100110101101"
    x, idx = 122, 0
    while x < 408:
        bit = pattern[idx % len(pattern)]
        bw = 3 if bit == "1" else 2
        if bit == "1":
            draw.rectangle([x, 264, x + bw, 322], fill=(20, 20, 24))
        x += bw + 2
        idx += 1

    draw.text((406, 232), f"10{cin[:6]}", fill=(38, 38, 44), font=_font(13, bold=True))
    draw.text((34, 288), "02", fill=ink, font=_font(16, bold=True))
    draw.text((466, 288), "10", fill=ink, font=_font(16, bold=True))
    draw.text((14, 240), "E-BALADIYA TEST SPECIMEN", fill=(155, 44, 44), font=_font(8, bold=True))
    base.save(output_path, format="PNG")


def _draw_passport_photo(output_path, label="SPECIMEN", tint=(65, 85, 110)):
    p = Image.new("RGB", (320, 400), color=(236, 240, 244))
    d = ImageDraw.Draw(p)
    d.rectangle([0, 0, 319, 399], outline=(180, 188, 196), width=2)
    d.ellipse([95, 75, 225, 215], fill=tint)
    d.pieslice([35, 215, 285, 430], start=180, end=360, fill=(42, 58, 78))
    d.text((88, 365), f"PHOTO {label}", fill=(160, 45, 45), font=_font(14, bold=True))
    p.save(output_path, format="PNG")


def _draw_invalid_pdf(output_path):
    pdf = canvas.Canvas(str(output_path), pagesize=A4)
    w, h = A4
    pdf.setFont("Helvetica", 12)
    pdf.drawString(60, h - 80, "Random Unofficial Notes")
    pdf.drawString(60, h - 110, "This file has no Tunisian administrative header or reference.")
    pdf.showPage()
    pdf.save()


def _draw_not_a_cin_image(output_path, title="NOT A TUNISIAN CIN"):
    img = Image.new("RGB", (500, 310), color=(238, 242, 248))
    draw = ImageDraw.Draw(img)
    draw.rectangle([20, 20, 480, 290], outline=(180, 50, 50), width=4)
    draw.text((65, 125), title, fill=(180, 50, 50), font=_font(22, bold=True))
    draw.text((90, 175), "Should FAIL Step 1 Template Check", fill=(60, 60, 60), font=_font(16))
    img.save(output_path, format="PNG")


def _copy(src: Path, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


class Command(BaseCommand):
    help = "Generate a complete service-by-service authentic Tunisian test document pack covering all 16 services & all DB citizens."

    def handle(self, *args, **options):
        # 1. Ensure the two single unmarried adult citizens exist in local DB for Marriage Contract testing
        for cin_val, fn, ln, dob, pob, gender, occ, ref_no in (
            ("10000021", "Amine", "Gharbi", date(1994, 5, 12), "Nabeul", Citizen.Gender.MALE, "Software Engineer", "SIM-BIRTH-21"),
            ("10000022", "Sarra", "Trabelsi", date(1996, 9, 20), "Sousse", Citizen.Gender.FEMALE, "Dentist", "SIM-BIRTH-22"),
        ):
            citizen_obj, _ = Citizen.objects.get_or_create(
                cin=cin_val,
                defaults={
                    "first_name": fn, "last_name": ln, "date_of_birth": dob,
                    "place_of_birth": pob, "gender": gender, "occupation": occ,
                },
            )
            CivilStatusRecord.objects.get_or_create(
                reference_number=ref_no,
                defaults={
                    "record_type": CivilStatusRecord.RecordType.BIRTH,
                    "citizen": citizen_obj, "event_date": dob,
                    "status": CivilStatusRecord.Status.REGISTERED,
                },
            )

        for cin, prof in ARABIC_CITIZEN_PROFILES.items():
            Citizen.objects.filter(cin=cin).update(gender=prof["gender"])

        # 2. Clean out old cluttered layout and rebuild cleanly per service
        out_root = Path(settings.BASE_DIR).parent / "test_documents_for_demo"
        if out_root.exists():
            shutil.rmtree(out_root)
        out_root.mkdir(parents=True, exist_ok=True)

        # =====================================================================
        # FOLDER 00 — ALL CITIZENS CIN CARDS (ALL 16 ADULTS IN DB + UNREGISTERED + INVALID)
        # =====================================================================
        cin_root = out_root / "00_ALL_CITIZENS_CIN_CARDS"
        cin_in_db = cin_root / "01_IN_DATABASE"
        cin_not_db = cin_root / "02_NOT_IN_DATABASE"
        cin_invalid = cin_root / "03_INVALID_TEMPLATE"
        for d in (cin_in_db, cin_not_db, cin_invalid):
            d.mkdir(parents=True, exist_ok=True)

        cin_front_map = {}
        cin_back_map = {}
        for cin, prof in ARABIC_CITIZEN_PROFILES.items():
            slug = CITIZEN_SLUGS.get(cin, f"citizen_{cin}")
            fp = cin_in_db / f"{slug}_{cin}_FRONT.png"
            bp = cin_in_db / f"{slug}_{cin}_BACK.png"
            _draw_specimen_cin_front(cin, prof, fp)
            _draw_specimen_cin_back(cin, prof, bp)
            cin_front_map[cin] = fp
            cin_back_map[cin] = bp

        unregistered_profiles = [
            ("99887766", "karim_unregistered", {
                "first_name_ar": "كريم", "last_name_ar": "الغربي", "father_lineage_ar": "بن طارق بن الهادي",
                "dob_ar": "05 جانفي 1995", "pob_ar": "أريانة", "mother_ar": "سلوى التونسي",
                "profession_ar": "تقني", "address_ar": "09 نهج قرطاج أريانة",
                "municipality_ar": "أريانة", "issue_date_ar": "03 مارس 2021",
            }),
            ("99445522", "salma_unregistered", {
                "first_name_ar": "سلمى", "last_name_ar": "المرابط", "father_lineage_ar": "بنت منير بن علي",
                "dob_ar": "19 أكتوبر 1997", "pob_ar": "نابل", "mother_ar": "فوزية الساحلي",
                "profession_ar": "مهندسة", "address_ar": "22 شارع البيئة نابل",
                "municipality_ar": "نابل", "issue_date_ar": "12 جويلية 2022",
            }),
            ("99112233", "mohsen_mannai_unregistered", {
                "first_name_ar": "محسن", "last_name_ar": "مناعي", "father_lineage_ar": "بن صالح بن عمر",
                "dob_ar": "14 فيفري 1984", "pob_ar": "بنزرت", "mother_ar": "مبروكة الشابي",
                "profession_ar": "تاجر", "address_ar": "11 نهج البحر بنزرت",
                "municipality_ar": "بنزرت", "issue_date_ar": "09 ماي 2019",
            }),
        ]
        unreg_front = {}
        unreg_back = {}
        for ucin, uslug, uprof in unregistered_profiles:
            fp = cin_not_db / f"{uslug}_{ucin}_FRONT.png"
            bp = cin_not_db / f"{uslug}_{ucin}_BACK.png"
            _draw_specimen_cin_front(ucin, uprof, fp)
            _draw_specimen_cin_back(ucin, uprof, bp)
            unreg_front[ucin] = fp
            unreg_back[ucin] = bp

        bad_cin_f = cin_invalid / "not_a_cin_FRONT.png"
        bad_cin_b = cin_invalid / "not_a_cin_BACK.png"
        _draw_not_a_cin_image(bad_cin_f, "NOT A TUNISIAN CIN (FRONT)")
        _draw_not_a_cin_image(bad_cin_b, "NOT A TUNISIAN CIN (BACK)")
        bad_pdf_master = cin_invalid / "invalid_unofficial_document.pdf"
        _draw_invalid_pdf(bad_pdf_master)
        blank_photo_master = cin_invalid / "invalid_blank_passport_photo.png"
        Image.new("RGB", (240, 280), color=(255, 255, 255)).save(blank_photo_master, format="PNG")

        # =====================================================================
        # SERVICES 01–03: INSTANT CIVIL EXTRACTS (CIN FRONT + BACK ONLY)
        # =====================================================================
        # 01. Birth Certificate Extract
        s01 = out_root / "01_Birth_Certificate_Extract"
        for idx, cin in enumerate(("10000006", "10000007", "10000003", "10000011", "10000012"), start=1):
            ex = s01 / f"01_VALID_ex{idx}_{CITIZEN_SLUGS[cin]}"
            _copy(cin_front_map[cin], ex / f"1_cin_front_{cin}.png")
            _copy(cin_back_map[cin], ex / f"2_cin_back_{cin}.png")
        _copy(unreg_front["99887766"], s01 / "02_NOT_IN_DATABASE" / "1_cin_front_99887766.png")
        _copy(unreg_back["99887766"], s01 / "02_NOT_IN_DATABASE" / "2_cin_back_99887766.png")
        _copy(bad_cin_f, s01 / "03_INVALID_TEMPLATE" / "1_not_a_cin_front.png")
        _copy(bad_cin_b, s01 / "03_INVALID_TEMPLATE" / "2_not_a_cin_back.png")

        # 02. Marriage Certificate Extract
        s02 = out_root / "02_Marriage_Certificate_Extract"
        for idx, cin in enumerate(("10000006", "10000007", "10000003", "10000011"), start=1):
            ex = s02 / f"01_VALID_ex{idx}_{CITIZEN_SLUGS[cin]}"
            _copy(cin_front_map[cin], ex / f"1_cin_front_{cin}.png")
            _copy(cin_back_map[cin], ex / f"2_cin_back_{cin}.png")
        # Violation: unmarried citizen (no marriage record!)
        ex_u = s02 / "02_VIOLATION_unmarried_amine"
        _copy(cin_front_map["10000021"], ex_u / "1_cin_front_10000021.png")
        _copy(cin_back_map["10000021"], ex_u / "2_cin_back_10000021.png")
        _copy(unreg_front["99887766"], s02 / "03_NOT_IN_DATABASE" / "1_cin_front_99887766.png")
        _copy(unreg_back["99887766"], s02 / "03_NOT_IN_DATABASE" / "2_cin_back_99887766.png")

        # 03. Death Certificate Extract
        s03 = out_root / "03_Death_Certificate_Extract"
        for idx, cin in enumerate(("10000003", "10000004", "10000006"), start=1):
            ex = s03 / f"01_VALID_ex{idx}_{CITIZEN_SLUGS[cin]}_family_of_hedi_najet"
            _copy(cin_front_map[cin], ex / f"1_cin_front_{cin}.png")
            _copy(cin_back_map[cin], ex / f"2_cin_back_{cin}.png")
        _copy(unreg_front["99887766"], s03 / "02_NOT_IN_DATABASE" / "1_cin_front_99887766.png")
        _copy(unreg_back["99887766"], s03 / "02_NOT_IN_DATABASE" / "2_cin_back_99887766.png")

        # =====================================================================
        # SERVICE 04: BIRTH REGISTRATION (3 VALID COUPLES + NEGATIVE CASES)
        # =====================================================================
        s04 = out_root / "04_Birth_Registration"
        birth_reg_couples = [
            ("ex1_youssef_hana", "10000006", "10000013", "يوسف بن سالم", "هناء الجزيري", "مستشفى شارل نيكول بتونس"),
            ("ex2_mariem_karim", "10000007", "10000008", "كريم المنصور", "مريم بن سالم", "مصحة المنزه بتونس"),
            ("ex3_walid_rim", "10000011", "10000017", "وليد القلال", "ريم الغربي", "مستشفى نابل الجامعي"),
        ]
        for label, c1, c2, father_ar, mother_ar, hosp in birth_reg_couples:
            d = s04 / f"01_VALID_{label}"
            d.mkdir(parents=True, exist_ok=True)
            render_medical_certificate_pdf(
                d / f"1_medical_birth_cert_MEDB-TN-2026-{c1}.pdf",
                kind="birth", reference=f"MEDB-TN-2026-{c1}", cin=c1,
                person_ar=f"{mother_ar} (زوجة {father_ar})",
                details_lines=[
                    ("تاريخ الولادة", "15 نوفمبر 2026"),
                    ("المستشفى", hosp),
                    ("الأب", f"{father_ar} ({c1})"),
                    ("الأم", f"{mother_ar} ({c2})"),
                ],
            )
            render_cin_copies_sheet_pdf(
                d / f"2_parents_cin_PCIN-TN-2026-{c1}.pdf",
                reference=f"PCIN-TN-2026-{c1}", primary_cin=c1,
                title_ar="نسختان من بطاقتي التعريف الوطنيتين للأبوين — ملف ترسيم ولادة",
                card_entries=[
                    (f"{father_ar} ({c1})", cin_front_map[c1], cin_back_map[c1]),
                    (f"{mother_ar} ({c2})", cin_front_map[c2], cin_back_map[c2]),
                ],
            )
            render_supporting_civil_extract_pdf(
                d / f"3_marriage_extract_MARR-TN-2026-{c1}.pdf",
                section_title_ar="الزواج", reference=f"MARR-TN-2026-{c1}", cin=c1,
                act_year=2015, act_number="0002",
                rows=[
                    (["اسم الزوج ولقبه"], f"{father_ar} — تونسي"),
                    (["اسم الزوجة ولقبها"], f"{mother_ar} — تونسية"),
                    ("نظام الأملاك", "التفرقة في الأملاك"),
                    (["ضابط الحالة المدنية"], "بوابة إي-بلدية الرسمية — إصدار إلكتروني آلي"),
                ],
            )
        # Not in DB
        d_nd = s04 / "02_NOT_IN_DATABASE"
        d_nd.mkdir(parents=True, exist_ok=True)
        render_medical_certificate_pdf(
            d_nd / "1_unregistered_medical_birth_MEDB-TN-2026-99887766.pdf",
            kind="birth", reference="MEDB-TN-2026-99887766", cin="99887766",
            person_ar="سلمى المرابط", details_lines=[("الحالة", "مرجع غير مسجّل بقاعدة البيانات")],
        )
        _copy(bad_pdf_master, s04 / "03_INVALID_TEMPLATE" / "invalid_birth_doc.pdf")

        # =====================================================================
        # SERVICE 05: MARRIAGE CONTRACT (VALID SINGLE ADULTS + VIOLATIONS)
        # =====================================================================
        s05 = out_root / "05_Marriage_Contract"
        d_m = s05 / "01_VALID_amine_gharbi_and_sarra_trabelsi"
        d_m.mkdir(parents=True, exist_ok=True)
        render_supporting_civil_extract_pdf(
            d_m / "1_birth_extracts_BIRT-TN-2026-10000021.pdf",
            section_title_ar="الولادات", reference="BIRT-TN-2026-10000021", cin="10000021",
            act_year=1994, act_number="0021",
            rows=[
                (["الاسم", "اللقب"], ["أمين", "الغربي"]),
                ("تاريخ الولادة", "12 ماي 1994 — نابل"),
                (["المقبلة على الزواج"], "سارة الطرابلسي (10000022) — 20 سبتمبر 1996 — سوسة"),
            ],
        )
        render_medical_certificate_pdf(
            d_m / "2_premarital_medical_PMED-TN-2026-10000021.pdf",
            kind="premarital", reference="PMED-TN-2026-10000021", cin="10000021",
            person_ar="أمين الغربي وسارة الطرابلسي",
            details_lines=[
                ("الزوج", "أمين الغربي — ب.ت.و 10000021"),
                ("الزوجة", "سارة الطرابلسي — ب.ت.و 10000022"),
            ],
        )
        render_cin_copies_sheet_pdf(
            d_m / "3_spouses_witnesses_cin_WCIN-TN-2026-10000021.pdf",
            reference="WCIN-TN-2026-10000021", primary_cin="10000021",
            title_ar="نسخ بطاقات التعريف الوطنية للزوجين والشاهدين — ملف عقد الزواج",
            card_entries=[
                ("الزوج: أمين الغربي (10000021)", cin_front_map["10000021"], cin_back_map["10000021"]),
                ("الزوجة: سارة الطرابلسي (10000022)", cin_front_map["10000022"], cin_back_map["10000022"]),
                ("الشاهد الأول: يوسف بن سالم (10000006)", cin_front_map["10000006"], cin_back_map["10000006"]),
                ("الشاهد الثاني: مهدي العياري (10000019)", cin_front_map["10000019"], cin_back_map["10000019"]),
            ],
        )
        # Violation: Already married (CSP Art. 18 — Polygamy prohibited)
        d_mv = s05 / "02_VIOLATION_already_married_mariem_karim"
        d_mv.mkdir(parents=True, exist_ok=True)
        render_supporting_civil_extract_pdf(
            d_mv / "1_birth_extracts_BIRT-TN-2026-10000007.pdf",
            section_title_ar="الولادات", reference="BIRT-TN-2026-10000007", cin="10000007",
            act_year=1992, act_number="0007",
            rows=[(["الاسم", "اللقب"], ["مريم", "بن سالم"]), ("الحالة", "متزوجة مسبقاً (اختبار منع تعدّد الزوجات)")],
        )
        render_medical_certificate_pdf(
            d_mv / "2_premarital_medical_PMED-TN-2026-10000007.pdf",
            kind="premarital", reference="PMED-TN-2026-10000007", cin="10000007",
            person_ar="مريم بن سالم وكريم المنصور",
            details_lines=[("الحالة المدنية", "متزوجان مسبقاً — اختبار الفصل 18")],
        )
        render_cin_copies_sheet_pdf(
            d_mv / "3_spouses_cin_WCIN-TN-2026-10000007.pdf",
            reference="WCIN-TN-2026-10000007", primary_cin="10000007",
            title_ar="نسخ ب.ت.و لزوجين متزوجين مسبقاً (اختبار منع تعدّد الزوجات)",
            card_entries=[
                ("كريم المنصور (10000008)", cin_front_map["10000008"], cin_back_map["10000008"]),
                ("مريم بن سالم (10000007)", cin_front_map["10000007"], cin_back_map["10000007"]),
            ],
        )
        _copy(bad_pdf_master, s05 / "03_INVALID_TEMPLATE" / "invalid_marriage_doc.pdf")

        # =====================================================================
        # SERVICE 06: DEATH REGISTRATION (3 VALID LIVING CITIZENS + ALREADY DEAD VIOLATION)
        # =====================================================================
        s06 = out_root / "06_Death_Registration"
        living_death_examples = [
            ("ex1_ines_kallel", "10000012", "إيناس القلال", "10000019", "مستشفى شارل نيكول بتونس"),
            ("ex2_nabil_kallel", "10000010", "نبيل القلال", "10000011", "مستشفى فطومة بورقيبة بالمنستير"),
            ("ex3_walid_kallel", "10000011", "وليد القلال", "10000017", "مستشفى الرابطة بتونس"),
        ]
        for label, dcin, dname, declarant_cin, hosp in living_death_examples:
            d = s06 / f"01_VALID_{label}"
            d.mkdir(parents=True, exist_ok=True)
            render_medical_certificate_pdf(
                d / f"1_medical_death_cert_MEDD-TN-2026-{dcin}.pdf",
                kind="death", reference=f"MEDD-TN-2026-{dcin}", cin=dcin,
                person_ar=dname,
                details_lines=[
                    ("تاريخ الوفاة", "04 ديسمبر 2026"),
                    ("مكان الوفاة", hosp),
                    ("طبيعة الوفاة", "وفاة طبيعية — لا مانع طبي من الدفن"),
                ],
            )
            render_supporting_civil_extract_pdf(
                d / f"2_deceased_birth_extract_BIRT-TN-2026-{dcin}.pdf",
                section_title_ar="الولادات", reference=f"BIRT-TN-2026-{dcin}", cin=dcin,
                act_year=1990, act_number=dcin[-4:],
                rows=[
                    (["الاسم واللقب"], dname),
                    ("تاريخ ومكان الولادة", f"{ARABIC_CITIZEN_PROFILES[dcin]['dob_ar']} — {ARABIC_CITIZEN_PROFILES[dcin]['pob_ar']}"),
                ],
            )
            _copy(cin_front_map[declarant_cin], d / f"3_declarant_cin_{declarant_cin}.png")

        # Violation: ALREADY DEAD (Hedi 10000001 & Najet 10000002)
        for vlabel, vcin, vname in (("hedi", "10000001", "الهادي بن سالم"), ("najet", "10000002", "نجاة بن سالم")):
            dv = s06 / f"02_VIOLATION_already_dead_{vlabel}"
            dv.mkdir(parents=True, exist_ok=True)
            render_medical_certificate_pdf(
                dv / f"1_medical_death_ALREADY_DEAD_MEDD-TN-2026-{vcin}.pdf",
                kind="death", reference=f"MEDD-TN-2026-{vcin}", cin=vcin,
                person_ar=vname, details_lines=[("الحالة", "مرسّم كمتوفى مسبقاً في السجل المدني")],
            )
            render_supporting_civil_extract_pdf(
                dv / f"2_birth_extract_ALREADY_DEAD_BIRT-TN-2026-{vcin}.pdf",
                section_title_ar="الولادات", reference=f"BIRT-TN-2026-{vcin}", cin=vcin,
                act_year=1940, act_number=vcin[-4:],
                rows=[(["الاسم واللقب"], vname)],
            )
            _copy(cin_front_map["10000003"], dv / "3_declarant_cin_sami_10000003.png")

        # Not in DB
        dn6 = s06 / "03_NOT_IN_DATABASE"
        dn6.mkdir(parents=True, exist_ok=True)
        render_medical_certificate_pdf(
            dn6 / "1_unregistered_medical_death_MEDD-TN-2026-99887766.pdf",
            kind="death", reference="MEDD-TN-2026-99887766", cin="99887766",
            person_ar="كريم الغربي", details_lines=[("الحالة", "غير موجود بقاعدة البيانات")],
        )
        _copy(unreg_front["99887766"], dn6 / "3_unregistered_declarant_cin_99887766.png")

        # =====================================================================
        # SERVICE 07: FAMILY BOOK — FIRST ISSUANCE (3 MARRIED HEADS + UNMARRIED VIOLATION)
        # =====================================================================
        s07 = out_root / "07_Family_Book_First_Issuance"
        fb_examples = [
            ("ex1_youssef_ben_salem", "10000006", "يوسف بن سالم", "هناء الجزيري"),
            ("ex2_sami_ben_salem", "10000003", "سامي بن سالم", "آمال الطرابلسي"),
            ("ex3_walid_kallel", "10000011", "وليد القلال", "ريم الغربي"),
        ]
        for label, hcin, hname, sname in fb_examples:
            d = s07 / f"01_VALID_{label}"
            d.mkdir(parents=True, exist_ok=True)
            render_supporting_civil_extract_pdf(
                d / f"1_marriage_extract_MARR-TN-2026-{hcin}.pdf",
                section_title_ar="الزواج", reference=f"MARR-TN-2026-{hcin}", cin=hcin,
                act_year=2015, act_number=hcin[-4:],
                rows=[(["الزوج"], hname), (["الزوجة"], sname)],
            )
            render_supporting_civil_extract_pdf(
                d / f"2_birth_extracts_BIRT-TN-2026-{hcin}.pdf",
                section_title_ar="الولادات", reference=f"BIRT-TN-2026-{hcin}", cin=hcin,
                act_year=1988, act_number=hcin[-4:],
                rows=[(["الاسم واللقب"], hname), (["الزوجة"], sname)],
            )
            _copy(cin_front_map[hcin], d / f"3_head_of_household_cin_{hcin}.png")
            _draw_passport_photo(d / f"4_passport_photo_{hcin}.png", label=hcin[-4:])

        dv7 = s07 / "02_VIOLATION_unmarried_amine"
        dv7.mkdir(parents=True, exist_ok=True)
        _copy(cin_front_map["10000021"], dv7 / "3_head_cin_UNMARRIED_amine_10000021.png")
        _copy(blank_photo_master, s07 / "03_INVALID_TEMPLATE" / "4_invalid_blank_photo.png")

        # =====================================================================
        # SERVICE 08: FAMILY BOOK — DUPLICATE (3 VALID MARRIED HEADS + UNMARRIED VIOLATION)
        # =====================================================================
        s08 = out_root / "08_Family_Book_Duplicate"
        for label, hcin, hname in (
            ("ex1_youssef_ben_salem", "10000006", "يوسف بن سالم"),
            ("ex2_mariem_ben_salem", "10000007", "مريم بن سالم"),
            ("ex3_walid_kallel", "10000011", "وليد القلال"),
        ):
            d = s08 / f"01_VALID_{label}"
            d.mkdir(parents=True, exist_ok=True)
            _copy(cin_front_map[hcin], d / f"1_head_cin_{hcin}.png")
            render_police_loss_declaration_pdf(
                d / f"2_loss_declaration_LOSS-TN-2026-{hcin}.pdf",
                reference=f"LOSS-TN-2026-{hcin}", cin=hcin,
                holder_ar=hname, address_ar=ARABIC_CITIZEN_PROFILES[hcin]["address_ar"],
            )
        dv8 = s08 / "02_VIOLATION_unmarried_amine"
        dv8.mkdir(parents=True, exist_ok=True)
        _copy(cin_front_map["10000021"], dv8 / "1_head_cin_UNMARRIED_amine_10000021.png")
        render_police_loss_declaration_pdf(
            dv8 / "2_loss_declaration_LOSS-TN-2026-10000006.pdf",
            reference="LOSS-TN-2026-10000006", cin="10000006",
            holder_ar="يوسف بن سالم", address_ar="تونس",
        )

        # =====================================================================
        # SERVICE 09: BURIAL AUTHORIZATION (2 DECEASED CITIZENS + LIVING CITIZEN VIOLATION)
        # =====================================================================
        s09 = out_root / "09_Burial_Authorization"
        for label, dcin, dname, ddate, app_cin in (
            ("ex1_hedi_ben_salem", "10000001", "الهادي بن سالم", "11 فيفري 2018", "10000003"),
            ("ex2_najet_ben_salem", "10000002", "نجاة بن سالم", "04 ديسمبر 2026", "10000003"),
        ):
            d = s09 / f"01_VALID_{label}"
            d.mkdir(parents=True, exist_ok=True)
            render_medical_certificate_pdf(
                d / f"1_medical_death_cert_MEDD-TN-2026-{dcin}.pdf",
                kind="death", reference=f"MEDD-TN-2026-{dcin}", cin=dcin,
                person_ar=dname, details_lines=[("تاريخ الوفاة", ddate), ("طبيعة الوفاة", "وفاة طبيعية")],
            )
            render_supporting_civil_extract_pdf(
                d / f"2_death_extract_DEAT-TN-2026-{dcin}.pdf",
                section_title_ar="الوفيات", reference=f"DEAT-TN-2026-{dcin}", cin=dcin,
                act_year=2026 if dcin == "10000002" else 2018, act_number=dcin[-4:],
                rows=[(["اسم المتوفى"], dname), ("تاريخ الوفاة", ddate), ("مكان الوفاة", "تونس")],
            )
            _copy(cin_front_map[app_cin], d / f"3_applicant_cin_sami_{app_cin}.png")

        # Violation: Living citizen (Ines 10000012 — alive!)
        dv9 = s09 / "02_VIOLATION_living_citizen_ines"
        dv9.mkdir(parents=True, exist_ok=True)
        render_medical_certificate_pdf(
            dv9 / "1_medical_death_LIVING_MEDD-TN-2026-10000012.pdf",
            kind="death", reference="MEDD-TN-2026-10000012", cin="10000012",
            person_ar="إيناس القلال", details_lines=[("الحالة", "مواطنة على قيد الحياة — لا رسم وفاة")],
        )
        render_supporting_civil_extract_pdf(
            dv9 / "2_death_extract_LIVING_DEAT-TN-2026-10000012.pdf",
            section_title_ar="الوفيات", reference="DEAT-TN-2026-10000012", cin="10000012",
            act_year=2026, act_number="0012",
            rows=[(["الاسم"], "إيناس القلال (لا يوجد رسم وفاة مسجّل)")],
        )
        _copy(cin_front_map["10000019"], dv9 / "3_applicant_cin_mehdi_10000019.png")

        # =====================================================================
        # SERVICE 10: SIGNATURE LEGALIZATION (4 VALID CITIZENS + WRONG SIGNER + DECEASED)
        # =====================================================================
        s10 = out_root / "10_Signature_Legalization"
        for idx, (cin, doc_title, body_txt) in enumerate((
            ("10000007", "توكيل إداري خاص", "إني الممضية أسفله مريم بن سالم (ب.ت.و 10000007) أوكّل يوسف بن سالم لإيداع الوثائق."),
            ("10000006", "عقد كراء محل سكني", "إني الممضي أسفله يوسف بن سالم (ب.ت.و 10000006) ألتزم ببنود عقد الكراء بتونس."),
            ("10000003", "ترخيص أبوي بالسفر", "إني الممضي أسفله سامي بن سالم (ب.ت.و 10000003) أرخّص لابنتي القاصر بالسفر."),
            ("10000012", "التزام وتوكيل مهني", "إني الممضية أسفله إيناس القلال (ب.ت.و 10000012) أصادق على التزامي الإداري."),
        ), start=1):
            d = s10 / f"01_VALID_ex{idx}_{CITIZEN_SLUGS[cin]}"
            d.mkdir(parents=True, exist_ok=True)
            render_formal_letter_pdf(
                d / f"1_document_to_legalize_LEGL-TN-2026-{cin}.pdf",
                reference=f"LEGL-TN-2026-{cin}", cin=cin,
                header_ar="وثيقة مقدّمة للتعريف بالإمضاء — بلدية تونس",
                title_ar=doc_title, body_lines=[body_txt, "حُرّر بتونس في 05 ديسمبر 2026."],
                show_legalization_box=True,
            )
            _copy(cin_front_map[cin], d / f"2_applicant_cin_{cin}.png")

        # Violation 1: Wrong signer (Youssef's document + Mariem's CIN)
        dv10a = s10 / "02_VIOLATION_wrong_signer_mismatch"
        dv10a.mkdir(parents=True, exist_ok=True)
        render_formal_letter_pdf(
            dv10a / "1_youssef_doc_LEGL-TN-2026-10000006.pdf",
            reference="LEGL-TN-2026-10000006", cin="10000006",
            header_ar="اختبار عدم تطابق الممضي", title_ar="التزام باسم يوسف بن سالم",
            body_lines=["وثيقة باسم يوسف (10000006) مرفوعة مع بطاقة تعريف مريم (10000007)."],
            show_legalization_box=True,
        )
        _copy(cin_front_map["10000007"], dv10a / "2_mariem_cin_10000007.png")

        # Violation 2: Deceased applicant CIN (Hedi 10000001)
        dv10b = s10 / "03_VIOLATION_deceased_applicant_hedi"
        dv10b.mkdir(parents=True, exist_ok=True)
        render_formal_letter_pdf(
            dv10b / "1_letter_for_hedi.pdf",
            reference="", cin="10000001",
            header_ar="اختبار تقديم مطلب باسم شخص متوفى", title_ar="التزام إداري",
            body_lines=["مطلب مقدم ببطاقة تعريف شخص متوفى (الهادي بن سالم 10000001)."],
            show_legalization_box=True,
        )
        _copy(cin_front_map["10000001"], dv10b / "2_deceased_hedi_cin_10000001.png")

        # =====================================================================
        # SERVICE 11: COPY CONFORMITY CERTIFICATION (3 VALID DIPLOMA SETS + MISMATCH)
        # =====================================================================
        s11 = out_root / "11_Copy_Conformity_Certification"
        for idx, (cin, holder_ar) in enumerate((
            ("10000007", "مريم بن سالم"),
            ("10000006", "يوسف بن سالم"),
            ("10000012", "إيناس القلال"),
        ), start=1):
            d = s11 / f"01_VALID_ex{idx}_{CITIZEN_SLUGS[cin]}"
            d.mkdir(parents=True, exist_ok=True)
            render_diploma_pdf(d / f"1_original_diploma_ORIG-TN-2026-{cin}.pdf", reference=f"ORIG-TN-2026-{cin}", cin=cin, holder_ar=holder_ar, is_copy=False)
            render_diploma_pdf(d / f"2_copy_to_certify_COPY-TN-2026-{cin}.pdf", reference=f"COPY-TN-2026-{cin}", cin=cin, holder_ar=holder_ar, is_copy=True)
            _copy(cin_front_map[cin], d / f"3_applicant_cin_{cin}.png")

        dv11 = s11 / "02_VIOLATION_holder_mismatch"
        dv11.mkdir(parents=True, exist_ok=True)
        render_diploma_pdf(dv11 / "1_original_mariem_ORIG-TN-2026-10000007.pdf", reference="ORIG-TN-2026-10000007", cin="10000007", holder_ar="مريم بن سالم", is_copy=False)
        render_diploma_pdf(dv11 / "2_copy_youssef_COPY-TN-2026-10000006.pdf", reference="COPY-TN-2026-10000006", cin="10000006", holder_ar="يوسف بن سالم", is_copy=True)
        _copy(cin_front_map["10000007"], dv11 / "3_applicant_cin_10000007.png")

        # =====================================================================
        # SERVICE 12: BUILDING PERMIT (3 VALID OWNERS WITH PARCEL NUMBERS)
        # =====================================================================
        s12 = out_root / "12_Building_Permit"
        for idx, (cin, owner_ar, parcel, addr, area) in enumerate((
            ("10000003", "سامي بن سالم", "44821 / تونس", "12 نهج الحرية، باب البحر، تونس", "310 متر مربع"),
            ("10000010", "نبيل القلال", "55210 / المنستير", "07 نهج الجمهورية، المنستير", "420 متر مربع"),
            ("10000019", "مهدي العياري", "61904 / تونس", "21 شارع باريس، تونس", "260 متر مربع"),
        ), start=1):
            d = s12 / f"01_VALID_ex{idx}_{CITIZEN_SLUGS[cin]}_parcel_{parcel.split()[0]}"
            d.mkdir(parents=True, exist_ok=True)
            render_onpf_property_title_pdf(d / f"1_property_title_ONPF_PROP-TN-2026-{cin}.pdf", reference=f"PROP-TN-2026-{cin}", cin=cin, owner_ar=owner_ar, parcel_no=parcel, address_ar=addr, area_str=area)
            render_cad_plan_pdf(d / f"2_architectural_plans_ARCH-TN-2026-{cin}.pdf", kind="architectural", reference=f"ARCH-TN-2026-{cin}", cin=cin, owner_ar=owner_ar, title_ar="الأمثلة الهندسية — رخصة بناء", subtitle_fr="PLANS D'ARCHITECTURE — PERMIS DE BATIR", location_ar=f"{addr} — الرسم العقاري {parcel}")
            render_tax_quitus_pdf(d / f"3_municipal_tax_clearance_TAX-TN-2026-{cin}.pdf", reference=f"TAX-TN-2026-{cin}", cin=cin, taxpayer_ar=owner_ar, address_ar=addr)
            _copy(cin_front_map[cin], d / f"4_applicant_cin_{cin}.png")

        dn12 = s12 / "02_NOT_IN_DATABASE"
        dn12.mkdir(parents=True, exist_ok=True)
        render_onpf_property_title_pdf(dn12 / "1_unregistered_title_PROP-TN-2026-99887766.pdf", reference="PROP-TN-2026-99887766", cin="99887766", owner_ar="كريم الغربي", parcel_no="99999 / أريانة", address_ar="أريانة", area_str="250 م²")
        _copy(bad_pdf_master, s12 / "03_INVALID_TEMPLATE" / "invalid_property_title.pdf")

        # =====================================================================
        # SERVICE 13: SUBDIVISION APPROVAL (2 VALID OWNERS)
        # =====================================================================
        s13 = out_root / "13_Subdivision_Approval"
        for idx, (cin, owner_ar, parcel, addr) in enumerate((
            ("10000003", "سامي بن سالم", "44821 / تونس", "12 نهج الحرية، تونس"),
            ("10000010", "نبيل القلال", "55210 / المنستير", "07 نهج الجمهورية، المنستير"),
        ), start=1):
            d = s13 / f"01_VALID_ex{idx}_{CITIZEN_SLUGS[cin]}_parcel_{parcel.split()[0]}"
            d.mkdir(parents=True, exist_ok=True)
            render_onpf_property_title_pdf(d / f"1_property_title_ONPF_PROP-TN-2026-{cin}.pdf", reference=f"PROP-TN-2026-{cin}", cin=cin, owner_ar=owner_ar, parcel_no=parcel, address_ar=addr, area_str="2400 متر مربع")
            render_cad_plan_pdf(d / f"2_subdivision_plan_SUBD-TN-2026-{cin}.pdf", kind="subdivision", reference=f"SUBD-TN-2026-{cin}", cin=cin, owner_ar=owner_ar, title_ar="مثال التقسيم العقاري — 6 مقاسم سكنية", subtitle_fr="PLAN DE LOTISSEMENT — APPROBATION MUNICIPALE", location_ar=f"الرسم العقاري {parcel}")
            render_tax_quitus_pdf(d / f"3_municipal_tax_clearance_TAX-TN-2026-{cin}.pdf", reference=f"TAX-TN-2026-{cin}", cin=cin, taxpayer_ar=owner_ar, address_ar=addr)
            _copy(cin_front_map[cin], d / f"4_applicant_cin_{cin}.png")
        _copy(bad_pdf_master, s13 / "02_INVALID_TEMPLATE" / "invalid_subdivision.pdf")

        # =====================================================================
        # SERVICE 14: SIDEWALK OCCUPATION PERMIT (3 VALID BUSINESSES)
        # =====================================================================
        s14 = out_root / "14_Sidewalk_Occupation_Permit"
        for idx, (cin, mgr_ar, comp_ar, comp_fr, addr) in enumerate((
            ("10000006", "يوسف بن سالم", "مكتب بن سالم للهندسة ش.م.م", "CABINET BEN SALEM INGENIERIE SARL", "45 شارع الحبيب بورقيبة، تونس"),
            ("10000007", "مريم بن سالم", "ورشة المدينة للتصميم ش.ش.و.ذ.م.م", "ATELIER EL MEDINA DESIGN SUARL", "18 نهج ابن خلدون، المنزه، تونس"),
            ("10000010", "نبيل القلال", "شركة القلال للتجارة والتوزيع ش.م.م", "STE KALLEL COMMERCE SARL", "07 نهج الجمهورية، المنستير"),
        ), start=1):
            d = s14 / f"01_VALID_ex{idx}_{CITIZEN_SLUGS[cin]}"
            d.mkdir(parents=True, exist_ok=True)
            render_rne_extract_pdf(d / f"1_RNE_extract_RNE-TN-2026-{cin}.pdf", reference=f"RNE-TN-2026-{cin}", cin=cin, company_ar=comp_ar, company_fr=comp_fr, manager_ar=mgr_ar, address_ar=addr)
            render_tax_quitus_pdf(d / f"2_municipal_tax_clearance_TAX-TN-2026-{cin}.pdf", reference=f"TAX-TN-2026-{cin}", cin=cin, taxpayer_ar=mgr_ar, address_ar=addr)
            render_cad_plan_pdf(d / f"3_site_plan_SITE-TN-2026-{cin}.pdf", kind="sidewalk", reference=f"SITE-TN-2026-{cin}", cin=cin, owner_ar=mgr_ar, title_ar="مثال موقعي لإشغال وقتي للرصيف", subtitle_fr="PLAN DE SITUATION — OCCUPATION TROTTOIR", location_ar=f"{addr} (8.00 م²)")
            _copy(cin_front_map[cin], d / f"4_applicant_cin_{cin}.png")

        dn14 = s14 / "02_NOT_IN_DATABASE"
        dn14.mkdir(parents=True, exist_ok=True)
        render_rne_extract_pdf(dn14 / "1_unregistered_RNE-TN-2026-99887766.pdf", reference="RNE-TN-2026-99887766", cin="99887766", company_ar="شركة غير مسجّلة", company_fr="SOCIETE NON ENREGISTREE", manager_ar="كريم الغربي", address_ar="أريانة")
        _copy(bad_pdf_master, s14 / "03_INVALID_TEMPLATE" / "invalid_rne.pdf")

        # =====================================================================
        # SERVICE 15: STREET NAMING CERTIFICATE (3 VALID SETS — STEG BILLS & ONPF TITLE)
        # =====================================================================
        s15 = out_root / "15_Street_Naming_Certificate"
        for idx, (cin, ref_code, holder_ar, addr, dist) in enumerate((
            ("10000007", "STEG-TN-2026-10000007", "مريم بن سالم", "18 نهج ابن خلدون، المنزه، تونس", "EL MENZAH"),
            ("10000006", "RES-TN-2026-10000006", "يوسف بن سالم", "45 شارع الحبيب بورقيبة، تونس", "TUNIS VILLE"),
            ("10000017", "STEG-TN-2026-10000017", "ريم الغربي", "14 نهج الشاطئ، نابل", "NABEUL"),
        ), start=1):
            d = s15 / f"01_VALID_ex{idx}_{CITIZEN_SLUGS[cin]}"
            d.mkdir(parents=True, exist_ok=True)
            render_steg_bill_pdf(d / f"1_STEG_bill_{ref_code}.pdf", reference=ref_code, cin=cin, holder_ar=holder_ar, address_ar=addr, district=dist)
            _copy(cin_front_map[cin], d / f"2_applicant_cin_{cin}.png")
        dn15 = s15 / "02_NOT_IN_DATABASE"
        dn15.mkdir(parents=True, exist_ok=True)
        render_steg_bill_pdf(dn15 / "1_unregistered_STEG-TN-2026-99887766.pdf", reference="STEG-TN-2026-99887766", cin="99887766", holder_ar="كريم الغربي", address_ar="أريانة", district="ARIANA")
        _copy(unreg_front["99887766"], dn15 / "2_unregistered_cin_99887766.png")

        # =====================================================================
        # SERVICE 16: FAMILY CEREMONY AUTHORIZATION (3 VALID SETS + DECEASED VIOLATION)
        # =====================================================================
        s16 = out_root / "16_Family_Ceremony_Authorization"
        for idx, (cin, holder_ar, venue) in enumerate((
            ("10000007", "مريم بن سالم", "الدائرة البلدية بالمنزه، تونس"),
            ("10000011", "وليد القلال", "الدائرة البلدية بباب البحر، تونس"),
            ("10000017", "ريم الغربي", "بلدية نابل — شارع الشاطئ"),
        ), start=1):
            d = s16 / f"01_VALID_ex{idx}_{CITIZEN_SLUGS[cin]}"
            d.mkdir(parents=True, exist_ok=True)
            _copy(cin_front_map[cin], d / f"1_applicant_cin_{cin}.png")
            render_formal_letter_pdf(
                d / f"2_signed_ceremony_request_CERM-TN-2026-{cin}.pdf",
                reference=f"CERM-TN-2026-{cin}", cin=cin,
                header_ar=f"إلى السيد رئيس البلدية — {venue}",
                title_ar="مطلب ترخيص في إقامة حفل عائلي",
                body_lines=[
                    f"المقدّم: {holder_ar} (ب.ت.و {cin}).",
                    f"المكان: {venue} — من الساعة 19:00 إلى 23:00.",
                    "ألتزم باحترام التراتيب البلدية والهدوء العام.",
                ],
            )
        dv16 = s16 / "02_VIOLATION_deceased_applicant_hedi"
        dv16.mkdir(parents=True, exist_ok=True)
        _copy(cin_front_map["10000001"], dv16 / "1_deceased_cin_hedi_10000001.png")
        render_formal_letter_pdf(
            dv16 / "2_ceremony_request.pdf", reference="", cin="10000001",
            header_ar="مطلب إقامة حفل عائلي", title_ar="مطلب ترخيص",
            body_lines=["اختبار إيداع مطلب ببطاقة تعريف شخص متوفى (الهادي بن سالم 10000001)."],
        )

        # Master README
        readme = (
            "E-BALADIYA — SERVICE-BY-SERVICE TESTING PACK (ALL 16 TUNISIAN SERVICES)\n"
            "========================================================================\n\n"
            "HOW TO USE:\n"
            "  1. Open the numbered folder matching the service you want to test (01 to 16).\n"
            "  2. Pick ANY `01_VALID_ex...` subfolder — files inside are numbered `1_`, `2_`, `3_`, `4_`\n"
            "     in the EXACT upload slot order shown on the website!\n"
            "  3. Use `02_VIOLATION_...` to test Tunisian civil-law / cross-document rejections.\n"
            "  4. Use `02/03_NOT_IN_DATABASE` (valid template, fake CIN/ref) & `INVALID_TEMPLATE` to test rejections.\n"
            "  5. `00_ALL_CITIZENS_CIN_CARDS/` holds FRONT + BACK CIN cards for ALL 16 adult citizens in the DB!\n\n"
            "QUICK SERVICE MAP:\n"
            "  00_ALL_CITIZENS_CIN_CARDS        -> All 16 DB adults (FRONT+BACK) + 3 unregistered + invalid\n"
            "  01_Birth_Certificate_Extract     -> 5 valid citizens (Youssef, Mariem, Sami, Walid, Ines)\n"
            "  02_Marriage_Certificate_Extract  -> 4 valid married citizens + 1 unmarried violation (Amine)\n"
            "  03_Death_Certificate_Extract     -> 3 valid family members (Sami, Leila, Youssef -> Hedi & Najet)\n"
            "  04_Birth_Registration            -> 3 valid married couples (Youssef+Hana, Mariem+Karim, Walid+Rim)\n"
            "  05_Marriage_Contract             -> 1 valid unmarried couple (Amine+Sarra) + already-married violation\n"
            "  06_Death_Registration            -> 3 valid living citizens (Ines, Nabil, Walid) + already-dead violations (Hedi, Najet)\n"
            "  07_Family_Book_First_Issuance    -> 3 valid married heads (Youssef, Sami, Walid) + unmarried violation (Amine)\n"
            "  08_Family_Book_Duplicate         -> 3 valid married heads (Youssef, Mariem, Walid) + unmarried violation\n"
            "  09_Burial_Authorization          -> 2 valid deceased citizens (Hedi, Najet) + living citizen violation (Ines)\n"
            "  10_Signature_Legalization        -> 4 valid citizens (Mariem, Youssef, Sami, Ines) + wrong-signer + deceased violations\n"
            "  11_Copy_Conformity_Certification -> 3 valid diploma sets (Mariem, Youssef, Ines) + holder-mismatch violation\n"
            "  12_Building_Permit               -> 3 valid property owners (Sami 44821, Nabil 55210, Mehdi 61904)\n"
            "  13_Subdivision_Approval          -> 2 valid property owners (Sami 44821, Nabil 55210)\n"
            "  14_Sidewalk_Occupation_Permit    -> 3 valid businesses (Youssef, Mariem, Nabil)\n"
            "  15_Street_Naming_Certificate     -> 3 valid STEG sets (Mariem, Youssef, Rim)\n"
            "  16_Family_Ceremony_Authorization -> 3 valid sets (Mariem, Walid, Rim) + deceased violation\n"
        )
        (out_root / "README_HOW_TO_TEST.txt").write_text(readme, encoding="utf-8")

        total_files = sum(1 for p in out_root.rglob("*") if p.is_file())
        self.stdout.write(
            self.style.SUCCESS(
                f"Generated service-organized Tunisian test pack ({total_files} files across 17 folders) in: {out_root}"
            )
        )
