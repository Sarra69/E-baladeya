from dataclasses import dataclass

from django.db.models import Q
from django.utils import timezone

from .cin_ocr import (
    CINOCRDependencyError,
    _new_ocr_engine,
    _prepare_cin_image,
    recognize_cin,
)
from .models import (
    Citizen,
    CivilStatusRecord,
    FamilyRelationship,
)
from .municipal_registry import get_arabic_citizen_profile


BIRTH_CERTIFICATE = "birth-certificate-extract"
DEATH_CERTIFICATE = "death-certificate-extract"
MARRIAGE_CERTIFICATE = "marriage-certificate-extract"
CIN_FRONT_DOCUMENT_NAME = "CIN front side"
CIN_BACK_DOCUMENT_NAME = "CIN back side"
CIN_EXTRACTION_VERSION = "front-region-template-v1"
CIN_DOCUMENT_NAMES = {
    CIN_FRONT_DOCUMENT_NAME,
    CIN_BACK_DOCUMENT_NAME,
}

CERTIFICATE_SERVICE_SLUGS = {
    BIRTH_CERTIFICATE,
    DEATH_CERTIFICATE,
    MARRIAGE_CERTIFICATE,
}


@dataclass
class CertificateResolution:
    status: str
    message: str
    matched_citizen: Citizen | None = None
    subject_citizen: Citizen | None = None
    record: CivilStatusRecord | None = None
    relationship_type: str | None = None
    choices: list | None = None
    choice_type: str | None = None
    family_relationship_valid: bool | None = None
    civil_status_valid: bool | None = None


def is_certificate_service(service):
    return service.slug in CERTIFICATE_SERVICE_SLUGS


def extract_cin_candidates(front_document, back_document):
    candidates = set()
    image_inputs = []
    for side, uploaded_document in (
        ("front", front_document),
        ("back", back_document),
    ):
        with uploaded_document.file.open("rb") as image_file:
            image_inputs.append((side, image_file.read()))

    prepared_inputs = [
        (side, image, _prepare_cin_image(image, side))
        for side, image in image_inputs
    ]
    engine = _new_ocr_engine()

    for side, image, prepared_image in prepared_inputs:
        result, _ = recognize_cin(
            image,
            side,
            ocr_engine=engine,
            prepared_image=prepared_image,
        )
        if side != "front":
            continue
        cin_field = result["fields"]["cin_number"]
        if cin_field["status"] == "extracted":
            candidates.add(cin_field["value"])
        elif cin_field["status"] == "ambiguous":
            candidates.update(cin_field.get("candidate_values", ()))

    return candidates


def _is_minor(citizen, today):
    age = today.year - citizen.date_of_birth.year
    if (today.month, today.day) < (
        citizen.date_of_birth.month,
        citizen.date_of_birth.day,
    ):
        age -= 1
    return age < 18


def _citizen_name_ar(citizen):
    ar = get_arabic_citizen_profile(citizen)
    if ar:
        return f"{ar['first_name_ar']} {ar['last_name_ar']}"
    return str(citizen)


def _choice(citizen, record=None, relationship_type=None):
    label = str(citizen)
    label_ar = _citizen_name_ar(citizen)
    label_fr = label
    if record is not None:
        label = (
            f"{label} — {record.reference_number} "
            f"({record.event_date.isoformat()})"
        )
        label_fr = label
        label_ar = f"{label_ar} — رسم عدد {record.reference_number} ({record.event_date.strftime('%d/%m/%Y')})"
    return {
        "id": record.pk if record is not None else citizen.pk,
        "label": label,
        "label_fr": label_fr,
        "label_ar": label_ar,
        "relationship_type": relationship_type,
    }


def _select_choice(choices, selected_id, choice_type):
    if not choices:
        return None
    if selected_id is None:
        if len(choices) > 1:
            return CertificateResolution(
                status="choose",
                message=(
                    "More than one eligible registry match exists. "
                    "Select the exact subject or record to continue."
                ),
                choices=choices,
                choice_type=choice_type,
            )
        return choices[0] if choices else None

    selected = next(
        (choice for choice in choices if str(choice["id"]) == str(selected_id)),
        None,
    )
    if selected is None:
        return CertificateResolution(
            status="choose",
            message="Select an eligible registry option to continue.",
            choices=choices,
            choice_type=choice_type,
        )
    return selected


