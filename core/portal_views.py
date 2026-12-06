from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import IntegrityError, connection, transaction
from django.db.models import Count, Q
from django.db.models.deletion import ProtectedError
from django.http import FileResponse, Http404, HttpResponse, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.http import require_POST

from .access import (
    get_citizen_application_or_404,
    get_employee_application_or_404,
    get_employee_document_or_404,
    get_employee_generated_document_or_404,
    is_administrator,
)
from .analytics import build_analytics_summary, export_applications_csv
from .forms import (
    EmployeeAdditionalDocsForm,
    EmployeeApproveForm,
    EmployeeCommentForm,
    EmployeeRejectForm,
    ProfileUpdateForm,
)
from .i18n import (
    PROCESSING_TYPE_TRANSLATIONS,
    SESSION_LANGUAGE_KEY,
    SUPPORTED_LANGUAGES,
    get_language,
)
from .models import (
    Application,
    ApplicationEvent,
    Citizen,
    DocumentVerification,
    EmployeeComment,
    FamilyRelationship,
    GeneratedDocument,
    MunicipalService,
    Notification,
    Profile,
    User,
)
from .notifications import (
    mark_all_notifications_read,
    mark_notification_read,
)
from .permissions import administrator_required, employee_required
from .workflows import (
    InvalidStatusTransitionError,
    add_employee_comment,
    approve_application,
    assign_application,
    cancel_citizen_application,
    is_employee_actionable,
    reject_application,
    request_additional_documents,
)


def _public_base_url(request):
    return (
        getattr(settings, "PUBLIC_BASE_URL", "")
        or request.build_absolute_uri("/").rstrip("/")
    )


# ==============================================================================
# 1. PLATFORM UTILITIES (LANGUAGE SWITCHER & HEALTH CHECK)
# ==============================================================================


@require_POST
def set_language_view(request):
    lang = (request.POST.get("language") or "en").strip().lower()
    if lang in SUPPORTED_LANGUAGES:
        request.session[SESSION_LANGUAGE_KEY] = lang

    next_url = request.POST.get("next") or request.META.get("HTTP_REFERER") or "/"
    if not url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        next_url = reverse("home")
    return redirect(next_url)


def health_check(request):
    db_ok = True
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        db_ok = False

    status_code = 200 if db_ok else 503
    return JsonResponse(
        {
            "status": "ok" if db_ok else "degraded",
            "service": "e-baladiya",
            "database": "connected" if db_ok else "error",
        },
        status=status_code,
    )


# ==============================================================================
# 2. CITIZEN NOTIFICATIONS, PROFILE, FULL REQUEST LIST & CANCEL
# ==============================================================================


@login_required(login_url="login")
def citizen_notifications(request):
    filter_mode = request.GET.get("filter", "all")
    qs = Notification.objects.filter(recipient=request.user).select_related(
        "application",
        "application__service",
    )
    if filter_mode == "unread":
        qs = qs.filter(is_read=False)

    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "notifications.html",
        {
            "page_obj": page_obj,
            "notifications": page_obj.object_list,
            "filter_mode": filter_mode,
        },
    )


@login_required(login_url="login")
@require_POST
def mark_notification_read_view(request, notification_id):
    mark_notification_read(request.user, notification_id)
    next_url = request.POST.get("next") or reverse("citizen_notifications")
    if not url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        next_url = reverse("citizen_notifications")
    return redirect(next_url)


@login_required(login_url="login")
@require_POST
def mark_all_notifications_read_view(request):
    count = mark_all_notifications_read(request.user)
    if count:
        messages.success(request, f"Marked {count} notification(s) as read.")
    return redirect("citizen_notifications")


@login_required(login_url="login")
def citizen_profile(request):
    profile, _ = Profile.objects.get_or_create(
        user=request.user,
        defaults={"role": Profile.Role.CITIZEN},
    )
    lang = get_language(request)
    if request.method == "POST":
        form = ProfileUpdateForm(request.POST, lang=lang)
        if form.is_valid():
            request.user.first_name = form.cleaned_data["first_name"].strip()
            request.user.last_name = form.cleaned_data["last_name"].strip()
            request.user.save(update_fields=["first_name", "last_name"])

            profile.phone = form.cleaned_data["phone"].strip()
            profile.cin = form.cleaned_data["cin"].strip()
            profile.municipality = form.cleaned_data["municipality"].strip()
            profile.address = form.cleaned_data["address"].strip()
            profile.save(update_fields=["phone", "cin", "municipality", "address"])

            messages.success(request, "Your profile has been updated.")
            return redirect("citizen_profile")
    else:
        form = ProfileUpdateForm(
            initial={
                "first_name": request.user.first_name,
                "last_name": request.user.last_name,
                "phone": profile.phone,
                "cin": profile.cin,
                "municipality": profile.municipality,
                "address": profile.address,
            },
            lang=lang,
        )

    return render(
        request,
        "profile.html",
        {
            "form": form,
            "profile": profile,
        },
    )


@login_required(login_url="login")
def citizen_requests_list(request):
    status_filter = request.GET.get("status", "").strip()
    search = request.GET.get("q", "").strip()

    qs = (
        Application.objects.filter(applicant=request.user)
        .select_related("service")
        .order_by("-updated_at", "-pk")
    )
    if status_filter:
        qs = qs.filter(status=status_filter)
    if search:
        qs = qs.filter(
            Q(reference_number__icontains=search)
            | Q(service__name__icontains=search)
        )

    paginator = Paginator(qs, 12)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "citizen_requests.html",
        {
            "page_obj": page_obj,
            "applications": page_obj.object_list,
            "status_filter": status_filter,
            "search_query": search,
            "status_choices": Application.Status.choices,
        },
    )


@login_required(login_url="login")
@require_POST
def citizen_application_cancel(request, application_id):
    application = get_citizen_application_or_404(request.user, application_id)
    try:
        cancel_citizen_application(application, request.user)
        messages.success(
            request,
            f"Request {application.reference_number} has been cancelled.",
        )
    except InvalidStatusTransitionError as exc:
        messages.error(request, str(exc))
    return redirect("citizen_application_detail", application_id=application.pk)


@login_required(login_url="login")
@require_POST
def citizen_request_agent_review(request, application_id):
    """Allow a citizen whose automatic verification failed to opt in to municipal agent review (max 24h)."""
    application = get_citizen_application_or_404(
        user=request.user,
        application_id=application_id,
    )
    allowed_statuses = {
        Application.Status.CORRECTION_REQUIRED,
        Application.Status.DOCUMENTS_PENDING,
        Application.Status.VERIFICATION_PENDING,
    }
    if application.status not in allowed_statuses:
        messages.info(
            request,
            "This request cannot be transferred to manual review in its current state.",
        )
    else:
        old_status = application.status
        application.status = Application.Status.MANUAL_REVIEW
        application.save(update_fields=["status", "updated_at"])
        ApplicationEvent.objects.create(
            application=application,
            actor=request.user,
            event_type=ApplicationEvent.EventType.STATUS_CHANGED,
            old_status=old_status,
            new_status=Application.Status.MANUAL_REVIEW,
            message="Citizen requested manual verification by a municipal agent (max 24 hours).",
        )
        messages.success(
            request,
            "Your dossier has been sent to a municipal agent for manual verification (max 24 hours).",
        )
    return redirect(
        f"{reverse('verification_result_service', args=[application.service.slug])}?application_id={application.pk}"
    )


# ==============================================================================
# 3. EMPLOYEE ADMINISTRATION PORTAL & DECISION WORKFLOWS
# ==============================================================================


def _filtered_employee_applications(request):
    qs = (
        Application.objects.select_related(
            "service",
            "applicant",
            "applicant__profile",
            "assigned_employee",
        )
        .prefetch_related("uploaded_documents__verifications")
        .order_by("-updated_at", "-pk")
    )

    status_filter = request.GET.get("status", "").strip()
    service_slug = request.GET.get("service", "").strip()
    assigned_filter = request.GET.get("assigned", "").strip()
    verification_filter = request.GET.get("verification", "").strip()
    date_range = request.GET.get("range", "").strip()
    search_query = request.GET.get("q", "").strip()

    if status_filter and status_filter != "all":
        qs = qs.filter(status=status_filter)
    if service_slug:
        qs = qs.filter(service__slug=service_slug)
    if assigned_filter == "me":
        qs = qs.filter(assigned_employee=request.user)
    elif assigned_filter == "unassigned":
        qs = qs.filter(assigned_employee__isnull=True)
    if verification_filter:
        qs = qs.filter(
            uploaded_documents__is_active=True,
            uploaded_documents__verifications__status=verification_filter,
        ).distinct()
    if date_range in {"7", "30", "90"}:
        cutoff = timezone.now() - timedelta(days=int(date_range))
        qs = qs.filter(created_at__gte=cutoff)
    if search_query:
        qs = qs.filter(
            Q(reference_number__icontains=search_query)
            | Q(applicant__email__icontains=search_query)
            | Q(applicant__first_name__icontains=search_query)
            | Q(applicant__last_name__icontains=search_query)
            | Q(service__name__icontains=search_query)
        )

    return qs, {
        "status": status_filter or "all",
        "service": service_slug,
        "assigned": assigned_filter,
        "verification": verification_filter,
        "range": date_range,
        "q": search_query,
    }


