from pathlib import Path

from django.http import Http404, FileResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.core.exceptions import ImproperlyConfigured
from django.conf import settings

from django.utils import timezone
import hashlib
from django.core.files.base import ContentFile

from django.contrib import messages
from django.db import IntegrityError, transaction
from django.db.models import Count, Max, Q

from .forms import (
    CINDocumentUploadForm,
    CitizenRegistrationForm,
    DocumentUploadForm,
)
from .models import (
    Profile,
    User,
    MunicipalService,
    RequiredDocument,
    Application,
    ApplicationField,
    Citizen,
    EmployeeComment,
    UploadedDocument,
    DocumentVerification,
    VerificationCheck,
    ApplicationEvent,
    Notification,
    GeneratedDocument,
    RegistryVerification,
    CivilStatusRecord,
)

from django.contrib.auth import login as auth_login
from .forms import EmailLoginForm


from django.contrib.auth import logout as auth_logout
from django.views.decorators.http import require_POST

from django.contrib.auth.decorators import login_required
from django.utils.http import url_has_allowed_host_and_scheme

from .access import (
    get_citizen_application_or_404,
    get_citizen_document_or_404,
    is_employee_or_admin,
)
from .business_rules import (
    evaluate_dossier_business_rules,
    validate_intake_business_rules,
)
from .verification import get_verification_provider
from .certificate_workflows import (
    CIN_BACK_DOCUMENT_NAME,
    CIN_DOCUMENT_NAMES,
    CIN_EXTRACTION_VERSION,
    CIN_FRONT_DOCUMENT_NAME,
    CertificateResolution,
    extract_cin_candidates,
    is_certificate_service,
    resolve_certificate_request,
)
from .cin_ocr import CINImageValidationError, CINOCRDependencyError
from .certificate_generation import (
    create_or_reuse_birth_certificate,
    create_or_reuse_civil_certificate,
    create_or_reuse_decision_document,
    render_marriage_certificate_pdf,
    upgrade_legacy_birth_certificate,
)
from .notifications import notify_citizen, send_welcome_email
from .workflows import (
    can_transition,
    get_intake_fields_for_service,
)

def page(template_name):
    def view(request):
        return render(request, template_name)

    return view


def services_catalogue(request):
    active_services = MunicipalService.objects.filter(
        is_active=True
    ).prefetch_related("required_documents")

    search = request.GET.get("search", "").strip()
    category_slug = request.GET.get("category", "").strip()

    if search:
        active_services = active_services.filter(
            name__icontains=search
        )
    if category_slug:
        active_services = active_services.filter(
            category_slug=category_slug
        )

    categories = []
    for service in active_services:
        category = next(
            (item for item in categories
             if item["slug"] == service.category_slug),
            None,
        )
        if category is None:
            category = {
                "slug": service.category_slug,
                "name": service.category,
                "services": [],
            }
            categories.append(category)
        category["services"].append(service)

    return render(request, "services.html", {
        "services": active_services,
        "categories": categories,
    })


def citizen_dashboard(request):
    applications = Application.objects.filter(applicant=request.user)
    counts = applications.aggregate(
        active_requests=Count(
            "pk",
            filter=Q(
                status__in=[
                    Application.Status.DRAFT,
                    Application.Status.DOCUMENTS_PENDING,
                    Application.Status.VERIFICATION_PENDING,
                    Application.Status.MANUAL_REVIEW,
                    Application.Status.APPROVED,
                ]
            ),
        ),
        completed_requests=Count(
            "pk",
            filter=Q(status=Application.Status.COMPLETED),
        ),
        action_required_requests=Count(
            "pk",
            filter=Q(
                status__in=[
                    Application.Status.CORRECTION_REQUIRED,
                    Application.Status.ADDITIONAL_DOCUMENTS_REQUIRED,
                ]
            ),
        ),
    )
    recent_applications = list(
        applications.select_related("service").order_by(
            "-updated_at",
            "-pk",
        )[:5]
    )
    for application in recent_applications:
        if application.status == Application.Status.COMPLETED:
            application.dashboard_url = (
                f"{reverse('application_complete_service', args=[application.service.slug])}"
                f"?application_id={application.pk}&reviewed=1"
            )
        elif application.status in {
            Application.Status.MANUAL_REVIEW,
            Application.Status.ADDITIONAL_DOCUMENTS_REQUIRED,
            Application.Status.REJECTED,
            Application.Status.CANCELLED,
        } and not is_certificate_service(application.service):
            application.dashboard_url = reverse(
                "citizen_application_detail",
                args=[application.pk],
            )
        elif application.status in {
            Application.Status.DRAFT,
            Application.Status.DOCUMENTS_PENDING,
            Application.Status.CORRECTION_REQUIRED,
            Application.Status.ADDITIONAL_DOCUMENTS_REQUIRED,
            Application.Status.MANUAL_REVIEW,
            Application.Status.VERIFICATION_PENDING,
        }:
            application.dashboard_url = (
                f"{reverse('document_upload_service', args=[application.service.slug])}"
                f"?application_id={application.pk}"
            )
        else:
            application.dashboard_url = (
                f"{reverse('verification_result_service', args=[application.service.slug])}"
                f"?application_id={application.pk}"
            )
        application.detail_url = reverse(
            "citizen_application_detail",
            args=[application.pk],
        )

    recent_notifications = list(
        Notification.objects.filter(recipient=request.user)
        .select_related("application")
        .order_by("-created_at")[:5]
    )

    return render(
        request,
        "dashboard.html",
        {
            **counts,
            "recent_applications": recent_applications,
            "total_applications_count": applications.count(),
            "recent_notifications": recent_notifications,
        },
    )


def service_detail(request, service_slug):
    service = MunicipalService.objects.filter(
        slug=service_slug,
        is_active=True,
    ).prefetch_related("required_documents").first()
    if service is None:
        raise Http404("Municipal service not found")
    return render(request, 'service_detail.html', {
        "service": service,
        "required_documents": service.required_documents.filter(
            required=True,
        ),
    })


def default_service_detail(request):
    service = MunicipalService.objects.filter(
        is_active=True,
        slug="birth-certificate-extract",
    ).first()
    if service is None:
        raise Http404("Municipal service not found")
    return redirect("service_detail_slug", service_slug=service.slug)


def application_create(request, service_slug=None):
    from .i18n import get_language

    services = MunicipalService.objects.filter(
        is_active=True
    ).prefetch_related("required_documents")
    lang = get_language(request)
    intake_errors = []
    submitted_values = {}

    if request.method == "POST":
        selected_slug = (
            service_slug
            or request.POST.get("service_slug")
        )
        service = services.filter(slug=selected_slug).first()
        if service is None:
            raise Http404("Municipal service not found")

        submitted_values = {
            k: v for k, v in request.POST.items()
            if k not in {"csrfmiddlewaretoken", "service_slug"}
        }
        provider_key = (
            getattr(settings, "VERIFICATION_PROVIDER", "local") or "local"
        ).strip().lower()
        if provider_key in {"smart", "ai", "enhanced", "2step"}:
            intake_errors = validate_intake_business_rules(
                service,
                submitted_values,
                lang=lang,
            )

        if not intake_errors:
            with transaction.atomic():
                application = (
                    Application.objects.select_for_update()
                    .filter(
                        applicant=request.user,
                        service=service,
                        status__in=[
                            Application.Status.DRAFT,
                            Application.Status.DOCUMENTS_PENDING,
                        ],
                    )
                    .order_by("-created_at")
                    .first()
                )

                if application is None:
                    application = Application.objects.create(
                        applicant=request.user,
                        service=service,
                        status=Application.Status.DOCUMENTS_PENDING,
                    )
                    ApplicationEvent.objects.create(
                        application=application,
                        actor=request.user,
                        event_type=ApplicationEvent.EventType.CREATED,
                        new_status=application.status,
                        message="Application created for database municipal service.",
                    )
                else:
                    application.status = Application.Status.DOCUMENTS_PENDING
                    application.save(update_fields=["status", "updated_at"])

            for field_name, value in request.POST.items():
                cleaned_name = str(field_name).strip()[:100].lower().replace(" ", "-")
                cleaned_val = str(value).strip()[:10000]
                if cleaned_name in {"csrfmiddlewaretoken", "service_slug", "municipality", "purpose"} or not cleaned_name:
                    continue
                if not cleaned_val:
                    continue
                ApplicationField.objects.update_or_create(
                    application=application,
                    field_name=cleaned_name,
                    defaults={"value": cleaned_val},
                )

            messages.success(
                request,
                f"Request {application.reference_number} is ready.",
            )
            if is_certificate_service(service):
                return redirect(
                    f"{reverse('document_upload_service', args=[service.slug])}"
                    f"?application_id={application.pk}"
                )
            return redirect(
                "document_upload_service",
                service_slug=service.slug,
            )

    selected_service = None
    if service_slug:
        selected_service = services.filter(slug=service_slug).first()
        if selected_service is None:
            raise Http404("Municipal service not found")

    intake_fields = get_intake_fields_for_service(selected_service, lang=lang)
    for field in intake_fields:
        field["value"] = submitted_values.get(field["name"], "")

    return render(request, "application_create.html", {
        "service": selected_service,
        "services": services,
        "intake_fields": intake_fields,
        "intake_errors": intake_errors,
    })


