from django.http import Http404
from django.shortcuts import get_object_or_404

from .models import Application, GeneratedDocument, Profile, UploadedDocument


def is_employee_or_admin(user):
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    profile = getattr(user, "profile", None)
    return profile is not None and profile.role in (
        Profile.Role.EMPLOYEE,
        Profile.Role.ADMINISTRATOR,
    )


def is_administrator(user):
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    profile = getattr(user, "profile", None)
    return profile is not None and profile.role == Profile.Role.ADMINISTRATOR


def get_citizen_application_or_404(user, application_id):
    """
    Return an application only if it belongs to this user.

    Otherwise, return HTTP 404.
    """

    if not user.is_authenticated:
        raise Http404("Application not found.")

    return get_object_or_404(
        Application.objects.select_related("service"),
        pk=application_id,
        applicant_id=user.pk,
    )


def get_citizen_document_or_404(user, document_id):
    """
    Return an uploaded document only if its application
    belongs to this user.

    Otherwise, return HTTP 404.
    """

    if not user.is_authenticated:
        raise Http404("Document not found.")

    return get_object_or_404(
        UploadedDocument.objects.select_related(
            "application",
            "required_document",
        ),
        pk=document_id,
        application__applicant_id=user.pk,
    )


def get_employee_application_or_404(user, application_id):
    """
    Return an application for an authorized municipal employee or administrator.
    """
    if not is_employee_or_admin(user):
        raise Http404("Application not found.")

    return get_object_or_404(
        Application.objects.select_related(
            "service",
            "applicant",
            "applicant__profile",
            "assigned_employee",
        ),
        pk=application_id,
    )


def get_employee_document_or_404(user, document_id):
    """
    Return an uploaded document for an authorized municipal employee or administrator.
    """
    if not is_employee_or_admin(user):
        raise Http404("Document not found.")

    return get_object_or_404(
        UploadedDocument.objects.select_related(
            "application",
            "application__service",
            "required_document",
        ),
        pk=document_id,
    )


def get_employee_generated_document_or_404(user, document_id):
    """
    Return a generated document for an authorized municipal employee or administrator.
    """
    if not is_employee_or_admin(user):
        raise Http404("Document not found.")

    return get_object_or_404(
        GeneratedDocument.objects.select_related(
            "application",
            "application__service",
        ),
        pk=document_id,
    )
