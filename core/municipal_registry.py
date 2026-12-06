"""
Simulated Tunisian civil & municipal registry metadata for local testing.
Provides complete authentic Tunisian Arabic profiles for ALL 20 seeded citizens
(adults with CIN and minors without CIN) plus verified municipal document
references (RNE, STEG/SONEDE, ONPF Property Title, Tax Clearance).
"""

from .models import Citizen

# All 20 seeded citizens in pure authentic Tunisian Arabic
ARABIC_CITIZEN_PROFILES = {
    "10000001": {
        "first_name_ar": "الهادي",
        "last_name_ar": "بن سالم",
        "father_lineage_ar": "بن محمد بن علي",
        "dob_ar": "12 مارس 1940",
        "pob_ar": "تونس",
        "mother_ar": "فاطمة بن عمار",
        "profession_ar": "متقاعد",
        "address_ar": "04 نهج القصبة تونس",
        "municipality_ar": "تونس",
        "governorate_ar": "تونس",
        "delegation_ar": "المدينة",
        "district_ar": "المدينة",
        "imada_ar": "القصبة",
        "issue_date_ar": "05 جانفي 2010",
        "gender": "male",
    },
    "10000002": {
        "first_name_ar": "نجاة",
        "last_name_ar": "بن سالم",
        "father_lineage_ar": "بنت الطاهر بن صالح",
        "dob_ar": "04 جويلية 1943",
        "pob_ar": "تونس",
        "mother_ar": "خديجة الساحلي",
        "profession_ar": "متقاعدة",
        "address_ar": "04 نهج القصبة تونس",
        "municipality_ar": "تونس",
        "governorate_ar": "تونس",
        "delegation_ar": "المدينة",
        "district_ar": "المدينة",
        "imada_ar": "القصبة",
        "issue_date_ar": "05 جانفي 2010",
        "gender": "female",
    },
    "10000003": {
        "first_name_ar": "سامي",
        "last_name_ar": "بن سالم",
        "father_lineage_ar": "بن الهادي بن محمد",
        "dob_ar": "16 ماي 1964",
        "pob_ar": "تونس",
        "mother_ar": "نجاة بن سالم",
        "profession_ar": "أستاذ",
        "address_ar": "12 نهج الحرية تونس",
        "municipality_ar": "تونس",
        "governorate_ar": "تونس",
        "delegation_ar": "باب البحر",
        "district_ar": "باب البحر",
        "imada_ar": "لافاييت",
        "issue_date_ar": "14 مارس 2018",
        "gender": "male",
    },
    "10000004": {
        "first_name_ar": "ليلى",
        "last_name_ar": "بن سالم",
        "father_lineage_ar": "بنت الهادي بن محمد",
        "dob_ar": "21 سبتمبر 1967",
        "pob_ar": "تونس",
        "mother_ar": "نجاة بن سالم",
        "profession_ar": "ممرّضة",
        "address_ar": "07 نهج الجمهورية المنستير",
        "municipality_ar": "تونس",
        "governorate_ar": "تونس",
        "delegation_ar": "باب البحر",
        "district_ar": "باب البحر",
        "imada_ar": "باب البحر",
        "issue_date_ar": "11 أفريل 2017",
        "gender": "female",
    },
    "10000005": {
        "first_name_ar": "آمال",
        "last_name_ar": "الطرابلسي",
        "father_lineage_ar": "بنت المنصف بن أحمد",
        "dob_ar": "08 فيفري 1966",
        "pob_ar": "صفاقس",
        "mother_ar": "سعاد الكراي",
        "profession_ar": "محاسبة",
        "address_ar": "12 نهج الحرية تونس",
        "municipality_ar": "صفاقس",
        "governorate_ar": "صفاقس",
        "delegation_ar": "صفاقس المدينة",
        "district_ar": "صفاقس المدينة",
        "imada_ar": "المدينة",
        "issue_date_ar": "19 جوان 2018",
        "gender": "female",
    },
    "10000006": {
        "first_name_ar": "يوسف",
        "last_name_ar": "بن سالم",
        "father_lineage_ar": "بن سامي بن الهادي",
        "dob_ar": "25 جانفي 1988",
        "pob_ar": "تونس",
        "mother_ar": "آمال الطرابلسي",
        "profession_ar": "مهندس",
        "address_ar": "45 شارع الحبيب بورقيبة تونس",
        "municipality_ar": "تونس",
        "governorate_ar": "تونس",
        "delegation_ar": "باب البحر",
        "district_ar": "باب البحر",
        "imada_ar": "الهادي شاكر",
        "issue_date_ar": "10 أكتوبر 2019",
        "gender": "male",
    },
    "10000007": {
        "first_name_ar": "مريم",
        "last_name_ar": "بن سالم",
        "father_lineage_ar": "بنت سامي بن الهادي",
        "dob_ar": "11 أفريل 1992",
        "pob_ar": "تونس",
        "mother_ar": "آمال الطرابلسي",
        "profession_ar": "مصمّمة",
        "address_ar": "18 نهج ابن خلدون المنزه تونس",
        "municipality_ar": "تونس",
        "governorate_ar": "تونس",
        "delegation_ar": "المنزه",
        "district_ar": "المنزه",
        "imada_ar": "المنزه الخامس",
        "issue_date_ar": "22 جويلية 2020",
        "gender": "female",
    },
    "10000008": {
        "first_name_ar": "كريم",
        "last_name_ar": "المنصور",
        "father_lineage_ar": "بن رشيد بن محمود",
        "dob_ar": "03 جوان 1990",
        "pob_ar": "سوسة",
        "mother_ar": "منيرة بن حميدة",
        "profession_ar": "صيدلي",
        "address_ar": "18 نهج ابن خلدون المنزه تونس",
        "municipality_ar": "سوسة",
        "governorate_ar": "سوسة",
        "delegation_ar": "سوسة الجوهرة",
        "district_ar": "سوسة المدينة",
        "imada_ar": "بوحسينة",
        "issue_date_ar": "09 نوفمبر 2019",
        "gender": "male",
    },
    "10000010": {
        "first_name_ar": "نبيل",
        "last_name_ar": "القلال",
        "father_lineage_ar": "بن علي بن مصطفى",
        "dob_ar": "01 ديسمبر 1965",
        "pob_ar": "المنستير",
        "mother_ar": "حليمة بن يونس",
        "profession_ar": "تاجر",
        "address_ar": "07 نهج الجمهورية المنستير",
        "municipality_ar": "المنستير",
        "governorate_ar": "المنستير",
        "delegation_ar": "المنستير",
        "district_ar": "المنستير",
        "imada_ar": "المدينة",
        "issue_date_ar": "02 ماي 2016",
        "gender": "male",
    },
    "10000011": {
        "first_name_ar": "وليد",
        "last_name_ar": "القلال",
        "father_lineage_ar": "بن نبيل بن علي",
        "dob_ar": "14 أوت 1988",
        "pob_ar": "تونس",
        "mother_ar": "ليلى بن سالم",
        "profession_ar": "محاسب",
        "address_ar": "07 نهج الجمهورية المنستير",
        "municipality_ar": "تونس",
        "governorate_ar": "تونس",
        "delegation_ar": "باب البحر",
        "district_ar": "باب البحر",
        "imada_ar": "باب البحر",
        "issue_date_ar": "05 فيفري 2021",
        "gender": "male",
    },
    "10000012": {
        "first_name_ar": "إيناس",
        "last_name_ar": "القلال",
        "father_lineage_ar": "بنت نبيل بن علي",
        "dob_ar": "06 نوفمبر 1991",
        "pob_ar": "تونس",
        "mother_ar": "ليلى بن سالم",
        "profession_ar": "محامية",
        "address_ar": "21 شارع باريس تونس",
        "municipality_ar": "تونس",
        "governorate_ar": "تونس",
        "delegation_ar": "باب البحر",
        "district_ar": "باب البحر",
        "imada_ar": "باب البحر",
        "issue_date_ar": "18 جوان 2021",
        "gender": "female",
    },
    "10000013": {
        "first_name_ar": "هناء",
        "last_name_ar": "الجزيري",
        "father_lineage_ar": "بنت فتحي بن عبد الله",
        "dob_ar": "17 فيفري 1990",
        "pob_ar": "صفاقس",
        "mother_ar": "راضية كمون",
        "profession_ar": "طبيبة",
        "address_ar": "45 شارع الحبيب بورقيبة تونس",
        "municipality_ar": "صفاقس",
        "governorate_ar": "صفاقس",
        "delegation_ar": "صفاقس المدينة",
        "district_ar": "صفاقس المدينة",
        "imada_ar": "المدينة",
        "issue_date_ar": "12 مارس 2020",
        "gender": "female",
    },
    "10000017": {
        "first_name_ar": "ريم",
        "last_name_ar": "الغربي",
        "father_lineage_ar": "بنت عبد الرزاق بن الحسين",
        "dob_ar": "27 سبتمبر 1990",
        "pob_ar": "نابل",
        "mother_ar": "لطيفة بن مبروك",
        "profession_ar": "محاسبة",
        "address_ar": "14 نهج الشاطئ نابل",
        "municipality_ar": "نابل",
        "governorate_ar": "نابل",
        "delegation_ar": "نابل",
        "district_ar": "نابل",
        "imada_ar": "الأسواق",
        "issue_date_ar": "08 أفريل 2020",
        "gender": "female",
    },
    "10000019": {
        "first_name_ar": "مهدي",
        "last_name_ar": "العياري",
        "father_lineage_ar": "بن رضا بن بلقاسم",
        "dob_ar": "02 أفريل 1989",
        "pob_ar": "القيروان",
        "mother_ar": "منية الشابي",
        "profession_ar": "مهندس معماري",
        "address_ar": "21 شارع باريس تونس",
        "municipality_ar": "القيروان",
        "governorate_ar": "القيروان",
        "delegation_ar": "القيروان الشمالية",
        "district_ar": "القيروان",
        "imada_ar": "المدينة",
        "issue_date_ar": "25 أوت 2019",
        "gender": "male",
    },
    "10000021": {
        "first_name_ar": "أمين",
        "last_name_ar": "الغربي",
        "father_lineage_ar": "بن طارق بن مختار",
        "dob_ar": "12 ماي 1994",
        "pob_ar": "نابل",
        "mother_ar": "سلوى بن حميدة",
        "profession_ar": "مهندس إعلامية",
        "address_ar": "09 نهج المنستير نابل",
        "municipality_ar": "نابل",
        "governorate_ar": "نابل",
        "delegation_ar": "نابل",
        "district_ar": "نابل",
        "imada_ar": "المدينة",
        "issue_date_ar": "15 جوان 2021",
        "gender": "male",
    },
    "10000022": {
        "first_name_ar": "سارة",
        "last_name_ar": "الطرابلسي",
        "father_lineage_ar": "بنت خليل بن منصور",
        "dob_ar": "20 سبتمبر 1996",
        "pob_ar": "سوسة",
        "mother_ar": "حسناء بن عمار",
        "profession_ar": "طبيبة أسنان",
        "address_ar": "15 شارع البيئة سوسة",
        "municipality_ar": "سوسة",
        "governorate_ar": "سوسة",
        "delegation_ar": "سوسة الجوهرة",
        "district_ar": "سوسة المدينة",
        "imada_ar": "خزامة",
        "issue_date_ar": "03 أكتوبر 2022",
        "gender": "female",
    },
}

