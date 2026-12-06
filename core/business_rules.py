"""
Authentic Tunisian Municipal Verification Policies & Civil-Registry Business Rules.

Defines:
1. Per-document verification mode across all 16 municipal services:
   - `template_and_content`: Official standardized institutional documents
     (CIN, Civil Extracts, Ministry of Health Medical Certificates, ONPF Property
     Title, RNE Extract, STEG/SONEDE Bill, Recette des Finances Tax Clearance,
     Police Loss Declaration). Must match BOTH the exact official document type
     template AND verified database/content records.
   - `content_only`: Citizen-drafted, private, or technical studio documents
     (Document to legalize, Original/Copy diploma or deed, Architectural plans,
     Subdivision plan, Sidewalk site plan, Signed ceremony letter). Does NOT
     require a rigid government template, but still validates file readability,
     rejects mismatched official document types, verifies any referenced CIN /
     registry identifier, and enforces cross-document consistency.
   - `visual_only`: Visual non-text assets (Passport-size photograph).

2. Cross-document & Tunisian civil-law business-rule integrity checks (Step 1 + Step 3):
   - Living adult applicant / declarant requirement (deceased or minor cannot file).
   - Death registration: person must exist in civil registry, CANNOT be registered
     dead twice, declarant cannot be the deceased, death date cannot be in the
     future or before birth, intake name must match uploaded medical/birth docs.
   - Burial authorization: person must exist in civil registry, MUST already have a
     registered death record (cannot authorize burial of a living citizen), intake
     name must match both medical death cert and death extract, applicant must be
     alive and different from deceased.
   - Marriage contract (Tunisian CSP): both spouses must exist in civil registry,
     both must be ALIVE, both >= 18 (CSP Art. 5), cannot marry oneself, cannot be
     already married to a living spouse (CSP Art. 18 — polygamy prohibited; widows
     may remarry), cannot be close blood relatives (parent/child/grandparent/siblings,
     CSP Art. 14-16), male groom + female bride, and uploaded docs must match named
     spouses.
   - Birth registration: newborn DOB cannot be in the future or before parents'
     birth, cannot duplicate an already-registered citizen with same name + DOB,
     and parents must have a registered marriage in the civil registry.
   - Family book (first issuance & duplicate): head of household must exist in DB,
     be alive, match CIN copy, and have a registered marriage; cannot request first
     issuance twice (must use duplicate service instead).
   - Signature legalization: strictly personal — signer CIN on document must match
     uploaded Applicant CIN.
   - Copy conformity certification: Original & Copy must belong to the same holder
     and cannot be byte-identical duplicate files.
   - Building permit & Subdivision approval: ONPF land title number in Step 1 must
     match the uploaded ONPF Property Title parcel number.
   - Family ceremony authorization: ceremony date cannot be in the past.
"""

from __future__ import annotations

import re
import unicodedata
from datetime import date

from django.db.models import Q

from .models import Application, Citizen, CivilStatusRecord, FamilyRelationship
from .municipal_registry import (
    ARABIC_CITIZEN_PROFILES,
    ARABIC_MINORS_BY_NAME,
    get_arabic_citizen_profile,
)

# ---------------------------------------------------------------------------
# 1. Per-Document Verification Policy Matrix (All 16 Tunisian Services)
# ---------------------------------------------------------------------------

DOC_TYPE_LABELS = {
    "CIN_IMAGE": {
        "en": "Tunisian National ID Card (CIN)",
        "fr": "Carte d'identité nationale (CIN)",
        "ar": "بطاقة التعريف الوطنية",
    },
    "MEDICAL_BIRTH_CERTIFICATE": {
        "en": "Medical birth certificate",
        "fr": "Certificat médical de naissance",
        "ar": "شهادة ولادة طبية",
    },
    "MEDICAL_DEATH_CERTIFICATE": {
        "en": "Medical death certificate",
        "fr": "Certificat médical de décès",
        "ar": "شهادة طبية تثبت الوفاة",
    },
    "PREMARITAL_MEDICAL_CERT": {
        "en": "Premarital medical certificate",
        "fr": "Certificat médical prénuptial",
        "ar": "الشهادة الطبية السابقة للزواج",
    },
    "BIRTH_EXTRACT": {
        "en": "Birth certificate extract",
        "fr": "Extrait d'acte de naissance",
        "ar": "مضمون ولادة",
    },
    "MARRIAGE_EXTRACT": {
        "en": "Marriage certificate extract",
        "fr": "Extrait d'acte de mariage",
        "ar": "مضمون زواج",
    },
    "DEATH_EXTRACT": {
        "en": "Death certificate extract",
        "fr": "Extrait d'acte de décès",
        "ar": "مضمون وفاة",
    },
    "PARENTS_CIN_DOSSIER": {
        "en": "Parents' National ID cards (CIN)",
        "fr": "Copies CIN des parents",
        "ar": "نسخة من بطاقتي التعريف للأبوين",
    },
    "SPOUSES_WITNESSES_CIN": {
        "en": "CIN copies of spouses and witnesses",
        "fr": "Copies CIN des époux et témoins",
        "ar": "نسخ ب.ت.و للزوجين والشاهدين",
    },
    "LOSS_DECLARATION": {
        "en": "Police loss declaration",
        "fr": "Déclaration de perte",
        "ar": "تصريح بالضياع",
    },
    "PROPERTY_TITLE": {
        "en": "ONPF Property title",
        "fr": "Titre foncier (ONPF)",
        "ar": "شهادة ملكية (إدارة الملكية العقارية)",
    },
    "STEG_BILL": {
        "en": "STEG/SONEDE utility bill",
        "fr": "Facture STEG/SONEDE",
        "ar": "فاتورة STEG/SONEDE",
    },
    "RNE_EXTRACT": {
        "en": "National Business Register extract (RNE)",
        "fr": "Extrait RNE",
        "ar": "مضمون السجل الوطني للمؤسسات (RNE)",
    },
    "TAX_CLEARANCE": {
        "en": "Municipal tax clearance certificate",
        "fr": "Quitus fiscal municipal",
        "ar": "شهادة إبراء في خلاص الأداءات البلدية",
    },
    "DOCUMENT_TO_LEGALIZE": {
        "en": "Document to legalize",
        "fr": "Document à légaliser",
        "ar": "الوثيقة المراد التعريف بإمضائها",
    },
    "ORIGINAL_DOCUMENT": {
        "en": "Original document",
        "fr": "Document original",
        "ar": "الوثيقة الأصلية",
    },
    "COPY_TO_CERTIFY": {
        "en": "Copy to certify",
        "fr": "Copie à certifier",
        "ar": "النسخة المراد مطابقتها للأصل",
    },
    "ARCHITECTURAL_PLANS": {
        "en": "Architectural plans",
        "fr": "Plans d'architecture",
        "ar": "الأمثلة الهندسية",
    },
    "SUBDIVISION_PLAN": {
        "en": "Subdivision plan",
        "fr": "Plan de lotissement",
        "ar": "مثال التقسيم العقاري",
    },
    "SITE_PLAN": {
        "en": "Sidewalk site plan",
        "fr": "Plan de situation",
        "ar": "مثال موقعي لإشغال الرصيف",
    },
    "CEREMONY_REQUEST": {
        "en": "Signed ceremony request",
        "fr": "Demande signée de cérémonie",
        "ar": "مطلب إقامة حفل عائلي",
    },
}

REF_PREFIX_TO_DOC_TYPE = {
    "MEDB": "MEDICAL_BIRTH_CERTIFICATE",
    "MEDD": "MEDICAL_DEATH_CERTIFICATE",
    "PMED": "PREMARITAL_MEDICAL_CERT",
    "BIRT": "BIRTH_EXTRACT",
    "MARR": "MARRIAGE_EXTRACT",
    "DEAT": "DEATH_EXTRACT",
    "PCIN": "PARENTS_CIN_DOSSIER",
    "WCIN": "SPOUSES_WITNESSES_CIN",
    "LOSS": "LOSS_DECLARATION",
    "PROP": "PROPERTY_TITLE",
    "STEG": "STEG_BILL",
    "RES": "STEG_BILL",
    "RNE": "RNE_EXTRACT",
    "TAX": "TAX_CLEARANCE",
    "LEGL": "DOCUMENT_TO_LEGALIZE",
    "ORIG": "ORIGINAL_DOCUMENT",
    "COPY": "COPY_TO_CERTIFY",
    "ARCH": "ARCHITECTURAL_PLANS",
    "SUBD": "SUBDIVISION_PLAN",
    "SITE": "SITE_PLAN",
    "CERM": "CEREMONY_REQUEST",
}

