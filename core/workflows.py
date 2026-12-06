from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from .certificate_generation import (
    attach_uploaded_final_document,
    create_or_reuse_decision_document,
)
from .models import (
    Application,
    ApplicationEvent,
    EmployeeComment,
    Notification,
)
from .notifications import notify_citizen


class InvalidStatusTransitionError(ValueError):
    """Raised when a workflow attempts a disallowed application status transition."""


ALLOWED_STATUS_TRANSITIONS = {
    Application.Status.DRAFT: {
        Application.Status.DOCUMENTS_PENDING,
        Application.Status.CANCELLED,
    },
    Application.Status.DOCUMENTS_PENDING: {
        Application.Status.VERIFICATION_PENDING,
        Application.Status.CORRECTION_REQUIRED,
        Application.Status.MANUAL_REVIEW,
        Application.Status.CANCELLED,
    },
    Application.Status.VERIFICATION_PENDING: {
        Application.Status.CORRECTION_REQUIRED,
        Application.Status.MANUAL_REVIEW,
        Application.Status.COMPLETED,
        Application.Status.REJECTED,
    },
    Application.Status.CORRECTION_REQUIRED: {
        Application.Status.VERIFICATION_PENDING,
        Application.Status.MANUAL_REVIEW,
        Application.Status.CANCELLED,
    },
    Application.Status.MANUAL_REVIEW: {
        Application.Status.ADDITIONAL_DOCUMENTS_REQUIRED,
        Application.Status.APPROVED,
        Application.Status.COMPLETED,
        Application.Status.REJECTED,
    },
    Application.Status.ADDITIONAL_DOCUMENTS_REQUIRED: {
        Application.Status.VERIFICATION_PENDING,
        Application.Status.MANUAL_REVIEW,
        Application.Status.APPROVED,
        Application.Status.COMPLETED,
        Application.Status.REJECTED,
        Application.Status.CANCELLED,
    },
    Application.Status.APPROVED: {
        Application.Status.COMPLETED,
    },
    Application.Status.REJECTED: set(),
    Application.Status.COMPLETED: set(),
    Application.Status.CANCELLED: set(),
}


def can_transition(old_status, new_status):
    if old_status == new_status:
        return True
    return new_status in ALLOWED_STATUS_TRANSITIONS.get(old_status, set())


def validate_transition(old_status, new_status):
    if not can_transition(old_status, new_status):
        raise InvalidStatusTransitionError(
            f"Cannot transition request from '{old_status}' to '{new_status}'."
        )


def is_employee_actionable(application):
    return application.status in {
        Application.Status.MANUAL_REVIEW,
        Application.Status.ADDITIONAL_DOCUMENTS_REQUIRED,
        Application.Status.APPROVED,
    }


@transaction.atomic
def assign_application(application, employee, actor=None):
    application = Application.objects.select_for_update().get(pk=application.pk)
    actor = actor or employee
    if application.assigned_employee_id == employee.pk:
        return application

    application.assigned_employee = employee
    application.save(update_fields=["assigned_employee", "updated_at"])
    assignee_name = employee.get_full_name() or employee.email
    ApplicationEvent.objects.create(
        application=application,
        actor=actor,
        event_type=ApplicationEvent.EventType.ASSIGNED,
        old_status=application.status,
        new_status=application.status,
        message=f"Assigned to municipal agent {assignee_name}.",
    )
    return application


@transaction.atomic
def add_employee_comment(application, employee, text, visibility=EmployeeComment.Visibility.INTERNAL):
    cleaned_text = (text or "").strip()
    if not cleaned_text:
        raise ValueError("Comment text is required.")
    if visibility not in {
        EmployeeComment.Visibility.INTERNAL,
        EmployeeComment.Visibility.PUBLIC,
    }:
        visibility = EmployeeComment.Visibility.INTERNAL

    comment = EmployeeComment.objects.create(
        application=application,
        employee=employee,
        text=cleaned_text,
        visibility=visibility,
    )
    ApplicationEvent.objects.create(
        application=application,
        actor=employee,
        event_type=ApplicationEvent.EventType.COMMENT_ADDED,
        old_status=application.status,
        new_status=application.status,
        message=(
            f"Public note sent to citizen: {cleaned_text[:160]}"
            if visibility == EmployeeComment.Visibility.PUBLIC
            else f"Internal agent note added."
        ),
    )
    if visibility == EmployeeComment.Visibility.PUBLIC:
        notify_citizen(
            recipient=application.applicant,
            notification_type=Notification.NotificationType.STATUS_UPDATE,
            title=f"Message regarding {application.reference_number}",
            body=cleaned_text,
            application=application,
            action_url=reverse("citizen_application_detail", args=[application.pk]),
        )
    return comment


