from django.contrib.auth.decorators import login_required
from django.urls import path

from .portal_views import (
    admin_full_database_export_csv,
    admin_full_database_export_json,
    admin_settings_panel,
    analytics_dashboard,
    analytics_export_csv,
    citizen_application_cancel,
    citizen_notifications,
    citizen_profile,
    citizen_request_agent_review,
    citizen_requests_list,
    citizen_upload_supplementary_document,
    employee_application_approve,
    employee_application_assign,
    employee_application_comment,
    employee_application_detail,
    employee_application_detail_default,
    employee_application_reject,
    employee_application_request_docs,
    employee_citizens_directory,
    employee_dashboard,
    employee_database_export_csv,
    employee_database_export_json,
    employee_document_download,
    employee_document_preview,
    employee_documents_registry,
    employee_generated_document_download,
    employee_revoke_document,
    health_check,
    mark_all_notifications_read_view,
    mark_notification_read_view,
    set_language_view,
)
from .views import (
    application_complete,
    application_create,
    application_review,
    citizen_application_detail,
    citizen_application_detail_default,
    citizen_dashboard,
    citizen_document_download,
    citizen_document_preview,
    default_service_detail,
    document_upload,
    generated_certificate_download,
    login_view,
    logout_view,
    marriage_certificate_pdf_download,
    page,
    public_certificate_verification,
    register,
    service_detail,
    services_catalogue,
    verification_result,
)