def document_upload(request, service_slug=None):
    if service_slug is None:
        return render(request, "document_upload.html", {"service": None})

    service = MunicipalService.objects.filter(
        slug=service_slug,
        is_active=True,
    ).prefetch_related("required_documents").first()
    if service is None:
        raise Http404("Municipal service not found")

    certificate_service = is_certificate_service(service)
    if certificate_service:
        documents_by_name = {
            document.name: document
            for document in service.required_documents.filter(
                name__in=CIN_DOCUMENT_NAMES,
                required=True,
            )
        }
        if set(documents_by_name) != CIN_DOCUMENT_NAMES:
            raise ImproperlyConfigured(
                f"{service.slug} must require both CIN front and back images."
            )
        upload_documents = [
            documents_by_name[CIN_FRONT_DOCUMENT_NAME],
            documents_by_name[CIN_BACK_DOCUMENT_NAME],
        ]
    else:
        upload_documents = list(
            service.required_documents.filter(required=True)
        )

    requested_application_id = (
        request.POST.get("application_id")
        or request.GET.get("application_id")
    )
    applications = Application.objects.filter(
        applicant=request.user,
        service=service,
        status__in=[
            Application.Status.DRAFT,
            Application.Status.DOCUMENTS_PENDING,
            Application.Status.CORRECTION_REQUIRED,
            Application.Status.ADDITIONAL_DOCUMENTS_REQUIRED,
            Application.Status.MANUAL_REVIEW,
            Application.Status.VERIFICATION_PENDING,
        ],
    )
    if requested_application_id:
        application = applications.filter(pk=requested_application_id).first()
        if application is None:
            raise Http404("Application not found.")
    else:
        application = applications.order_by("-created_at").first()
    if application is None:
        application = Application.objects.create(
            applicant=request.user,
            service=service,
            status=Application.Status.DOCUMENTS_PENDING,
        )
        ApplicationEvent.objects.create(
            application=application,
            actor=request.user,
            event_type=ApplicationEvent.EventType.CREATED,
            new_status=application.status,
            message="Application created for document upload.",
        )

    if request.method == "POST":
        if certificate_service:
            form = CINDocumentUploadForm(request.POST, request.FILES)
            if form.is_valid():
                sides = (
                    (
                        upload_documents[0],
                        form.cleaned_data["front_file"],
                        "front_file",
                    ),
                    (
                        upload_documents[1],
                        form.cleaned_data["back_file"],
                        "back_file",
                    ),
                )
                digests = []
                for _, uploaded_file, _ in sides:
                    uploaded_file.seek(0)
                    digests.append(
                        hashlib.sha256(uploaded_file.read()).hexdigest()
                    )
                    uploaded_file.seek(0)

                if digests[0] == digests[1]:
                    form.add_error(
                        "back_file",
                        "Upload the distinct back-side image, not the front image again.",
                    )
                else:
                    with transaction.atomic():
                        for side_index, (
                            required_document,
                            uploaded_file,
                            _,
                        ) in enumerate(sides):
                            old = (
                                UploadedDocument.objects.select_for_update()
                                .filter(
                                    application=application,
                                    required_document=required_document,
                                    is_active=True,
                                )
                                .first()
                            )
                            next_version = (
                                UploadedDocument.objects.filter(
                                    application=application,
                                    required_document=required_document,
                                ).aggregate(Max("version"))["version__max"]
                                or 0
                            ) + 1
                            if old:
                                old.is_active = False
                                old.status = UploadedDocument.Status.REPLACED
                                old.save(update_fields=["is_active", "status"])

                            uploaded_document = UploadedDocument(
                                application=application,
                                required_document=required_document,
                                file=uploaded_file,
                                original_name=uploaded_file.name[:255],
                                mime_type=(
                                    "image/jpeg"
                                    if uploaded_file.name.lower().endswith(
                                        (".jpg", ".jpeg")
                                    )
                                    else "image/png"
                                ),
                                size_bytes=uploaded_file.size,
                                sha256=digests[side_index],
                                version=next_version,
                                is_active=True,
                                status=UploadedDocument.Status.PENDING,
                            )
                            uploaded_document.save()
                            ApplicationEvent.objects.create(
                                application=application,
                                actor=request.user,
                                event_type=(
                                    ApplicationEvent.EventType.DOCUMENT_REPLACED
                                    if old
                                    else ApplicationEvent.EventType.DOCUMENT_UPLOADED
                                ),
                                message=(
                                    f"Uploaded {required_document.name} "
                                    f"as version {next_version}."
                                ),
                            )

                    messages.success(
                        request,
                        "Both CIN images were received. Verifying the identity now.",
                    )
                    return _verify_civil_certificate(
                        request,
                        service,
                        application,
                    )
        elif request.POST.get("batch_upload") == "1":
            form = DocumentUploadForm()
            saved_count = 0
            errors_found = False
            for required_document in upload_documents:
                field_key = f"doc_{required_document.pk}"
                if field_key not in request.FILES:
                    continue
                single_form = DocumentUploadForm(
                    {"required_document_id": required_document.pk},
                    {"file": request.FILES[field_key]},
                )
                if not single_form.is_valid():
                    errors_found = True
                    for err_list in single_form.errors.values():
                        for err in err_list:
                            form.add_error(None, f"{required_document.name}: {err}")
                    continue

                uploaded_file = single_form.cleaned_data["file"]
                uploaded_file.seek(0)
                digest = hashlib.sha256(uploaded_file.read()).hexdigest()
                uploaded_file.seek(0)

                duplicate = UploadedDocument.objects.filter(
                    application=application,
                    required_document=required_document,
                    is_active=True,
                    sha256=digest,
                ).exists()
                if duplicate:
                    continue

                with transaction.atomic():
                    old = UploadedDocument.objects.select_for_update().filter(
                        application=application,
                        required_document=required_document,
                        is_active=True,
                    ).first()
                    next_version = (
                        UploadedDocument.objects.filter(
                            application=application,
                            required_document=required_document,
                        ).aggregate(Max("version"))["version__max"]
                        or 0
                    ) + 1

                    if old:
                        old.is_active = False
                        old.status = UploadedDocument.Status.REPLACED
                        old.save(update_fields=["is_active", "status"])

                    document = UploadedDocument(
                        application=application,
                        required_document=required_document,
                        file=uploaded_file,
                        original_name=uploaded_file.name[:255],
                        mime_type=uploaded_file.content_type[:127],
                        size_bytes=uploaded_file.size,
                        sha256=digest,
                        version=next_version,
                        is_active=True,
                        status=UploadedDocument.Status.PENDING,
                    )
                    document.save()
                    ApplicationEvent.objects.create(
                        application=application,
                        actor=request.user,
                        event_type=(
                            ApplicationEvent.EventType.DOCUMENT_REPLACED
                            if old
                            else ApplicationEvent.EventType.DOCUMENT_UPLOADED
                        ),
                        message=f"Uploaded {required_document.name} as version {next_version}.",
                    )
                    saved_count += 1

            if not errors_found:
                required_ids = {d.pk for d in upload_documents}
                uploaded_ids = set(
                    application.uploaded_documents.filter(is_active=True).values_list(
                        "required_document_id", flat=True
                    )
                )
                if saved_count == 0 and not required_ids.issubset(uploaded_ids):
                    messages.error(request, "Please select the required documents to upload.")
                    return redirect(
                        f"{reverse('document_upload_service', args=[service.slug])}?application_id={application.pk}"
                    )
                if request.POST.get("auto_verify") == "1" and required_ids.issubset(uploaded_ids):
                    return verification_result(request, service_slug=service.slug)
                if saved_count > 0:
                    messages.success(request, "Documents uploaded successfully.")
                return redirect(
                    f"{reverse('document_upload_service', args=[service.slug])}?application_id={application.pk}"
                )
        else:
            form = DocumentUploadForm(request.POST, request.FILES)
            if form.is_valid():
                required_document = RequiredDocument.objects.filter(
                    pk=form.cleaned_data["required_document_id"],
                    service=service,
                    required=True,
                ).first()
                uploaded_file = form.cleaned_data["file"]

                if required_document is None:
                    form.add_error(
                        "required_document_id",
                        "This document is not required for the selected service.",
                    )
                else:
                    uploaded_file.seek(0)
                    digest = hashlib.sha256(uploaded_file.read()).hexdigest()
                    uploaded_file.seek(0)

                    duplicate = UploadedDocument.objects.filter(
                        application=application,
                        required_document=required_document,
                        is_active=True,
                        sha256=digest,
                    ).exists()
                    if duplicate:
                        form.add_error(
                            "file",
                            "This exact file is already uploaded.",
                        )
                    else:
                        with transaction.atomic():
                            old = UploadedDocument.objects.select_for_update().filter(
                                application=application,
                                required_document=required_document,
                                is_active=True,
                            ).first()
                            next_version = (
                                UploadedDocument.objects.filter(
                                    application=application,
                                    required_document=required_document,
                                ).aggregate(Max("version"))["version__max"]
                                or 0
                            ) + 1

                            if old:
                                old.is_active = False
                                old.status = UploadedDocument.Status.REPLACED
                                old.save(update_fields=["is_active", "status"])

                            document = UploadedDocument(
                                application=application,
                                required_document=required_document,
                                file=uploaded_file,
                                original_name=uploaded_file.name[:255],
                                mime_type=uploaded_file.content_type[:127],
                                size_bytes=uploaded_file.size,
                                sha256=digest,
                                version=next_version,
                                is_active=True,
                                status=UploadedDocument.Status.PENDING,
                            )
                            document.save()

                            ApplicationEvent.objects.create(
                                application=application,
                                actor=request.user,
                                event_type=(
                                    ApplicationEvent.EventType.DOCUMENT_REPLACED
                                    if old
                                    else ApplicationEvent.EventType.DOCUMENT_UPLOADED
                                ),
                                message=(
                                    f"Uploaded {required_document.name} "
                                    f"as version {next_version}."
                                ),
                            )

                        messages.success(
                            request,
                            f"{required_document.name} uploaded successfully.",
                        )
                        return redirect(
                            "document_upload_service",
                            service_slug=service.slug,
                        )
    else:
        form = (
            CINDocumentUploadForm()
            if certificate_service
            else DocumentUploadForm()
        )

    active_uploads = {
        upload.required_document_id: upload
        for upload in application.uploaded_documents.filter(is_active=True)
    }
    upload_sides = []
    if certificate_service:
        upload_sides = [
            {
                "key": "front",
                "label": "Upload CIN front side",
                "field": form["front_file"],
                "document": upload_documents[0],
                "upload": active_uploads.get(upload_documents[0].pk),
            },
            {
                "key": "back",
                "label": "Upload CIN back side",
                "field": form["back_file"],
                "document": upload_documents[1],
                "upload": active_uploads.get(upload_documents[1].pk),
            },
        ]
    certificate_uploads_complete = (
        certificate_service
        and all(side["upload"] is not None for side in upload_sides)
    )

    verification_action = (
        f"{reverse('verification_result_service', args=[service.slug])}"
        f"?application_id={application.pk}"
        if certificate_service
        else f"{reverse('verification_result_service', args=[service.slug])}?application_id={application.pk}"
    )
    public_comments = list(
        application.comments.filter(
            visibility=EmployeeComment.Visibility.PUBLIC
        ).select_related("employee").order_by("-created_at")[:5]
    )
    return render(request, "document_upload.html", {
        "service": service,
        "application": application,
        "form": form,
        "active_uploads": active_uploads,
        "upload_documents": upload_documents,
        "is_certificate_service": certificate_service,
        "upload_sides": upload_sides,
        "certificate_uploads_complete": certificate_uploads_complete,
        "verification_action": verification_action,
        "public_comments": public_comments,
        "max_upload_size_bytes": getattr(
            settings,
            "MAX_UPLOAD_SIZE_BYTES",
            10 * 1024 * 1024,
        ),
    })