def _attach_verification_summary(applications):
    for app in applications:
        statuses = []
        scores = []
        for doc in app.uploaded_documents.all():
            if not doc.is_active:
                continue
            latest = doc.verifications.first()
            if latest:
                statuses.append(latest.status)
                if latest.score is not None:
                    scores.append(float(latest.score))

        if not statuses:
            app.verification_label = "Not checked yet"
            app.verification_tone = "muted"
        elif any(s in {"invalid", "incomplete"} for s in statuses):
            app.verification_label = "Issue detected"
            app.verification_tone = "danger"
        elif all(s == "valid" for s in statuses):
            avg = f" {round(sum(scores) / len(scores))}%" if scores else ""
            app.verification_label = f"Verified{avg}"
            app.verification_tone = "ok"
        else:
            avg = f" {round(sum(scores) / len(scores))}%" if scores else ""
            app.verification_label = f"Manual check{avg}"
            app.verification_tone = "pending"


@employee_required
def employee_dashboard(request):
    today = timezone.localdate()
    metrics = Application.objects.aggregate(
        awaiting_review=Count(
            "pk",
            filter=Q(status=Application.Status.MANUAL_REVIEW),
        ),
        additional_docs=Count(
            "pk",
            filter=Q(
                status__in=[
                    Application.Status.ADDITIONAL_DOCUMENTS_REQUIRED,
                    Application.Status.CORRECTION_REQUIRED,
                ]
            ),
        ),
        processed_today=Count(
            "pk",
            filter=Q(decision_at__date=today),
        ),
        total_requests=Count("pk"),
    )

    qs, filters = _filtered_employee_applications(request)
    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get("page"))
    page_apps = list(page_obj.object_list)
    _attach_verification_summary(page_apps)

    services = MunicipalService.objects.filter(is_active=True).order_by("name")

    return render(
        request,
        "employee_dashboard.html",
        {
            **metrics,
            "applications": page_apps,
            "page_obj": page_obj,
            "filters": filters,
            "services": services,
            "today_display": timezone.localtime(),
            "active_nav": "requests" if request.GET.get("status") else "overview",
        },
    )


@employee_required
def employee_application_detail_default(request):
    candidate = (
        Application.objects.filter(status=Application.Status.MANUAL_REVIEW)
        .order_by("-updated_at", "-pk")
        .first()
        or Application.objects.order_by("-updated_at", "-pk").first()
    )
    if candidate is not None:
        return redirect(
            "employee_application_detail_id",
            application_id=candidate.pk,
        )
    return render(
        request,
        "employee_application_detail.html",
        {
            "application": None,
            "active_nav": "requests",
        },
    )