# Arabic profiles for the 6 seeded minor citizens (who do not yet have a CIN)
ARABIC_MINORS_BY_NAME = {
    ("amina", "ben salem"): {
        "first_name_ar": "أمينة", "last_name_ar": "بن سالم", "pob_ar": "تونس",
        "governorate_ar": "تونس", "municipality_ar": "تونس", "delegation_ar": "باب البحر",
        "district_ar": "باب البحر", "imada_ar": "لافاييت", "gender": "female",
    },
    ("lina", "ben salem"): {
        "first_name_ar": "لينة", "last_name_ar": "بن سالم", "pob_ar": "تونس",
        "governorate_ar": "تونس", "municipality_ar": "تونس", "delegation_ar": "باب البحر",
        "district_ar": "باب البحر", "imada_ar": "الهادي شاكر", "gender": "female",
    },
    ("adam", "ben salem"): {
        "first_name_ar": "آدم", "last_name_ar": "بن سالم", "pob_ar": "تونس",
        "governorate_ar": "تونس", "municipality_ar": "تونس", "delegation_ar": "باب البحر",
        "district_ar": "باب البحر", "imada_ar": "الهادي شاكر", "gender": "male",
    },
    ("salim", "mansour"): {
        "first_name_ar": "سليم", "last_name_ar": "المنصور", "pob_ar": "سوسة",
        "governorate_ar": "سوسة", "municipality_ar": "سوسة", "delegation_ar": "سوسة الجوهرة",
        "district_ar": "سوسة المدينة", "imada_ar": "بوحسينة", "gender": "male",
    },
    ("yasmine", "kallel"): {
        "first_name_ar": "ياسمين", "last_name_ar": "القلال", "pob_ar": "تونس",
        "governorate_ar": "تونس", "municipality_ar": "تونس", "delegation_ar": "باب البحر",
        "district_ar": "باب البحر", "imada_ar": "باب البحر", "gender": "female",
    },
    ("nour", "kallel"): {
        "first_name_ar": "نور", "last_name_ar": "القلال", "pob_ar": "تونس",
        "governorate_ar": "تونس", "municipality_ar": "تونس", "delegation_ar": "باب البحر",
        "district_ar": "باب البحر", "imada_ar": "باب البحر", "gender": "female",
    },
}