def _registry_verification(
    application,
    operation,
    outcome,
    matched_citizen=None,
    subject_citizen=None,
    details=None,
):
    return RegistryVerification.objects.create(
        application=application,
        operation=operation,
        outcome=outcome,
        matched_citizen=matched_citizen,
        subject_citizen=subject_citizen,
        details=details or {},
    )


def _record_cin_document_verification(uploaded, status, message):
    verification = uploaded.verifications.filter(
        provider="simulated-civil-registry",
    ).first()
    if verification is None:
        verification = DocumentVerification.objects.create(
            uploaded_document=uploaded,
            provider="simulated-civil-registry",
            status=status,
            raw_result_reference=(
                f"civil-registry://application/{uploaded.application_id}"
                f"/document/{uploaded.pk}"
            ),
        )
    else:
        verification.status = status
        verification.save(update_fields=["status"])
    VerificationCheck.objects.update_or_create(
        verification=verification,
        check_type="cin_identity",
        defaults={
            "passed": (
                True if status == DocumentVerification.Status.VALID
                else False if status == DocumentVerification.Status.INVALID
                else None
            ),
            "message": message,
        },
    )
    return verification


def _registry_verifications_for(application):
    return application.registry_verifications.select_related(
        "matched_citizen",
        "subject_citizen",
    ).order_by("created_at", "pk")


def _certificate_verification_context(
    service,
    application,
    verifications,
    registry_message="",
    subject_choices=None,
    choice_type=None,
    choice_error="",
    certificate_ready=False,
):
    generated_documents = list(application.generated_documents.all())
    for document in generated_documents:
        try:
            document.file_available = (
                bool(document.file)
                and document.file.storage.exists(document.file.name)
            )
        except (FileNotFoundError, OSError):
            document.file_available = False

    registry_verifications = list(_registry_verifications_for(application))
    latest_identity = next(
        (
            item
            for item in reversed(registry_verifications)
            if item.operation == RegistryVerification.Operation.IDENTITY
        ),
        None,
    )
    failure_reason = (
        latest_identity.details.get("failure_reason", "")
        if latest_identity and latest_identity.details
        else ""
    )

    return {
        "service": service,
        "application": application,
        "is_certificate_service": True,
        "cin_upload_form": CINDocumentUploadForm(),
        "cin_upload_action": (
            f"{reverse('document_upload_service', args=[service.slug])}"
            f"?application_id={application.pk}"
        ),
        "failure_reason": failure_reason,
        "verification_action": (
            f"{reverse('verification_result_service', args=[service.slug])}"
            f"?application_id={application.pk}"
        ),
        "verifications": verifications,
        "registry_verifications": registry_verifications,
        "registry_message": registry_message,
        "subject_choices": subject_choices or [],
        "choice_type": choice_type,
        "choice_error": choice_error,
        "certificate_ready": certificate_ready,
        "generated_documents": generated_documents,
    }


def _certificate_contents(service, subject, record):
    if service.slug == "birth-certificate-extract":
        title = "Birth certificate extract"
        lines = [
            f"Name: {subject.first_name} {subject.last_name}",
            f"Date of birth: {subject.date_of_birth.isoformat()}",
            f"Place of birth: {subject.place_of_birth}",
        ]
    elif service.slug == "death-certificate-extract":
        title = "Death certificate extract"
        lines = [
            f"Name: {subject.first_name} {subject.last_name}",
            f"Date of death: {record.event_date.isoformat()}",
        ]
    else:
        title = "Marriage certificate extract"
        spouse = record.related_citizen
        lines = [
            f"Spouse 1: {record.citizen.first_name} {record.citizen.last_name}",
            f"Spouse 2: {spouse.first_name} {spouse.last_name}",
            f"Date of marriage: {record.event_date.isoformat()}",
        ]

    lines.extend([
        f"Civil status record: {record.reference_number}",
        "Source: simulated civil registry prototype; not an official document.",
    ])
    return (title + "\n\n" + "\n".join(lines) + "\n").encode("utf-8")


def _render_certificate_choice(
    request,
    service,
    application,
    choices,
    choice_type,
    message,
    choice_error="",
):
    return render(
        request,
        "verification_result.html",
        _certificate_verification_context(
            service,
            application,
            [],
            registry_message=message,
            subject_choices=choices,
            choice_type=choice_type,
            choice_error=choice_error,
        ),
        )