@employee_required
def employee_application_detail(request, application_id):
    application = get_employee_application_or_404(request.user, application_id)

    uploaded_documents = list(
        application.uploaded_documents.select_related("required_document")
        .prefetch_related("verifications__checks")
        .order_by("required_document__position", "-version")
    )
    active_documents = [doc for doc in uploaded_documents if doc.is_active]
    archived_documents = [doc for doc in uploaded_documents if not doc.is_active]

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
    comments = list(
        application.comments.select_related("employee").order_by("created_at", "pk")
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
    generated_documents = list(application.generated_documents.all())

    has_verification_warnings = any(
        v.status != DocumentVerification.Status.VALID for v in verifications
    ) or not verifications

    required_count = application.service.required_documents.filter(required=True).count()
    missing_docs_count = max(0, required_count - len(active_documents))

    return render(
        request,
        "employee_application_detail.html",
        {
            "application": application,
            "active_documents": active_documents,
            "archived_documents": archived_documents,
            "verifications": verifications,
            "registry_verifications": registry_verifications,
            "events": events,
            "comments": comments,
            "submitted_fields": submitted_fields,
            "generated_documents": generated_documents,
            "actionable": is_employee_actionable(application),
            "has_verification_warnings": has_verification_warnings,
            "missing_docs_count": missing_docs_count,
            "comment_form": EmployeeCommentForm(lang=get_language(request)),
            "additional_docs_form": EmployeeAdditionalDocsForm(lang=get_language(request)),
            "approve_form": EmployeeApproveForm(lang=get_language(request)),
            "reject_form": EmployeeRejectForm(lang=get_language(request)),
            "active_nav": "requests",
        },
    )


@employee_required
@require_POST
def employee_application_assign(request, application_id):
    application = get_employee_application_or_404(request.user, application_id)
    assign_application(application, request.user, actor=request.user)
    messages.success(
        request,
        f"Request {application.reference_number} is now assigned to you.",
    )
    return redirect("employee_application_detail_id", application_id=application.pk)


@employee_required
@require_POST
def employee_application_comment(request, application_id):
    application = get_employee_application_or_404(request.user, application_id)
    form = EmployeeCommentForm(request.POST)
    if form.is_valid():
        add_employee_comment(
            application=application,
            employee=request.user,
            text=form.cleaned_data["text"],
            visibility=form.cleaned_data["visibility"],
        )
        messages.success(request, "Comment added successfully.")
    else:
        messages.error(request, "Please enter a valid comment.")
    return redirect("employee_application_detail_id", application_id=application.pk)


@employee_required
@require_POST
def employee_application_request_docs(request, application_id):
    application = get_employee_application_or_404(request.user, application_id)
    form = EmployeeAdditionalDocsForm(request.POST)
    if not form.is_valid():
        messages.error(
            request,
            "Please provide an explanation of the required additional documents.",
        )
        return redirect("employee_application_detail_id", application_id=application.pk)

    delivery_mode = form.cleaned_data.get("delivery_mode") or "online_upload"
    reason_text = form.cleaned_data["reason"].strip()
    if delivery_mode == "in_person":
        reason_text = f"[IN_PERSON] {reason_text}"

    try:
        request_additional_documents(
            application=application,
            employee=request.user,
            reason=reason_text,
        )
        messages.success(
            request,
            f"Citizen notified to provide additional documents for {application.reference_number}.",
        )
    except (InvalidStatusTransitionError, ValueError) as exc:
        messages.error(request, str(exc))
    return redirect("employee_application_detail_id", application_id=application.pk)


@login_required(login_url="login")
@require_POST
def citizen_upload_supplementary_document(request, application_id):
    """Allow a citizen to upload an extra supplementary document requested by a municipal agent without redoing Step 2."""
    import hashlib
    from django.db.models import Max
    from .models import RequiredDocument, UploadedDocument

    application = get_citizen_application_or_404(
        user=request.user,
        application_id=application_id,
    )
    uploaded_file = request.FILES.get("supplementary_file")
    if not uploaded_file:
        messages.error(request, "Please select a supplementary file to upload.")
        return redirect("citizen_application_detail", application_id=application.pk)

    ext = Path(uploaded_file.name).suffix.lower()
    if ext not in {".pdf", ".jpg", ".jpeg", ".png"}:
        messages.error(request, "Only PDF, JPG, JPEG, and PNG files are allowed.")
        return redirect("citizen_application_detail", application_id=application.pk)

    limit = getattr(settings, "MAX_UPLOAD_SIZE_BYTES", 10 * 1024 * 1024)
    if uploaded_file.size <= 0 or uploaded_file.size > limit:
        messages.error(request, "Invalid file size.")
        return redirect("citizen_application_detail", application_id=application.pk)

    uploaded_file.seek(0)
    raw = uploaded_file.read()
    digest = hashlib.sha256(raw).hexdigest()
    uploaded_file.seek(0)

    supp_slot, _ = RequiredDocument.objects.get_or_create(
        service=application.service,
        name="Supplementary document (agent request)",
        defaults={
            "description": "Additional document requested by the municipal agent.",
            "accepted_file_types": "PDF, JPG, PNG",
            "required": False,
            "position": 99,
        },
    )
    next_version = (
        UploadedDocument.objects.filter(
            application=application,
            required_document=supp_slot,
        ).aggregate(Max("version"))["version__max"]
        or 0
    ) + 1

    UploadedDocument.objects.create(
        application=application,
        required_document=supp_slot,
        file=uploaded_file,
        original_name=uploaded_file.name[:255],
        mime_type=(uploaded_file.content_type or "application/octet-stream")[:127],
        size_bytes=uploaded_file.size,
        sha256=digest,
        version=next_version,
        is_active=True,
        status=UploadedDocument.Status.PENDING,
    )
    old_status = application.status
    application.status = Application.Status.MANUAL_REVIEW
    application.save(update_fields=["status", "updated_at"])
    ApplicationEvent.objects.create(
        application=application,
        actor=request.user,
        event_type=ApplicationEvent.EventType.DOCUMENT_UPLOADED,
        old_status=old_status,
        new_status=Application.Status.MANUAL_REVIEW,
        message="Supplementary document submitted for municipal agent review.",
    )
    messages.success(
        request,
        "Supplementary document sent to the municipal agent for review.",
    )
    return redirect("citizen_application_detail", application_id=application.pk)


@employee_required
@require_POST
def employee_application_approve(request, application_id):
    application = get_employee_application_or_404(request.user, application_id)
    form = EmployeeApproveForm(request.POST, request.FILES)
    if not form.is_valid():
        for err in form.errors.values():
            messages.error(request, " ".join(err))
        return redirect("employee_application_detail_id", application_id=application.pk)

    try:
        _, generated_doc = approve_application(
            application=application,
            employee=request.user,
            note=form.cleaned_data.get("note", ""),
            uploaded_final_file=form.cleaned_data.get("final_pdf"),
            public_base_url=_public_base_url(request),
        )
        messages.success(
            request,
            f"Request {application.reference_number} approved. "
            f"Final document {generated_doc.public_reference} generated and citizen notified.",
        )
    except (InvalidStatusTransitionError, ValueError) as exc:
        messages.error(request, str(exc))
    return redirect("employee_application_detail_id", application_id=application.pk)


@employee_required
@require_POST
def employee_application_reject(request, application_id):
    application = get_employee_application_or_404(request.user, application_id)
    form = EmployeeRejectForm(request.POST)
    if not form.is_valid():
        messages.error(request, "A rejection reason is mandatory.")
        return redirect("employee_application_detail_id", application_id=application.pk)

    try:
        reject_application(
            application=application,
            employee=request.user,
            reason=form.cleaned_data["reason"],
        )
        messages.success(
            request,
            f"Request {application.reference_number} rejected and citizen notified.",
        )
    except (InvalidStatusTransitionError, ValueError) as exc:
        messages.error(request, str(exc))
    return redirect("employee_application_detail_id", application_id=application.pk)


@employee_required
def employee_document_download(request, document_id):
    document = get_employee_document_or_404(request.user, document_id)
    if not document.file:
        raise Http404("Document file not found.")
    try:
        handle = document.file.open("rb")
    except (FileNotFoundError, OSError) as exc:
        raise Http404("Document file unavailable.") from exc
    return FileResponse(
        handle,
        as_attachment=True,
        filename=document.original_name,
        content_type=document.mime_type or "application/octet-stream",
    )


@employee_required
@xframe_options_sameorigin
def employee_document_preview(request, document_id):
    document = get_employee_document_or_404(request.user, document_id)
    if not document.file:
        raise Http404("Document file not found.")

    lower = document.original_name.lower()
    if lower.endswith((".jpg", ".jpeg")):
        content_type = "image/jpeg"
    elif lower.endswith(".png"):
        content_type = "image/png"
    elif lower.endswith(".pdf"):
        content_type = "application/pdf"
    else:
        raise Http404("Preview not supported for this file format.")

    try:
        handle = document.file.open("rb")
    except (FileNotFoundError, OSError) as exc:
        raise Http404("Document file unavailable.") from exc

    return FileResponse(
        handle,
        as_attachment=False,
        filename=document.original_name,
        content_type=content_type,
    )


@employee_required
def employee_generated_document_download(request, document_id):
    document = get_employee_generated_document_or_404(request.user, document_id)
    if not document.file:
        raise Http404("Generated document unavailable.")
    try:
        handle = document.file.open("rb")
    except (FileNotFoundError, OSError) as exc:
        raise Http404("Generated document unavailable.") from exc
    return FileResponse(
        handle,
        as_attachment=True,
        filename=Path(document.file.name).name,
        content_type="application/pdf"
        if document.file.name.lower().endswith(".pdf")
        else "application/octet-stream",
    )


# ==============================================================================
# 4. EMPLOYEE DIRECTORY VIEWS (CITIZENS & ISSUED DOCUMENTS)
# ==============================================================================


@employee_required
def employee_citizens_directory(request):
    from .business_rules import (
        display_citizen_name,
        doc_type_label,
        get_active_living_spouse,
        get_citizen_age,
        get_citizen_death_record,
        get_registered_marriages,
        normalize_name,
        parse_any_date,
    )
    from .models import CivilStatusRecord
    from .municipal_registry import (
        MUNICIPAL_DOCUMENT_REGISTRY,
        get_arabic_citizen_profile,
    )

    lang = get_language(request)
    search = request.GET.get("q", "").strip()
    tab = request.GET.get("tab", "registry")

    if request.method == "POST":
        if not is_administrator(request.user):
            return HttpResponseForbidden("Administrator access required.")

        action = (request.POST.get("action") or "").strip()
        next_tab = (request.POST.get("next_tab") or tab or "registry").strip()

        if action == "create_citizen":
            first_name = (request.POST.get("first_name") or "").strip()[:100]
            last_name = (request.POST.get("last_name") or "").strip()[:100]
            raw_cin = (request.POST.get("cin") or "").strip()
            cin_val = raw_cin if raw_cin else None
            gender = (request.POST.get("gender") or "").strip()
            dob = parse_any_date(request.POST.get("date_of_birth") or "")
            pob = (request.POST.get("place_of_birth") or "تونس").strip()[:120]
            occupation = (request.POST.get("occupation") or "").strip()[:120]

            if not first_name or not last_name or dob is None:
                messages.error(request, "First name, last name, and valid birth date are required.")
            elif cin_val is not None and (not cin_val.isdigit() or len(cin_val) != 8):
                messages.error(request, "CIN must be exactly 8 digits (or leave empty for minors).")
            elif cin_val is not None and Citizen.objects.filter(cin=cin_val).exists():
                messages.error(request, "A citizen with this CIN already exists in the civil registry.")
            else:
                try:
                    with transaction.atomic():
                        citizen_obj = Citizen.objects.create(
                            cin=cin_val,
                            first_name=first_name,
                            last_name=last_name,
                            gender=gender if gender in {"male", "female"} else "",
                            date_of_birth=dob,
                            place_of_birth=pob,
                            occupation=occupation,
                        )
                        CivilStatusRecord.objects.create(
                            record_type=CivilStatusRecord.RecordType.BIRTH,
                            citizen=citizen_obj,
                            event_date=dob,
                            reference_number=f"ADMIN-BIRTH-{citizen_obj.pk:04d}",
                            status=CivilStatusRecord.Status.REGISTERED,
                        )
                    messages.success(request, f"Citizen '{first_name} {last_name}' added to the civil registry.")
                except (ValidationError, IntegrityError) as exc:
                    messages.error(request, f"Could not add citizen: {exc}")

        elif action == "update_citizen":
            citizen_obj = get_object_or_404(Citizen, pk=request.POST.get("citizen_id"))
            first_name = (request.POST.get("first_name") or "").strip()[:100]
            last_name = (request.POST.get("last_name") or "").strip()[:100]
            raw_cin = (request.POST.get("cin") or "").strip()
            cin_val = raw_cin if raw_cin else None
            gender = (request.POST.get("gender") or "").strip()
            dob = parse_any_date(request.POST.get("date_of_birth") or "")
            pob = (request.POST.get("place_of_birth") or "").strip()[:120]
            occupation = (request.POST.get("occupation") or "").strip()[:120]
            vital_status = (request.POST.get("vital_status") or "alive").strip()
            death_date = parse_any_date(request.POST.get("death_date") or "")

            if not first_name or not last_name or dob is None:
                messages.error(request, "First name, last name, and valid birth date are required.")
            elif cin_val is not None and (not cin_val.isdigit() or len(cin_val) != 8):
                messages.error(request, "CIN must be exactly 8 digits (or leave empty for minors).")
            elif cin_val is not None and Citizen.objects.filter(cin=cin_val).exclude(pk=citizen_obj.pk).exists():
                messages.error(request, "Another citizen with this CIN already exists.")
            else:
                try:
                    with transaction.atomic():
                        citizen_obj.cin = cin_val
                        citizen_obj.first_name = first_name
                        citizen_obj.last_name = last_name
                        citizen_obj.gender = gender if gender in {"male", "female"} else ""
                        citizen_obj.date_of_birth = dob
                        citizen_obj.place_of_birth = pob or citizen_obj.place_of_birth
                        citizen_obj.occupation = occupation
                        citizen_obj.save()

                        # Keep registered birth record event_date in sync with citizen DOB
                        CivilStatusRecord.objects.filter(
                            citizen=citizen_obj,
                            record_type=CivilStatusRecord.RecordType.BIRTH,
                        ).update(event_date=dob)

                        if vital_status == "deceased":
                            existing_death = CivilStatusRecord.objects.filter(
                                citizen=citizen_obj,
                                record_type=CivilStatusRecord.RecordType.DEATH,
                            ).first()
                            ev_date = death_date or timezone.localdate()
                            if existing_death:
                                existing_death.event_date = ev_date
                                existing_death.status = CivilStatusRecord.Status.REGISTERED
                                existing_death.save(update_fields=["event_date", "status"])
                            else:
                                CivilStatusRecord.objects.create(
                                    record_type=CivilStatusRecord.RecordType.DEATH,
                                    citizen=citizen_obj,
                                    event_date=ev_date,
                                    reference_number=f"ADMIN-DEATH-{citizen_obj.pk:04d}",
                                    status=CivilStatusRecord.Status.REGISTERED,
                                )
                        else:
                            death_recs = list(
                                CivilStatusRecord.objects.filter(
                                    citizen=citizen_obj,
                                    record_type=CivilStatusRecord.RecordType.DEATH,
                                )
                            )
                            for dr in death_recs:
                                if GeneratedDocument.objects.filter(civil_status_record=dr).exists():
                                    if dr.status != CivilStatusRecord.Status.VOID:
                                        dr.status = CivilStatusRecord.Status.VOID
                                        dr.save(update_fields=["status"])
                                else:
                                    dr.delete()

                    messages.success(request, f"Citizen '{first_name} {last_name}' updated in database.")
                except (ValidationError, IntegrityError, ProtectedError) as exc:
                    messages.error(request, f"Could not update citizen: {exc}")

        elif action == "delete_citizen":
            citizen_obj = get_object_or_404(Citizen, pk=request.POST.get("citizen_id"))
            full = f"{citizen_obj.first_name} {citizen_obj.last_name}".strip()
            has_issued_certs = GeneratedDocument.objects.filter(
                Q(citizen=citizen_obj)
                | Q(civil_status_record__citizen=citizen_obj)
                | Q(civil_status_record__related_citizen=citizen_obj)
            ).exists()
            if has_issued_certs:
                messages.error(
                    request,
                    f"Cannot delete '{full}' because official municipal certificates were already issued for this citizen.",
                )
            else:
                try:
                    with transaction.atomic():
                        CivilStatusRecord.objects.filter(
                            Q(citizen=citizen_obj) | Q(related_citizen=citizen_obj)
                        ).delete()
                        FamilyRelationship.objects.filter(
                            Q(person=citizen_obj) | Q(related_person=citizen_obj)
                        ).delete()
                        citizen_obj.delete()
                    messages.success(request, f"Citizen '{full}' deleted from database.")
                except ProtectedError:
                    messages.error(
                        request,
                        f"Cannot delete '{full}' because it is still referenced by protected municipal records.",
                    )

        elif action == "create_civil_record":
            rec_type = (request.POST.get("record_type") or "").strip()
            citizen_id = request.POST.get("citizen_id")
            related_id = request.POST.get("related_citizen_id") or None
            ev_date = parse_any_date(request.POST.get("event_date") or "") or timezone.localdate()
            ref_num = (request.POST.get("reference_number") or "").strip()[:40]

            valid_types = {
                CivilStatusRecord.RecordType.BIRTH,
                CivilStatusRecord.RecordType.MARRIAGE,
                CivilStatusRecord.RecordType.DEATH,
            }
            if rec_type not in valid_types or not citizen_id:
                messages.error(request, "Please select a valid record type and citizen.")
            else:
                citizen_obj = get_object_or_404(Citizen, pk=citizen_id)
                related_obj = Citizen.objects.filter(pk=related_id).first() if related_id else None
                if rec_type == CivilStatusRecord.RecordType.BIRTH:
                    ev_date = citizen_obj.date_of_birth
                if not ref_num:
                    ref_num = f"ADMIN-{rec_type.upper()}-{citizen_obj.pk:04d}-{CivilStatusRecord.objects.count() + 1}"[:40]
                if CivilStatusRecord.objects.filter(reference_number=ref_num).exists():
                    messages.error(request, "A civil status record with this reference number already exists.")
                else:
                    try:
                        with transaction.atomic():
                            if rec_type == CivilStatusRecord.RecordType.MARRIAGE and related_obj and related_obj.pk != citizen_obj.pk:
                                p1, p2 = (
                                    (citizen_obj, related_obj)
                                    if citizen_obj.pk < related_obj.pk
                                    else (related_obj, citizen_obj)
                                )
                                FamilyRelationship.objects.get_or_create(
                                    person=p1,
                                    related_person=p2,
                                    defaults={"relationship_type": FamilyRelationship.RelationshipType.SPOUSE},
                                )
                            CivilStatusRecord.objects.create(
                                record_type=rec_type,
                                citizen=citizen_obj,
                                related_citizen=related_obj if rec_type == CivilStatusRecord.RecordType.MARRIAGE else None,
                                event_date=ev_date,
                                reference_number=ref_num,
                                status=CivilStatusRecord.Status.REGISTERED,
                            )
                        messages.success(request, f"Civil status record '{ref_num}' added to database.")
                    except (ValidationError, IntegrityError) as exc:
                        messages.error(request, f"Could not add civil status record: {exc}")

        elif action == "delete_civil_record":
            rec_obj = get_object_or_404(CivilStatusRecord, pk=request.POST.get("record_id"))
            ref = rec_obj.reference_number
            try:
                rec_obj.delete()
                messages.success(request, f"Civil status record '{ref}' deleted from database.")
            except ProtectedError:
                messages.error(
                    request,
                    f"Cannot delete record '{ref}' because an official certificate was issued from it.",
                )

        elif action == "update_account":
            target_user = get_object_or_404(User, pk=request.POST.get("user_id"))
            email = (request.POST.get("email") or "").strip().lower()
            first_name = (request.POST.get("first_name") or "").strip()[:150]
            last_name = (request.POST.get("last_name") or "").strip()[:150]
            cin = (request.POST.get("cin") or "").strip()[:30]
            phone = (request.POST.get("phone") or "").strip()[:20]
            new_role = (request.POST.get("role") or "").strip()
            is_active_flag = request.POST.get("is_active") == "1"
            new_password = request.POST.get("new_password") or ""

            if not email or "@" not in email:
                messages.error(request, "Please enter a valid email address.")
            elif User.objects.filter(email__iexact=email).exclude(pk=target_user.pk).exists():
                messages.error(request, "Another account already uses this email address.")
            elif target_user.pk == request.user.pk and new_role and new_role != Profile.Role.ADMINISTRATOR:
                messages.error(request, "You cannot demote your own administrator account.")
            elif target_user.pk == request.user.pk and not is_active_flag:
                messages.error(request, "You cannot deactivate your own account.")
            else:
                target_user.email = email
                target_user.first_name = first_name
                target_user.last_name = last_name
                target_user.is_active = is_active_flag
                if new_password and len(new_password) >= 8:
                    target_user.set_password(new_password)
                target_user.save()
                profile, _ = Profile.objects.get_or_create(user=target_user)
                if new_role in {Profile.Role.CITIZEN, Profile.Role.EMPLOYEE, Profile.Role.ADMINISTRATOR}:
                    profile.role = new_role
                profile.cin = cin
                profile.phone = phone
                profile.save()
                messages.success(request, f"Account {target_user.email} updated in database.")

        elif action == "delete_account":
            target_user = get_object_or_404(User, pk=request.POST.get("user_id"))
            if target_user.pk == request.user.pk:
                messages.error(request, "You cannot delete your own account.")
            else:
                em = target_user.email
                try:
                    target_user.delete()
                    messages.success(request, f"Account {em} deleted from database.")
                except ProtectedError:
                    target_user.is_active = False
                    target_user.save(update_fields=["is_active"])
                    messages.warning(
                        request,
                        f"Account {em} has existing applications/audit history and was deactivated instead of permanently deleted.",
                    )

        return redirect(f"{reverse('employee_citizens_directory')}?tab={next_tab}")

    accounts_qs = (
        User.objects.select_related("profile")
        .annotate(request_count=Count("submitted_applications"))
        .order_by("-date_joined")
    )
    if search:
        accounts_qs = accounts_qs.filter(
            Q(email__icontains=search)
            | Q(first_name__icontains=search)
            | Q(last_name__icontains=search)
            | Q(profile__cin__icontains=search)
        )

    citizen_rows, doc_rows = _build_verification_database_rows(lang=lang, search=search)

    accounts_page = Paginator(accounts_qs, 25).get_page(request.GET.get("page"))
    registry_page = Paginator(citizen_rows, 50).get_page(request.GET.get("rpage"))

    civil_records_db = (
        CivilStatusRecord.objects.filter(status=CivilStatusRecord.Status.REGISTERED)
        .select_related("citizen", "related_citizen")
        .order_by("-pk")[:100]
    )
    all_citizens_list = Citizen.objects.all().order_by("first_name", "last_name")
    role_labels = {
        "citizen": {"en": "Citizen", "fr": "Citoyen", "ar": "مواطن"},
        "employee": {"en": "Employee", "fr": "Agent municipal", "ar": "عون بلدي"},
        "administrator": {"en": "Administrator", "fr": "Administrateur", "ar": "مدير النظام"},
    }
    localized_role_choices = [
        (code, role_labels.get(code, {}).get(lang, label))
        for code, label in Profile.Role.choices
    ]

    return render(
        request,
        "employee_citizens.html",
        {
            "accounts_page": accounts_page,
            "registry_page": registry_page,
            "citizen_rows_count": len(citizen_rows),
            "doc_rows": doc_rows,
            "doc_rows_count": len(doc_rows),
            "civil_records_db": civil_records_db,
            "all_citizens_list": all_citizens_list,
            "role_choices": localized_role_choices,
            "today_iso": timezone.localdate().isoformat(),
            "search_query": search,
            "tab": tab,
            "active_nav": "citizens",
        },
    )


def _build_verification_database_rows(lang="en", search=""):
    from .business_rules import (
        display_citizen_name,
        doc_type_label,
        get_active_living_spouse,
        get_citizen_age,
        get_citizen_death_record,
        get_registered_marriages,
        normalize_name,
    )
    from .models import CivilStatusRecord, FamilyRelationship
    from .municipal_registry import (
        MUNICIPAL_DOCUMENT_REGISTRY,
        get_arabic_citizen_profile,
    )

    # Index municipal supporting documents by CIN
    docs_by_cin = {}
    doc_rows = []
    norm_q = normalize_name(search) if search else ""
    raw_q = search.lower()

    for ref, rec in MUNICIPAL_DOCUMENT_REGISTRY.items():
        cins = list(rec.get("cins") or ([rec["cin"]] if rec.get("cin") else []))
        for c in cins:
            docs_by_cin.setdefault(c, []).append(ref)
        extra_parts = [
            rec.get("parcel", ""),
            rec.get("company", ""),
            rec.get("address", ""),
        ]
        extra_str = " · ".join(p for p in extra_parts if p)
        row = {
            "reference": ref,
            "doc_type": rec.get("doc_type", ""),
            "doc_type_label": doc_type_label(rec.get("doc_type", ""), lang),
            "cins": ", ".join(cins),
            "holder": rec.get("holder", ""),
            "issuer": rec.get("issuer", ""),
            "details": extra_str,
            "status": rec.get("status", "VALID"),
        }
        if not search or (
            raw_q in ref.lower()
            or raw_q in row["cins"].lower()
            or raw_q in row["doc_type"].lower()
            or (norm_q and norm_q in normalize_name(f"{row['holder']} {row['issuer']} {row['details']} {row['doc_type_label']}"))
        ):
            doc_rows.append(row)

    # Preload family relationships & civil records
    parent_types = {
        FamilyRelationship.RelationshipType.FATHER,
        FamilyRelationship.RelationshipType.MOTHER,
    }
    parents_by_child = {}
    children_by_parent = {}
    for rel in FamilyRelationship.objects.filter(
        relationship_type__in=parent_types
    ).select_related("person", "related_person"):
        parents_by_child.setdefault(rel.related_person_id, []).append(rel.person)
        children_by_parent.setdefault(rel.person_id, []).append(rel.related_person)

    records_by_citizen = {}
    for rec in (
        CivilStatusRecord.objects.filter(status=CivilStatusRecord.Status.REGISTERED)
        .select_related("citizen", "related_citizen")
        .order_by("record_type", "pk")
    ):
        records_by_citizen.setdefault(rec.citizen_id, []).append(rec)
        if rec.related_citizen_id and rec.related_citizen_id != rec.citizen_id:
            records_by_citizen.setdefault(rec.related_citizen_id, []).append(rec)

    citizen_rows = []
    for c in Citizen.objects.all().order_by("pk"):
        ar = get_arabic_citizen_profile(c)
        ar_name = f"{ar['first_name_ar']} {ar['last_name_ar']}".strip() if ar.get("first_name_ar") else ""
        latin_name = f"{c.first_name} {c.last_name}".strip()
        age = get_citizen_age(c)
        death_rec = get_citizen_death_record(c)
        is_alive = death_rec is None
        marriages = list(get_registered_marriages(c))
        living_spouse = get_active_living_spouse(c)

        if living_spouse is not None:
            spouse_name = display_citizen_name(living_spouse, lang)
            marital_code = "married"
            marital_label = (
                f"متزوّج(ة) — {spouse_name}" if lang == "ar"
                else f"Marié(e) — {spouse_name}" if lang == "fr"
                else f"Married — {spouse_name}"
            )
        elif marriages:
            other = marriages[0].related_citizen if marriages[0].citizen_id == c.pk else marriages[0].citizen
            spouse_name = display_citizen_name(other, lang) if other else ""
            marital_code = "widowed"
            marital_label = (
                f"أرمل(ة) — {spouse_name}" if lang == "ar"
                else f"Veuf/Veuve — {spouse_name}" if lang == "fr"
                else f"Widowed — {spouse_name}"
            )
        else:
            spouse_name = ""
            marital_code = "single"
            marital_label = (
                "أعزب / عزباء" if lang == "ar"
                else "Célibataire" if lang == "fr"
                else "Single"
            )

        parents_names = [display_citizen_name(p, lang) for p in parents_by_child.get(c.pk, [])]
        children_names = [display_citizen_name(ch, lang) for ch in children_by_parent.get(c.pk, [])]
        civil_refs = [f"{r.reference_number} ({r.record_type})" for r in records_by_citizen.get(c.pk, [])]
        linked_docs = docs_by_cin.get(c.cin or "", [])

        gender_label = (
            ("ذكر" if c.gender == "male" else "أنثى" if c.gender == "female" else "—")
            if lang == "ar"
            else ("Masculin" if c.gender == "male" else "Féminin" if c.gender == "female" else "—")
            if lang == "fr"
            else (c.get_gender_display() or "—")
        )

        row = {
            "id": c.pk,
            "cin": c.cin or "",
            "raw_first_name": c.first_name or "",
            "raw_last_name": c.last_name or "",
            "raw_pob": c.place_of_birth or "",
            "raw_occupation": c.occupation or "",
            "dob_iso": c.date_of_birth.isoformat() if c.date_of_birth else "",
            "death_date_iso": death_rec.event_date.isoformat() if (death_rec and death_rec.event_date) else "",
            "arabic_name": ar_name,
            "latin_name": latin_name,
            "display_name": ar_name if (lang == "ar" and ar_name) else latin_name,
            "gender": c.gender or "",
            "gender_label": gender_label,
            "date_of_birth": c.date_of_birth,
            "age": age,
            "is_minor": (age is not None and age < 18),
            "place_of_birth": ar.get("pob_ar", c.place_of_birth) if lang == "ar" else c.place_of_birth,
            "address": ar.get("address_ar", ""),
            "profession": ar.get("profession_ar", c.occupation) if lang == "ar" else c.occupation,
            "is_alive": is_alive,
            "death_date": death_rec.event_date if death_rec else None,
            "marital_code": marital_code,
            "marital_label": marital_label,
            "spouse_name": spouse_name,
            "parents": parents_names,
            "children": children_names,
            "civil_records": civil_refs,
            "document_refs": linked_docs,
        }

        if not search or (
            raw_q in (c.cin or "").lower()
            or raw_q in latin_name.lower()
            or raw_q in " ".join(linked_docs).lower()
            or raw_q in " ".join(civil_refs).lower()
            or (norm_q and norm_q in normalize_name(f"{ar_name} {latin_name} {row['place_of_birth']} {spouse_name}"))
        ):
            citizen_rows.append(row)

    return citizen_rows, doc_rows


@employee_required
def employee_database_export_csv(request):
    import csv
    import io

    lang = get_language(request)
    citizen_rows, doc_rows = _build_verification_database_rows(lang=lang)
    buf = io.StringIO()
    # UTF-8 BOM so Microsoft Excel renders Arabic cleanly without encoding issues
    buf.write("\ufeff")
    writer = csv.writer(buf)

    writer.writerow(["=== SECTION 1: TUNISIAN CIVIL REGISTRY CITIZENS DATABASE ==="])
    writer.writerow([
        "CIN",
        "Arabic Name",
        "Latin Name",
        "Gender",
        "Date of Birth",
        "Age",
        "Minor (<18)",
        "Place of Birth",
        "Profession",
        "Address",
        "Life Status",
        "Death Date",
        "Marital Status",
        "Parents",
        "Children",
        "Civil Status Record Refs",
        "Registered Municipal Document Refs",
    ])
    for r in citizen_rows:
        writer.writerow([
            r["cin"] or "MINOR (NO CIN)",
            r["arabic_name"],
            r["latin_name"],
            r["gender_label"],
            r["date_of_birth"].strftime("%d/%m/%Y") if r["date_of_birth"] else "",
            r["age"] if r["age"] is not None else "",
            "Yes" if r["is_minor"] else "No",
            r["place_of_birth"],
            r["profession"],
            r["address"],
            "Alive" if r["is_alive"] else "Deceased",
            r["death_date"].strftime("%d/%m/%Y") if r["death_date"] else "",
            r["marital_label"],
            " | ".join(r["parents"]),
            " | ".join(r["children"]),
            " | ".join(r["civil_records"]),
            " | ".join(r["document_refs"]),
        ])

    writer.writerow([])
    writer.writerow(["=== SECTION 2: REGISTERED MUNICIPAL SUPPORTING DOCUMENTS DATABASE ==="])
    writer.writerow([
        "Reference",
        "Document Type Code",
        "Document Type",
        "Linked CIN(s)",
        "Holder",
        "Issuing Authority",
        "Details (Parcel / Company / Address)",
        "Status",
    ])
    for d in doc_rows:
        writer.writerow([
            d["reference"],
            d["doc_type"],
            d["doc_type_label"],
            d["cins"],
            d["holder"],
            d["issuer"],
            d["details"],
            d["status"],
        ])

    filename = f"ebaladiya-verification-database-{timezone.localdate().isoformat()}.csv"
    response = HttpResponse(buf.getvalue(), content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


@employee_required
def employee_database_export_json(request):
    import json

    lang = get_language(request)
    citizen_rows, doc_rows = _build_verification_database_rows(lang=lang)
    payload = {
        "exported_at": timezone.now().isoformat(),
        "citizens_count": len(citizen_rows),
        "documents_count": len(doc_rows),
        "citizens": [
            {
                **r,
                "date_of_birth": r["date_of_birth"].isoformat() if r["date_of_birth"] else None,
                "death_date": r["death_date"].isoformat() if r["death_date"] else None,
            }
            for r in citizen_rows
        ],
        "municipal_documents_registry": doc_rows,
    }
    filename = f"ebaladiya-verification-database-{timezone.localdate().isoformat()}.json"
    response = HttpResponse(
        json.dumps(payload, ensure_ascii=False, indent=2),
        content_type="application/json; charset=utf-8",
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


@employee_required
def employee_documents_registry(request):
    search = request.GET.get("q", "").strip()
    docs_qs = GeneratedDocument.objects.select_related(
        "application",
        "application__service",
        "application__applicant",
    ).order_by("-generated_at")

    if search:
        docs_qs = docs_qs.filter(
            Q(public_reference__icontains=search)
            | Q(document_type__icontains=search)
            | Q(application__reference_number__icontains=search)
            | Q(application__applicant__email__icontains=search)
        )

    page_obj = Paginator(docs_qs, 15).get_page(request.GET.get("page"))

    return render(
        request,
        "employee_documents.html",
        {
            "page_obj": page_obj,
            "documents": page_obj.object_list,
            "search_query": search,
            "can_revoke": is_administrator(request.user),
            "active_nav": "documents",
        },
    )


@administrator_required
@require_POST
def employee_revoke_document(request, document_id):
    document = get_object_or_404(GeneratedDocument, pk=document_id)
    if document.revoked_at is None:
        document.revoked_at = timezone.now()
        document.save(update_fields=["revoked_at"])
        messages.success(
            request,
            f"Certificate {document.public_reference or document.pk} has been revoked.",
        )
    else:
        messages.info(request, "This certificate is already revoked.")
    return redirect("employee_documents_registry")


# ==============================================================================
# 5. ANALYTICS & CSV EXPORT
# ==============================================================================


@employee_required
def analytics_dashboard(request):
    range_key = request.GET.get("range", "30").strip()
    summary = build_analytics_summary(range_key=range_key)
    return render(
        request,
        "analytics.html",
        {
            **summary,
            "active_nav": "analytics",
        },
    )


@employee_required
def analytics_export_csv(request):
    qs, _ = _filtered_employee_applications(request)
    csv_content = export_applications_csv(qs)
    filename = f"ebaladiya-requests-{timezone.localdate().isoformat()}.csv"
    response = HttpResponse(csv_content, content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


# ==============================================================================
# 6. ADMINISTRATOR SETTINGS PANEL (USERS, ROLES, SERVICES, PARAMETERS)
# ==============================================================================


@administrator_required
def admin_settings_panel(request):
    if request.method == "POST":
        action = request.POST.get("action", "")

        if action == "update_user_role":
            user_id = request.POST.get("user_id")
            new_role = request.POST.get("role")
            target_user = get_object_or_404(User, pk=user_id)
            if target_user.pk == request.user.pk and new_role != Profile.Role.ADMINISTRATOR:
                messages.error(request, "You cannot demote your own administrator account.")
            elif new_role in {
                Profile.Role.CITIZEN,
                Profile.Role.EMPLOYEE,
                Profile.Role.ADMINISTRATOR,
            }:
                profile, _ = Profile.objects.get_or_create(user=target_user)
                profile.role = new_role
                profile.save(update_fields=["role"])
                messages.success(
                    request,
                    f"Updated {target_user.email} role to {profile.get_role_display()}.",
                )
            else:
                messages.error(request, "Invalid role selected.")

        elif action == "toggle_user_active":
            user_id = request.POST.get("user_id")
            target_user = get_object_or_404(User, pk=user_id)
            if target_user.pk == request.user.pk:
                messages.error(request, "You cannot deactivate your own account.")
            else:
                target_user.is_active = not target_user.is_active
                target_user.save(update_fields=["is_active"])
                state = "activated" if target_user.is_active else "deactivated"
                messages.success(request, f"Account {target_user.email} {state}.")

        elif action == "create_user":
            email = (request.POST.get("email") or "").strip().lower()
            first_name = (request.POST.get("first_name") or "").strip()[:150]
            last_name = (request.POST.get("last_name") or "").strip()[:150]
            password = request.POST.get("password") or ""
            new_role = (request.POST.get("role") or Profile.Role.CITIZEN).strip()
            cin = (request.POST.get("cin") or "").strip()[:30]
            phone = (request.POST.get("phone") or "").strip()[:20]

            if not email or "@" not in email:
                messages.error(request, "Please enter a valid email address.")
            elif len(password) < 8:
                messages.error(request, "Password must be at least 8 characters long.")
            elif User.objects.filter(email__iexact=email).exists():
                messages.error(request, "An account with this email address already exists.")
            elif new_role not in {
                Profile.Role.CITIZEN,
                Profile.Role.EMPLOYEE,
                Profile.Role.ADMINISTRATOR,
            }:
                messages.error(request, "Invalid role selected.")
            else:
                new_user = User.objects.create_user(
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name,
                )
                Profile.objects.update_or_create(
                    user=new_user,
                    defaults={
                        "role": new_role,
                        "cin": cin,
                        "phone": phone,
                    },
                )
                messages.success(request, f"Account {email} created successfully.")

        elif action == "create_citizen":
            from .business_rules import parse_any_date
            from .models import CivilStatusRecord

            first_name = (request.POST.get("first_name") or "").strip()[:100]
            last_name = (request.POST.get("last_name") or "").strip()[:100]
            raw_cin = (request.POST.get("cin") or "").strip()
            cin_val = raw_cin if raw_cin else None
            gender = (request.POST.get("gender") or "").strip()
            dob = parse_any_date(request.POST.get("date_of_birth") or "")
            pob = (request.POST.get("place_of_birth") or "تونس").strip()[:120]
            occupation = (request.POST.get("occupation") or "").strip()[:120]

            if not first_name or not last_name or dob is None:
                messages.error(request, "First name, last name, and valid birth date are required.")
            elif cin_val is not None and (not cin_val.isdigit() or len(cin_val) != 8):
                messages.error(request, "CIN must be exactly 8 digits (or leave empty for minors).")
            elif cin_val is not None and Citizen.objects.filter(cin=cin_val).exists():
                messages.error(request, "A citizen with this CIN already exists in the civil registry.")
            else:
                citizen_obj = Citizen.objects.create(
                    cin=cin_val,
                    first_name=first_name,
                    last_name=last_name,
                    gender=gender if gender in {"male", "female"} else "",
                    date_of_birth=dob,
                    place_of_birth=pob,
                    occupation=occupation,
                )
                CivilStatusRecord.objects.create(
                    record_type=CivilStatusRecord.RecordType.BIRTH,
                    citizen=citizen_obj,
                    event_date=dob,
                    reference_number=f"ADMIN-BIRTH-{citizen_obj.pk:04d}",
                    status=CivilStatusRecord.Status.REGISTERED,
                )
                messages.success(request, f"Citizen '{first_name} {last_name}' added to the civil registry.")

        elif action == "create_service":
            from django.utils.text import slugify
            from .models import RequiredDocument

            name = (request.POST.get("service_name") or "").strip()[:200]
            category_slug = (request.POST.get("category_slug") or "local-authorizations").strip()
            processing_type = (request.POST.get("processing_type") or MunicipalService.ProcessingType.MANUAL_REVIEW).strip()
            description = (request.POST.get("description") or "").strip()[:1000]
            fee = (request.POST.get("fee") or "").strip()[:100]
            docs_raw = request.POST.get("required_docs") or ""

            category_names = {
                "civil-status": "Civil status",
                "certification": "Certification & legalization",
                "urbanism": "Urbanism & construction",
                "public-space": "Public space & mobility",
                "local-authorizations": "Local authorizations",
            }
            if category_slug not in category_names:
                category_slug = "local-authorizations"

            if not name:
                messages.error(request, "Please enter a municipal service name.")
            elif processing_type not in {
                MunicipalService.ProcessingType.AUTOMATIC,
                MunicipalService.ProcessingType.MANUAL_REVIEW,
            }:
                messages.error(request, "Invalid processing type.")
            else:
                base_slug = slugify(name)[:90]
                if not base_slug:
                    base_slug = f"municipal-service-{MunicipalService.objects.count() + 1}"
                slug = base_slug
                suffix = 2
                while MunicipalService.objects.filter(slug=slug).exists():
                    slug = f"{base_slug[:85]}-{suffix}"
                    suffix += 1

                new_service = MunicipalService.objects.create(
                    name=name,
                    slug=slug,
                    category=category_names[category_slug],
                    category_slug=category_slug,
                    description=description or name,
                    processing_type=processing_type,
                    issuing_authority="Municipality",
                    fee=fee or "0.500 TND",
                    is_active=True,
                )
                doc_lines = [line.strip()[:200] for line in docs_raw.splitlines() if line.strip()]
                if not doc_lines:
                    doc_lines = ["Applicant National ID card (CIN)"]
                for pos, doc_name in enumerate(doc_lines, start=1):
                    RequiredDocument.objects.create(
                        service=new_service,
                        name=doc_name,
                        description=doc_name,
                        accepted_file_types="PDF, JPG, PNG",
                        required=True,
                        position=pos,
                    )
                messages.success(request, f"Municipal service '{new_service.name}' created successfully.")

        elif action == "update_service":
            service_id = request.POST.get("service_id")
            service = get_object_or_404(MunicipalService, pk=service_id)
            processing_type = request.POST.get("processing_type")
            is_active = request.POST.get("is_active") == "1"
            new_name = (request.POST.get("service_name") or "").strip()[:200]
            new_desc = (request.POST.get("description") or "").strip()[:1000]
            new_fee = (request.POST.get("fee") or "").strip()[:100]
            new_cat_slug = (request.POST.get("category_slug") or "").strip()
            category_names = {
                "civil-status": "Civil status",
                "certification": "Certification & legalization",
                "urbanism": "Urbanism & construction",
                "public-space": "Public space & mobility",
                "local-authorizations": "Local authorizations",
            }
            if processing_type in {
                MunicipalService.ProcessingType.AUTOMATIC,
                MunicipalService.ProcessingType.MANUAL_REVIEW,
            }:
                if new_name:
                    service.name = new_name
                if new_desc:
                    service.description = new_desc
                if new_fee:
                    service.fee = new_fee
                if new_cat_slug in category_names:
                    service.category_slug = new_cat_slug
                    service.category = category_names[new_cat_slug]
                service.processing_type = processing_type
                service.is_active = is_active
                service.save()
                messages.success(request, f"Updated municipal service '{service.name}'.")
            else:
                messages.error(request, "Invalid processing type.")

        elif action == "delete_service":
            service = get_object_or_404(MunicipalService, pk=request.POST.get("service_id"))
            if service.applications.exists():
                service.is_active = False
                service.save(update_fields=["is_active", "updated_at"])
                messages.warning(
                    request,
                    f"Service '{service.name}' has existing applications and was deactivated instead of permanently deleted.",
                )
            else:
                sname = service.name
                try:
                    service.delete()
                    messages.success(request, f"Municipal service '{sname}' deleted from database.")
                except ProtectedError:
                    service.is_active = False
                    service.save(update_fields=["is_active", "updated_at"])
                    messages.warning(
                        request,
                        f"Service '{service.name}' is referenced by existing records and was deactivated instead.",
                    )

        elif action == "update_user_details":
            target_user = get_object_or_404(User, pk=request.POST.get("user_id"))
            email = (request.POST.get("email") or "").strip().lower()
            first_name = (request.POST.get("first_name") or "").strip()[:150]
            last_name = (request.POST.get("last_name") or "").strip()[:150]
            cin = (request.POST.get("cin") or "").strip()[:30]
            phone = (request.POST.get("phone") or "").strip()[:20]
            new_role = (request.POST.get("role") or "").strip()
            if not email or "@" not in email:
                messages.error(request, "Please enter a valid email address.")
            elif User.objects.filter(email__iexact=email).exclude(pk=target_user.pk).exists():
                messages.error(request, "Another account already uses this email address.")
            elif target_user.pk == request.user.pk and new_role and new_role != Profile.Role.ADMINISTRATOR:
                messages.error(request, "You cannot demote your own administrator account.")
            else:
                target_user.email = email
                target_user.first_name = first_name
                target_user.last_name = last_name
                target_user.save()
                profile, _ = Profile.objects.get_or_create(user=target_user)
                if new_role in {Profile.Role.CITIZEN, Profile.Role.EMPLOYEE, Profile.Role.ADMINISTRATOR}:
                    profile.role = new_role
                profile.cin = cin
                profile.phone = phone
                profile.save()
                messages.success(request, f"Updated user {target_user.email} in database.")

        elif action == "delete_user":
            target_user = get_object_or_404(User, pk=request.POST.get("user_id"))
            if target_user.pk == request.user.pk:
                messages.error(request, "You cannot delete your own account.")
            else:
                em = target_user.email
                try:
                    target_user.delete()
                    messages.success(request, f"Account {em} deleted from database.")
                except ProtectedError:
                    target_user.is_active = False
                    target_user.save(update_fields=["is_active"])
                    messages.warning(
                        request,
                        f"Account {em} has existing applications/audit history and was deactivated instead of permanently deleted.",
                    )

        return redirect("admin_settings")

    users = User.objects.select_related("profile").order_by("email")
    services = MunicipalService.objects.annotate(
        docs_count=Count("required_documents", filter=Q(required_documents__required=True)),
        apps_count=Count("applications"),
    ).order_by("category", "name")

    system_params = [
        ("Verification provider", getattr(settings, "VERIFICATION_PROVIDER", "local")),
        ("Max upload size", f"{getattr(settings, 'MAX_UPLOAD_SIZE_BYTES', 10485760) // (1024 * 1024)} MB"),
        ("Email backend", getattr(settings, "EMAIL_BACKEND", "")),
        ("Default sender", getattr(settings, "DEFAULT_FROM_EMAIL", "")),
        ("Debug mode", "Enabled (Local Dev)" if settings.DEBUG else "Disabled (Production)"),
        ("Time zone", settings.TIME_ZONE),
    ]

    lang = get_language(request)
    role_labels = {
        "citizen": {"en": "Citizen", "fr": "Citoyen", "ar": "مواطن"},
        "employee": {"en": "Employee", "fr": "Agent municipal", "ar": "عون بلدي"},
        "administrator": {"en": "Administrator", "fr": "Administrateur", "ar": "مدير النظام"},
        "admin": {"en": "Administrator", "fr": "Administrateur", "ar": "مدير النظام"},
    }
    localized_role_choices = [
        (code, role_labels.get(code, {}).get(lang, label))
        for code, label in Profile.Role.choices
    ]
    localized_processing_choices = [
        (code, PROCESSING_TYPE_TRANSLATIONS.get(code, {}).get(lang, label))
        for code, label in MunicipalService.ProcessingType.choices
    ]
    from .i18n import CATEGORY_TRANSLATIONS

    category_choices = [
        (slug, CATEGORY_TRANSLATIONS.get(slug, {}).get(lang, slug))
        for slug in ("civil-status", "certification", "urbanism", "public-space", "local-authorizations")
    ]

    return render(
        request,
        "admin_settings.html",
        {
            "users": users,
            "services": services,
            "role_choices": localized_role_choices,
            "processing_choices": localized_processing_choices,
            "category_choices": category_choices,
            "system_params": system_params,
            "today_iso": timezone.localdate().isoformat(),
            "active_nav": "settings",
        },
    )


def _build_platform_accounts_rows(lang="en"):
    role_labels = {
        "citizen": {"en": "Citizen", "fr": "Citoyen", "ar": "مواطن"},
        "employee": {"en": "Municipal Agent", "fr": "Agent municipal", "ar": "عون بلدي"},
        "administrator": {"en": "Administrator", "fr": "Administrateur", "ar": "مدير النظام"},
    }
    rows = []
    qs = (
        User.objects.select_related("profile")
        .annotate(requests_count=Count("submitted_applications"))
        .order_by("profile__role", "email")
    )
    for u in qs:
        prof = getattr(u, "profile", None)
        role_code = prof.role if prof else Profile.Role.CITIZEN
        rows.append({
            "id": u.pk,
            "email": u.email,
            "full_name": u.get_full_name() or "",
            "role_code": role_code,
            "role_label": role_labels.get(role_code, {}).get(lang, role_code),
            "cin": prof.cin if prof else "",
            "phone": prof.phone if prof else "",
            "municipality": prof.municipality if prof else "",
            "is_active": u.is_active,
            "requests_count": u.requests_count,
            "date_joined": u.date_joined,
        })
    return rows


@administrator_required
def admin_full_database_export_csv(request):
    import csv
    import io

    lang = get_language(request)
    account_rows = _build_platform_accounts_rows(lang=lang)
    citizen_rows, doc_rows = _build_verification_database_rows(lang=lang)

    buf = io.StringIO()
    buf.write("\ufeff")
    writer = csv.writer(buf)

    writer.writerow(["=== SECTION 1: PLATFORM ACCOUNTS (ADMINS, MUNICIPAL AGENTS & CITIZENS) ==="])
    writer.writerow([
        "Role Code",
        "Role",
        "Full Name",
        "Email",
        "CIN",
        "Phone",
        "Municipality",
        "Account Status",
        "Requests Submitted",
        "Date Joined",
    ])
    for a in account_rows:
        writer.writerow([
            a["role_code"],
            a["role_label"],
            a["full_name"],
            a["email"],
            a["cin"],
            a["phone"],
            a["municipality"],
            "Active" if a["is_active"] else "Disabled",
            a["requests_count"],
            a["date_joined"].strftime("%d/%m/%Y %H:%M") if a["date_joined"] else "",
        ])

    writer.writerow([])
    writer.writerow(["=== SECTION 2: TUNISIAN CIVIL REGISTRY CITIZENS DATABASE ==="])
    writer.writerow([
        "CIN",
        "Arabic Name",
        "Latin Name",
        "Gender",
        "Date of Birth",
        "Age",
        "Minor (<18)",
        "Place of Birth",
        "Profession",
        "Life Status",
        "Death Date",
        "Marital Status",
        "Parents",
        "Children",
        "Civil Status Record Refs",
        "Registered Municipal Document Refs",
    ])
    for r in citizen_rows:
        writer.writerow([
            r["cin"] or "MINOR (NO CIN)",
            r["arabic_name"],
            r["latin_name"],
            r["gender_label"],
            r["date_of_birth"].strftime("%d/%m/%Y") if r["date_of_birth"] else "",
            r["age"] if r["age"] is not None else "",
            "Yes" if r["is_minor"] else "No",
            r["place_of_birth"],
            r["profession"],
            "Alive" if r["is_alive"] else "Deceased",
            r["death_date"].strftime("%d/%m/%Y") if r["death_date"] else "",
            r["marital_label"],
            " | ".join(r["parents"]),
            " | ".join(r["children"]),
            " | ".join(r["civil_records"]),
            " | ".join(r["document_refs"]),
        ])

    writer.writerow([])
    writer.writerow(["=== SECTION 3: REGISTERED MUNICIPAL SUPPORTING DOCUMENTS ==="])
    writer.writerow(["Reference", "Document Type", "Linked CIN(s)", "Holder", "Issuer", "Details", "Status"])
    for d in doc_rows:
        writer.writerow([
            d["reference"],
            d["doc_type_label"],
            d["cins"],
            d["holder"],
            d["issuer"],
            d["details"],
            d["status"],
        ])

    filename = f"ebaladiya-full-admin-database-{timezone.localdate().isoformat()}.csv"
    response = HttpResponse(buf.getvalue(), content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


@administrator_required
def admin_full_database_export_json(request):
    import json

    lang = get_language(request)
    account_rows = _build_platform_accounts_rows(lang=lang)
    citizen_rows, doc_rows = _build_verification_database_rows(lang=lang)

    def _ser_account(a):
        return {
            **a,
            "date_joined": a["date_joined"].isoformat() if a["date_joined"] else None,
        }

    payload = {
        "exported_at": timezone.now().isoformat(),
        "summary": {
            "administrators_count": sum(1 for a in account_rows if a["role_code"] == Profile.Role.ADMINISTRATOR),
            "municipal_agents_count": sum(1 for a in account_rows if a["role_code"] == Profile.Role.EMPLOYEE),
            "citizen_accounts_count": sum(1 for a in account_rows if a["role_code"] == Profile.Role.CITIZEN),
            "civil_registry_citizens_count": len(citizen_rows),
            "municipal_documents_count": len(doc_rows),
        },
        "administrators": [_ser_account(a) for a in account_rows if a["role_code"] == Profile.Role.ADMINISTRATOR],
        "municipal_agents": [_ser_account(a) for a in account_rows if a["role_code"] == Profile.Role.EMPLOYEE],
        "citizen_accounts": [_ser_account(a) for a in account_rows if a["role_code"] == Profile.Role.CITIZEN],
        "civil_registry_citizens": [
            {
                **r,
                "date_of_birth": r["date_of_birth"].isoformat() if r["date_of_birth"] else None,
                "death_date": r["death_date"].isoformat() if r["death_date"] else None,
            }
            for r in citizen_rows
        ],
        "municipal_documents_registry": doc_rows,
    }
    filename = f"ebaladiya-full-admin-database-{timezone.localdate().isoformat()}.json"
    response = HttpResponse(
        json.dumps(payload, ensure_ascii=False, indent=2),
        content_type="application/json; charset=utf-8",
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response