@transaction.atomic
def request_additional_documents(application, employee, reason):
    cleaned_reason = (reason or "").strip()
    if not cleaned_reason:
        raise ValueError("An explanation is required when requesting additional documents.")

    application = Application.objects.select_for_update().get(pk=application.pk)
    old_status = application.status
    new_status = Application.Status.ADDITIONAL_DOCUMENTS_REQUIRED
    validate_transition(old_status, new_status)

    application.status = new_status
    if application.assigned_employee_id is None:
        application.assigned_employee = employee
    application.save(update_fields=["status", "assigned_employee", "updated_at"])

    is_in_person = cleaned_reason.startswith("[IN_PERSON]")
    display_reason = cleaned_reason[len("[IN_PERSON]"):].strip() if is_in_person else cleaned_reason

    EmployeeComment.objects.create(
        application=application,
        employee=employee,
        text=(
            f"In-person originals requested at nearest municipality: {display_reason}"
            if is_in_person
            else f"Additional documents requested: {display_reason}"
        ),
        visibility=EmployeeComment.Visibility.PUBLIC,
    )
    ApplicationEvent.objects.create(
        application=application,
        actor=employee,
        event_type=ApplicationEvent.EventType.ADDITIONAL_DOCUMENTS,
        old_status=old_status,
        new_status=new_status,
        message=cleaned_reason,
    )
    notify_citizen(
        recipient=application.applicant,
        notification_type=Notification.NotificationType.ADDITIONAL_DOCUMENTS,
        title=f"Additional documents needed for {application.reference_number}",
        body=(
            f"Please present the original documents in person at the nearest municipality office:\n\n{display_reason}"
            if is_in_person
            else f"A municipal agent reviewed your {application.service.name} request and requested a supplementary document:\n\n{display_reason}"
        ),
        application=application,
        action_url=reverse("citizen_application_detail", args=[application.pk]),
    )
    return application


@transaction.atomic
def approve_application(
    application,
    employee,
    note="",
    uploaded_final_file=None,
    public_base_url="http://127.0.0.1:8000",
):
    application = Application.objects.select_for_update().get(pk=application.pk)
    old_status = application.status
    validate_transition(old_status, Application.Status.COMPLETED)

    if application.assigned_employee_id is None:
        application.assigned_employee = employee

    cleaned_note = (note or "").strip()
    if uploaded_final_file is not None:
        generated_doc = attach_uploaded_final_document(
            application=application,
            uploaded_file=uploaded_final_file,
            document_type=f"{application.service.name} (Agent issued)",
        )
    else:
        generated_doc = create_or_reuse_decision_document(
            application=application,
            approving_employee=employee,
            decision_note=cleaned_note,
            public_base_url=public_base_url,
            is_automatic=False,
        )

    application.status = Application.Status.COMPLETED
    application.decision_at = timezone.now()
    application.save(
        update_fields=["status", "assigned_employee", "decision_at", "updated_at"]
    )

    # Persist real civil-registry changes (death / marriage / birth registration) into DB
    from .business_rules import apply_civil_registry_update_on_approval

    apply_civil_registry_update_on_approval(application)

    if cleaned_note:
        EmployeeComment.objects.create(
            application=application,
            employee=employee,
            text=f"Approval note: {cleaned_note}",
            visibility=EmployeeComment.Visibility.PUBLIC,
        )

    ApplicationEvent.objects.create(
        application=application,
        actor=employee,
        event_type=ApplicationEvent.EventType.APPROVED,
        old_status=old_status,
        new_status=Application.Status.COMPLETED,
        message=(
            f"Approved by {employee.get_full_name() or employee.email}. "
            f"Document reference: {generated_doc.public_reference}."
        ),
    )
    notify_citizen(
        recipient=application.applicant,
        notification_type=Notification.NotificationType.COMPLETED,
        title=f"Your {application.service.name} is approved and ready",
        body=(
            f"Good news! Your request {application.reference_number} for "
            f"{application.service.name} has been approved by the municipality. "
            f"Your document (reference {generated_doc.public_reference}) is now available "
            f"to download from your citizen space."
            + (f"\n\nAgent note: {cleaned_note}" if cleaned_note else "")
        ),
        application=application,
        action_url=reverse("citizen_application_detail", args=[application.pk]),
        extra_context={"generated_document": generated_doc},
    )
    return application, generated_doc