def _set_certificate_application_status(
    application,
    status,
    actor,
    message,
):
    old_status = application.status
    application.status = status
    if status in {
        Application.Status.COMPLETED,
        Application.Status.REJECTED,
    }:
        application.decision_at = timezone.now()
        application.save(update_fields=[
            "status",
            "decision_at",
            "updated_at",
        ])
    else:
        application.save(update_fields=["status", "updated_at"])
    ApplicationEvent.objects.create(
        application=application,
        actor=actor,
        event_type=ApplicationEvent.EventType.STATUS_CHANGED,
        old_status=old_status,
        new_status=status,
        message=message,
    )


def _certificate_redirect(route_name, service, application):
    url = reverse(route_name, args=[service.slug])
    return redirect(f"{url}?application_id={application.pk}")


def _upgrade_legacy_birth_certificate(request, service, application):
    if (
        service.slug != "birth-certificate-extract"
        or application.status != Application.Status.COMPLETED
    ):
        return
    document = application.generated_documents.filter(
        document_type=service.name,
        public_reference__isnull=True,
        verification_token__isnull=True,
    ).order_by("-generated_at").first()
    if document is None:
        return

    identity = application.registry_verifications.filter(
        operation=RegistryVerification.Operation.IDENTITY,
        outcome=RegistryVerification.Outcome.VALID,
    ).order_by("-created_at", "-pk").first()
    civil_status = application.registry_verifications.filter(
        operation=RegistryVerification.Operation.CIVIL_STATUS,
        outcome=RegistryVerification.Outcome.VALID,
    ).order_by("-created_at", "-pk").first()
    eligibility = application.registry_verifications.filter(
        operation=RegistryVerification.Operation.ELIGIBILITY,
        outcome=RegistryVerification.Outcome.VALID,
    ).order_by("-created_at", "-pk").first()
    if not identity or not civil_status or not eligibility:
        return
    if eligibility.details.get("service") != service.slug:
        return

    citizen = identity.subject_citizen
    if (
        citizen is None
        or identity.matched_citizen_id is None
        or civil_status.subject_citizen_id != citizen.pk
        or eligibility.subject_citizen_id != citizen.pk
        or civil_status.matched_citizen_id != identity.matched_citizen_id
        or eligibility.matched_citizen_id != identity.matched_citizen_id
    ):
        return

    if identity.matched_citizen_id != citizen.pk:
        relationship = application.registry_verifications.filter(
            operation=RegistryVerification.Operation.FAMILY_RELATIONSHIP,
            outcome=RegistryVerification.Outcome.VALID,
            matched_citizen_id=identity.matched_citizen_id,
            subject_citizen_id=citizen.pk,
        ).exists()
        if not relationship:
            return

    upload_details = identity.details
    expected_uploads = (
        (
            upload_details.get("front_uploaded_document_id"),
            upload_details.get("front_version"),
            CIN_FRONT_DOCUMENT_NAME,
        ),
        (
            upload_details.get("back_uploaded_document_id"),
            upload_details.get("back_version"),
            CIN_BACK_DOCUMENT_NAME,
        ),
    )
    for upload_id, version, expected_name in expected_uploads:
        if upload_id is None or version is None:
            return
        if not application.uploaded_documents.filter(
            pk=upload_id,
            version=version,
            is_active=True,
            required_document__name=expected_name,
        ).exists():
            return

    record = CivilStatusRecord.objects.filter(
        pk=civil_status.details.get("record_id"),
        reference_number=civil_status.details.get("record_reference"),
        record_type=CivilStatusRecord.RecordType.BIRTH,
        status=CivilStatusRecord.Status.REGISTERED,
        citizen=citizen,
    ).first()
    if record is None:
        return

    public_base_url = (
        settings.PUBLIC_BASE_URL
        or request.build_absolute_uri("/").rstrip("/")
    )
    upgrade_legacy_birth_certificate(
        document=document,
        citizen=citizen,
        record=record,
        public_base_url=public_base_url,
    )