REQUIRED_DOC_POLICIES = {
    # --- BOTH Template + Content/DB (Official Institutional Documents) ---
    "CIN front side": {
        "mode": "template_and_content",
        "allowed_doc_types": {"CIN_IMAGE"},
        "role": "applicant_cin",
    },
    "CIN back side": {
        "mode": "template_and_content",
        "allowed_doc_types": {"CIN_IMAGE"},
        "role": "applicant_cin",
    },
    "Applicant National ID card (CIN)": {
        "mode": "template_and_content",
        "allowed_doc_types": {"CIN_IMAGE"},
        "role": "applicant_cin",
    },
    "Declarant National ID card (CIN)": {
        "mode": "template_and_content",
        "allowed_doc_types": {"CIN_IMAGE"},
        "role": "declarant_cin",
    },
    "Head of household CIN copy": {
        "mode": "template_and_content",
        "allowed_doc_types": {"CIN_IMAGE"},
        "role": "head_of_household_cin",
    },
    "Parents National ID cards (CIN)": {
        "mode": "template_and_content",
        "allowed_doc_types": {"PARENTS_CIN_DOSSIER", "CIN_IMAGE"},
        "text_markers": ("PCIN", "الأبوين", "PARENTS", "CIN"),
        "role": "parents_cin",
    },
    "CIN copies of spouses and witnesses": {
        "mode": "template_and_content",
        "allowed_doc_types": {"SPOUSES_WITNESSES_CIN"},
        "text_markers": ("WCIN", "الزوجين", "الشاهد", "TEMOINS", "EPOUX"),
        "role": "spouses_cin",
    },
    "Medical birth certificate": {
        "mode": "template_and_content",
        "allowed_doc_types": {"MEDICAL_BIRTH_CERTIFICATE"},
        "text_markers": ("MEDB", "ولادة طبية", "NAISSANCE", "التوليد"),
        "role": "medical_birth",
    },
    "Medical death certificate": {
        "mode": "template_and_content",
        "allowed_doc_types": {"MEDICAL_DEATH_CERTIFICATE"},
        "text_markers": ("MEDD", "تثبت الوفاة", "DECES", "DÉCÈS", "الوفاة"),
        "role": "medical_death",
    },
    "Premarital medical certificates": {
        "mode": "template_and_content",
        "allowed_doc_types": {"PREMARITAL_MEDICAL_CERT"},
        "text_markers": ("PMED", "السابقة للزواج", "PRENUPTIAL", "PRÉNUPTIAL"),
        "role": "premarital_medical",
    },
    "Death certificate extract": {
        "mode": "template_and_content",
        "allowed_doc_types": {"DEATH_EXTRACT"},
        "text_markers": ("DEAT", "مضمون وفاة", "دفتر الوفيات", "ACTE DE DECES", "الوفيات"),
        "role": "death_extract",
    },
    "Marriage certificate extract": {
        "mode": "template_and_content",
        "allowed_doc_types": {"MARRIAGE_EXTRACT"},
        "text_markers": ("MARR", "مضمون زواج", "الزواج", "MARIAGE"),
        "role": "marriage_extract",
    },
    "Marriage extract or family book": {
        "mode": "template_and_content",
        "allowed_doc_types": {"MARRIAGE_EXTRACT"},
        "text_markers": ("MARR", "مضمون زواج", "الدفتر العائلي", "MARIAGE", "LIVRET"),
        "role": "marriage_extract",
    },
    "Birth extracts of both spouses": {
        "mode": "template_and_content",
        "allowed_doc_types": {"BIRTH_EXTRACT"},
        "text_markers": ("BIRT", "الولادات", "مضمون ولادة", "NAISSANCE"),
        "role": "spouses_birth_extract",
    },
    "Deceased CIN or birth extract": {
        "mode": "template_and_content",
        "allowed_doc_types": {"BIRTH_EXTRACT", "CIN_IMAGE"},
        "text_markers": ("BIRT", "الولادات", "مضمون ولادة", "NAISSANCE"),
        "role": "deceased_identity",
    },
    "Property title (ONPF)": {
        "mode": "template_and_content",
        "allowed_doc_types": {"PROPERTY_TITLE"},
        "text_markers": ("PROP", "ONPF", "PROPRIETE FONCIERE", "الملكية العقارية", "رسم عقاري"),
        "role": "property_title",
    },
    "Property title or STEG/SONEDE bill": {
        "mode": "template_and_content",
        "allowed_doc_types": {"PROPERTY_TITLE", "STEG_BILL"},
        "text_markers": ("PROP", "STEG", "SONEDE", "ONPF", "PROPRIETE FONCIERE", "الكهرباء"),
        "role": "property_or_utility",
    },
    "National Business Register extract (RNE)": {
        "mode": "template_and_content",
        "allowed_doc_types": {"RNE_EXTRACT"},
        "text_markers": ("RNE", "REGISTRE NATIONAL DES ENTREPRISES", "السجل الوطني للمؤسسات"),
        "role": "rne_extract",
    },
    "Municipal tax clearance certificate": {
        "mode": "template_and_content",
        "allowed_doc_types": {"TAX_CLEARANCE"},
        "text_markers": ("TAX", "QUITUS", "RECETTE DES FINANCES", "إبراء", "القباضة المالية"),
        "role": "tax_clearance",
    },
    "Loss declaration or marriage extract": {
        "mode": "template_and_content",
        "allowed_doc_types": {"LOSS_DECLARATION", "MARRIAGE_EXTRACT"},
        "text_markers": ("LOSS", "MARR", "ضياع", "PERTE", "الزواج", "MARIAGE"),
        "role": "loss_or_marriage",
    },
    # --- CONTENT & CONSISTENCY Focus (Citizen-Drafted / Variable Layout Documents) ---
    "Document to legalize": {
        "mode": "content_only",
        "allowed_doc_types": {"DOCUMENT_TO_LEGALIZE"},
        "role": "document_to_legalize",
    },
    "Original document": {
        "mode": "content_only",
        "allowed_doc_types": {"ORIGINAL_DOCUMENT"},
        "role": "original_document",
    },
    "Copy to certify": {
        "mode": "content_only",
        "allowed_doc_types": {"COPY_TO_CERTIFY"},
        "role": "copy_to_certify",
    },
    "Architectural plans & technical sheet": {
        "mode": "content_only",
        "allowed_doc_types": {"ARCHITECTURAL_PLANS"},
        "role": "architectural_plans",
    },
    "Subdivision plan": {
        "mode": "content_only",
        "allowed_doc_types": {"SUBDIVISION_PLAN"},
        "role": "subdivision_plan",
    },
    "Site plan & requested area": {
        "mode": "content_only",
        "allowed_doc_types": {"SITE_PLAN"},
        "role": "site_plan",
    },
    "Signed request specifying date & venue": {
        "mode": "content_only",
        "allowed_doc_types": {"CEREMONY_REQUEST"},
        "role": "ceremony_request",
    },
    # --- VISUAL QUALITY ONLY ---
    "Passport-size photograph": {
        "mode": "visual_only",
        "allowed_doc_types": {"PASSPORT_PHOTO"},
        "role": "passport_photo",
    },
}


def get_document_policy(required_doc_name: str) -> dict:
    if required_doc_name in REQUIRED_DOC_POLICIES:
        return REQUIRED_DOC_POLICIES[required_doc_name]
    lower = (required_doc_name or "").lower()
    if any(tok in lower for tok in ("photo", "photograph", "صورة")):
        return {
            "mode": "visual_only",
            "allowed_doc_types": {"PASSPORT_PHOTO"},
            "role": "passport_photo",
        }
    if any(tok in lower for tok in ("cin", "national id", "identity", "تعريف")):
        return {
            "mode": "template_and_content",
            "allowed_doc_types": {"CIN_IMAGE"},
            "role": "applicant_cin",
        }
    return {
        "mode": "content_only",
        "allowed_doc_types": set(),
        "role": "generic",
    }


def doc_type_label(doc_type: str, lang: str = "en") -> str:
    entry = DOC_TYPE_LABELS.get(doc_type)
    if entry:
        return entry.get(lang, entry["en"])
    return doc_type


# ---------------------------------------------------------------------------
# 2. Bilingual Name Normalization & Civil-Registry Lookup Helpers
# ---------------------------------------------------------------------------

