from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from core.models import (
    Application,
    ApplicationEvent,
    DocumentVerification,
    MunicipalService,
    Notification,
    Profile,
    RequiredDocument,
    UploadedDocument,
    User,
)


class IchrakWorkflowTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            email="ichrak.citizen@example.com",
            password="Ichrak!Secure2026",
            first_name="Ichrak",
            last_name="Citizen",
        )
        Profile.objects.create(
            user=cls.user,
            role=Profile.Role.CITIZEN,
        )
        cls.service = MunicipalService.objects.create(
            name="Database Test Service",
            slug="database-test-service",
            category="Test",
            category_slug="test",
            description="Test database-backed workflow",
            processing_type=MunicipalService.ProcessingType.AUTOMATIC,
        )
        cls.document = RequiredDocument.objects.create(
            service=cls.service,
            name="Identity document",
            description="Identity document",
            required=True,
            accepted_file_types="PDF",
        )

    def setUp(self):
        self.client.force_login(self.user)

    def pdf_upload(self, name="identity.pdf"):
        return SimpleUploadedFile(
            name,
            b"%PDF-1.4\n%test document\n%%EOF",
            content_type="application/pdf",
        )

    def test_database_catalogue_and_application_creation(self):
        response = self.client.get(reverse("services"))
        self.assertContains(response, "Database Test Service")

        response = self.client.get(
            reverse("service_detail_slug", args=[self.service.slug])
        )
        self.assertContains(response, "Identity document")

        response = self.client.post(
            reverse("application_create", args=[self.service.slug])
        )
        application = Application.objects.get(applicant=self.user)

        self.assertRedirects(
            response,
            reverse(
                "document_upload_service",
                args=[self.service.slug],
            ),
        )
        self.assertTrue(application.reference_number.startswith("REQ-"))
        self.assertEqual(
            application.status,
            Application.Status.DOCUMENTS_PENDING,
        )
        self.assertTrue(
            ApplicationEvent.objects.filter(
                application=application,
                event_type=ApplicationEvent.EventType.CREATED,
            ).exists()
        )

    def test_homepage_popular_services_have_distinct_routes(self):
        response = self.client.get(reverse("home"))

        self.assertContains(
            response,
            reverse("service_detail_slug", args=["birth-certificate-extract"]),
        )
        self.assertContains(
            response,
            reverse("service_detail_slug", args=["building-permit"]),
        )
        self.assertContains(
            response,
            reverse("service_detail_slug", args=["signature-legalization"]),
        )

    def test_unconfigured_template_verification_fails_closed(self):
        self.client.post(
            reverse("application_create", args=[self.service.slug])
        )
        response = self.client.post(
            reverse(
                "document_upload_service",
                args=[self.service.slug],
            ),
            {
                "required_document_id": self.document.pk,
                "file": self.pdf_upload(),
            },
        )
        self.assertEqual(response.status_code, 302)

        document = UploadedDocument.objects.get(
            application__applicant=self.user,
            is_active=True,
        )
        self.assertGreater(document.size_bytes, 0)
        self.assertEqual(len(document.sha256), 64)

        response = self.client.post(
            reverse(
                "verification_result_service",
                args=[self.service.slug],
            )
        )
        self.assertEqual(response.status_code, 302)

        document.refresh_from_db()
        application = Application.objects.get(applicant=self.user)
        verification = DocumentVerification.objects.get(
            uploaded_document=document,
        )
        self.assertEqual(document.status, UploadedDocument.Status.PENDING)
        self.assertEqual(
            verification.status,
            DocumentVerification.Status.MANUAL_REVIEW,
        )
        self.assertIsNone(verification.score)
        self.assertFalse(verification.checks.filter(passed=True).exists())
        self.assertEqual(
            application.status,
            Application.Status.MANUAL_REVIEW,
        )
        self.assertFalse(application.generated_documents.exists())
        response = self.client.get(
            reverse(
                "verification_result_service",
                args=[self.service.slug],
            )
        )
        self.assertContains(response, "Manual review")
        self.assertContains(
            response,
            "reference template and service-specific comparison rules",
        )

    def test_filename_does_not_fake_a_verification_failure(self):
        self.client.post(
            reverse("application_create", args=[self.service.slug])
        )
        self.client.post(
            reverse(
                "document_upload_service",
                args=[self.service.slug],
            ),
            {
                "required_document_id": self.document.pk,
                "file": self.pdf_upload("invalid-identity.pdf"),
            },
        )
        self.client.post(
            reverse(
                "verification_result_service",
                args=[self.service.slug],
            )
        )

        application = Application.objects.get(applicant=self.user)
        self.assertEqual(
            application.status,
            Application.Status.MANUAL_REVIEW,
        )
        self.assertFalse(
            Notification.objects.filter(
                recipient=self.user,
                application=application,
            ).exists()
        )

    def test_missing_required_documents_create_correction_notification(self):
        self.client.post(
            reverse("application_create", args=[self.service.slug])
        )
        response = self.client.post(
            reverse(
                "verification_result_service",
                args=[self.service.slug],
            )
        )

        self.assertEqual(response.status_code, 302)
        application = Application.objects.get(applicant=self.user)
        self.assertEqual(
            application.status,
            Application.Status.CORRECTION_REQUIRED,
        )
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.user,
                application=application,
            ).exists()
        )

    def test_duplicate_and_invalid_upload_are_rejected(self):
        self.client.post(
            reverse("application_create", args=[self.service.slug])
        )
        url = reverse(
            "document_upload_service",
            args=[self.service.slug],
        )
        data = {
            "required_document_id": self.document.pk,
            "file": self.pdf_upload(),
        }
        self.assertEqual(self.client.post(url, data).status_code, 302)

        response = self.client.post(url, {
            "required_document_id": self.document.pk,
            "file": self.pdf_upload(),
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn("file", response.context["form"].errors)
        self.assertIn(
            "already uploaded",
            str(response.context["form"].errors["file"]),
        )

        response = self.client.post(url, {
            "required_document_id": self.document.pk,
            "file": SimpleUploadedFile(
                "executable.exe",
                b"MZ-not-a-document",
                content_type="application/octet-stream",
            ),
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors)