def _verify_civil_certificate(request, service, application):
    if request.method != "POST":
        _upgrade_legacy_birth_certificate(request, service, application)
        _, _, step_data = _certificate_step_data(request, service.slug)
        verifications = (
            DocumentVerification.objects
            .filter(
                uploaded_document__application=application,
                uploaded_document__is_active=True,
            )
            .select_related(
                "uploaded_document",
                "uploaded_document__required_document",
            )
            .prefetch_related("checks")
        )
        return render(
            request,
            "verification_result.html",
            _certificate_verification_context(
                service,
                application,
                verifications,
                certificate_ready=step_data["checks_passed"],
            ),
        )

    if application.status == Application.Status.COMPLETED:
        return _certificate_redirect(
            "verification_result_service",
            service,
            application,
        )

    active_uploads = list(application.uploaded_documents.filter(is_active=True))
    uploads_by_name = {
        upload.required_document.name: upload
        for upload in active_uploads
        if upload.required_document.name in CIN_DOCUMENT_NAMES
    }
    if set(uploads_by_name) != CIN_DOCUMENT_NAMES:
        missing_sides = [
            side
            for name, side in (
                (CIN_FRONT_DOCUMENT_NAME, "front"),
                (CIN_BACK_DOCUMENT_NAME, "back"),
            )
            if name not in uploads_by_name
        ]
        missing_message = (
            f" Upload the CIN {', '.join(missing_sides)} side."
            if missing_sides
            else ""
        )
        message = (
            "Both front and back images of the same CIN are required."
            + missing_message
        )
        _set_certificate_application_status(
            application,
            Application.Status.CORRECTION_REQUIRED,
            request.user,
            message,
        )
        Notification.objects.create(
            recipient=request.user,
            application=application,
            notification_type=Notification.NotificationType.CORRECTION_REQUIRED,
            title="Both CIN sides are required",
            body=message,
        )
        messages.error(request, message)
        return _certificate_redirect(
            "document_upload_service",
            service,
            application,
        )

    front_upload = uploads_by_name[CIN_FRONT_DOCUMENT_NAME]
    back_upload = uploads_by_name[CIN_BACK_DOCUMENT_NAME]
    identity_verification = next(
        (
            item
            for item in application.registry_verifications.filter(
                operation=RegistryVerification.Operation.IDENTITY,
            )
            if (
                item.details.get("front_uploaded_document_id")
                == front_upload.pk
                and item.details.get("front_version") == front_upload.version
                and item.details.get("back_uploaded_document_id")
                == back_upload.pk
                and item.details.get("back_version") == back_upload.version
                and item.details.get("cin_extraction_version")
                == CIN_EXTRACTION_VERSION
            )
        ),
        None,
    )

    if identity_verification is None:
        smart_mode = getattr(settings, "VERIFICATION_PROVIDER", "local") == "smart"
        failure_reason = ""
        try:
            cin_candidates = extract_cin_candidates(front_upload, back_upload)
        except CINImageValidationError as exc:
            cin_candidates = set()
            if smart_mode:
                failure_reason = "invalid_template"
                identity_message = (
                    "The uploaded image does not match the official Tunisian "
                    "National ID card (CIN) template. Please upload clear "
                    "photos of your real Tunisian CIN."
                )
                identity_outcome = RegistryVerification.Outcome.INVALID
            else:
                identity_message = str(exc)
                identity_outcome = (
                    RegistryVerification.Outcome.MANUAL_REVIEW
                    if exc.classification == "uncertain"
                    else RegistryVerification.Outcome.INVALID
                )
            matched_citizen = None
        except CINOCRDependencyError as exc:
            cin_candidates = set()
            identity_message = (
                "CIN image validation or OCR is unavailable; manual review "
                f"is required: {exc}"
            )
            identity_outcome = (
                RegistryVerification.Outcome.INVALID
                if smart_mode
                else RegistryVerification.Outcome.MANUAL_REVIEW
            )
            failure_reason = "invalid_template" if smart_mode else ""
            matched_citizen = None
        except ValueError:
            cin_candidates = set()
            if smart_mode:
                failure_reason = "invalid_template"
                identity_message = (
                    "The uploaded image does not match the official Tunisian "
                    "National ID card (CIN) template. Please upload clear "
                    "photos of your real Tunisian CIN."
                )
                identity_outcome = RegistryVerification.Outcome.INVALID
            else:
                identity_message = (
                    "The OCR system could not read one or both CIN images. "
                    "Manual review is required; upload clearer images if requested."
                )
                identity_outcome = RegistryVerification.Outcome.MANUAL_REVIEW
            matched_citizen = None
        else:
            identity_message = ""
            identity_outcome = (
                RegistryVerification.Outcome.INVALID
                if smart_mode
                else RegistryVerification.Outcome.MANUAL_REVIEW
            )
            matched_citizen = None
            if len(cin_candidates) == 1:
                cin_candidate = next(iter(cin_candidates))
                matched_citizen = Citizen.objects.filter(
                    cin=cin_candidate,
                ).first()
                if matched_citizen is None:
                    if smart_mode:
                        failure_reason = "not_in_registry"
                        identity_outcome = RegistryVerification.Outcome.INVALID
                        identity_message = (
                            f"CIN {cin_candidate} is not registered in the Tunisian "
                            "civil registry database (not registered or not a "
                            "resident in Tunisia)."
                        )
                    else:
                        identity_outcome = (
                            RegistryVerification.Outcome.MANUAL_REVIEW
                        )
                        identity_message = (
                            "The detected CIN number is not available in the "
                            "citizen registry. Please contact the administration. "
                            "Your images have been retained for manual review."
                        )
                else:
                    identity_outcome = RegistryVerification.Outcome.VALID
                    identity_message = (
                        "The detected CIN matched a simulated registry "
                        "citizen."
                    )
            elif len(cin_candidates) > 1:
                failure_reason = "invalid_template" if smart_mode else ""
                identity_message = (
                    "Please upload clear photos of your real Tunisian National "
                    "ID card (CIN) so the 8-digit number can be verified."
                    if smart_mode
                    else "OCR found multiple distinct eight-digit candidates; "
                    "manual review is required."
                )
            else:
                failure_reason = "invalid_template" if smart_mode else ""
                identity_message = (
                    "The uploaded image does not match a readable Tunisian "
                    "National ID card (CIN). Please upload clear photos of "
                    "your real Tunisian CIN."
                    if smart_mode
                    else "OCR could not reliably read an eight-digit CIN; "
                    "manual review is required."
                )

        identity_verification = _registry_verification(
            application,
            RegistryVerification.Operation.IDENTITY,
            identity_outcome,
            matched_citizen=matched_citizen,
            details={
                "front_uploaded_document_id": front_upload.pk,
                "front_version": front_upload.version,
                "back_uploaded_document_id": back_upload.pk,
                "back_version": back_upload.version,
                "cin_extraction_version": CIN_EXTRACTION_VERSION,
                "candidate_count": len(cin_candidates),
                "failure_reason": failure_reason,
                "message": identity_message,
            },
        )

    identity_message = identity_verification.details.get(
        "message",
        "CIN identity verification requires manual review.",
    )
    if identity_verification.outcome != RegistryVerification.Outcome.VALID:
        if (
            identity_verification.outcome
            == RegistryVerification.Outcome.MANUAL_REVIEW
        ):
            front_upload.status = UploadedDocument.Status.PENDING
            back_upload.status = UploadedDocument.Status.PENDING
            application_status = Application.Status.MANUAL_REVIEW
            document_status = DocumentVerification.Status.MANUAL_REVIEW
        else:
            front_upload.status = UploadedDocument.Status.INVALID
            back_upload.status = UploadedDocument.Status.INVALID
            application_status = Application.Status.CORRECTION_REQUIRED
            document_status = DocumentVerification.Status.INVALID
        front_upload.save(update_fields=["status"])
        back_upload.save(update_fields=["status"])
        for uploaded_document in (front_upload, back_upload):
            _record_cin_document_verification(
                uploaded_document,
                document_status,
                identity_message,
            )
        if application.status != application_status:
            _set_certificate_application_status(
                application,
                application_status,
                request.user,
                identity_message,
            )
        if application_status == Application.Status.CORRECTION_REQUIRED:
            Notification.objects.create(
                recipient=request.user,
                application=application,
                notification_type=(
                    Notification.NotificationType.CORRECTION_REQUIRED
                ),
                title="CIN identity could not be matched",
                body=identity_message,
            )
        messages.info(request, identity_message)
        return _certificate_redirect(
            "verification_result_service",
            service,
            application,
        )

    for uploaded_document in (front_upload, back_upload):
        uploaded_document.status = UploadedDocument.Status.VALID
        uploaded_document.save(update_fields=["status"])
        if not uploaded_document.verifications.filter(
            provider="simulated-civil-registry",
        ).exists():
            _record_cin_document_verification(
                uploaded_document,
                DocumentVerification.Status.VALID,
                identity_message
                or "CIN identity matched the simulated registry.",
            )
    if application.status != Application.Status.VERIFICATION_PENDING:
        application.status = Application.Status.VERIFICATION_PENDING
        application.save(update_fields=["status", "updated_at"])

    resolution = resolve_certificate_request(
        service.slug,
        identity_verification.matched_citizen,
        selected_subject_id=request.POST.get("subject_id"),
        selected_record_id=request.POST.get("record_id"),
    )
    if resolution.status == "choose":
        return _render_certificate_choice(
            request,
            service,
            application,
            resolution.choices or [],
            resolution.choice_type,
            resolution.message,
            choice_error=(
                resolution.message
                if request.POST.get("subject_id")
                or request.POST.get("record_id")
                else ""
            ),
        )

    identity_verification.subject_citizen = resolution.subject_citizen
    identity_verification.save(update_fields=["subject_citizen"])
    if resolution.status == "invalid":
        if resolution.family_relationship_valid is not None:
            _registry_verification(
                application,
                RegistryVerification.Operation.FAMILY_RELATIONSHIP,
                (
                    RegistryVerification.Outcome.VALID
                    if resolution.family_relationship_valid
                    else RegistryVerification.Outcome.INVALID
                ),
                matched_citizen=resolution.matched_citizen,
                subject_citizen=resolution.subject_citizen,
                details={"message": resolution.message},
            )
        if resolution.civil_status_valid is not None:
            _registry_verification(
                application,
                RegistryVerification.Operation.CIVIL_STATUS,
                (
                    RegistryVerification.Outcome.VALID
                    if resolution.civil_status_valid
                    else RegistryVerification.Outcome.INVALID
                ),
                matched_citizen=resolution.matched_citizen,
                subject_citizen=resolution.subject_citizen,
                details={"message": resolution.message},
            )
        _registry_verification(
            application,
            RegistryVerification.Operation.ELIGIBILITY,
            RegistryVerification.Outcome.INVALID,
            matched_citizen=resolution.matched_citizen,
            subject_citizen=resolution.subject_citizen,
            details={"message": resolution.message},
        )
        _set_certificate_application_status(
            application,
            Application.Status.REJECTED,
            request.user,
            resolution.message,
        )
        messages.error(request, resolution.message)
        return _certificate_redirect(
            "verification_result_service",
            service,
            application,
        )

    if resolution.family_relationship_valid is not None:
        _registry_verification(
            application,
            RegistryVerification.Operation.FAMILY_RELATIONSHIP,
            (
                RegistryVerification.Outcome.VALID
                if resolution.family_relationship_valid
                else RegistryVerification.Outcome.INVALID
            ),
            matched_citizen=resolution.matched_citizen,
            subject_citizen=resolution.subject_citizen,
            details={
                "relationship": resolution.relationship_type,
            },
        )
    if resolution.civil_status_valid:
        _registry_verification(
            application,
            RegistryVerification.Operation.CIVIL_STATUS,
            RegistryVerification.Outcome.VALID,
            matched_citizen=resolution.matched_citizen,
            subject_citizen=resolution.subject_citizen,
            details={
                "record_id": resolution.record.pk,
                "record_reference": resolution.record.reference_number,
                "record_type": resolution.record.record_type,
            },
        )
    _registry_verification(
        application,
        RegistryVerification.Operation.ELIGIBILITY,
        RegistryVerification.Outcome.VALID,
        matched_citizen=resolution.matched_citizen,
        subject_citizen=resolution.subject_citizen,
        details={
            "service": service.slug,
            "relationship": resolution.relationship_type,
        },
    )
    public_base_url = (
        settings.PUBLIC_BASE_URL
        or request.build_absolute_uri("/").rstrip("/")
    )
    if service.slug == "birth-certificate-extract":
        create_or_reuse_birth_certificate(
            application=application,
            citizen=resolution.subject_citizen,
            record=resolution.record,
            document_type=service.name,
            public_base_url=public_base_url,
        )
    elif service.slug == "death-certificate-extract":
        create_or_reuse_civil_certificate(
            application=application,
            citizen=resolution.subject_citizen,
            record=resolution.record,
            document_type=service.name,
            public_base_url=public_base_url,
        )
    else:
        import secrets
        from uuid import uuid4

        reference = f"EBAL-MC-{timezone.localdate().year}-{uuid4().hex[:12].upper()}"
        GeneratedDocument.objects.create(
            application=application,
            citizen=resolution.subject_citizen,
            civil_status_record=resolution.record,
            file=ContentFile(
                _certificate_contents(
                    service,
                    resolution.subject_citizen,
                    resolution.record,
                ),
                name=f"{service.slug}-{application.reference_number}.txt",
            ),
            document_type=service.name,
            public_reference=reference,
            verification_token=secrets.token_urlsafe(32),
            delivery_status=GeneratedDocument.DeliveryStatus.AVAILABLE,
        )
    _set_certificate_application_status(
        application,
        Application.Status.COMPLETED,
        request.user,
        "Registry eligibility passed and a simulated certificate was generated.",
    )
    notify_citizen(
        recipient=request.user,
        notification_type=Notification.NotificationType.COMPLETED,
        title=f"Your {service.name} is ready",
        body=(
            f"Verification passed for request {application.reference_number}. "
            f"Your {service.name} is ready for review and download."
        ),
        application=application,
        action_url=(
            f"{reverse('application_review_service', args=[service.slug])}"
            f"?application_id={application.pk}"
        ),
    )
    messages.success(request, "The certificate was generated from the simulated registry.")
    return _certificate_redirect(
        "verification_result_service",
        service,
        application,
    )