urlpatterns = [
    # ==========================================================
    # 1. PUBLIC ROUTES & UTILITIES
    # ==========================================================
    path("", page("home.html"), name="home"),
    path("services/", services_catalogue, name="services"),
    path("services/detail/", default_service_detail, name="service_detail"),
    path(
        "services/<slug:service_slug>/",
        service_detail,
        name="service_detail_slug",
    ),
    path(
        "verify/<str:token>/",
        public_certificate_verification,
        name="public_certificate_verification",
    ),
    path("language/", set_language_view, name="set_language"),
    path("health/", health_check, name="health_check"),

    # ==========================================================
    # 2. AUTHENTICATION ROUTES
    # ==========================================================
    path("register/", register, name="register"),
    path("login/", login_view, name="login"),
    path("logout/", logout_view, name="logout"),

    # ==========================================================
    # 3. AUTHENTICATED CITIZEN PORTAL
    # ==========================================================
    path(
        "dashboard/",
        login_required(citizen_dashboard, login_url="login"),
        name="dashboard",
    ),
    path(
        "requests/",
        citizen_requests_list,
        name="citizen_requests_list",
    ),
    path(
        "notifications/",
        citizen_notifications,
        name="citizen_notifications",
    ),
    path(
        "notifications/<int:notification_id>/read/",
        mark_notification_read_view,
        name="mark_notification_read",
    ),
    path(
        "notifications/read-all/",
        mark_all_notifications_read_view,
        name="mark_all_notifications_read",
    ),
    path(
        "profile/",
        citizen_profile,
        name="citizen_profile",
    ),

    # ==========================================================
    # 4. PROTECTED APPLICATION FLOW ROUTES
    # ==========================================================
    path(
        "requests/new/",
        login_required(application_create, login_url="login"),
        name="application_create_generic",
    ),
    path(
        "applications/new/<slug:service_slug>/",
        login_required(application_create, login_url="login"),
        name="application_create",
    ),
    path(
        "requests/documents/",
        login_required(document_upload, login_url="login"),
        name="document_upload",
    ),
    path(
        "applications/<slug:service_slug>/documents/",
        login_required(document_upload, login_url="login"),
        name="document_upload_service",
    ),
    path(
        "requests/verification/",
        login_required(verification_result, login_url="login"),
        name="verification_result",
    ),
    path(
        "applications/<slug:service_slug>/verification/",
        login_required(verification_result, login_url="login"),
        name="verification_result_service",
    ),
    path(
        "applications/<int:application_id>/request-agent-review/",
        citizen_request_agent_review,
        name="citizen_request_agent_review",
    ),
    path(
        "requests/review/",
        login_required(application_review, login_url="login"),
        name="application_review",
    ),
    path(
        "applications/<slug:service_slug>/review/",
        login_required(application_review, login_url="login"),
        name="application_review_service",
    ),
    path(
        "requests/complete/",
        login_required(application_complete, login_url="login"),
        name="application_complete",
    ),
    path(
        "applications/<slug:service_slug>/complete/",
        login_required(application_complete, login_url="login"),
        name="application_complete_service",
    ),
    path(
        "requests/detail/",
        citizen_application_detail_default,
        name="application_detail",
    ),
    path(
        "applications/<int:application_id>/",
        citizen_application_detail,
        name="citizen_application_detail",
    ),
    path(
        "applications/<int:application_id>/cancel/",
        citizen_application_cancel,
        name="citizen_application_cancel",
    ),
    path(
        "applications/<int:application_id>/supplementary-upload/",
        citizen_upload_supplementary_document,
        name="citizen_upload_supplementary_document",
    ),
    path(
        "documents/<int:document_id>/download/",
        citizen_document_download,
        name="citizen_document_download",
    ),
    path(
        "documents/<int:document_id>/preview/",
        citizen_document_preview,
        name="citizen_document_preview",
    ),
    path(
        "generated-certificates/<int:document_id>/download/",
        generated_certificate_download,
        name="generated_certificate_download",
    ),
    path(
        "generated-certificates/<int:document_id>/pdf/",
        marriage_certificate_pdf_download,
        name="marriage_certificate_pdf_download",
    ),

    # ==========================================================
    # 5. EMPLOYEE & ADMINISTRATION PORTAL ROUTES
    # ==========================================================
    path(
        "administration/",
        employee_dashboard,
        name="employee_dashboard",
    ),
    path(
        "administration/requests/detail/",
        employee_application_detail_default,
        name="employee_application_detail",
    ),
    path(
        "administration/requests/<int:application_id>/",
        employee_application_detail,
        name="employee_application_detail_id",
    ),
    path(
        "administration/requests/<int:application_id>/assign/",
        employee_application_assign,
        name="employee_application_assign",
    ),
    path(
        "administration/requests/<int:application_id>/comment/",
        employee_application_comment,
        name="employee_application_comment",
    ),
    path(
        "administration/requests/<int:application_id>/request-documents/",
        employee_application_request_docs,
        name="employee_application_request_docs",
    ),
    path(
        "administration/requests/<int:application_id>/approve/",
        employee_application_approve,
        name="employee_application_approve",
    ),
    path(
        "administration/requests/<int:application_id>/reject/",
        employee_application_reject,
        name="employee_application_reject",
    ),
    path(
        "administration/documents/<int:document_id>/download/",
        employee_document_download,
        name="employee_document_download",
    ),
    path(
        "administration/documents/<int:document_id>/preview/",
        employee_document_preview,
        name="employee_document_preview",
    ),
    path(
        "administration/generated-certificates/<int:document_id>/download/",
        employee_generated_document_download,
        name="employee_generated_document_download",
    ),
    path(
        "administration/generated-certificates/<int:document_id>/revoke/",
        employee_revoke_document,
        name="employee_revoke_document",
    ),
    path(
        "administration/citizens/",
        employee_citizens_directory,
        name="employee_citizens_directory",
    ),
    path(
        "administration/citizens/export.csv",
        employee_database_export_csv,
        name="employee_database_export_csv",
    ),
    path(
        "administration/citizens/export.json",
        employee_database_export_json,
        name="employee_database_export_json",
    ),
    path(
        "administration/documents/",
        employee_documents_registry,
        name="employee_documents_registry",
    ),
    path(
        "administration/analytics/",
        analytics_dashboard,
        name="analytics",
    ),
    path(
        "administration/analytics/export.csv",
        analytics_export_csv,
        name="analytics_export_csv",
    ),
    path(
        "administration/settings/",
        admin_settings_panel,
        name="admin_settings",
    ),
    path(
        "administration/settings/export.csv",
        admin_full_database_export_csv,
        name="admin_full_database_export_csv",
    ),
    path(
        "administration/settings/export.json",
        admin_full_database_export_json,
        name="admin_full_database_export_json",
    ),
]