_AR_DIACRITICS_RE = re.compile(r"[\u064B-\u065F\u0670\u0640]")
_NON_WORD_RE = re.compile(r"[^\w\u0600-\u06FF\s]+")


def normalize_name(text: str) -> str:
    if not text:
        return ""
    s = unicodedata.normalize("NFKC", str(text)).strip().lower()
    s = _AR_DIACRITICS_RE.sub("", s)
    # Normalize common Arabic orthographic variants
    s = (
        s.replace("أ", "ا")
        .replace("إ", "ا")
        .replace("آ", "ا")
        .replace("ة", "ه")
        .replace("ى", "ي")
        .replace("ؤ", "و")
        .replace("ئ", "ي")
    )
    s = _NON_WORD_RE.sub(" ", s)
    return " ".join(s.split())


def display_citizen_name(citizen: Citizen, lang: str = "en") -> str:
    if lang == "ar":
        ar = get_arabic_citizen_profile(citizen)
        if ar and ar.get("first_name_ar"):
            return f"{ar['first_name_ar']} {ar['last_name_ar']}".strip()
    return f"{citizen.first_name} {citizen.last_name}".strip()


def display_declared_name(raw_text: str, lang: str = "en") -> str:
    """
    Renders a user-typed citizen name in the active page language (`ar` / `fr` / `en`)
    if it matches a known citizen in the civil registry, avoiding mixed scripts.
    """
    raw = (raw_text or "").strip()
    if not raw:
        return ""
    matched = find_citizen_by_name_or_cin(raw)
    if matched is not None:
        return display_citizen_name(matched, lang)
    return raw


_AR_TO_LATIN = {
    "ا": "a", "أ": "a", "إ": "i", "آ": "a", "ب": "b", "ت": "t", "ث": "th",
    "ج": "j", "ح": "h", "خ": "kh", "د": "d", "ذ": "dh", "ر": "r", "ز": "z",
    "س": "s", "ش": "sh", "ص": "s", "ض": "d", "ط": "t", "ظ": "z", "ع": "a",
    "غ": "gh", "ف": "f", "ق": "k", "ك": "k", "ل": "l", "م": "m", "ن": "n",
    "ه": "h", "ة": "a", "و": "o", "ي": "i", "ى": "a", "ئ": "i", "ؤ": "o",
}


def phonetic_skeleton(text: str) -> str:
    """Language-agnostic consonant skeleton so 'إسلام مرداسي' matches 'islem merdassi'."""
    norm = normalize_name(text)
    if not norm:
        return ""
    latin = "".join(_AR_TO_LATIN.get(ch, ch) for ch in norm)
    # Collapse common French/Tunisian transliteration variants & drop vowels for skeleton match
    latin = (
        latin.replace("ou", "u")
        .replace("ph", "f")
        .replace("qu", "k")
        .replace("c", "k")
        .replace("q", "k")
        .replace("y", "i")
    )
    # Keep consonants + spaces, deduplicate repeated consonants (ss -> s, ll -> l)
    out = []
    for word in latin.split():
        skel = re.sub(r"[aeiou]+", "", word)
        skel = re.sub(r"(.)\1+", r"\1", skel)
        if skel:
            out.append(skel)
    return " ".join(out)


def find_citizen_by_name_or_cin(raw_value: str) -> Citizen | None:
    """Resolve a citizen from an 8-digit CIN, Latin full name, Arabic full name, or cross-script transliteration."""
    if not raw_value or not str(raw_value).strip():
        return None
    text = str(raw_value).strip()

    # 1. Exact 8-digit CIN inside string
    cin_m = re.search(r"\b(\d{8})\b", text)
    if cin_m:
        by_cin = Citizen.objects.filter(cin=cin_m.group(1)).first()
        if by_cin:
            return by_cin

    norm_query = normalize_name(text)
    if not norm_query:
        return None
    skel_query = phonetic_skeleton(text)

    # 2. Exact match first (Latin or Arabic), fallback to cross-script phonetic match
    phonetic_match = None
    for citizen in Citizen.objects.all():
        latin_full = normalize_name(f"{citizen.first_name} {citizen.last_name}")
        latin_rev = normalize_name(f"{citizen.last_name} {citizen.first_name}")
        if norm_query in {latin_full, latin_rev}:
            return citizen
        ar = get_arabic_citizen_profile(citizen)
        if ar and ar.get("first_name_ar"):
            ar_full = normalize_name(f"{ar['first_name_ar']} {ar['last_name_ar']}")
            ar_rev = normalize_name(f"{ar['last_name_ar']} {ar['first_name_ar']}")
            if norm_query in {ar_full, ar_rev}:
                return citizen
        if phonetic_match is None and skel_query and len(skel_query.split()) >= 2:
            if skel_query in {
                phonetic_skeleton(f"{citizen.first_name} {citizen.last_name}"),
                phonetic_skeleton(f"{citizen.last_name} {citizen.first_name}"),
            }:
                phonetic_match = citizen
    return phonetic_match


def parse_any_date(raw_value: str) -> date | None:
    """Extract a date in DD/MM/YYYY, DD-MM-YYYY, or YYYY-MM-DD from free text."""
    if not raw_value:
        return None
    text = str(raw_value)
    m_dmy = re.search(r"\b(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})\b", text)
    if m_dmy:
        d, m, y = int(m_dmy.group(1)), int(m_dmy.group(2)), int(m_dmy.group(3))
        try:
            return date(y, m, d)
        except ValueError:
            return None
    m_ymd = re.search(r"\b(\d{4})[/.-](\d{1,2})[/.-](\d{1,2})\b", text)
    if m_ymd:
        y, m, d = int(m_ymd.group(1)), int(m_ymd.group(2)), int(m_ymd.group(3))
        try:
            return date(y, m, d)
        except ValueError:
            return None
    return None


def get_citizen_death_record(citizen: Citizen | None) -> CivilStatusRecord | None:
    if citizen is None:
        return None
    return (
        CivilStatusRecord.objects.filter(
            citizen=citizen,
            record_type=CivilStatusRecord.RecordType.DEATH,
            status=CivilStatusRecord.Status.REGISTERED,
        )
        .order_by("-event_date")
        .first()
    )


def is_citizen_deceased(citizen: Citizen | None) -> bool:
    return get_citizen_death_record(citizen) is not None


def get_citizen_age(citizen: Citizen | None, ref_date: date | None = None) -> int | None:
    if citizen is None or not citizen.date_of_birth:
        return None
    today = ref_date or date.today()
    dob = citizen.date_of_birth
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


def get_registered_marriages(citizen: Citizen | None):
    if citizen is None:
        return CivilStatusRecord.objects.none()
    return CivilStatusRecord.objects.filter(
        Q(citizen=citizen) | Q(related_citizen=citizen),
        record_type=CivilStatusRecord.RecordType.MARRIAGE,
        status=CivilStatusRecord.Status.REGISTERED,
    ).select_related("citizen", "related_citizen")


def get_active_living_spouse(citizen: Citizen | None) -> Citizen | None:
    """
    Returns the living spouse if the citizen is currently married (under Tunisian law,
    widowed citizens whose spouse is deceased are legally free to remarry).
    """
    if citizen is None:
        return None
    for rec in get_registered_marriages(citizen):
        other = rec.related_citizen if rec.citizen_id == citizen.pk else rec.citizen
        if other and not is_citizen_deceased(other):
            return other
    return None


def are_close_blood_relatives(c1: Citizen | None, c2: Citizen | None) -> bool:
    """Check direct lineage (parent/child/grandparent) or shared-parent siblings."""
    if not c1 or not c2 or c1.pk == c2.pk:
        return False
    parent_types = [
        FamilyRelationship.RelationshipType.FATHER,
        FamilyRelationship.RelationshipType.MOTHER,
    ]
    c1_parents = set(
        FamilyRelationship.objects.filter(
            related_person=c1, relationship_type__in=parent_types
        ).values_list("person_id", flat=True)
    )
    c2_parents = set(
        FamilyRelationship.objects.filter(
            related_person=c2, relationship_type__in=parent_types
        ).values_list("person_id", flat=True)
    )
    # Parent-child
    if c1.pk in c2_parents or c2.pk in c1_parents:
        return True
    # Siblings (share a parent)
    if c1_parents & c2_parents:
        return True
    # Grandparent-grandchild
    c1_grandparents = set(
        FamilyRelationship.objects.filter(
            related_person_id__in=c1_parents, relationship_type__in=parent_types
        ).values_list("person_id", flat=True)
    )
    c2_grandparents = set(
        FamilyRelationship.objects.filter(
            related_person_id__in=c2_parents, relationship_type__in=parent_types
        ).values_list("person_id", flat=True)
    )
    if c1.pk in c2_grandparents or c2.pk in c1_grandparents:
        return True
    return False