def verification_result(request, service_slug=None):
    if service_slug is None:
        return render(request, "verification_result.html", {"service": None})

    service = MunicipalService.objects.filter(
        slug=service_slug,
        is_active=True,
    ).first()
    if service is None:
        raise Http404("Municipal service not found")

    requested_application_id = (
        request.POST.get("application_id")
        or request.GET.get("application_id")
    )
    applications = Application.objects.filter(
        applicant=request.user,
        service=service,
    )
    if requested_application_id:
        application = applications.filter(pk=requested_application_id).first()
        if application is None:
            raise Http404("Application not found.")
    else:
        application = applications.order_by("-created_at").first()
    if application is None:
        return redirect("document_upload_service", service_slug=service_slug)

    if is_certificate_service(service):
        return _verify_civil_certificate(
            request,
            service,
            application,
        )

    if request.method == "POST":
        required_documents = list(
            service.required_documents.filter(required=True)
        )
        active_uploads = {
            upload.required_document_id: upload
            for upload in application.uploaded_documents.filter(is_active=True)
        }
        missing = [
            document.name
            for document in required_documents
            if document.id not in active_uploads
        ]
        if missing:
            application.status = Application.Status.CORRECTION_REQUIRED
            application.save(update_fields=["status", "updated_at"])
            Notification.objects.create(
                recipient=request.user,
                application=application,
                notification_type=Notification.NotificationType.CORRECTION_REQUIRED,
                title="Required documents missing",
                body="Missing documents: " + ", ".join(missing),
            )
            messages.error(
                request,
                "Upload all required documents before verification.",
            )
            return redirect(
                "document_upload_service",
                service_slug=service_slug,
            )

        application.status = Application.Status.VERIFICATION_PENDING
        application.save(update_fields=["status", "updated_at"])
        provider = get_verification_provider()
        overall_invalid = []
        needs_manual_review = []
        doc_contexts = []
        verifications_by_doc_pk = {}

        for uploaded in active_uploads.values():
            uploaded.status = UploadedDocument.Status.CHECKING
            uploaded.save(update_fields=["status"])
            result = provider.verify(uploaded, application)
            verification = DocumentVerification.objects.create(
                uploaded_document=uploaded,
                provider=provider.provider_name,
                score=result.score,
                status=result.status,
                raw_result_reference=result.provider_reference,
                checked_at=timezone.now(),
            )
            verifications_by_doc_pk[uploaded.pk] = (uploaded, verification)
            for check in result.checks:
                VerificationCheck.objects.create(
                    verification=verification,
                    check_type=check["check_type"],
                    passed=check["passed"],
                    score=check["score"],
                    message=check["message"],
                )

            if result.meta:
                doc_contexts.append({
                    "uploaded": uploaded,
                    **result.meta,
                })

            if result.status == "valid":
                uploaded.status = UploadedDocument.Status.VALID
            elif result.status in {"invalid", "incomplete"}:
                uploaded.status = UploadedDocument.Status.INVALID
                overall_invalid.append(
                    f"{uploaded.required_document.name}: {result.status}"
                )
            else:
                uploaded.status = UploadedDocument.Status.PENDING
                needs_manual_review.append(
                    uploaded.required_document.name
                )
            uploaded.save(update_fields=["status"])

        # Cross-document & Tunisian civil-registry business-rule integrity checks
        provider_key = (
            getattr(settings, "VERIFICATION_PROVIDER", "local") or "local"
        ).strip().lower()
        if provider_key in {"smart", "ai", "enhanced", "2step"}:
            from .i18n import get_language

            rule_violations = evaluate_dossier_business_rules(
                application,
                doc_contexts,
                lang=get_language(request),
            )
            for violation in rule_violations:
                target_pk = violation.get("uploaded_pk")
                if target_pk not in verifications_by_doc_pk and verifications_by_doc_pk:
                    target_pk = next(iter(verifications_by_doc_pk.keys()))
                if target_pk in verifications_by_doc_pk:
                    target_uploaded, target_verif = verifications_by_doc_pk[target_pk]
                    VerificationCheck.objects.create(
                        verification=target_verif,
                        check_type="business_rule_control",
                        passed=False,
                        score=0.0,
                        message=violation["message"],
                    )
                    if target_verif.status != DocumentVerification.Status.INVALID:
                        target_verif.status = DocumentVerification.Status.INVALID
                        target_verif.score = min(float(target_verif.score or 0.0), 25.0)
                        target_verif.save(update_fields=["status", "score"])
                    if target_uploaded.status != UploadedDocument.Status.INVALID:
                        target_uploaded.status = UploadedDocument.Status.INVALID
                        target_uploaded.save(update_fields=["status"])
                overall_invalid.append(violation["message"])

        if overall_invalid:
            application.status = Application.Status.CORRECTION_REQUIRED
            application.save(update_fields=["status", "updated_at"])
            Notification.objects.create(
                recipient=request.user,
                application=application,
                notification_type=Notification.NotificationType.CORRECTION_REQUIRED,
                title="Document correction required",
                body="Please correct: " + "; ".join(overall_invalid),
            )
            ApplicationEvent.objects.create(
                application=application,
                actor=request.user,
                event_type=ApplicationEvent.EventType.CORRECTION_REQUESTED,
                old_status=Application.Status.VERIFICATION_PENDING,
                new_status=Application.Status.CORRECTION_REQUIRED,
                message="Verification found documents requiring correction.",
            )
        elif (
            not needs_manual_review
            and service.processing_type
            == MunicipalService.ProcessingType.AUTOMATIC
        ):
            application.status = Application.Status.COMPLETED
            application.decision_at = timezone.now()
            application.save(update_fields=["status", "decision_at", "updated_at"])
            ApplicationEvent.objects.create(
                application=application,
                actor=request.user,
                event_type=ApplicationEvent.EventType.STATUS_CHANGED,
                old_status=Application.Status.VERIFICATION_PENDING,
                new_status=Application.Status.COMPLETED,
                message="Automatic service routed to document generation.",
            )
            public_base_url = (
                settings.PUBLIC_BASE_URL
                or request.build_absolute_uri("/").rstrip("/")
            )
            generated_doc = create_or_reuse_decision_document(
                application=application,
                approving_employee=None,
                public_base_url=public_base_url,
                is_automatic=True,
            )
            notify_citizen(
                recipient=request.user,
                notification_type=Notification.NotificationType.COMPLETED,
                title=f"Your {service.name} is ready",
                body=(
                    f"Automatic verification succeeded for {application.reference_number}. "
                    f"Your document ({generated_doc.public_reference}) is ready to download."
                ),
                application=application,
                action_url=reverse("citizen_application_detail", args=[application.pk]),
                extra_context={"generated_document": generated_doc},
            )
        else:
            application.status = Application.Status.MANUAL_REVIEW
            application.save(update_fields=["status", "updated_at"])
            ApplicationEvent.objects.create(
                application=application,
                actor=request.user,
                event_type=ApplicationEvent.EventType.STATUS_CHANGED,
                old_status=Application.Status.VERIFICATION_PENDING,
                new_status=Application.Status.MANUAL_REVIEW,
                message=(
                    "Documents routed to employee manual review because "
                    "template-based verification is not configured."
                    if needs_manual_review
                    else "Validated documents routed to employee manual review."
                ),
            )

        return redirect(
            f"{reverse('verification_result_service', args=[service_slug])}?application_id={application.pk}"
        )

    # Keep ONLY the latest verification record per active uploaded document
    latest_verifications = []
    seen_doc_ids = set()
    for verif in (
        DocumentVerification.objects
        .filter(
            uploaded_document__application=application,
            uploaded_document__is_active=True,
        )
        .select_related(
            "uploaded_document",
            "uploaded_document__required_document",
        )
        .prefetch_related("checks")
        .order_by("-checked_at", "-pk")
    ):
        if verif.uploaded_document_id not in seen_doc_ids:
            seen_doc_ids.add(verif.uploaded_document_id)
            latest_verifications.append(verif)
    latest_verifications.sort(
        key=lambda v: v.uploaded_document.required_document.position
    )
    generated_documents = list(
        application.generated_documents.filter(revoked_at__isnull=True)
    )
    for gdoc in generated_documents:
        try:
            gdoc.file_available = bool(gdoc.file) and gdoc.file.storage.exists(gdoc.file.name)
        except (FileNotFoundError, OSError):
            gdoc.file_available = False

    return render(request, "verification_result.html", {
        "service": service,
        "application": application,
        "verifications": latest_verifications,
        "generated_documents": generated_documents,
    })


