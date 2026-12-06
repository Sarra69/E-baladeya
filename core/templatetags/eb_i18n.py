from django import template

from core.i18n import (
    AUTHORITY_TRANSLATIONS,
    CATEGORY_TRANSLATIONS,
    CHECK_TYPE_TRANSLATIONS,
    DATE_RANGE_TRANSLATIONS,
    DOC_STATUS_TRANSLATIONS,
    EVENT_TYPE_TRANSLATIONS,
    FEE_TRANSLATIONS,
    PROCESSING_TYPE_TRANSLATIONS,
    REGISTRY_OP_TRANSLATIONS,
    REGISTRY_OUTCOME_TRANSLATIONS,
    REQUIRED_DOC_DESC_TRANSLATIONS,
    REQUIRED_DOC_TRANSLATIONS,
    SERVICE_TRANSLATIONS,
    STATUS_TRANSLATIONS,
    localize_dynamic_message,
)
from core.municipal_registry import get_arabic_citizen_profile

register = template.Library()


@register.filter
def svc_name(service, lang="en"):
    if service is None:
        return ""
    entry = SERVICE_TRANSLATIONS.get(getattr(service, "slug", ""), {})
    if lang in entry:
        return entry[lang][0]
    return getattr(service, "name", str(service))


@register.filter
def svc_desc(service, lang="en"):
    if service is None:
        return ""
    entry = SERVICE_TRANSLATIONS.get(getattr(service, "slug", ""), {})
    if lang in entry:
        return entry[lang][1]
    return getattr(service, "description", "")


@register.filter
def svc_cat(service, lang="en"):
    if service is None:
        return ""
    slug = getattr(service, "category_slug", "")
    return CATEGORY_TRANSLATIONS.get(slug, {}).get(lang, getattr(service, "category", ""))


@register.filter
def cat_name(category_dict, lang="en"):
    if not category_dict:
        return ""
    slug = category_dict.get("slug", "")
    return CATEGORY_TRANSLATIONS.get(slug, {}).get(lang, category_dict.get("name", ""))


@register.filter
def svc_proc(service, lang="en"):
    if service is None:
        return ""
    code = getattr(service, "processing_type", "")
    return PROCESSING_TYPE_TRANSLATIONS.get(code, {}).get(
        lang,
        service.get_processing_type_display() if hasattr(service, "get_processing_type_display") else code,
    )


@register.filter
def svc_authority(service, lang="en"):
    val = getattr(service, "issuing_authority", str(service or ""))
    return AUTHORITY_TRANSLATIONS.get(val, {}).get(lang, val)


@register.filter
def svc_fee(service, lang="en"):
    val = getattr(service, "fee", str(service or ""))
    return FEE_TRANSLATIONS.get(val, {}).get(lang, val)


@register.filter
def app_status(application, lang="en"):
    if application is None:
        return ""
    code = getattr(application, "status", str(application))
    return STATUS_TRANSLATIONS.get(code, {}).get(
        lang,
        application.get_status_display() if hasattr(application, "get_status_display") else code,
    )


@register.filter
def doc_status(obj, lang="en"):
    if obj is None:
        return ""
    code = getattr(obj, "status", str(obj))
    return DOC_STATUS_TRANSLATIONS.get(code, {}).get(
        lang,
        obj.get_status_display() if hasattr(obj, "get_status_display") else code,
    )


@register.filter
def event_label(event, lang="en"):
    if event is None:
        return ""
    code = getattr(event, "event_type", str(event))
    return EVENT_TYPE_TRANSLATIONS.get(code, {}).get(
        lang,
        event.get_event_type_display() if hasattr(event, "get_event_type_display") else code,
    )


@register.filter
def req_doc_name(req_doc, lang="en"):
    name = getattr(req_doc, "name", str(req_doc))
    return REQUIRED_DOC_TRANSLATIONS.get(name, {}).get(lang, name)


@register.filter
def req_doc_desc(req_doc, lang="en"):
    name = getattr(req_doc, "name", "")
    desc = getattr(req_doc, "description", "")
    return REQUIRED_DOC_DESC_TRANSLATIONS.get(name, {}).get(lang, desc)


@register.filter
def check_type_label(check_type, lang="en"):
    key = str(check_type or "").strip().lower()
    return CHECK_TYPE_TRANSLATIONS.get(key, {}).get(lang, key.replace("_", " ").title())