def _msg(lang: str, en: str, fr: str, ar: str) -> str:
    if lang == "ar":
        return ar
    if lang == "fr":
        return fr
    return en


def find_existing_single_issuance_application(
    service_slug: str,
    subject_citizen: Citizen,
    field_name: str,
    exclude_application_id: int | None = None,
) -> Application | None:
    """
    Checks if a one-time municipal authorization (such as a Burial Authorization
    or First-Time Family Book Issuance) has already been approved/completed for
    `subject_citizen` (and not revoked).
    """
    if subject_citizen is None:
        return None
    qs = (
        Application.objects.filter(
            service__slug=service_slug,
            status__in=[
                Application.Status.APPROVED,
                Application.Status.COMPLETED,
            ],
        )
        .prefetch_related("fields", "generated_documents")
        .order_by("-created_at")
    )
    if exclude_application_id is not None:
        qs = qs.exclude(pk=exclude_application_id)

    for candidate in qs:
        docs = list(candidate.generated_documents.all())
        if docs and all(d.revoked_at is not None for d in docs):
            continue
        if any(d.citizen_id == subject_citizen.pk for d in docs):
            return candidate
        if any(d.citizen_id is not None for d in docs):
            continue
        for fld in candidate.fields.all():
            if fld.field_name.replace("-", "_") == field_name:
                matched = find_citizen_by_name_or_cin((fld.value or "").strip())
                if matched is not None and matched.pk == subject_citizen.pk:
                    return candidate
    return None


def citizen_matches_declared_name(citizen: Citizen | None, declared_text: str) -> bool:
    """
    Homonym-safe check: returns True if `declared_text` (Arabic name, Latin name,
    or 8-digit CIN) matches THIS specific `citizen` identified from an uploaded
    official document (CIN / birth extract / death extract).
    """
    raw = (declared_text or "").strip()
    if not raw or citizen is None:
        return True
    digits = re.sub(r"\D+", "", raw)
    if len(digits) == 8 and citizen.cin:
        return digits == citizen.cin
    norm_decl = normalize_name(raw)
    if not norm_decl:
        return True
    candidates = {
        normalize_name(f"{citizen.first_name} {citizen.last_name}"),
        normalize_name(f"{citizen.last_name} {citizen.first_name}"),
    }
    ar = get_arabic_citizen_profile(citizen)
    if ar.get("first_name_ar") or ar.get("last_name_ar"):
        candidates.add(normalize_name(f"{ar.get('first_name_ar', '')} {ar.get('last_name_ar', '')}"))
        candidates.add(normalize_name(f"{ar.get('last_name_ar', '')} {ar.get('first_name_ar', '')}"))
    candidates.discard("")
    if norm_decl in candidates:
        return True
    decl_tokens = set(norm_decl.split())
    if len(decl_tokens) >= 2:
        for cand in candidates:
            if decl_tokens.issubset(set(cand.split())):
                return True
    return False


# ---------------------------------------------------------------------------
# 3. Step 1 Intake Business Rules (Intrinsic Form & Date Sanity Only)
# ---------------------------------------------------------------------------

def validate_intake_business_rules(service, intake_data: dict, lang: str = "en") -> list[str]:
    """
    Validates ONLY intrinsic Step 1 form/date sanity BEFORE Step 2 document upload.
    Never rejects based on typed-name civil-registry lookup alone (two citizens
    may share the same name — homonyms!). All civil-registry identity & legal
    comparisons run in Step 3 (`evaluate_dossier_business_rules`) AFTER the
    citizen uploads official ID / birth / death / marriage documents.
    """
    if service is None:
        return []
    slug = service.slug
    errors: list[str] = []
    today = date.today()

    def _val(key: str) -> str:
        return (intake_data.get(key) or "").strip()

    # 1. Death Registration (ترسيم وفاة) — only intrinsic future-date check at Step 1
    if slug == "death-registration":
        death_dt = parse_any_date(_val("death_date") or _val("death_date_place"))
        if death_dt and death_dt > today:
            errors.append(_msg(
                lang,
                "Date of death cannot be in the future.",
                "La date du décès ne peut pas être dans le futur.",
                "تاريخ الوفاة لا يمكن أن يكون في المستقبل.",
            ))

    # 2. Marriage Contract (إبرام عقد زواج) — only intrinsic past ceremony date check at Step 1
    elif slug == "marriage-contract":
        ceremony_dt = parse_any_date(_val("preferred_date"))
        if ceremony_dt and ceremony_dt < today:
            errors.append(_msg(
                lang,
                "Preferred ceremony date cannot be in the past.",
                "La date souhaitée du contrat ne peut pas être dans le passé.",
                "التاريخ المقترح لإبرام عقد الزواج لا يمكن أن يكون في الماضي.",
            ))

    # 3. Birth Registration (ترسيم ولادة) — only intrinsic future DOB check at Step 1
    elif slug == "birth-registration":
        birth_dt = parse_any_date(_val("birth_date"))
        if birth_dt and birth_dt > today:
            errors.append(_msg(
                lang,
                "Newborn date of birth cannot be in the future.",
                "La date de naissance du nouveau-né ne peut pas être dans le futur.",
                "تاريخ ولادة المولود لا يمكن أن يكون في المستقبل.",
            ))

    # 4. Family Ceremony Authorization — only intrinsic past ceremony date check at Step 1
    elif slug == "family-ceremony-authorization":
        ceremony_dt = parse_any_date(_val("ceremony_date") or _val("ceremony_date_venue"))
        if ceremony_dt and ceremony_dt < today:
            errors.append(_msg(
                lang,
                "Family ceremony date cannot be in the past.",
                "La date de la cérémonie familiale ne peut pas être dans le passé.",
                "تاريخ الحفل العائلي لا يمكن أن يكون في الماضي.",
            ))

    return errors


# ---------------------------------------------------------------------------
# 4. Step 3 Full Dossier & Cross-Document Business Rules
# ---------------------------------------------------------------------------