def _certificate_step_data(request, service_slug):
    service = MunicipalService.objects.filter(
        slug=service_slug,
        is_active=True,
    ).first()
    if service is None:
        raise Http404("Municipal service not found.")
    if not is_certificate_service(service):
        return service, None, None

    application_id = (
        request.POST.get("application_id")
        or request.GET.get("application_id")
    )
    if not application_id:
        raise Http404("Application not found.")
    application = get_citizen_application_or_404(
        user=request.user,
        application_id=application_id,
    )
    if application.service_id != service.pk:
        raise Http404("Application not found.")

    registry_checks = {}
    for operation in (
        RegistryVerification.Operation.IDENTITY,
        RegistryVerification.Operation.CIVIL_STATUS,
        RegistryVerification.Operation.ELIGIBILITY,
    ):
        registry_checks[operation] = application.registry_verifications.filter(
            operation=operation,
        ).order_by("-created_at", "-pk").first()

    document = application.generated_documents.filter(
        revoked_at__isnull=True,
        delivery_status=GeneratedDocument.DeliveryStatus.AVAILABLE,
    ).order_by("-generated_at", "-pk").first()
    file_available = False
    if document and document.file:
        try:
            file_available = document.file.storage.exists(document.file.name)
        except (FileNotFoundError, OSError):
            file_available = False

    identity = registry_checks[
        RegistryVerification.Operation.IDENTITY
    ]
    civil_status = registry_checks[
        RegistryVerification.Operation.CIVIL_STATUS
    ]
    eligibility = registry_checks[
        RegistryVerification.Operation.ELIGIBILITY
    ]
    record = None
    if civil_status and civil_status.details.get("record_id"):
        record = CivilStatusRecord.objects.filter(
            pk=civil_status.details["record_id"],
            reference_number=civil_status.details.get("record_reference"),
            status=CivilStatusRecord.Status.REGISTERED,
        ).first()
    checks_passed = all(
        check is not None
        and check.outcome == RegistryVerification.Outcome.VALID
        for check in (identity, civil_status, eligibility)
    )
    if (
        checks_passed
        and identity.matched_citizen_id != eligibility.matched_citizen_id
    ):
        checks_passed = False
    if (
        checks_passed
        and (
            civil_status.subject_citizen_id
            != eligibility.subject_citizen_id
            or civil_status.matched_citizen_id
            != eligibility.matched_citizen_id
        )
    ):
        checks_passed = False
    if document is None or not file_available:
        checks_passed = False
    if application.status != Application.Status.COMPLETED:
        checks_passed = False

    if service.slug == "birth-certificate-extract":
        checks_passed = checks_passed and bool(
            document
            and record
            and record.record_type == CivilStatusRecord.RecordType.BIRTH
            and document.citizen_id == eligibility.subject_citizen_id
            and document.civil_status_record_id == record.pk
        )
    elif document and document.civil_status_record_id:
        checks_passed = checks_passed and (
            document.civil_status_record_id == getattr(record, "pk", None)
        )

    return service, application, {
        "registry_checks": registry_checks,
        "document": document,
        "file_available": file_available,
        "checks_passed": checks_passed,
        "citizen": eligibility.subject_citizen if eligibility else None,
        "civil_status_record": record,
        "birth_record": (
            record
            if record
            and record.record_type == CivilStatusRecord.RecordType.BIRTH
            else None
        ),
    }


def application_review(request, service_slug=None):
    if service_slug is None:
        return render(
            request,
            "application_review.html",
            {"service": None},
        )

    service, application, step_data = _certificate_step_data(
        request,
        service_slug,
    )
    if application is None:
        return render(
            request,
            "application_review.html",
            {"service": service},
        )
    if not step_data["checks_passed"]:
        return _certificate_redirect(
            "verification_result_service",
            service,
            application,
        )

    uploaded_documents = application.uploaded_documents.filter(
        is_active=True,
    ).select_related("required_document")
    return render(
        request,
        "application_review.html",
        {
            "service": service,
            "application": application,
            "uploaded_documents": uploaded_documents,
            **step_data,
        },
    )


def application_complete(request, service_slug=None):
    if service_slug is None:
        return render(
            request,
            "application_complete.html",
            {"service": None},
        )

    service = MunicipalService.objects.filter(
        slug=service_slug,
        is_active=True,
    ).first()
    if service is None:
        raise Http404("Municipal service not found.")

    if not is_certificate_service(service):
        application_id = (
            request.POST.get("application_id")
            or request.GET.get("application_id")
        )
        if application_id:
            application = get_citizen_application_or_404(
                user=request.user,
                application_id=application_id,
            )
            if application.service_id != service.pk:
                raise Http404("Application not found.")
        else:
            application = (
                Application.objects.filter(
                    applicant=request.user,
                    service=service,
                    status=Application.Status.COMPLETED,
                )
                .order_by("-updated_at", "-pk")
                .first()
            )
        if application is None:
            return render(
                request,
                "application_complete.html",
                {"service": service},
            )
        document = (
            application.generated_documents.filter(
                revoked_at__isnull=True,
                delivery_status=GeneratedDocument.DeliveryStatus.AVAILABLE,
            )
            .order_by("-generated_at", "-pk")
            .first()
        )
        file_available = False
        if document and document.file:
            try:
                file_available = document.file.storage.exists(document.file.name)
            except (FileNotFoundError, OSError):
                file_available = False
        if (
            application.status != Application.Status.COMPLETED
            or document is None
            or not file_available
        ):
            return redirect("citizen_application_detail", application_id=application.pk)
        return render(
            request,
            "application_complete.html",
            {
                "service": service,
                "application": application,
                "document": document,
                "file_available": file_available,
                "checks_passed": True,
                "citizen": None,
                "is_certificate_service": False,
            },
        )

    service, application, step_data = _certificate_step_data(
        request,
        service_slug,
    )
    if application is None:
        return render(
            request,
            "application_complete.html",
            {"service": service},
        )
    if not step_data["checks_passed"]:
        return _certificate_redirect(
            "verification_result_service",
            service,
            application,
        )
    if request.method == "POST":
        return redirect(
            f"{reverse('application_complete_service', args=[service.slug])}"
            f"?application_id={application.pk}&reviewed=1"
        )
    if request.GET.get("reviewed") != "1":
        return redirect(
            f"{reverse('application_review_service', args=[service.slug])}"
            f"?application_id={application.pk}"
        )

    return render(
        request,
        "application_complete.html",
        {
            "service": service,
            "application": application,
            "is_certificate_service": True,
            **step_data,
        },
    )




def register(request):

    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = CitizenRegistrationForm(request.POST)

        if form.is_valid():

            try:
                with transaction.atomic():

                    user = form.save(commit=False)

                    user.is_staff = False
                    user.is_superuser = False

                    user.save()

                    Profile.objects.create(
                        user=user,
                        phone=form.cleaned_data.get("phone", ""),
                        cin=form.cleaned_data.get("cin", ""),
                        role=Profile.Role.CITIZEN,
                    )

            except IntegrityError:
                if User.objects.filter(
                    email__iexact=form.cleaned_data["email"]
                ).exists():
                    form.add_error(
                        "email",
                        "An account with this email already exists."
                    )
                else:
                    raise

            else:
                send_welcome_email(user)
                messages.success(
                    request,
                    "Your account has been created successfully. "
                    "You can now log in."
                )

                return redirect("login")

    else:
        form = CitizenRegistrationForm()

    return render(
        request,
        "register.html",
        {"form": form},
    )