@transaction.atomic
def reject_application(application, employee, reason):
    cleaned_reason = (reason or "").strip()
    if not cleaned_reason:
        raise ValueError("A rejection reason is mandatory.")

    application = Application.objects.select_for_update().get(pk=application.pk)
    old_status = application.status
    validate_transition(old_status, Application.Status.REJECTED)

    if application.assigned_employee_id is None:
        application.assigned_employee = employee
    application.status = Application.Status.REJECTED
    application.rejection_reason = cleaned_reason
    application.decision_at = timezone.now()
    application.save(
        update_fields=[
            "status",
            "assigned_employee",
            "rejection_reason",
            "decision_at",
            "updated_at",
        ]
    )

    EmployeeComment.objects.create(
        application=application,
        employee=employee,
        text=f"Rejection reason: {cleaned_reason}",
        visibility=EmployeeComment.Visibility.PUBLIC,
    )
    ApplicationEvent.objects.create(
        application=application,
        actor=employee,
        event_type=ApplicationEvent.EventType.REJECTED,
        old_status=old_status,
        new_status=Application.Status.REJECTED,
        message=cleaned_reason,
    )
    notify_citizen(
        recipient=application.applicant,
        notification_type=Notification.NotificationType.REJECTED,
        title=f"Update on your request {application.reference_number}",
        body=(
            f"Your request {application.reference_number} for {application.service.name} "
            f"was rejected by the municipality.\n\nReason: {cleaned_reason}"
        ),
        application=application,
        action_url=reverse("citizen_application_detail", args=[application.pk]),
    )
    return application


@transaction.atomic
def cancel_citizen_application(application, citizen):
    application = Application.objects.select_for_update().get(
        pk=application.pk,
        applicant=citizen,
    )
    old_status = application.status
    validate_transition(old_status, Application.Status.CANCELLED)

    application.status = Application.Status.CANCELLED
    application.decision_at = timezone.now()
    application.save(update_fields=["status", "decision_at", "updated_at"])

    ApplicationEvent.objects.create(
        application=application,
        actor=citizen,
        event_type=ApplicationEvent.EventType.CANCELLED,
        old_status=old_status,
        new_status=Application.Status.CANCELLED,
        message="Request cancelled by the citizen.",
    )
    return application