def evaluate_dossier_business_rules(application: Application, doc_contexts: list[dict], lang: str = "en") -> list[dict]:
    """
    Runs AFTER per-document verification on Step 3 (`verification_result`).
    Checks cross-document consistency + civil-registry legal rules across all
    uploaded documents AND Step 1 intake fields.

    Each item in `doc_contexts` contains:
      - `uploaded`: UploadedDocument
      - `role`: policy role string (e.g. 'applicant_cin', 'medical_death', ...)
      - `doc_type`: detected doc type
      - `extracted_ref`: str | None
      - `citizens`: list[Citizen] resolved from document
      - `record`: dict | None from MUNICIPAL_DOCUMENT_REGISTRY
      - `pdf_text`: str

    Returns a list of violations:
      `[{"message": str, "uploaded_pk": int | None, "code": str}, ...]`
    """
    service = application.service
    slug = service.slug
    intake = {
        f.field_name.replace("-", "_"): (f.value or "").strip()
        for f in application.fields.all()
    }
    today = date.today()
    violations: list[dict] = []

    def add_violation(code: str, en: str, fr: str, ar: str, uploaded_pk: int | None = None):
        violations.append({
            "code": code,
            "message": _msg(lang, en, fr, ar),
            "uploaded_pk": uploaded_pk,
        })

    by_role: dict[str, dict] = {}
    for ctx in doc_contexts:
        by_role[ctx["role"]] = ctx

    # --- Universal Rule U1: Applicant / Declarant / Head of Household must be ALIVE & ADULT ---
    for actor_role in ("applicant_cin", "declarant_cin", "head_of_household_cin"):
        ctx = by_role.get(actor_role)
        if not ctx or not ctx["citizens"]:
            continue
        actor = ctx["citizens"][0]
        aname = display_citizen_name(actor, lang)
        if is_citizen_deceased(actor):
            add_violation(
                "deceased_applicant",
                f"ID card belongs to {aname}, who is registered as deceased — a deceased citizen cannot submit a request.",
                f"La CIN appartient à {aname}, enregistré(e) comme décédé(e) — impossible de déposer une demande.",
                f"بطاقة التعريف المودعة تعود إلى «{aname}» وهو(ي) مسجّل(ة) كمتوفى — لا يمكن إيداع مطلب باسم شخص متوفى.",
                ctx["uploaded"].pk,
            )
        age = get_citizen_age(actor, today)
        if age is not None and age < 18:
            add_violation(
                "minor_applicant",
                f"ID card belongs to {aname} ({age} years old) — applicant must be an adult (>= 18).",
                f"La CIN appartient à {aname} ({age} ans) — le demandeur doit être majeur (18 ans minimum).",
                f"بطاقة التعريف المودعة تعود إلى قاصر («{aname}»، {age} سنة) — يجب أن يكون مقدم المطلب راشداً (18 سنة على الأقل).",
                ctx["uploaded"].pk,
            )

    # --- Service-Specific Cross-Document & Legal Integrity Rules ---

    # A. Death Registration (ترسيم وفاة)
    if slug == "death-registration":
        med_ctx = by_role.get("medical_death")
        id_ctx = by_role.get("deceased_identity")
        decl_ctx = by_role.get("declarant_cin")

        med_person = med_ctx["citizens"][0] if (med_ctx and med_ctx["citizens"]) else None
        id_person = id_ctx["citizens"][0] if (id_ctx and id_ctx["citizens"]) else None
        decl_person = decl_ctx["citizens"][0] if (decl_ctx and decl_ctx["citizens"]) else None

        deceased_raw = intake.get("deceased_full_name", "")
        death_dt = parse_any_date(intake.get("death_date") or intake.get("death_date_place") or "")

        # Medical death cert & Deceased CIN/birth extract must belong to SAME person
        if med_person and id_person and med_person.pk != id_person.pk:
            add_violation(
                "deceased_docs_mismatch",
                f"Mismatch between medical death certificate ({display_citizen_name(med_person, lang)}) and deceased identity/birth extract ({display_citizen_name(id_person, lang)}).",
                f"Incohérence entre le certificat médical ({display_citizen_name(med_person, lang)}) et l'identité du défunt ({display_citizen_name(id_person, lang)}).",
                f"تعارض بين شهادة الوفاة الطبية ({display_citizen_name(med_person, lang)}) ووثيقة هوية المتوفى ({display_citizen_name(id_person, lang)}).",
                id_ctx["uploaded"].pk,
            )

        # Check EACH uploaded subject document (homonym-safe!) against declared name, DOB, and already-dead rule!
        for doc_ctx, doc_person in ((med_ctx, med_person), (id_ctx, id_person)):
            if not doc_ctx or not doc_person:
                continue
            if deceased_raw and not citizen_matches_declared_name(doc_person, deceased_raw):
                decl_disp = display_declared_name(deceased_raw, lang)
                add_violation(
                    "deceased_intake_doc_mismatch",
                    f"Declared person ({decl_disp}) does not match the citizen on this document ({display_citizen_name(doc_person, lang)}).",
                    f"Le défunt déclaré ({decl_disp}) ne correspond pas au citoyen sur ce document ({display_citizen_name(doc_person, lang)}).",
                    f"الاسم المصرّح به ({decl_disp}) لا يطابق الشخص الوارد بهذه الوثيقة ({display_citizen_name(doc_person, lang)}).",
                    doc_ctx["uploaded"].pk,
                )
            death_rec = get_citizen_death_record(doc_person)
            if death_rec is not None:
                tname = display_citizen_name(doc_person, lang)
                add_violation(
                    "death_already_registered",
                    f"Death of {tname} is already registered ({death_rec.event_date:%d/%m/%Y}) — cannot register a death twice.",
                    f"Le décès de {tname} est déjà enregistré ({death_rec.event_date:%d/%m/%Y}) — double enregistrement interdit.",
                    f"وفاة «{tname}» مرسّمة مسبقاً بالسجل المدني (بتاريخ {death_rec.event_date:%d/%m/%Y}) — لا يمكن ترسيم وفاة شخص مرتين.",
                    doc_ctx["uploaded"].pk,
                )
            if death_dt and doc_person.date_of_birth and death_dt < doc_person.date_of_birth:
                add_violation(
                    "death_before_birth",
                    "Date of death cannot be earlier than the citizen's date of birth.",
                    "La date du décès ne peut pas être antérieure à la date de naissance.",
                    "تاريخ الوفاة لا يمكن أن يكون قبل تاريخ ولادة المعني بالأمر.",
                    doc_ctx["uploaded"].pk,
                )

        # If neither subject doc resolved a citizen in DB, flag unregistered citizen
        if deceased_raw and not med_person and not id_person:
            if find_citizen_by_name_or_cin(deceased_raw) is None:
                for ctx_item in (med_ctx, id_ctx):
                    if ctx_item:
                        add_violation(
                            "deceased_not_in_db",
                            f"Citizen '{deceased_raw}' could not be matched in the Tunisian civil registry.",
                            f"La personne « {deceased_raw} » est introuvable dans le registre civil tunisien.",
                            f"الشخص «{deceased_raw}» غير موجود في قاعدة بيانات السجل المدني التونسي.",
                            ctx_item["uploaded"].pk,
                        )

        # Declarant cannot be the deceased
        target = id_person or med_person
        if target and decl_person and target.pk == decl_person.pk:
            add_violation(
                "declarant_is_deceased",
                "The declarant cannot be the same person whose death is being registered.",
                "Le déclarant ne peut pas être la personne décédée elle-même.",
                "لا يمكن أن يكون المُعلم بالوفاة هو نفسه الشخص المتوفى.",
                decl_ctx["uploaded"].pk,
            )

    # B. Burial Authorization (رخصة دفن)
    elif slug == "burial-authorization":
        med_ctx = by_role.get("medical_death")
        ext_ctx = by_role.get("death_extract")
        app_ctx = by_role.get("applicant_cin")

        med_person = med_ctx["citizens"][0] if (med_ctx and med_ctx["citizens"]) else None
        ext_person = ext_ctx["citizens"][0] if (ext_ctx and ext_ctx["citizens"]) else None
        app_person = app_ctx["citizens"][0] if (app_ctx and app_ctx["citizens"]) else None

        deceased_raw = intake.get("deceased_full_name", "")

        if med_person and ext_person and med_person.pk != ext_person.pk:
            add_violation(
                "burial_docs_mismatch",
                f"Medical death certificate ({display_citizen_name(med_person, lang)}) and death extract ({display_citizen_name(ext_person, lang)}) belong to different citizens.",
                f"Le certificat médical ({display_citizen_name(med_person, lang)}) et l'extrait de décès ({display_citizen_name(ext_person, lang)}) concernent deux personnes différentes.",
                f"تعارض بين شهادة الوفاة الطبية ({display_citizen_name(med_person, lang)}) ومضمون الوفاة ({display_citizen_name(ext_person, lang)}).",
                ext_ctx["uploaded"].pk,
            )

        # Check EACH burial document individually (homonym-safe!) against declared name AND must-be-deceased rule!
        for doc_ctx, doc_person in ((med_ctx, med_person), (ext_ctx, ext_person)):
            if not doc_ctx or not doc_person:
                continue
            if deceased_raw and not citizen_matches_declared_name(doc_person, deceased_raw):
                decl_disp = display_declared_name(deceased_raw, lang)
                add_violation(
                    "burial_intake_mismatch",
                    f"Declared deceased ({decl_disp}) does not match the citizen on this document ({display_citizen_name(doc_person, lang)}).",
                    f"Le défunt déclaré ({decl_disp}) ne correspond pas à ce document ({display_citizen_name(doc_person, lang)}).",
                    f"الاسم المصرّح به ({decl_disp}) لا يطابق اسم المتوفى بهذه الوثيقة ({display_citizen_name(doc_person, lang)}).",
                    doc_ctx["uploaded"].pk,
                )
            if not is_citizen_deceased(doc_person):
                tname = display_citizen_name(doc_person, lang)
                add_violation(
                    "burial_living_person",
                    f"{tname} has no registered death record — cannot issue a burial authorization for a living citizen.",
                    f"{tname} n'a aucun acte de décès enregistré — impossible de délivrer une autorisation d'inhumation pour une personne vivante.",
                    f"المواطن(ة) «{tname}» على قيد الحياة ولا يوجد له رسم وفاة مسجّل — لا يمكن إصدار رخصة دفن لشخص حيّ.",
                    doc_ctx["uploaded"].pk,
                )

        if deceased_raw and not med_person and not ext_person:
            if find_citizen_by_name_or_cin(deceased_raw) is None:
                for ctx_item in (med_ctx, ext_ctx):
                    if ctx_item:
                        add_violation(
                            "burial_person_not_in_db",
                            f"Citizen '{deceased_raw}' could not be matched in the Tunisian civil registry.",
                            f"La personne « {deceased_raw} » n'existe pas dans le registre civil tunisien.",
                            f"الشخص «{deceased_raw}» غير موجود في قاعدة بيانات السجل المدني التونسي.",
                            ctx_item["uploaded"].pk,
                        )

        target = ext_person or med_person
        if target and app_person and target.pk == app_person.pk:
            add_violation(
                "burial_applicant_is_deceased",
                "Applicant cannot be the deceased person.",
                "Le demandeur ne peut pas être la personne décédée.",
                "لا يمكن أن يكون مقدم مطلب رخصة الدفن هو نفسه المتوفى.",
                app_ctx["uploaded"].pk,
            )
        if target:
            prior_burial = find_existing_single_issuance_application(
                "burial-authorization",
                target,
                "deceased_full_name",
                exclude_application_id=application.pk,
            )
            if prior_burial is not None:
                tname = display_citizen_name(target, lang)
                ref = prior_burial.reference_number or f"#{prior_burial.pk}"
                add_violation(
                    "burial_already_authorized",
                    f"A burial authorization has already been issued for {tname} (Ref. {ref}) — cannot issue a second burial permit.",
                    f"Une autorisation d'inhumation a déjà été délivrée pour {tname} (Réf. {ref}) — impossible d'en délivrer une seconde.",
                    f"تم إصدار رخصة دفن مسبقاً للمتوفى «{tname}» (المرجع: {ref}) — لا يمكن منح رخصة دفن ثانية لنفس المتوفى.",
                    ext_ctx["uploaded"].pk if ext_ctx else (med_ctx["uploaded"].pk if med_ctx else None),
                )

    # C. Marriage Contract (إبرام عقد زواج)
    elif slug == "marriage-contract":
        spouses_by_pk: dict[int, Citizen] = {}
        marriage_doc_ctxs = []
        for role_k in ("spouses_birth_extract", "premarital_medical", "spouses_cin"):
            ctx = by_role.get(role_k)
            if ctx:
                marriage_doc_ctxs.append(ctx)
                for c in ctx["citizens"]:
                    spouses_by_pk[c.pk] = c

        groom_raw = intake.get("groom_full_name", "")
        bride_raw = intake.get("bride_full_name", "")
        declared_raws = [v for v in (groom_raw, bride_raw) if v]

        # Check EACH marriage document individually (homonym-safe!) against declared names AND legal eligibility!
        for ctx in marriage_doc_ctxs:
            for person in ctx["citizens"]:
                pname = display_citizen_name(person, lang)
                if declared_raws and not any(
                    citizen_matches_declared_name(person, decl_name) for decl_name in declared_raws
                ):
                    decl_names = " / ".join(display_declared_name(d, lang) for d in declared_raws)
                    add_violation(
                        "marriage_spouse_doc_mismatch",
                        f"Document belongs to ({pname}), which does not match declared spouses ({decl_names}).",
                        f"Cette pièce concerne ({pname}), ce qui ne correspond pas aux époux déclarés ({decl_names}).",
                        f"هذه الوثيقة تخص ({pname}) ولا تطابق الزوجين المصرّح بهما ({decl_names}).",
                        ctx["uploaded"].pk,
                    )
                if is_citizen_deceased(person):
                    add_violation(
                        "marriage_deceased",
                        f"Cannot contract marriage: {pname} is registered as deceased.",
                        f"Impossible de conclure le mariage : {pname} est décédé(e).",
                        f"لا يمكن إبرام عقد الزواج: «{pname}» مسجّل(ة) كمتوفى.",
                        ctx["uploaded"].pk,
                    )
                age = get_citizen_age(person, today)
                if age is not None and age < 18:
                    add_violation(
                        "marriage_minor",
                        f"Cannot contract marriage: {pname} is under 18 ({age} years old — CSP Art. 5).",
                        f"Impossible de conclure le mariage : {pname} a moins de 18 ans ({age} ans — CSP art. 5).",
                        f"لا يمكن إبرام عقد الزواج: «{pname}» قاصر ({age} سنة — الفصل 5 من مجلة الأحوال الشخصية).",
                        ctx["uploaded"].pk,
                    )
                living_spouse = get_active_living_spouse(person)
                if living_spouse is not None:
                    sname = display_citizen_name(living_spouse, lang)
                    add_violation(
                        "marriage_already_married",
                        f"Cannot contract marriage: {pname} is already legally married to {sname} (polygamy prohibited — CSP Art. 18).",
                        f"Impossible de conclure le mariage : {pname} est déjà marié(e) à {sname} (polygamie interdite — CSP art. 18).",
                        f"لا يمكن إبرام عقد الزواج: «{pname}» متزوّج(ة) حالياً من «{sname}» (يُمنع تعدّد الزوجات — الفصل 18 من مجلة الأحوال الشخصية).",
                        ctx["uploaded"].pk,
                    )

        first_doc_pk = marriage_doc_ctxs[0]["uploaded"].pk if marriage_doc_ctxs else None
        spouses_list = list(spouses_by_pk.values())
        if len(spouses_list) == 1 and groom_raw and bride_raw:
            # If both groom & bride names match the exact same uploaded citizen, flag self-marriage
            only_person = spouses_list[0]
            if (
                citizen_matches_declared_name(only_person, groom_raw)
                and citizen_matches_declared_name(only_person, bride_raw)
            ):
                add_violation(
                    "marriage_same_person",
                    "Groom and bride cannot be the same citizen.",
                    "L'époux et l'épouse ne peuvent pas être la même personne.",
                    "لا يمكن أن يكون الزوج والزوجة نفس الشخص.",
                    first_doc_pk,
                )
        elif len(spouses_list) == 2:
            if are_close_blood_relatives(spouses_list[0], spouses_list[1]):
                add_violation(
                    "marriage_relatives",
                    "Marriage between close blood relatives is prohibited under Tunisian law (CSP Art. 14-16).",
                    "Le mariage entre proches parents est interdit par la loi tunisienne (CSP art. 14-16).",
                    "لا يجوز الزواج بين الأقارب المحرّمين قانوناً (الفصول 14 إلى 16 من مجلة الأحوال الشخصية).",
                    first_doc_pk,
                )
            if (
                spouses_list[0].gender
                and spouses_list[1].gender
                and spouses_list[0].gender == spouses_list[1].gender
            ):
                add_violation(
                    "marriage_gender",
                    "Civil marriage requires opposite-gender spouses under Tunisian civil status law.",
                    "Le mariage civil requiert deux époux de sexes différents selon l'état civil tunisien.",
                    "عقد الزواج المدني يتطلب تطابق بيانات الجنس (زوج وزوجة) وفق قانون الحالة المدنية.",
                    first_doc_pk,
                )

    # D. Birth Registration (ترسيم ولادة)
    elif slug == "birth-registration":
        marr_ctx = by_role.get("marriage_extract")
        parents_ctx = by_role.get("parents_cin")
        med_ctx = by_role.get("medical_birth")

        # Verify parents have a registered marriage
        if marr_ctx and marr_ctx["citizens"]:
            parent = marr_ctx["citizens"][0]
            if not get_registered_marriages(parent).exists():
                pname = display_citizen_name(parent, lang)
                add_violation(
                    "birth_no_marriage",
                    f"No registered marriage record found for {pname} in the civil registry.",
                    f"Aucun acte de mariage enregistré pour {pname} dans le registre civil.",
                    f"لا يوجد رسم زواج مسجّل لـ «{pname}» في السجل المدني.",
                    marr_ctx["uploaded"].pk,
                )

        # Verify ALL 3 documents refer to the SAME couple/parents
        p_ids = {c.pk for c in parents_ctx["citizens"]} if (parents_ctx and parents_ctx["citizens"]) else set()
        m_ids = {c.pk for c in med_ctx["citizens"]} if (med_ctx and med_ctx["citizens"]) else set()
        r_ids = {c.pk for c in marr_ctx["citizens"]} if (marr_ctx and marr_ctx["citizens"]) else set()
        if p_ids and m_ids and not (p_ids & m_ids):
            add_violation(
                "birth_parents_mismatch",
                "Parents on the CIN copies do not match the parents on the medical birth certificate.",
                "Les parents figurant sur les CIN ne correspondent pas au certificat médical de naissance.",
                "تعارض بين بطاقات تعريف الأبوين والشهادة الطبية للولادة.",
                parents_ctx["uploaded"].pk,
            )
        if r_ids and m_ids and not (r_ids & m_ids):
            add_violation(
                "birth_marriage_mismatch",
                "Marriage extract does not belong to the parents on the medical birth certificate.",
                "L'extrait de mariage ne correspond pas aux parents du certificat médical de naissance.",
                "مضمون الزواج لا يطابق الأبوين الواردين بشهادة الولادة الطبية.",
                marr_ctx["uploaded"].pk,
            )

        # Duplicate newborn check scoped to THESE exact verified parents' children!
        newborn_raw = intake.get("newborn_full_name", "")
        birth_dt = parse_any_date(intake.get("birth_date") or "")
        parent_pool = (
            (parents_ctx["citizens"] if parents_ctx else [])
            or (marr_ctx["citizens"] if marr_ctx else [])
            or (med_ctx["citizens"] if med_ctx else [])
        )
        if newborn_raw and parent_pool:
            checked_child_ids = set()
            for par in parent_pool:
                for ch in par.children:
                    if ch.pk in checked_child_ids:
                        continue
                    checked_child_ids.add(ch.pk)
                    if citizen_matches_declared_name(ch, newborn_raw) and (
                        birth_dt is None or ch.date_of_birth == birth_dt
                    ):
                        cname = display_citizen_name(ch, lang)
                        add_violation(
                            "birth_already_registered",
                            f"A birth record for {cname} ({ch.date_of_birth:%d/%m/%Y}) already exists under these parents — cannot register the same birth twice.",
                            f"Une naissance pour {cname} ({ch.date_of_birth:%d/%m/%Y}) est déjà enregistrée pour ces parents.",
                            f"ولادة «{cname}» ({ch.date_of_birth:%d/%m/%Y}) مرسّمة مسبقاً لنفس الأبوين — لا يمكن ترسيم نفس الولادة مرتين.",
                            med_ctx["uploaded"].pk if med_ctx else None,
                        )

    # E. Family Book (First Issuance & Duplicate)
    elif slug in {"family-book-first-issuance", "family-book-duplicate"}:
        head_ctx = by_role.get("head_of_household_cin")
        head_person = head_ctx["citizens"][0] if (head_ctx and head_ctx["citizens"]) else None
        head_raw = intake.get("head_of_household", "")

        if head_raw and head_person and not citizen_matches_declared_name(head_person, head_raw):
            head_disp = display_declared_name(head_raw, lang)
            add_violation(
                "family_book_head_mismatch",
                f"Head of household ({head_disp}) does not match the uploaded CIN ({display_citizen_name(head_person, lang)}).",
                f"Le chef de famille ({head_disp}) ne correspond pas à la CIN déposée ({display_citizen_name(head_person, lang)}).",
                f"اسم رئيس العائلة المصرّح به ({head_disp}) لا يطابق بطاقة التعريف المودعة ({display_citizen_name(head_person, lang)}).",
                head_ctx["uploaded"].pk,
            )

        target_head = head_person
        if target_head:
            if not get_registered_marriages(target_head).exists():
                hname = display_citizen_name(target_head, lang)
                add_violation(
                    "family_book_unmarried",
                    f"No registered marriage found for {hname} — cannot issue a family book.",
                    f"Aucun mariage enregistré pour {hname} — impossible de délivrer un livret de famille.",
                    f"لا يوجد رسم زواج مسجّل لـ «{hname}» — الدفتر العائلي يُسلّم للمتزوجين فقط.",
                    head_ctx["uploaded"].pk if head_ctx else None,
                )
            elif slug == "family-book-first-issuance":
                prior_fb = find_existing_single_issuance_application(
                    "family-book-first-issuance",
                    target_head,
                    "head_of_household",
                    exclude_application_id=application.pk,
                )
                if prior_fb is not None:
                    hname = display_citizen_name(target_head, lang)
                    ref = prior_fb.reference_number or f"#{prior_fb.pk}"
                    add_violation(
                        "family_book_already_issued",
                        f"A first-time family book has already been issued for {hname} (Ref. {ref}) — please request a Family Book Duplicate instead.",
                        f"Un premier livret de famille a déjà été délivré pour {hname} (Réf. {ref}) — veuillez demander un duplicata du livret de famille.",
                        f"تم إصدار دفتر عائلي لأول مرة مسبقاً باسم «{hname}» (المرجع: {ref}) — يرجى طلب نظير من الدفتر العائلي بدلاً من ذلك.",
                        head_ctx["uploaded"].pk if head_ctx else None,
                    )
            # Check supporting documents (marriage extract / loss declaration / birth extracts) match head of household or their spouse!
            spouse = get_active_living_spouse(target_head)
            allowed_family_pks = {target_head.pk} | ({spouse.pk} if spouse else set())
            for supp_role in ("marriage_extract", "loss_or_marriage", "spouses_birth_extract"):
                sctx = by_role.get(supp_role)
                if sctx and sctx["citizens"]:
                    s_pks = {c.pk for c in sctx["citizens"]}
                    if not (s_pks & allowed_family_pks):
                        doc_names = " / ".join(display_citizen_name(c, lang) for c in sctx["citizens"])
                        add_violation(
                            "family_book_doc_mismatch",
                            f"This document belongs to ({doc_names}), not to head of household {display_citizen_name(target_head, lang)}.",
                            f"Ce document appartient à ({doc_names}) et non au chef de famille {display_citizen_name(target_head, lang)}.",
                            f"هذه الوثيقة تخص ({doc_names}) ولا تطابق رئيس العائلة ({display_citizen_name(target_head, lang)}).",
                            sctx["uploaded"].pk,
                        )

    # F. Signature Legalization (التعريف بالإمضاء — strictly personal)
    elif slug == "signature-legalization":
        doc_ctx = by_role.get("document_to_legalize")
        cin_ctx = by_role.get("applicant_cin")
        if doc_ctx and cin_ctx and doc_ctx["citizens"] and cin_ctx["citizens"]:
            signer = doc_ctx["citizens"][0]
            applicant_c = cin_ctx["citizens"][0]
            if signer.pk != applicant_c.pk:
                add_violation(
                    "legalization_signer_mismatch",
                    f"Signature legalization is strictly personal: document holder ({display_citizen_name(signer, lang)}) does not match Applicant CIN ({display_citizen_name(applicant_c, lang)}).",
                    f"La légalisation de signature est personnelle : le signataire ({display_citizen_name(signer, lang)}) ne correspond pas à la CIN ({display_citizen_name(applicant_c, lang)}).",
                    f"التعريف بالإمضاء شخصي: صاحب الوثيقة ({display_citizen_name(signer, lang)}) لا يطابق صاحب بطاقة التعريف المودعة ({display_citizen_name(applicant_c, lang)}).",
                    doc_ctx["uploaded"].pk,
                )

    # G. Copy Conformity Certification (مطابقة النسخ للأصل)
    elif slug == "copy-conformity-certification":
        orig_ctx = by_role.get("original_document")
        copy_ctx = by_role.get("copy_to_certify")
        if orig_ctx and copy_ctx and orig_ctx["citizens"] and copy_ctx["citizens"]:
            if orig_ctx["citizens"][0].pk != copy_ctx["citizens"][0].pk:
                add_violation(
                    "conformity_holder_mismatch",
                    f"Copy to certify ({display_citizen_name(copy_ctx['citizens'][0], lang)}) does not match the holder of the original document ({display_citizen_name(orig_ctx['citizens'][0], lang)}).",
                    f"La copie ({display_citizen_name(copy_ctx['citizens'][0], lang)}) ne correspond pas au titulaire de l'original ({display_citizen_name(orig_ctx['citizens'][0], lang)}).",
                    f"النسخة المراد مطابقتها ({display_citizen_name(copy_ctx['citizens'][0], lang)}) لا تطابق صاحب الوثيقة الأصلية ({display_citizen_name(orig_ctx['citizens'][0], lang)}).",
                    copy_ctx["uploaded"].pk,
                )

    # H. Building Permit & Subdivision Approval (ONPF Land Title Match)
    elif slug in {"building-permit", "subdivision-approval"}:
        prop_ctx = by_role.get("property_title")
        typed_title = intake.get("land_title_number", "")
        if prop_ctx and typed_title:
            typed_digits = re.findall(r"\d{3,}", typed_title)
            parcel_str = (prop_ctx.get("record") or {}).get("parcel", "") + " " + prop_ctx.get("pdf_text", "")
            parcel_digits = re.findall(r"\d{3,}", parcel_str)
            if typed_digits and parcel_digits and typed_digits[0] not in parcel_digits:
                add_violation(
                    "land_title_mismatch",
                    f"Declared land title number ({typed_digits[0]}) does not match the uploaded ONPF property title.",
                    f"Le numéro du titre foncier déclaré ({typed_digits[0]}) ne correspond pas au titre ONPF déposé.",
                    f"عدد الرسم العقاري المصرّح به ({typed_digits[0]}) لا يطابق الرسم العقاري الوارد بشهادة الملكية المودعة.",
                    prop_ctx["uploaded"].pk,
                )

    return violations