_SEEDED_ENGLISH_CITIZENS = {
    "10000001": ("Hedi", "Ben Salem", "Tunis", "Retired"),
    "10000002": ("Najet", "Ben Salem", "Tunis", "Retired"),
    "10000003": ("Sami", "Ben Salem", "Tunis", "Teacher"),
    "10000004": ("Leila", "Ben Salem", "Tunis", "Nurse"),
    "10000005": ("Amel", "Trabelsi", "Sfax", "Accountant"),
    "10000006": ("Youssef", "Ben Salem", "Tunis", "Engineer"),
    "10000007": ("Mariem", "Ben Salem", "Tunis", "Designer"),
    "10000008": ("Karim", "Mansour", "Sousse", "Pharmacist"),
    "10000010": ("Nabil", "Kallel", "Monastir", "Merchant"),
    "10000011": ("Walid", "Kallel", "Tunis", "Accountant"),
    "10000012": ("Ines", "Kallel", "Tunis", "Lawyer"),
    "10000013": ("Hana", "Jaziri", "Sfax", "Doctor"),
    "10000017": ("Rim", "Gharbi", "Nabeul", "Accountant"),
    "10000019": ("Mehdi", "Ayari", "Kairouan", "Architect"),
    "10000021": ("Amine", "Gharbi", "Nabeul", "Software Engineer"),
    "10000022": ("Sarra", "Trabelsi", "Sousse", "Dentist"),
}