# Concrete, useful intake fields per Tunisian municipal service (localized EN / FR / AR).
# Instant civil-status extracts (birth/marriage/death) require ZERO extra form fields — only CIN!
SERVICE_INTAKE_FIELDS = {
    "birth-certificate-extract": [],
    "marriage-certificate-extract": [],
    "death-certificate-extract": [],
    "birth-registration": [
        {
            "name": "newborn_full_name",
            "label": {"en": "Newborn full name", "fr": "Nom et prénom du nouveau-né", "ar": "اسم ولقب المولود"},
            "placeholder": {"en": "e.g., Rayen Ben Salem", "fr": "ex. Rayen Ben Salem", "ar": "مثلاً: ريان بن سالم"},
            "type": "text",
        },
        {
            "name": "birth_date",
            "label": {"en": "Date of birth", "fr": "Date de naissance", "ar": "تاريخ الولادة"},
            "placeholder": {"en": "YYYY-MM-DD", "fr": "AAAA-MM-JJ", "ar": ""},
            "type": "date",
            "max_today": True,
        },
        {
            "name": "birth_hospital",
            "label": {"en": "Hospital / Maternity clinic", "fr": "Hôpital / Clinique de naissance", "ar": "المستشفى أو المصحة"},
            "placeholder": {"en": "e.g., Charles Nicolle Hospital, Tunis", "fr": "ex. Hôpital Charles Nicolle, Tunis", "ar": "مثلاً: مستشفى شارل نيكول بتونس"},
            "type": "text",
        },
    ],
    "marriage-contract": [
        {
            "name": "groom_full_name",
            "label": {"en": "Groom full name", "fr": "Nom et prénom de l'époux", "ar": "اسم ولقب الزوج"},
            "placeholder": {"en": "Full name on CIN", "fr": "Nom complet figurant sur la CIN", "ar": "الاسم واللقب كما في ب.ت.و"},
            "type": "text",
        },
        {
            "name": "bride_full_name",
            "label": {"en": "Bride full name", "fr": "Nom et prénom de l'épouse", "ar": "اسم ولقب الزوجة"},
            "placeholder": {"en": "Full name on CIN", "fr": "Nom complet figurant sur la CIN", "ar": "الاسم واللقب كما في ب.ت.و"},
            "type": "text",
        },
        {
            "name": "property_regime",
            "label": {"en": "Matrimonial property regime", "fr": "Régime des biens", "ar": "نظام الأملاك بين الزوجين"},
            "placeholder": {"en": "Separation or community of property", "fr": "Séparation ou communauté de biens", "ar": "التفرقة في الأملاك أو الاشتراك في الأملاك"},
            "type": "text",
        },
        {
            "name": "preferred_date",
            "label": {"en": "Preferred ceremony date", "fr": "Date souhaitée du contrat", "ar": "التاريخ المقترح لإبرام العقد"},
            "placeholder": {"en": "", "fr": "", "ar": ""},
            "type": "date",
            "min_today": True,
        },
    ],
    "death-registration": [
        {
            "name": "deceased_full_name",
            "label": {"en": "Deceased full name", "fr": "Nom et prénom du défunt", "ar": "اسم ولقب المتوفى"},
            "placeholder": {"en": "Full name of the deceased", "fr": "Nom complet du défunt", "ar": "الاسم واللقب الكامل للمتوفى"},
            "type": "text",
        },
        {
            "name": "death_date",
            "label": {"en": "Date of death", "fr": "Date du décès", "ar": "تاريخ الوفاة"},
            "placeholder": {"en": "", "fr": "", "ar": ""},
            "type": "date",
            "max_today": True,
        },
        {
            "name": "death_place",
            "label": {"en": "Place of death", "fr": "Lieu du décès", "ar": "مكان الوفاة"},
            "placeholder": {"en": "e.g., La Rabta Hospital, Tunis", "fr": "ex. Hôpital La Rabta, Tunis", "ar": "مثلاً: مستشفى الرابطة، تونس"},
            "type": "text",
        },
    ],
    "family-book-first-issuance": [
        {
            "name": "head_of_household",
            "label": {"en": "Head of household full name", "fr": "Nom du chef de famille", "ar": "اسم ولقب رئيس العائلة"},
            "placeholder": {"en": "Full name", "fr": "Nom complet", "ar": "الاسم واللقب"},
            "type": "text",
        },
        {
            "name": "marriage_act_ref",
            "label": {"en": "Marriage act number & year", "fr": "N° et année de l'acte de mariage", "ar": "عدد رسم الزواج وسنته"},
            "placeholder": {"en": "e.g., Act 0003 / 2016", "fr": "ex. Acte 0003 / 2016", "ar": "مثلاً: رسم عدد 0003 لسنة 2016"},
            "type": "text",
        },
    ],
    "family-book-duplicate": [
        {
            "name": "head_of_household",
            "label": {"en": "Head of household full name", "fr": "Nom du chef de famille", "ar": "اسم ولقب رئيس العائلة"},
            "placeholder": {"en": "Full name", "fr": "Nom complet", "ar": "الاسم واللقب"},
            "type": "text",
        },
        {
            "name": "duplicate_reason",
            "label": {"en": "Reason (loss or damage)", "fr": "Motif (perte ou détérioration)", "ar": "سبب الطلب (ضياع أو تلف)"},
            "placeholder": {"en": "Loss / damage", "fr": "Perte / détérioration", "ar": "ضياع أو تلف الدفتر الأصلي"},
            "type": "text",
        },
    ],
    "burial-authorization": [
        {
            "name": "deceased_full_name",
            "label": {"en": "Deceased full name", "fr": "Nom et prénom du défunt", "ar": "اسم ولقب المتوفى"},
            "placeholder": {"en": "Full name", "fr": "Nom complet", "ar": "الاسم واللقب"},
            "type": "text",
        },
        {
            "name": "burial_date",
            "label": {"en": "Burial date", "fr": "Date d'inhumation", "ar": "تاريخ الدفن"},
            "placeholder": {"en": "", "fr": "", "ar": ""},
            "type": "date",
        },
        {
            "name": "cemetery_name",
            "label": {"en": "Cemetery name", "fr": "Nom du cimetière", "ar": "اسم المقبرة"},
            "placeholder": {"en": "e.g., Jellaz Cemetery, Tunis", "fr": "ex. Cimetière du Jellaz, Tunis", "ar": "مثلاً: مقبرة الجلاز، تونس"},
            "type": "text",
        },
    ],
    "signature-legalization": [
        {
            "name": "document_title",
            "label": {"en": "Type of document to legalize", "fr": "Nature du document à légaliser", "ar": "نوع الوثيقة المراد التعريف بإمضائها"},
            "placeholder": {"en": "e.g., Power of attorney, lease contract", "fr": "ex. Procuration, contrat de bail", "ar": "مثلاً: توكيل، عقد كراء، التزام"},
            "type": "text",
        },
        {
            "name": "copies_count",
            "label": {"en": "Number of signatures", "fr": "Nombre de signatures", "ar": "عدد الإمضاءات"},
            "placeholder": {"en": "e.g., 1", "fr": "ex. 1", "ar": "مثلاً: 1"},
            "type": "text",
        },
    ],
    "copy-conformity-certification": [
        {
            "name": "document_title",
            "label": {"en": "Original document type", "fr": "Nature du document original", "ar": "نوع الوثيقة الأصلية"},
            "placeholder": {"en": "e.g., Diploma, property deed", "fr": "ex. Diplôme, acte de propriété", "ar": "مثلاً: شهادة علمية، عقد ملكية"},
            "type": "text",
        },
        {
            "name": "copies_count",
            "label": {"en": "Number of copies to certify", "fr": "Nombre de copies à certifier", "ar": "عدد النسخ المطلوب مطابقتها"},
            "placeholder": {"en": "e.g., 2", "fr": "ex. 2", "ar": "مثلاً: 2"},
            "type": "text",
        },
    ],
    "building-permit": [
        {
            "name": "land_title_number",
            "label": {"en": "Land title number (ONPF)", "fr": "N° du titre foncier (ONPF)", "ar": "عدد الرسم العقاري"},
            "placeholder": {"en": "e.g., 44821 / Tunis", "fr": "ex. 44821 / Tunis", "ar": "مثلاً: 44821 / تونس"},
            "type": "text",
        },
        {
            "name": "property_address",
            "label": {"en": "Exact parcel location", "fr": "Emplacement précis du terrain", "ar": "موقع العقار / العنوان"},
            "placeholder": {"en": "Street, lot number, district", "fr": "Rue, lotissement, quartier", "ar": "النهج، التقسيم، المنطقة"},
            "type": "text",
        },
        {
            "name": "surface_area",
            "label": {"en": "Planned built area (m²)", "fr": "Surface couverte prévue (m²)", "ar": "المساحة المغطاة المزمع بناؤها (م²)"},
            "placeholder": {"en": "e.g., 220", "fr": "ex. 220", "ar": "مثلاً: 220"},
            "type": "text",
        },
    ],
    "subdivision-approval": [
        {
            "name": "land_title_number",
            "label": {"en": "Land title number (ONPF)", "fr": "N° du titre foncier (ONPF)", "ar": "عدد الرسم العقاري"},
            "placeholder": {"en": "e.g., 44821 / Tunis", "fr": "ex. 44821 / Tunis", "ar": "مثلاً: 44821 / تونس"},
            "type": "text",
        },
        {
            "name": "lots_count",
            "label": {"en": "Total area (m²) & number of lots", "fr": "Superficie totale (m²) et nombre de lots", "ar": "المساحة الجملية وعدد المقاسم"},
            "placeholder": {"en": "e.g., 2400 m² — 6 lots", "fr": "ex. 2400 m² — 6 lots", "ar": "مثلاً: 2400 م² — 6 مقاسم"},
            "type": "text",
        },
    ],
    "sidewalk-occupation-permit": [
        {
            "name": "business_name",
            "label": {"en": "Business / Commercial name", "fr": "Nom du commerce / établissement", "ar": "اسم المحل أو المؤسسة"},
            "placeholder": {"en": "e.g., Café El Medina", "fr": "ex. Café El Medina", "ar": "مثلاً: مقهى المدينة"},
            "type": "text",
        },
        {
            "name": "location_street",
            "label": {"en": "Exact sidewalk address & area (m²)", "fr": "Adresse exacte et surface demandée (m²)", "ar": "عنوان الرصيف والمساحة المطلوبة (م²)"},
            "placeholder": {"en": "e.g., 14 Rue de Marseille — 8 m²", "fr": "ex. 14 Rue de Marseille — 8 m²", "ar": "مثلاً: 14 نهج مرسيليا — 8 م²"},
            "type": "text",
        },
        {
            "name": "requested_period",
            "label": {"en": "Occupation duration", "fr": "Durée d'occupation souhaitée", "ar": "المدة المطلوبة للإشغال"},
            "placeholder": {"en": "e.g., 6 months", "fr": "ex. 6 mois", "ar": "مثلاً: 6 أشهر"},
            "type": "text",
        },
    ],
    "street-naming-certificate": [
        {
            "name": "property_address",
            "label": {"en": "Property location / building address", "fr": "Emplacement / adresse du bien", "ar": "موقع العقار أو البناية"},
            "placeholder": {"en": "Street, neighborhood, municipality", "fr": "Rue, quartier, commune", "ar": "النهج، الحي، الدائرة البلدية"},
            "type": "text",
        },
        {
            "name": "meter_or_title_ref",
            "label": {"en": "Land title or STEG meter number", "fr": "Titre foncier ou n° compteur STEG", "ar": "عدد الرسم العقاري أو عدّاد STEG"},
            "placeholder": {"en": "Reference on deed or bill", "fr": "Référence du titre ou de la facture", "ar": "المرجع الموجود بشهادة الملكية أو الفاتورة"},
            "type": "text",
        },
    ],
    "family-ceremony-authorization": [
        {
            "name": "ceremony_type",
            "label": {"en": "Type of family ceremony", "fr": "Nature de la cérémonie familiale", "ar": "نوع الحفل العائلي"},
            "placeholder": {"en": "e.g., Wedding, engagement", "fr": "ex. Mariage, fiançailles", "ar": "مثلاً: حفل زفاف، خطوبة"},
            "type": "text",
        },
        {
            "name": "ceremony_date",
            "label": {"en": "Ceremony date", "fr": "Date de la cérémonie", "ar": "تاريخ الحفل"},
            "placeholder": {"en": "", "fr": "", "ar": ""},
            "type": "date",
            "min_today": True,
        },
        {
            "name": "ceremony_venue",
            "label": {"en": "Hours & venue address", "fr": "Horaires et adresse du lieu", "ar": "التوقيت ومكان إقامة الحفل"},
            "placeholder": {"en": "e.g., 19:00–23:00, El Menzah", "fr": "ex. 19h–23h, El Menzah", "ar": "مثلاً: 19:00–23:00، المنزه"},
            "type": "text",
        },
    ],
}