def resolve_certificate_request(
    service_slug,
    matched_citizen,
    selected_subject_id=None,
    selected_record_id=None,
):
    if service_slug == BIRTH_CERTIFICATE:
        return _resolve_birth(
            matched_citizen,
            selected_subject_id,
        )
    if service_slug == DEATH_CERTIFICATE:
        return _resolve_death(
            matched_citizen,
            selected_subject_id,
        )
    if service_slug == MARRIAGE_CERTIFICATE:
        return _resolve_marriage(
            matched_citizen,
            selected_record_id,
        )
    raise ValueError(f"Unsupported certificate service: {service_slug}")


def _resolve_birth(parent_or_subject, selected_subject_id):
    relationships = FamilyRelationship.objects.filter(
        person=parent_or_subject,
        relationship_type__in=[
            FamilyRelationship.RelationshipType.FATHER,
            FamilyRelationship.RelationshipType.MOTHER,
        ],
    ).select_related("related_person")
    minor_children = [
        relationship
        for relationship in relationships
        if _is_minor(relationship.related_person, timezone.localdate())
    ]
    choices = [
        {
            **_choice(
                relationship.related_person,
                relationship_type=relationship.relationship_type,
            ),
            "label": (
                f"Birth certificate for {relationship.related_person}"
            ),
            "label_fr": (
                f"Extrait de naissance de {relationship.related_person}"
            ),
            "label_ar": (
                f"مضمون ولادة للابن/الابنة — {_citizen_name_ar(relationship.related_person)}"
            ),
        }
        for relationship in minor_children
    ]
    if not _is_minor(parent_or_subject, timezone.localdate()):
        choices.insert(
            0,
            {
                **_choice(parent_or_subject),
                "label": f"Own birth certificate — {parent_or_subject}",
                "label_fr": f"Votre propre extrait de naissance — {parent_or_subject}",
                "label_ar": f"مضمون ولادة خاص بك — {_citizen_name_ar(parent_or_subject)}",
                "relationship_type": None,
            },
        )

    selected = _select_choice(choices, selected_subject_id, "subject")
    if isinstance(selected, CertificateResolution):
        selected.matched_citizen = parent_or_subject
        return selected
    if selected is None:
        return CertificateResolution(
            status="invalid",
            message=(
                "No eligible birth certificate subject is available for "
                "the identified citizen."
            ),
            matched_citizen=parent_or_subject,
            family_relationship_valid=False,
        )
    if not selected:
        return CertificateResolution(
            status="invalid",
            message="The selected person is not an eligible birth subject.",
            matched_citizen=parent_or_subject,
            family_relationship_valid=False,
        )
    subject = Citizen.objects.get(pk=selected["id"])
    relation_type = selected["relationship_type"]

    birth_records = CivilStatusRecord.objects.filter(
        citizen=subject,
        record_type=CivilStatusRecord.RecordType.BIRTH,
        status=CivilStatusRecord.Status.REGISTERED,
    )
    record = birth_records.first()
    if record is None:
        return CertificateResolution(
            status="invalid",
            message="No registered birth record exists for the selected citizen.",
            matched_citizen=parent_or_subject,
            subject_citizen=subject,
            relationship_type=relation_type,
            family_relationship_valid=(
                True if relation_type is not None else None
            ),
            civil_status_valid=False,
        )
    return CertificateResolution(
        status="ready",
        message="The registered birth record is available.",
        matched_citizen=parent_or_subject,
        subject_citizen=subject,
        record=record,
        relationship_type=relation_type,
        family_relationship_valid=(
            True if relation_type is not None else None
        ),
        civil_status_valid=True,
    )