def localize_citizen_names_in_text(text: str, lang: str = "en") -> str:
    """
    Replaces known seeded citizen full names (and partial mixed-script names
    from earlier checks) into pure Arabic when `lang == 'ar'` or pure
    French/Latin when `lang in ('fr', 'en')`.
    """
    if not text:
        return text
    pairs: list[tuple[str, str]] = []
    for cin, (fn_en, ln_en, _, _) in _SEEDED_ENGLISH_CITIZENS.items():
        prof = ARABIC_CITIZEN_PROFILES.get(cin)
        if not prof:
            continue
        en_full = f"{fn_en} {ln_en}".strip()
        ar_full = f"{prof['first_name_ar']} {prof['last_name_ar']}".strip()
        pairs.append((en_full, ar_full))
        # Also fix any previously persisted mixed-script names like "Walid القلال"
        mixed_1 = f"{fn_en} {prof['last_name_ar']}".strip()
        mixed_2 = f"{prof['first_name_ar']} {ln_en}".strip()
        if mixed_1 != ar_full and mixed_1 != en_full:
            pairs.append((mixed_1, ar_full if lang == "ar" else en_full))
        if mixed_2 != ar_full and mixed_2 != en_full:
            pairs.append((mixed_2, ar_full if lang == "ar" else en_full))
    for (fn_low, ln_low), prof in ARABIC_MINORS_BY_NAME.items():
        en_full = f"{fn_low.title()} {ln_low.title()}".strip()
        ar_full = f"{prof['first_name_ar']} {prof['last_name_ar']}".strip()
        pairs.append((en_full, ar_full))

    result = text
    if lang == "ar":
        for src, dst in pairs:
            if src in result:
                result = result.replace(src, dst)
    else:
        for en_name, ar_name in pairs:
            if any("\u0600" <= ch <= "\u06ff" for ch in en_name):
                # Mixed-script pair: en_name is the mixed form, ar_name is the clean Latin target
                if en_name in result:
                    result = result.replace(en_name, ar_name)
            elif ar_name in result:
                result = result.replace(ar_name, en_name)
    return result


def get_arabic_citizen_profile(citizen):
    if citizen is None:
        return {}
    if citizen.cin and citizen.cin in ARABIC_CITIZEN_PROFILES:
        prof = dict(ARABIC_CITIZEN_PROFILES[citizen.cin])
        seeded = _SEEDED_ENGLISH_CITIZENS.get(citizen.cin)
        if seeded:
            s_fn, s_ln, s_pob, s_occ = seeded
            if (citizen.first_name or "").strip().lower() != s_fn.lower():
                prof["first_name_ar"] = citizen.first_name
            if (citizen.last_name or "").strip().lower() != s_ln.lower():
                prof["last_name_ar"] = citizen.last_name
            if (citizen.place_of_birth or "").strip().lower() != s_pob.lower():
                prof["pob_ar"] = citizen.place_of_birth
            if (citizen.occupation or "").strip().lower() != s_occ.lower():
                prof["profession_ar"] = citizen.occupation
        return prof
    key = (
        (citizen.first_name or "").strip().lower(),
        (citizen.last_name or "").strip().lower(),
    )
    return dict(ARABIC_MINORS_BY_NAME.get(key, {}))