def get_intake_fields_for_service(service, lang="en"):
    if service is None:
        return []
    today_iso = timezone.localdate().isoformat()
    raw_fields = SERVICE_INTAKE_FIELDS.get(service.slug, [])
    localized = []
    for item in raw_fields:
        localized.append({
            "name": item["name"],
            "label": item["label"].get(lang, item["label"]["en"]),
            "placeholder": item["placeholder"].get(lang, item["placeholder"]["en"]),
            "type": item["type"],
            "min": today_iso if item.get("min_today") else "",
            "max": today_iso if item.get("max_today") else "",
        })
    return localized


def order_submitted_fields(service, fields_iterable):
    """Sort submitted ApplicationField items in the exact logical order of SERVICE_INTAKE_FIELDS (names first)."""
    slug = getattr(service, "slug", "") if service else ""
    declared = [item["name"] for item in SERVICE_INTAKE_FIELDS.get(slug, [])]
    order_map = {name: idx for idx, name in enumerate(declared)}
    # Keep name fields first even for legacy field keys
    return sorted(
        fields_iterable,
        key=lambda f: (
            order_map.get(f.field_name.replace("-", "_"), 500),
            0 if "name" in f.field_name and "cemetery" not in f.field_name else 1,
            f.pk,
        ),
    )