@register.filter
def reg_op_label(item, lang="en"):
    code = getattr(item, "operation", str(item or ""))
    return REGISTRY_OP_TRANSLATIONS.get(code, {}).get(
        lang,
        item.get_operation_display() if hasattr(item, "get_operation_display") else code,
    )


@register.filter
def reg_outcome_label(item, lang="en"):
    code = getattr(item, "outcome", str(item or ""))
    return REGISTRY_OUTCOME_TRANSLATIONS.get(code, {}).get(
        lang,
        item.get_outcome_display() if hasattr(item, "get_outcome_display") else code,
    )


@register.filter
def citizen_name(citizen, lang="en"):
    if citizen is None:
        return ""
    if lang == "ar":
        ar = get_arabic_citizen_profile(citizen)
        if ar:
            return f"{ar['first_name_ar']} {ar['last_name_ar']}"
    return f"{citizen.first_name} {citizen.last_name}".strip()


@register.filter
def citizen_pob(citizen, lang="en"):
    if citizen is None:
        return ""
    if lang == "ar":
        ar = get_arabic_citizen_profile(citizen)
        if ar and ar.get("pob_ar"):
            return ar["pob_ar"]
    return citizen.place_of_birth or ""


@register.filter
def citizen_gender(citizen, lang="en"):
    if citizen is None:
        return ""
    g = (getattr(citizen, "gender", "") or "").lower()
    if lang == "ar":
        return "ذكر" if g == "male" else "أنثى" if g == "female" else ""
    if lang == "fr":
        return "Masculin" if g == "male" else "Féminin" if g == "female" else ""
    return citizen.get_gender_display() if hasattr(citizen, "get_gender_display") else g


@register.filter
def choice_label(choice, lang="en"):
    if not isinstance(choice, dict):
        return str(choice)
    if lang == "ar" and choice.get("label_ar"):
        return choice["label_ar"]
    if lang == "fr" and choice.get("label_fr"):
        return choice["label_fr"]
    return choice.get("label", "")


@register.filter
def t_msg(message, lang="en"):
    return localize_dynamic_message(message, lang)


@register.filter
def svc_slug_name(slug, lang="en"):
    entry = SERVICE_TRANSLATIONS.get(str(slug or ""), {})
    if lang in entry:
        return entry[lang][0]
    return ""


@register.filter
def status_code_label(code, lang="en"):
    return STATUS_TRANSLATIONS.get(str(code or ""), {}).get(lang, str(code or ""))


@register.filter
def range_label_loc(key, lang="en"):
    return DATE_RANGE_TRANSLATIONS.get(str(key or ""), {}).get(lang, str(key or ""))


_INTAKE_FIELD_LABELS = None


def _get_intake_field_labels():
    global _INTAKE_FIELD_LABELS
    if _INTAKE_FIELD_LABELS is None:
        from core.workflows import SERVICE_INTAKE_FIELDS

        mapping = {
            "municipality": {"en": "Municipality", "fr": "Municipalité", "ar": "البلدية"},
            "purpose": {"en": "Purpose of request", "fr": "Objet de la demande", "ar": "الغرض من المطلب"},
            "notes": {"en": "Notes", "fr": "Observations", "ar": "ملاحظات"},
            "address": {"en": "Address", "fr": "Adresse", "ar": "العنوان"},
            "phone": {"en": "Phone", "fr": "Téléphone", "ar": "الهاتف"},
            "death_date_place": {"en": "Date & place of death", "fr": "Date et lieu du décès", "ar": "تاريخ ومكان الوفاة"},
            "ceremony_date_venue": {"en": "Date, hours & venue address", "fr": "Date, horaires et adresse du lieu", "ar": "التاريخ والتوقيت ومكان إقامة الحفل"},
        }
        for fields in SERVICE_INTAKE_FIELDS.values():
            for item in fields:
                key = str(item.get("name", "")).strip().lower()
                if key:
                    mapping[key] = item["label"]
        _INTAKE_FIELD_LABELS = mapping
    return _INTAKE_FIELD_LABELS


@register.filter
def field_label(field_name, lang="en"):
    key = str(field_name or "").strip().lower().replace("-", "_")
    entry = _get_intake_field_labels().get(key)
    if entry:
        return entry.get(lang, entry.get("en", key.replace("_", " ").title()))
    return str(field_name or "").replace("_", " ").replace("-", " ").title()