def _resolve_death(applicant, selected_subject_id):
    relationships = FamilyRelationship.objects.filter(
        Q(
            related_person=applicant,
            relationship_type__in=[
                FamilyRelationship.RelationshipType.FATHER,
                FamilyRelationship.RelationshipType.MOTHER,
            ],
        )
        | Q(
            person=applicant,
            relationship_type__in=[
                FamilyRelationship.RelationshipType.FATHER,
                FamilyRelationship.RelationshipType.MOTHER,
            ],
        )
    ).select_related("person", "related_person")

    eligible = {}
    for relationship in relationships:
        if relationship.related_person_id == applicant.pk:
            deceased = relationship.person
        else:
            deceased = relationship.related_person
        death_record = CivilStatusRecord.objects.filter(
            citizen=deceased,
            record_type=CivilStatusRecord.RecordType.DEATH,
            status=CivilStatusRecord.Status.REGISTERED,
        ).first()
        if death_record is not None:
            eligible[deceased.pk] = (deceased, death_record, relationship)

    choices = []
    for deceased, record, relationship in eligible.values():
        choice = _choice(
            deceased,
            record=record,
            relationship_type=relationship.get_relationship_type_display(),
        )
        choice["id"] = deceased.pk
        choices.append(choice)
    selected = _select_choice(choices, selected_subject_id, "subject")
    if isinstance(selected, CertificateResolution):
        selected.matched_citizen = applicant
        return selected
    if selected is None:
        return CertificateResolution(
            status="invalid",
            message=(
                "No registered death record was found for a parent or child "
                "of the identified applicant."
            ),
            matched_citizen=applicant,
            family_relationship_valid=bool(relationships),
            civil_status_valid=False if relationships else None,
        )
    if not selected:
        return CertificateResolution(
            status="invalid",
            message="The selected deceased person is not an eligible relative.",
            matched_citizen=applicant,
            family_relationship_valid=False,
        )

    deceased, record, relationship = eligible[selected["id"]]
    return CertificateResolution(
        status="ready",
        message="The family relationship and registered death record are valid.",
        matched_citizen=applicant,
        subject_citizen=deceased,
        record=record,
        relationship_type=relationship.get_relationship_type_display(),
        family_relationship_valid=True,
        civil_status_valid=True,
    )


def _resolve_marriage(applicant, selected_record_id):
    spouse_relationship_exists = FamilyRelationship.objects.filter(
        relationship_type=FamilyRelationship.RelationshipType.SPOUSE,
    ).filter(
        Q(person=applicant) | Q(related_person=applicant)
    ).exists()
    records = list(
        CivilStatusRecord.objects.filter(
            record_type=CivilStatusRecord.RecordType.MARRIAGE,
            status=CivilStatusRecord.Status.REGISTERED,
        )
        .filter(Q(citizen=applicant) | Q(related_citizen=applicant))
        .select_related("citizen", "related_citizen")
    )
    records = [
        record for record in records
        if FamilyRelationship.objects.filter(
            relationship_type=FamilyRelationship.RelationshipType.SPOUSE,
        ).filter(
            Q(person=record.citizen, related_person=record.related_citizen)
            | Q(person=record.related_citizen, related_person=record.citizen)
        ).exists()
    ]
    choices = [
        _choice(
            record.citizen if record.related_citizen_id == applicant.pk
            else record.related_citizen,
            record=record,
            relationship_type="Spouse",
        )
        for record in records
    ]
    selected = _select_choice(
        choices,
        selected_record_id,
        "record",
    )
    if isinstance(selected, CertificateResolution):
        selected.matched_citizen = applicant
        return selected
    if selected is None:
        return CertificateResolution(
            status="invalid",
            message="No registered marriage record exists for this spouse.",
            matched_citizen=applicant,
            family_relationship_valid=spouse_relationship_exists,
            civil_status_valid=False if spouse_relationship_exists else None,
        )
    if not selected:
        return CertificateResolution(
            status="invalid",
            message=(
                "The selected marriage record is not associated with the "
                "identified spouse."
            ),
            matched_citizen=applicant,
            family_relationship_valid=spouse_relationship_exists,
            civil_status_valid=False,
        )

    record = next(record for record in records if record.pk == selected["id"])
    return CertificateResolution(
        status="ready",
        message="The registered marriage record is available.",
        matched_citizen=applicant,
        subject_citizen=record.citizen,
        record=record,
        relationship_type="Spouse",
        family_relationship_valid=True,
        civil_status_valid=True,
    )