def login_view(request):

    if request.user.is_authenticated:
        return redirect("dashboard")

    from .i18n import get_language
    lang = get_language(request)

    if request.method == "POST":

        form = EmailLoginForm(
            request=request,
            data=request.POST,
            lang=lang,
        )

        if form.is_valid():

            user = form.get_user()

            auth_login(request, user)

            next_url = request.POST.get("next") or request.GET.get("next")
            if next_url and url_has_allowed_host_and_scheme(
                url=next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_url)

            if is_employee_or_admin(user):
                return redirect("employee_dashboard")

            return redirect("dashboard")

    else:
        form = EmailLoginForm(request=request, lang=lang)

    return render(
        request,
        "login.html",
        {"form": form},
    )



@require_POST
def logout_view(request):

    auth_logout(request)

    messages.success(
        request,
        "You have been logged out successfully."
    )

    return redirect("login")



@login_required(login_url="login")
def citizen_application_detail(request, application_id):

    application = get_citizen_application_or_404(
        user=request.user,
        application_id=application_id,
    )

    uploaded_documents = list(
        application.uploaded_documents.select_related("required_document")
        .prefetch_related("verifications__checks")
        .order_by("required_document__position", "-version")
    )
    active_documents = [doc for doc in uploaded_documents if doc.is_active]
    verifications = list(
        DocumentVerification.objects.filter(
            uploaded_document__application=application,
            uploaded_document__is_active=True,
        )
        .select_related(
            "uploaded_document",
            "uploaded_document__required_document",
        )
        .prefetch_related("checks")
        .order_by("-checked_at")
    )
    registry_verifications = list(
        application.registry_verifications.select_related(
            "matched_citizen",
            "subject_citizen",
        ).order_by("created_at", "pk")
    )
    events = list(
        application.events.select_related("actor").order_by("created_at", "pk")
    )
    public_comments = list(
        application.comments.filter(
            visibility=EmployeeComment.Visibility.PUBLIC,
        )
        .select_related("employee")
        .order_by("created_at", "pk")
    )
    generated_documents = list(
        application.generated_documents.filter(revoked_at__isnull=True)
    )
    from .workflows import order_submitted_fields

    submitted_fields = order_submitted_fields(
        application.service,
        [
            f
            for f in application.fields.all()
            if f.field_name not in {"municipality", "purpose"} and (f.value or "").strip()
        ],
    )

    can_upload_docs = application.status in {
        Application.Status.DRAFT,
        Application.Status.DOCUMENTS_PENDING,
        Application.Status.CORRECTION_REQUIRED,
    }
    can_cancel = can_transition(
        application.status,
        Application.Status.CANCELLED,
    )
    additional_docs_instruction = ""
    additional_docs_in_person = False
    if application.status == Application.Status.ADDITIONAL_DOCUMENTS_REQUIRED:
        latest_req_event = (
            application.events.filter(
                event_type=ApplicationEvent.EventType.ADDITIONAL_DOCUMENTS
            )
            .order_by("-created_at", "-pk")
            .first()
        )
        if latest_req_event and latest_req_event.message:
            raw_msg = latest_req_event.message.strip()
            if raw_msg.startswith("[IN_PERSON]"):
                additional_docs_in_person = True
                additional_docs_instruction = raw_msg[len("[IN_PERSON]"):].strip()
            else:
                additional_docs_instruction = raw_msg

    return render(
        request,
        "application_detail.html",
        {
            "application": application,
            "active_documents": active_documents,
            "uploaded_documents": uploaded_documents,
            "verifications": verifications,
            "registry_verifications": registry_verifications,
            "events": events,
            "public_comments": public_comments,
            "generated_documents": generated_documents,
            "submitted_fields": submitted_fields,
            "can_upload_docs": can_upload_docs,
            "can_cancel": can_cancel,
            "additional_docs_instruction": additional_docs_instruction,
            "additional_docs_in_person": additional_docs_in_person,
        },
    )


@login_required(login_url="login")
def citizen_application_detail_default(request):
    latest = (
        Application.objects.filter(applicant=request.user)
        .order_by("-updated_at", "-pk")
        .first()
    )
    if latest is not None:
        return redirect("citizen_application_detail", application_id=latest.pk)
    return render(request, "application_detail.html", {"application": None})


@login_required(login_url="login")
def marriage_certificate_pdf_download(request, document_id):
    document = GeneratedDocument.objects.filter(
        pk=document_id,
        application__applicant=request.user,
        revoked_at__isnull=True,
        civil_status_record__record_type=CivilStatusRecord.RecordType.MARRIAGE,
    ).select_related("civil_status_record", "civil_status_record__citizen", "civil_status_record__related_citizen").first()
    if document is None:
        raise Http404("Marriage certificate not found.")
    public_base_url = (
        settings.PUBLIC_BASE_URL
        or request.build_absolute_uri("/").rstrip("/")
    )
    token = document.verification_token or str(document.pk)
    verification_url = f"{public_base_url}{reverse('public_certificate_verification', args=[token])}"
    reference = document.public_reference or f"EBAL-MC-{document.pk}"
    pdf_bytes = render_marriage_certificate_pdf(
        document.civil_status_record,
        verification_url,
        reference,
    )
    import io
    return FileResponse(
        io.BytesIO(pdf_bytes),
        as_attachment=True,
        filename=f"{reference}.pdf",
        content_type="application/pdf",
    )


@login_required(login_url="login")
def citizen_document_preview(request, document_id):
    document = get_citizen_document_or_404(
        user=request.user,
        document_id=document_id,
    )
    if not document.file or document.required_document.name not in CIN_DOCUMENT_NAMES:
        raise Http404("CIN image preview not found.")

    content_type = (
        "image/jpeg"
        if document.original_name.lower().endswith((".jpg", ".jpeg"))
        else "image/png"
        if document.original_name.lower().endswith(".png")
        else ""
    )
    if content_type not in {"image/jpeg", "image/png"}:
        raise Http404("Unsupported CIN image type.")
    return FileResponse(
        document.file.open("rb"),
        as_attachment=False,
        filename=document.original_name,
        content_type=content_type,
    )


@login_required(login_url="login")
def citizen_document_download(request, document_id):
    document = get_citizen_document_or_404(
        user=request.user,
        document_id=document_id,
    )

    if not document.file:
        raise Http404("Document file not found.")

    return FileResponse(
        document.file.open("rb"),
        as_attachment=True,
        filename=document.original_name,
        content_type=document.mime_type or "application/octet-stream",
    )


@login_required(login_url="login")
def generated_certificate_download(request, document_id):
    document = GeneratedDocument.objects.filter(
        pk=document_id,
        application__applicant=request.user,
    ).first()
    if document is None:
        raise Http404("Generated certificate not found.")
    if document.revoked_at is not None:
        raise Http404("Generated certificate has been revoked.")
    if not document.file:
        raise Http404("Generated certificate file is unavailable.")
    try:
        certificate_file = document.file.open("rb")
    except (FileNotFoundError, OSError) as exc:
        raise Http404("Generated certificate file is unavailable.") from exc
    return FileResponse(
        certificate_file,
        as_attachment=True,
        filename=Path(document.file.name).name,
        content_type="application/pdf"
        if document.file.name.lower().endswith(".pdf")
        else "application/octet-stream",
    )


def public_certificate_verification(request, token):
    document = GeneratedDocument.objects.filter(
        verification_token=token,
    ).first()
    if document is None:
        status = "UNAVAILABLE"
    elif document.revoked_at is not None:
        status = "REVOKED"
    else:
        try:
            file_available = (
                bool(document.file)
                and document.file.storage.exists(document.file.name)
            )
        except (FileNotFoundError, OSError):
            file_available = False
        status = (
            "VALID"
            if (
                document.delivery_status
                == GeneratedDocument.DeliveryStatus.AVAILABLE
                and file_available
            )
            else "UNAVAILABLE"
        )

    return render(
        request,
        "certificate_verification.html",
        {
            "status": status,
            "document": document,
            "prototype_notice": (
                "This is a simulated E-Baladiya prototype document. "
                "It is not an official Tunisian government certificate."
            ),
        },
    )
