from datetime import timedelta

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from core.certificate_generation import create_or_reuse_decision_document
from core.models import (
    Application,
    ApplicationEvent,
    ApplicationField,
    DocumentVerification,
    EmployeeComment,
    MunicipalService,
    Notification,
    Profile,
    UploadedDocument,
    User,
    VerificationCheck,
)


DEMO_PDF_BYTES = b"%PDF-1.4\n1 0 obj << /Type /Catalog >> endobj\n%%EOF\n"


class Command(BaseCommand):
    help = "Seed realistic demo applications, verifications, comments, and generated PDFs for local presentations."

    def add_arguments(self, parser):
        parser.add_argument(
            "--citizen-email",
            default="citizen.demo@local.test",
            help="Email of the demo citizen account to attach sample requests to.",
        )
        parser.add_argument(
            "--employee-email",
            default="test.employee@local.test",
            help="Email of the demo municipal agent account.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        citizen = User.objects.filter(email__iexact=options["citizen_email"]).first()
        if citizen is None:
            citizen = User.objects.create_user(
                email=options["citizen_email"],
                password="DemoCitizen!2026",
                first_name="Yomna",
                last_name="Citizen",
            )
            Profile.objects.create(
                user=citizen,
                phone="+216 22 456 789",
                cin="10000007",
                municipality="Tunis",
                address="Avenue Habib Bourguiba, Tunis",
                role=Profile.Role.CITIZEN,
            )

        employee = User.objects.filter(email__iexact=options["employee_email"]).first()
        if employee is None:
            employee = User.objects.create_user(
                email=options["employee_email"],
                password="DemoEmployee!2026",
                first_name="Yosser",
                last_name="Kallel",
            )
            Profile.objects.create(
                user=employee,
                municipality="Tunis",
                role=Profile.Role.EMPLOYEE,
            )

        services = {
            s.slug: s
            for s in MunicipalService.objects.prefetch_related("required_documents")
        }
        if not services:
            self.stdout.write(
                self.style.WARNING(
                    "No municipal services found. Run `python manage.py seed_services` first."
                )
            )
            return

        if Application.objects.filter(applicant=citizen).count() >= 5:
            self.stdout.write("Demo applications already exist for this citizen.")
            return

        now = timezone.now()

        def create_sample(slug, status, days_ago, fields_dict, assigned=None, rejection=""):
            svc = services.get(slug)
            if not svc:
                return None
            app = Application.objects.create(
                applicant=citizen,
                service=svc,
                status=status,
                assigned_employee=assigned,
                rejection_reason=rejection,
                decision_at=(
                    now - timedelta(hours=max(1, days_ago * 4))
                    if status in {Application.Status.COMPLETED, Application.Status.REJECTED}
                    else None
                ),
            )
            Application.objects.filter(pk=app.pk).update(
                created_at=now - timedelta(days=days_ago, hours=3)
            )
            for key, val in fields_dict.items():
                ApplicationField.objects.update_or_create(
                    application=app,
                    field_name=key,
                    defaults={"value": val},
                )
            ApplicationEvent.objects.create(
                application=app,
                actor=citizen,
                event_type=ApplicationEvent.EventType.CREATED,
                new_status=Application.Status.DOCUMENTS_PENDING,
                message="Request created online by citizen.",
            )
            req_doc = svc.required_documents.filter(required=True).first()
            if req_doc:
                uploaded = UploadedDocument(
                    application=app,
                    required_document=req_doc,
                    original_name=f"{slug}-supporting.pdf",
                    mime_type="application/pdf",
                    size_bytes=len(DEMO_PDF_BYTES),
                    sha256="a" * 64,
                    version=1,
                    is_active=True,
                    status=(
                        UploadedDocument.Status.VALID
                        if status in {Application.Status.COMPLETED, Application.Status.MANUAL_REVIEW}
                        else UploadedDocument.Status.INVALID
                        if status == Application.Status.CORRECTION_REQUIRED
                        else UploadedDocument.Status.PENDING
                    ),
                )
                uploaded.file.save(
                    f"{slug}-demo.pdf",
                    ContentFile(DEMO_PDF_BYTES),
                    save=False,
                )
                uploaded.save()

                ver_status = (
                    DocumentVerification.Status.VALID
                    if status in {Application.Status.COMPLETED, Application.Status.MANUAL_REVIEW}
                    else DocumentVerification.Status.INVALID
                    if status == Application.Status.CORRECTION_REQUIRED
                    else DocumentVerification.Status.MANUAL_REVIEW
                )
                ver = DocumentVerification.objects.create(
                    uploaded_document=uploaded,
                    provider="ebaladiya-smart-verifier-v1",
                    score=94.5 if ver_status == DocumentVerification.Status.VALID else 45.0,
                    status=ver_status,
                    raw_result_reference=f"demo://app/{app.pk}",
                )
                VerificationCheck.objects.create(
                    verification=ver,
                    check_type="official_format",
                    passed=ver_status == DocumentVerification.Status.VALID,
                    score=95.0 if ver_status == DocumentVerification.Status.VALID else 40.0,
                    message=(
                        "Valid PDF structure and clear layout verified."
                        if ver_status == DocumentVerification.Status.VALID
                        else "Supporting document is blurry or missing signature stamp."
                    ),
                )
            return app

        # 1. Awaiting municipal agent review
        app_manual = create_sample(
            "sidewalk-occupation-permit",
            Application.Status.MANUAL_REVIEW,
            days_ago=1,
            fields_dict={
                "company_name": "Librairie El Medina",
                "location": "14 Rue Jamaa Zitouna, Tunis",
                "notes": "Temporary terrace occupation (6 m2).",
            },
        )
        if app_manual:
            ApplicationEvent.objects.create(
                application=app_manual,
                actor=citizen,
                event_type=ApplicationEvent.EventType.STATUS_CHANGED,
                old_status=Application.Status.VERIFICATION_PENDING,
                new_status=Application.Status.MANUAL_REVIEW,
                message="Automated checks passed; routed to municipal agent queue.",
            )

        # 2. Additional documents requested by agent
        app_add = create_sample(
            "building-permit",
            Application.Status.ADDITIONAL_DOCUMENTS_REQUIRED,
            days_ago=2,
            assigned=employee,
            fields_dict={
                "property_address": "Lot 24, Ennasr 2, Ariana",
                "surface_area": "320",
                "project_summary": "Two-story family residence extension.",
            },
        )
        if app_add:
            EmployeeComment.objects.create(
                application=app_add,
                employee=employee,
                visibility=EmployeeComment.Visibility.PUBLIC,
                text="Please upload the stamped architect structural plan and updated property title.",
            )
            Notification.objects.create(
                recipient=citizen,
                application=app_add,
                notification_type=Notification.NotificationType.ADDITIONAL_DOCUMENTS,
                title=f"Additional documents needed for {app_add.reference_number}",
                body="Please upload the stamped architect structural plan and updated property title.",
            )

        # 3. Completed with official generated PDF + QR
        app_done = create_sample(
            "street-naming-certificate",
            Application.Status.COMPLETED,
            days_ago=3,
            assigned=employee,
            fields_dict={
                "location": "18 Rue Ibn Khaldoun, El Menzah, Tunis",
                "subject": "شهادة في الترقيم وتسمية النهج",
            },
        )
        if app_done:
            doc = create_or_reuse_decision_document(
                application=app_done,
                approving_employee=employee,
                decision_note="تثبيت الترقيم البلدي وتسمية النهج بدائرة المنزه — بلدية تونس.",
                is_automatic=False,
            )
            ApplicationEvent.objects.create(
                application=app_done,
                actor=employee,
                event_type=ApplicationEvent.EventType.APPROVED,
                old_status=Application.Status.MANUAL_REVIEW,
                new_status=Application.Status.COMPLETED,
                message=f"Approved and certificate {doc.public_reference} generated.",
            )
            Notification.objects.create(
                recipient=citizen,
                application=app_done,
                notification_type=Notification.NotificationType.COMPLETED,
                title=f"Your Residence certificate is approved and ready",
                body=f"Your request {app_done.reference_number} was approved. Download certificate {doc.public_reference}.",
            )

        # 4. Correction required
        app_corr = create_sample(
            "sidewalk-occupation-permit",
            Application.Status.CORRECTION_REQUIRED,
            days_ago=4,
            fields_dict={
                "location_street": "Avenue Mohamed V, Tunis",
                "requested_period": "01 Jan 2027 - 31 Mar 2027",
                "purpose": "Outdoor café terrace seating (12 m²)",
            },
        )
        if app_corr:
            Notification.objects.create(
                recipient=citizen,
                application=app_corr,
                notification_type=Notification.NotificationType.CORRECTION_REQUIRED,
                title=f"Document correction needed for {app_corr.reference_number}",
                body="The uploaded site sketch was unreadable. Please upload a clearer PDF or PNG.",
            )

        # 5. Rejected with official reason
        app_rej = create_sample(
            "street-closure-authorization",
            Application.Status.REJECTED,
            days_ago=5,
            assigned=employee,
            fields_dict={
                "location_street": "Avenue de France",
                "requested_period": "20 Dec 2026",
                "purpose": "Private street reception",
            },
            rejection="Main arterial road cannot be closed during peak commercial hours without police clearance.",
        )
        if app_rej:
            Notification.objects.create(
                recipient=citizen,
                application=app_rej,
                notification_type=Notification.NotificationType.REJECTED,
                title=f"Update on your request {app_rej.reference_number}",
                body="Your street closure request was rejected: Main arterial road cannot be closed during peak hours.",
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Demo data seeded successfully for {citizen.email} and agent {employee.email}."
            )
        )