# Simulated official Tunisian supporting document registry covering ALL 16 municipal services
MUNICIPAL_DOCUMENT_REGISTRY = {
    # --- Civil Status Supporting Documents ---
    "MEDB-TN-2026-10000006": {
        "doc_type": "MEDICAL_BIRTH_CERTIFICATE",
        "cin": "10000006",
        "cins": ["10000006", "10000013"],
        "holder": "يوسف بن سالم",
        "issuer": "مستشفى شارل نيكول بتونس — قسم التوليد",
        "status": "VALID",
    },
    "PCIN-TN-2026-10000006": {
        "doc_type": "PARENTS_CIN_DOSSIER",
        "cin": "10000006",
        "cins": ["10000006", "10000013"],
        "holder": "يوسف بن سالم وهناء الجزيري",
        "issuer": "الإدارة العامة للأمن الوطني — تونس",
        "status": "VALID",
    },
    "MARR-TN-2026-10000006": {
        "doc_type": "MARRIAGE_EXTRACT",
        "cin": "10000006",
        "cins": ["10000006", "10000013"],
        "holder": "يوسف بن سالم وهناء الجزيري",
        "issuer": "بلدية تونس — مصلحة الحالة المدنية",
        "status": "VALID",
    },
    "BIRT-TN-2026-10000006": {
        "doc_type": "BIRTH_EXTRACT",
        "cin": "10000006",
        "cins": ["10000006", "10000013"],
        "holder": "يوسف بن سالم وهناء الجزيري",
        "issuer": "بلدية تونس — مصلحة الحالة المدنية",
        "status": "VALID",
    },
    "BIRT-TN-2026-10000007": {
        "doc_type": "BIRTH_EXTRACT",
        "cin": "10000007",
        "cins": ["10000007", "10000008"],
        "holder": "مريم بن سالم وكريم المنصور",
        "issuer": "بلدية تونس — مصلحة الحالة المدنية",
        "status": "VALID",
    },
    "BIRT-TN-2026-10000021": {
        "doc_type": "BIRTH_EXTRACT",
        "cin": "10000021",
        "cins": ["10000021", "10000022"],
        "holder": "أمين الغربي وسارة الطرابلسي",
        "issuer": "بلدية نابل وسوسة — مصلحة الحالة المدنية",
        "status": "VALID",
    },
    "BIRT-TN-2026-10000001": {
        "doc_type": "BIRTH_EXTRACT",
        "cin": "10000001",
        "cins": ["10000001"],
        "holder": "الهادي بن سالم",
        "issuer": "بلدية تونس — مصلحة الحالة المدنية",
        "status": "VALID",
    },
    "BIRT-TN-2026-10000002": {
        "doc_type": "BIRTH_EXTRACT",
        "cin": "10000002",
        "cins": ["10000002"],
        "holder": "نجاة بن سالم",
        "issuer": "بلدية تونس — مصلحة الحالة المدنية",
        "status": "VALID",
    },
    "PMED-TN-2026-10000007": {
        "doc_type": "PREMARITAL_MEDICAL_CERT",
        "cin": "10000007",
        "cins": ["10000007", "10000008"],
        "holder": "مريم بن سالم وكريم المنصور",
        "issuer": "وزارة الصحة التونسية — الشهادة الطبية السابقة للزواج",
        "status": "VALID",
    },
    "PMED-TN-2026-10000021": {
        "doc_type": "PREMARITAL_MEDICAL_CERT",
        "cin": "10000021",
        "cins": ["10000021", "10000022"],
        "holder": "أمين الغربي وسارة الطرابلسي",
        "issuer": "وزارة الصحة التونسية — الشهادة الطبية السابقة للزواج",
        "status": "VALID",
    },
    "WCIN-TN-2026-10000007": {
        "doc_type": "SPOUSES_WITNESSES_CIN",
        "cin": "10000007",
        "cins": ["10000008", "10000007"],
        "holder": "مريم بن سالم وكريم المنصور (والشاهدان)",
        "issuer": "ملف نسخ بطاقات التعريف الوطنية — تونس",
        "status": "VALID",
    },
    "WCIN-TN-2026-10000021": {
        "doc_type": "SPOUSES_WITNESSES_CIN",
        "cin": "10000021",
        "cins": ["10000021", "10000022"],
        "holder": "أمين الغربي وسارة الطرابلسي (والشاهدان)",
        "issuer": "ملف نسخ بطاقات التعريف الوطنية — تونس",
        "status": "VALID",
    },
    "MEDD-TN-2026-10000001": {
        "doc_type": "MEDICAL_DEATH_CERTIFICATE",
        "cin": "10000001",
        "cins": ["10000001"],
        "holder": "الهادي بن سالم",
        "issuer": "مستشفى الرابطة بتونس — شهادة طبية تثبت الوفاة",
        "status": "VALID",
    },
    "MEDD-TN-2026-10000002": {
        "doc_type": "MEDICAL_DEATH_CERTIFICATE",
        "cin": "10000002",
        "cins": ["10000002"],
        "holder": "نجاة بن سالم",
        "issuer": "مستشفى الرابطة بتونس — شهادة طبية تثبت الوفاة",
        "status": "VALID",
    },
    "DEAT-TN-2026-10000001": {
        "doc_type": "DEATH_EXTRACT",
        "cin": "10000001",
        "cins": ["10000001"],
        "holder": "الهادي بن سالم",
        "issuer": "بلدية تونس — دفتر الوفيات",
        "status": "VALID",
    },
    "DEAT-TN-2026-10000002": {
        "doc_type": "DEATH_EXTRACT",
        "cin": "10000002",
        "cins": ["10000002"],
        "holder": "نجاة بن سالم",
        "issuer": "بلدية تونس — دفتر الوفيات",
        "status": "VALID",
    },
    # --- Additional Multi-Citizen Civil Status Documents (for repeated testing across citizens) ---
    "MEDB-TN-2026-10000007": {
        "doc_type": "MEDICAL_BIRTH_CERTIFICATE",
        "cin": "10000007",
        "cins": ["10000007", "10000008"],
        "holder": "مريم بن سالم وكريم المنصور",
        "issuer": "مصحة المنزه بتونس — قسم التوليد",
        "status": "VALID",
    },
    "PCIN-TN-2026-10000007": {
        "doc_type": "PARENTS_CIN_DOSSIER",
        "cin": "10000007",
        "cins": ["10000008", "10000007"],
        "holder": "كريم المنصور ومريم بن سالم",
        "issuer": "الإدارة العامة للأمن الوطني — تونس",
        "status": "VALID",
    },
    "MARR-TN-2026-10000007": {
        "doc_type": "MARRIAGE_EXTRACT",
        "cin": "10000007",
        "cins": ["10000007", "10000008"],
        "holder": "كريم المنصور ومريم بن سالم",
        "issuer": "بلدية تونس — مصلحة الحالة المدنية",
        "status": "VALID",
    },
    "MEDB-TN-2026-10000011": {
        "doc_type": "MEDICAL_BIRTH_CERTIFICATE",
        "cin": "10000011",
        "cins": ["10000011", "10000017"],
        "holder": "وليد القلال وريم الغربي",
        "issuer": "مستشفى الطاهر صفر بالمهدية / نابل — قسم التوليد",
        "status": "VALID",
    },
    "PCIN-TN-2026-10000011": {
        "doc_type": "PARENTS_CIN_DOSSIER",
        "cin": "10000011",
        "cins": ["10000011", "10000017"],
        "holder": "وليد القلال وريم الغربي",
        "issuer": "الإدارة العامة للأمن الوطني — نابل",
        "status": "VALID",
    },
    "MARR-TN-2026-10000011": {
        "doc_type": "MARRIAGE_EXTRACT",
        "cin": "10000011",
        "cins": ["10000011", "10000017"],
        "holder": "وليد القلال وريم الغربي",
        "issuer": "بلدية نابل — مصلحة الحالة المدنية",
        "status": "VALID",
    },
    "BIRT-TN-2026-10000011": {
        "doc_type": "BIRTH_EXTRACT",
        "cin": "10000011",
        "cins": ["10000011", "10000017"],
        "holder": "وليد القلال وريم الغربي",
        "issuer": "بلدية تونس — مصلحة الحالة المدنية",
        "status": "VALID",
    },
    "MARR-TN-2026-10000003": {
        "doc_type": "MARRIAGE_EXTRACT",
        "cin": "10000003",
        "cins": ["10000003", "10000005"],
        "holder": "سامي بن سالم وآمال الطرابلسي",
        "issuer": "بلدية تونس — مصلحة الحالة المدنية",
        "status": "VALID",
    },
    "BIRT-TN-2026-10000003": {
        "doc_type": "BIRTH_EXTRACT",
        "cin": "10000003",
        "cins": ["10000003", "10000005"],
        "holder": "سامي بن سالم وآمال الطرابلسي",
        "issuer": "بلدية تونس — مصلحة الحالة المدنية",
        "status": "VALID",
    },
    # Additional living citizens for Death Registration tests (Ines 10000012, Nabil 10000010, Walid 10000011)
    "MEDD-TN-2026-10000012": {
        "doc_type": "MEDICAL_DEATH_CERTIFICATE",
        "cin": "10000012",
        "cins": ["10000012"],
        "holder": "إيناس القلال",
        "issuer": "المستشفى الجامعي شارل نيكول بتونس — شهادة طبية تثبت الوفاة",
        "status": "VALID",
    },
    "BIRT-TN-2026-10000012": {
        "doc_type": "BIRTH_EXTRACT",
        "cin": "10000012",
        "cins": ["10000012"],
        "holder": "إيناس القلال",
        "issuer": "بلدية تونس — مصلحة الحالة المدنية",
        "status": "VALID",
    },
    "DEAT-TN-2026-10000012": {
        "doc_type": "DEATH_EXTRACT",
        "cin": "10000012",
        "cins": ["10000012"],
        "holder": "إيناس القلال",
        "issuer": "بلدية تونس — دفتر الوفيات",
        "status": "VALID",
    },
    "MEDD-TN-2026-10000010": {
        "doc_type": "MEDICAL_DEATH_CERTIFICATE",
        "cin": "10000010",
        "cins": ["10000010"],
        "holder": "نبيل القلال",
        "issuer": "المستشفى الجامعي فطومة بورقيبة بالمنستير — شهادة طبية تثبت الوفاة",
        "status": "VALID",
    },
    "BIRT-TN-2026-10000010": {
        "doc_type": "BIRTH_EXTRACT",
        "cin": "10000010",
        "cins": ["10000010"],
        "holder": "نبيل القلال",
        "issuer": "بلدية المنستير — مصلحة الحالة المدنية",
        "status": "VALID",
    },
    "MEDD-TN-2026-10000011": {
        "doc_type": "MEDICAL_DEATH_CERTIFICATE",
        "cin": "10000011",
        "cins": ["10000011"],
        "holder": "وليد القلال",
        "issuer": "المستشفى الجامعي الرابطة بتونس — شهادة طبية تثبت الوفاة",
        "status": "VALID",
    },
    # Additional Loss Declarations (Family Book Duplicate)
    "LOSS-TN-2026-10000006": {
        "doc_type": "LOSS_DECLARATION",
        "cin": "10000006",
        "holder": "يوسف بن سالم",
        "issuer": "مركز الأمن الوطني بباب البحر — تصريح بالضياع",
        "status": "VALID",
    },
    "LOSS-TN-2026-10000007": {
        "doc_type": "LOSS_DECLARATION",
        "cin": "10000007",
        "holder": "مريم بن سالم",
        "issuer": "مركز الأمن الوطني بالمنزه — تصريح بالضياع",
        "status": "VALID",
    },
    "LOSS-TN-2026-10000011": {
        "doc_type": "LOSS_DECLARATION",
        "cin": "10000011",
        "holder": "وليد القلال",
        "issuer": "مركز الأمن الوطني بالمنستير — تصريح بالضياع",
        "status": "VALID",
    },
    # --- Certification (Legalization & Copy Conformity — multiple citizens) ---
    "LEGL-TN-2026-10000007": {
        "doc_type": "DOCUMENT_TO_LEGALIZE",
        "cin": "10000007",
        "holder": "مريم بن سالم",
        "issuer": "توكيل إداري خاص — للتعريف بالإمضاء ببلدية تونس",
        "status": "VALID",
    },
    "LEGL-TN-2026-10000006": {
        "doc_type": "DOCUMENT_TO_LEGALIZE",
        "cin": "10000006",
        "holder": "يوسف بن سالم",
        "issuer": "عقد كراء محل سكني — للتعريف بالإمضاء ببلدية تونس",
        "status": "VALID",
    },
    "LEGL-TN-2026-10000003": {
        "doc_type": "DOCUMENT_TO_LEGALIZE",
        "cin": "10000003",
        "holder": "سامي بن سالم",
        "issuer": "التزام أبوي بالسفر — للتعريف بالإمضاء ببلدية تونس",
        "status": "VALID",
    },
    "LEGL-TN-2026-10000012": {
        "doc_type": "DOCUMENT_TO_LEGALIZE",
        "cin": "10000012",
        "holder": "إيناس القلال",
        "issuer": "توكيل قضائي وإداري — للتعريف بالإمضاء ببلدية تونس",
        "status": "VALID",
    },
    "ORIG-TN-2026-10000007": {
        "doc_type": "ORIGINAL_DOCUMENT",
        "cin": "10000007",
        "holder": "مريم بن سالم",
        "issuer": "الشهادة الوطنية في التصميم — الوثيقة الأصلية",
        "status": "VALID",
    },
    "COPY-TN-2026-10000007": {
        "doc_type": "COPY_TO_CERTIFY",
        "cin": "10000007",
        "holder": "مريم بن سالم",
        "issuer": "نسخة مطابقة للأصل — الشهادة الوطنية في التصميم",
        "status": "VALID",
    },
    "ORIG-TN-2026-10000006": {
        "doc_type": "ORIGINAL_DOCUMENT",
        "cin": "10000006",
        "holder": "يوسف بن سالم",
        "issuer": "الشهادة الوطنية لمهندس — الوثيقة الأصلية",
        "status": "VALID",
    },
    "COPY-TN-2026-10000006": {
        "doc_type": "COPY_TO_CERTIFY",
        "cin": "10000006",
        "holder": "يوسف بن سالم",
        "issuer": "نسخة مطابقة للأصل — الشهادة الوطنية لمهندس",
        "status": "VALID",
    },
    "ORIG-TN-2026-10000012": {
        "doc_type": "ORIGINAL_DOCUMENT",
        "cin": "10000012",
        "holder": "إيناس القلال",
        "issuer": "الشهادة الوطنية للإجازة في القانون — الوثيقة الأصلية",
        "status": "VALID",
    },
    "COPY-TN-2026-10000012": {
        "doc_type": "COPY_TO_CERTIFY",
        "cin": "10000012",
        "holder": "إيناس القلال",
        "issuer": "نسخة مطابقة للأصل — الشهادة الوطنية للإجازة في القانون",
        "status": "VALID",
    },
    # --- Urbanism & Construction (Building Permit & Subdivision — multiple owners) ---
    "PROP-TN-2026-10000003": {
        "doc_type": "PROPERTY_TITLE",
        "cin": "10000003",
        "holder": "سامي بن سالم",
        "parcel": "الرسم العقاري عدد 44821 / تونس",
        "issuer": "إدارة الملكية العقارية (ONPF)",
        "status": "VALID",
    },
    "PROP-TN-2026-10000010": {
        "doc_type": "PROPERTY_TITLE",
        "cin": "10000010",
        "holder": "نبيل القلال",
        "parcel": "الرسم العقاري عدد 55210 / المنستير",
        "issuer": "إدارة الملكية العقارية (ONPF)",
        "status": "VALID",
    },
    "PROP-TN-2026-10000019": {
        "doc_type": "PROPERTY_TITLE",
        "cin": "10000019",
        "holder": "مهدي العياري",
        "parcel": "الرسم العقاري عدد 61904 / تونس",
        "issuer": "إدارة الملكية العقارية (ONPF)",
        "status": "VALID",
    },
    "ARCH-TN-2026-10000003": {
        "doc_type": "ARCHITECTURAL_PLANS",
        "cin": "10000003",
        "holder": "سامي بن سالم",
        "issuer": "هيئة المهندسين المعماريين بالبلاد التونسية — أمثلة هندسية",
        "status": "VALID",
    },
    "ARCH-TN-2026-10000010": {
        "doc_type": "ARCHITECTURAL_PLANS",
        "cin": "10000010",
        "holder": "نبيل القلال",
        "issuer": "هيئة المهندسين المعماريين — أمثلة هندسية (المنستير)",
        "status": "VALID",
    },
    "ARCH-TN-2026-10000019": {
        "doc_type": "ARCHITECTURAL_PLANS",
        "cin": "10000019",
        "holder": "مهدي العياري",
        "issuer": "هيئة المهندسين المعماريين — أمثلة هندسية (تونس)",
        "status": "VALID",
    },
    "SUBD-TN-2026-10000003": {
        "doc_type": "SUBDIVISION_PLAN",
        "cin": "10000003",
        "holder": "سامي بن سالم",
        "issuer": "مكتب الهندسة المدنية والطبوغرافية — مثال تقسيم عقاري",
        "status": "VALID",
    },
    "SUBD-TN-2026-10000010": {
        "doc_type": "SUBDIVISION_PLAN",
        "cin": "10000010",
        "holder": "نبيل القلال",
        "issuer": "مكتب الهندسة المدنية والطبوغرافية — مثال تقسيم (المنستير)",
        "status": "VALID",
    },
    "TAX-TN-2026-10000006": {
        "doc_type": "TAX_CLEARANCE",
        "cin": "10000006",
        "holder": "يوسف بن سالم",
        "issuer": "القباضة المالية — شهادة إبراء في خلاص المعاليم البلدية",
        "status": "VALID",
    },
    "TAX-TN-2026-10000003": {
        "doc_type": "TAX_CLEARANCE",
        "cin": "10000003",
        "holder": "سامي بن سالم",
        "issuer": "القباضة المالية بتونس — شهادة إبراء في خلاص المعاليم البلدية",
        "status": "VALID",
    },
    "TAX-TN-2026-10000010": {
        "doc_type": "TAX_CLEARANCE",
        "cin": "10000010",
        "holder": "نبيل القلال",
        "issuer": "القباضة المالية بالمنستير — شهادة إبراء في خلاص المعاليم البلدية",
        "status": "VALID",
    },
    "TAX-TN-2026-10000019": {
        "doc_type": "TAX_CLEARANCE",
        "cin": "10000019",
        "holder": "مهدي العياري",
        "issuer": "القباضة المالية بتونس — شهادة إبراء في خلاص المعاليم البلدية",
        "status": "VALID",
    },
    "TAX-TN-2026-10000007": {
        "doc_type": "TAX_CLEARANCE",
        "cin": "10000007",
        "holder": "مريم بن سالم",
        "issuer": "القباضة المالية بالمنزه — شهادة إبراء في خلاص المعاليم البلدية",
        "status": "VALID",
    },
    # --- Public Space & Local Authorizations ---
    "RNE-TN-2026-10000006": {
        "doc_type": "RNE_EXTRACT",
        "cin": "10000006",
        "holder": "يوسف بن سالم",
        "company": "مكتب بن سالم للهندسة ش.م.م",
        "issuer": "السجل الوطني للمؤسسات (RNE)",
        "status": "VALID",
    },
    "RNE-TN-2026-10000007": {
        "doc_type": "RNE_EXTRACT",
        "cin": "10000007",
        "holder": "مريم بن سالم",
        "company": "ورشة المدينة للتصميم ش.ش.و.ذ.م.م",
        "issuer": "السجل الوطني للمؤسسات (RNE)",
        "status": "VALID",
    },
    "RNE-TN-2026-10000010": {
        "doc_type": "RNE_EXTRACT",
        "cin": "10000010",
        "holder": "نبيل القلال",
        "company": "شركة القلال للتجارة والتوزيع ش.م.م",
        "issuer": "السجل الوطني للمؤسسات (RNE)",
        "status": "VALID",
    },
    "SITE-TN-2026-10000006": {
        "doc_type": "SITE_PLAN",
        "cin": "10000006",
        "holder": "يوسف بن سالم",
        "issuer": "مثال موقعي لإشغال الرصيف — 45 شارع الحبيب بورقيبة، تونس",
        "status": "VALID",
    },
    "SITE-TN-2026-10000007": {
        "doc_type": "SITE_PLAN",
        "cin": "10000007",
        "holder": "مريم بن سالم",
        "issuer": "مثال موقعي لإشغال الرصيف — 18 نهج ابن خلدون، المنزه",
        "status": "VALID",
    },
    "SITE-TN-2026-10000010": {
        "doc_type": "SITE_PLAN",
        "cin": "10000010",
        "holder": "نبيل القلال",
        "issuer": "مثال موقعي لإشغال الرصيف — 07 نهج الجمهورية، المنستير",
        "status": "VALID",
    },
    "STEG-TN-2026-10000007": {
        "doc_type": "STEG_BILL",
        "cin": "10000007",
        "holder": "مريم بن سالم",
        "issuer": "الشركة التونسية للكهرباء والغاز (STEG) — إقليم المنزه",
        "address": "18 نهج ابن خلدون المنزه، تونس",
        "status": "VALID",
    },
    "RES-TN-2026-10000006": {
        "doc_type": "STEG_BILL",
        "cin": "10000006",
        "holder": "يوسف بن سالم",
        "issuer": "الشركة التونسية للكهرباء والغاز (STEG) — إقليم تونس",
        "address": "45 شارع الحبيب بورقيبة، تونس",
        "status": "VALID",
    },
    "STEG-TN-2026-10000017": {
        "doc_type": "STEG_BILL",
        "cin": "10000017",
        "holder": "ريم الغربي",
        "issuer": "الشركة التونسية للكهرباء والغاز (STEG) — إقليم نابل",
        "address": "14 نهج الشاطئ، نابل",
        "status": "VALID",
    },
    "CERM-TN-2026-10000007": {
        "doc_type": "CEREMONY_REQUEST",
        "cin": "10000007",
        "holder": "مريم بن سالم",
        "issuer": "مطلب إقامة حفل عائلي — الدائرة البلدية بالمنزه",
        "status": "VALID",
    },
    "CERM-TN-2026-10000011": {
        "doc_type": "CEREMONY_REQUEST",
        "cin": "10000011",
        "holder": "وليد القلال",
        "issuer": "مطلب إقامة حفل عائلي — بلدية تونس",
        "status": "VALID",
    },
    "CERM-TN-2026-10000017": {
        "doc_type": "CEREMONY_REQUEST",
        "cin": "10000017",
        "holder": "ريم الغربي",
        "issuer": "مطلب إقامة حفل عائلي — بلدية نابل",
        "status": "VALID",
    },
}

TEMPLATE_MARKERS = (
    "EBALADIYA-TN-TEMPLATE",
    "REPUBLIQUE TUNISIENNE",
    "RÉPUBLIQUE TUNISIENNE",
    "الجمهورية التونسية",
    "REGISTRE NATIONAL DES ENTREPRISES",
    "STEG",
    "SONEDE",
    "MUNICIPALITE",
    "MUNICIPALITÉ",
    "PROPRIETE FONCIERE",
    "RECETTE DES FINANCES",
    "MINISTERE DE LA SANTE",
    "ORDRE DES ARCHITECTES",
)


def lookup_citizen_by_cin(cin):
    if not cin:
        return None
    cleaned = "".join(ch for ch in str(cin) if ch.isdigit())
    if len(cleaned) != 8:
        return None
    return Citizen.objects.filter(cin=cleaned).first()


def lookup_municipal_document(reference):
    if not reference:
        return None
    return MUNICIPAL_DOCUMENT_REGISTRY.get(reference.strip().upper())
