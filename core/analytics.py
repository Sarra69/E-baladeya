import csv
import io
from datetime import timedelta

from django.db.models import Avg, Count, DurationField, ExpressionWrapper, F, Q
from django.db.models.functions import TruncDate
from django.utils import timezone

from .models import (
    Application,
    DocumentVerification,
    MunicipalService,
)

DATE_RANGE_OPTIONS = {
    "7": ("Last 7 days", 7),
    "30": ("Last 30 days", 30),
    "90": ("Last 90 days", 90),
    "all": ("All time", None),
}


def _safe_csv_cell(value):
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + text
    return text


def build_analytics_summary(range_key="30"):
    if range_key not in DATE_RANGE_OPTIONS:
        range_key = "30"
    range_label, days = DATE_RANGE_OPTIONS[range_key]

    now = timezone.now()
    applications = Application.objects.select_related("service")
    verifications = DocumentVerification.objects.all()

    if days is not None:
        cutoff = now - timedelta(days=days)
        applications = applications.filter(created_at__gte=cutoff)
        verifications = verifications.filter(checked_at__gte=cutoff)

    total_requests = applications.count()

    status_counts = {
        row["status"]: row["count"]
        for row in applications.values("status").annotate(count=Count("pk"))
    }
    completed_count = status_counts.get(Application.Status.COMPLETED, 0)
    approved_count = status_counts.get(Application.Status.APPROVED, 0)
    rejected_count = status_counts.get(Application.Status.REJECTED, 0)
    manual_review_count = status_counts.get(Application.Status.MANUAL_REVIEW, 0)
    correction_count = (
        status_counts.get(Application.Status.CORRECTION_REQUIRED, 0)
        + status_counts.get(Application.Status.ADDITIONAL_DOCUMENTS_REQUIRED, 0)
    )

    verification_counts = {
        row["status"]: row["count"]
        for row in verifications.values("status").annotate(count=Count("pk"))
    }
    total_verifications = sum(verification_counts.values())
    valid_verifications = verification_counts.get(
        DocumentVerification.Status.VALID,
        0,
    )
    verification_success_rate = (
        round((valid_verifications / total_verifications) * 100, 1)
        if total_verifications
        else 0.0
    )
    correction_rate = (
        round((correction_count / total_requests) * 100, 1)
        if total_requests
        else 0.0
    )
    rejection_rate = (
        round((rejected_count / total_requests) * 100, 1)
        if total_requests
        else 0.0
    )

    decided = applications.filter(decision_at__isnull=False)
    avg_duration = decided.aggregate(
        avg_time=Avg(
            ExpressionWrapper(
                F("decision_at") - F("created_at"),
                output_field=DurationField(),
            )
        )
    )["avg_time"]
    avg_processing_hours = (
        round(avg_duration.total_seconds() / 3600, 2)
        if avg_duration is not None
        else 0.0
    )

    processing_split = applications.aggregate(
        automatic=Count(
            "pk",
            filter=Q(
                service__processing_type=MunicipalService.ProcessingType.AUTOMATIC
            ),
        ),
        manual=Count(
            "pk",
            filter=Q(
                service__processing_type=MunicipalService.ProcessingType.MANUAL_REVIEW
            ),
        ),
    )

    top_services = list(
        applications.values("service__slug", "service__name", "service__category")
        .annotate(total=Count("pk"))
        .order_by("-total", "service__name")[:8]
    )

    # Daily volume series
    chart_days = days if days is not None else 14
    series_start = (now - timedelta(days=chart_days - 1)).date()
    daily_counts = {
        row["day"]: row["count"]
        for row in (
            applications.filter(created_at__date__gte=series_start)
            .annotate(day=TruncDate("created_at"))
            .values("day")
            .annotate(count=Count("pk"))
        )
    }
    daily_labels = []
    daily_values = []
    for offset in range(chart_days):
        day = series_start + timedelta(days=offset)
        daily_labels.append(day.strftime("%d/%m"))
        daily_values.append(daily_counts.get(day, 0))

    status_breakdown = [
        {
            "code": code,
            "label": label,
            "count": status_counts.get(code, 0),
            "percent": (
                round((status_counts.get(code, 0) / total_requests) * 100, 1)
                if total_requests
                else 0.0
            ),
        }
        for code, label in Application.Status.choices
        if status_counts.get(code, 0) > 0
    ]

    verification_breakdown = [
        {
            "code": code,
            "label": label,
            "count": verification_counts.get(code, 0),
            "percent": (
                round(
                    (verification_counts.get(code, 0) / total_verifications)
                    * 100,
                    1,
                )
                if total_verifications
                else 0.0
            ),
        }
        for code, label in DocumentVerification.Status.choices
    ]

    return {
        "range_key": range_key,
        "range_label": range_label,
        "range_options": DATE_RANGE_OPTIONS,
        "total_requests": total_requests,
        "completed_count": completed_count + approved_count,
        "manual_review_count": manual_review_count,
        "correction_count": correction_count,
        "rejected_count": rejected_count,
        "total_verifications": total_verifications,
        "verification_success_rate": verification_success_rate,
        "correction_rate": correction_rate,
        "rejection_rate": rejection_rate,
        "avg_processing_hours": avg_processing_hours,
        "processing_split": processing_split,
        "top_services": top_services,
        "daily_labels": daily_labels,
        "daily_values": daily_values,
        "status_breakdown": status_breakdown,
        "verification_breakdown": verification_breakdown,
    }


def export_applications_csv(queryset):
    """
    Generate an escaped CSV administrative report (no sensitive personal documents).
    """
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow([
        "Reference",
        "Service",
        "Category",
        "Processing Type",
        "Status",
        "Assigned Employee",
        "Created At",
        "Decision At",
        "Processing Hours",
    ])

    for app in queryset.select_related("service", "assigned_employee").order_by(
        "-created_at"
    ):
        hours = ""
        if app.decision_at and app.created_at:
            hours = round(
                (app.decision_at - app.created_at).total_seconds() / 3600, 2
            )
        assigned_label = (
            app.assigned_employee.get_full_name()
            or app.assigned_employee.email
            if app.assigned_employee
            else "Unassigned"
        )
        writer.writerow([
            _safe_csv_cell(app.reference_number),
            _safe_csv_cell(app.service.name),
            _safe_csv_cell(app.service.category),
            _safe_csv_cell(app.service.get_processing_type_display()),
            _safe_csv_cell(app.get_status_display()),
            _safe_csv_cell(assigned_label),
            _safe_csv_cell(app.created_at.strftime("%Y-%m-%d %H:%M")),
            _safe_csv_cell(
                app.decision_at.strftime("%Y-%m-%d %H:%M")
                if app.decision_at
                else ""
            ),
            _safe_csv_cell(hours),
        ])

    return buffer.getvalue()