# ---------------------------------------------------------------------------
# 5. Live Civil-Registry Database Sync When Agent Approves a Registration
# ---------------------------------------------------------------------------

def _extract_cins_from_uploaded_filenames(application: Application, prefixes: tuple[str, ...]) -> list[str]:
    """Extract authoritative citizen CINs from registry references embedded in uploaded docs."""
    from .municipal_registry import lookup_municipal_document

    ref_re = re.compile(r"(?<![A-Z0-9])([A-Z]{3,4}-TN-\d{4}-\d{8})(?![A-Z0-9])", re.IGNORECASE)
    found: list[str] = []
    for doc in application.uploaded_documents.filter(is_active=True):
        m = ref_re.search(doc.original_name or "")
        if not m:
            continue
        ref = m.group(1).upper()
        if prefixes and not any(ref.startswith(p) for p in prefixes):
            continue
        rec = lookup_municipal_document(ref)
        if rec:
            for c in rec.get("cins") or ([rec["cin"]] if rec.get("cin") else []):
                if c not in found:
                    found.append(c)
        else:
            cin_tail = ref.rsplit("-", 1)[-1]
            if cin_tail.isdigit() and len(cin_tail) == 8 and cin_tail not in found:
                found.append(cin_tail)
    return found


def apply_civil_registry_update_on_approval(application: Application) -> dict:
    """
    Updates the live Tunisian Civil Registry database (`Citizen`, `CivilStatusRecord`,
    `FamilyRelationship`) when a municipal agent approves a civil registration:
      - `death-registration`: registers a DEATH CivilStatusRecord (citizen becomes deceased).
      - `marriage-contract`: links SPOUSE FamilyRelationship & registers MARRIAGE CivilStatusRecord.
      - `birth-registration`: creates newborn Citizen, registers BIRTH CivilStatusRecord,
        and links FATHER/MOTHER FamilyRelationship rows.

    Idempotent: safe to call on already-synced applications.
    Returns a dict describing what was updated (empty dict if no registry change applies).
    """
    slug = application.service.slug
    if slug not in {"death-registration", "marriage-contract", "birth-registration"}:
        return {}

    intake = {
        f.field_name.replace("-", "_"): (f.value or "").strip()
        for f in application.fields.all()
    }
    today = date.today()

    # 1. DEATH REGISTRATION -> mark citizen deceased with registered DEATH CivilStatusRecord
    if slug == "death-registration":
        deceased = find_citizen_by_name_or_cin(intake.get("deceased_full_name", ""))
        if deceased is None:
            for cin in _extract_cins_from_uploaded_filenames(application, ("MEDD", "BIRT")):
                deceased = Citizen.objects.filter(cin=cin).first()
                if deceased:
                    break
        if deceased is None:
            return {}
        if get_citizen_death_record(deceased) is not None:
            return {"action": "death_already_exists", "citizen_id": deceased.pk}

        death_dt = parse_any_date(intake.get("death_date") or intake.get("death_date_place") or "") or today
        if deceased.date_of_birth and death_dt < deceased.date_of_birth:
            death_dt = today
        ref_no = f"DEATH-{application.reference_number}"
        record, created = CivilStatusRecord.objects.get_or_create(
            reference_number=ref_no,
            defaults={
                "record_type": CivilStatusRecord.RecordType.DEATH,
                "citizen": deceased,
                "event_date": death_dt,
                "status": CivilStatusRecord.Status.REGISTERED,
            },
        )
        return {
            "action": "death_registered" if created else "death_already_exists",
            "citizen_id": deceased.pk,
            "record_reference": record.reference_number,
        }

    # 2. MARRIAGE CONTRACT -> link SPOUSE relationship & register MARRIAGE CivilStatusRecord
    if slug == "marriage-contract":
        groom = find_citizen_by_name_or_cin(intake.get("groom_full_name", ""))
        bride = find_citizen_by_name_or_cin(intake.get("bride_full_name", ""))
        if not (groom and bride):
            cins = _extract_cins_from_uploaded_filenames(application, ("WCIN", "BIRT", "PMED"))
            resolved = [c for cin in cins if (c := Citizen.objects.filter(cin=cin).first())]
            if not groom and len(resolved) >= 1:
                groom = resolved[0]
            if not bride and len(resolved) >= 2:
                bride = resolved[1]
        if not groom or not bride or groom.pk == bride.pk:
            return {}

        # Link spouse relationship (bidirectional check)
        spouse_exists = FamilyRelationship.objects.filter(
            Q(person=groom, related_person=bride) | Q(person=bride, related_person=groom),
            relationship_type=FamilyRelationship.RelationshipType.SPOUSE,
        ).exists()
        if not spouse_exists:
            FamilyRelationship.objects.create(
                person=groom,
                related_person=bride,
                relationship_type=FamilyRelationship.RelationshipType.SPOUSE,
            )

        already_married_rec = CivilStatusRecord.objects.filter(
            Q(citizen=groom, related_citizen=bride) | Q(citizen=bride, related_citizen=groom),
            record_type=CivilStatusRecord.RecordType.MARRIAGE,
            status=CivilStatusRecord.Status.REGISTERED,
        ).first()
        if already_married_rec:
            return {"action": "marriage_already_exists", "record_reference": already_married_rec.reference_number}

        marr_dt = parse_any_date(intake.get("preferred_date") or "") or today
        ref_no = f"MARR-{application.reference_number}"
        record, created = CivilStatusRecord.objects.get_or_create(
            reference_number=ref_no,
            defaults={
                "record_type": CivilStatusRecord.RecordType.MARRIAGE,
                "citizen": groom,
                "related_citizen": bride,
                "event_date": marr_dt,
                "status": CivilStatusRecord.Status.REGISTERED,
            },
        )
        return {
            "action": "marriage_registered" if created else "marriage_already_exists",
            "groom_id": groom.pk,
            "bride_id": bride.pk,
            "record_reference": record.reference_number,
        }

    # 3. BIRTH REGISTRATION -> create newborn Citizen, register BIRTH record, link parents
    if slug == "birth-registration":
        newborn_raw = intake.get("newborn_full_name", "").strip()
        if not newborn_raw:
            return {}
        dob = parse_any_date(intake.get("birth_date") or "") or today
        place = (intake.get("birth_hospital") or "تونس").strip()[:120]

        # Resolve parents from uploaded dossier docs
        parent_cins = _extract_cins_from_uploaded_filenames(application, ("PCIN", "MARR", "MEDB"))
        parents = [c for cin in parent_cins if (c := Citizen.objects.filter(cin=cin).first())]

        existing = find_citizen_by_name_or_cin(newborn_raw)
        if existing is not None and existing.date_of_birth == dob:
            return {"action": "birth_already_exists", "citizen_id": existing.pk}

        parts = newborn_raw.split()
        first_name = parts[0][:100]
        if len(parts) > 1:
            last_name = " ".join(parts[1:])[:100]
        elif parents:
            last_name = parents[0].last_name
        else:
            last_name = "-"

        newborn = Citizen.objects.create(
            cin=None,
            first_name=first_name,
            last_name=last_name,
            date_of_birth=dob,
            place_of_birth=place,
        )
        ref_no = f"BIRTH-{application.reference_number}"
        record, _ = CivilStatusRecord.objects.get_or_create(
            reference_number=ref_no,
            defaults={
                "record_type": CivilStatusRecord.RecordType.BIRTH,
                "citizen": newborn,
                "event_date": dob,
                "status": CivilStatusRecord.Status.REGISTERED,
            },
        )
        for parent in parents[:2]:
            rel_type = (
                FamilyRelationship.RelationshipType.MOTHER
                if parent.gender == Citizen.Gender.FEMALE
                else FamilyRelationship.RelationshipType.FATHER
            )
            FamilyRelationship.objects.get_or_create(
                person=parent,
                related_person=newborn,
                relationship_type=rel_type,
            )
        return {
            "action": "birth_registered",
            "citizen_id": newborn.pk,
            "record_reference": record.reference_number,
        }

    return {}
