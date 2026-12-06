from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from core.certificate_generation import (
    UNAVAILABLE_VALUE,
    _birth_fields,
    build_verification_qr_png,
    render_birth_certificate_pdf,
)
from core.cin_ocr import CINImageValidationError, OCRDetection, _extract_fields
from core.models import (
    Application,
    ApplicationEvent,
    Citizen,
    CivilStatusRecord,
    FamilyRelationship,
    GeneratedDocument,
    MunicipalService,
    Notification,
    Profile,
    RegistryVerification,
    RequiredDocument,
    User,
    UploadedDocument,
)
from core.certificate_workflows import (
    CIN_EXTRACTION_VERSION,
    extract_cin_candidates,
)


class CivilCertificateWorkflowTests(TestCase):

    def setUp(self):
        self.media_directory = TemporaryDirectory()
        self.addCleanup(self.media_directory.cleanup)
        self.enterContext(
            override_settings(
                MEDIA_ROOT=self.media_directory.name,
                PUBLIC_BASE_URL="",
            )
        )

        self.user = User.objects.create_user(
            email="certificate.citizen@example.com",
            password="Certificate!2026",
            first_name="Test",
            last_name="Requester",
        )
        Profile.objects.create(
            user=self.user,
            role=Profile.Role.CITIZEN,
        )
        self.client.force_login(self.user)

        self.services = {}
        self.documents = {}
        for slug, name in (
            ("birth-certificate-extract", "Birth certificate extract"),
            ("death-certificate-extract", "Death certificate extract"),
            ("marriage-certificate-extract", "Marriage certificate extract"),
        ):
            service = MunicipalService.objects.create(
                name=name,
                slug=slug,
                category="Civil status",
                category_slug="civil-status",
                description=name,
                processing_type=MunicipalService.ProcessingType.AUTOMATIC,
            )
            front_document = RequiredDocument.objects.create(
                service=service,
                name="CIN front side",
                description="Front image of the CIN",
                required=True,
                accepted_file_types="JPG, JPEG, PNG",
                position=1,
            )
            back_document = RequiredDocument.objects.create(
                service=service,
                name="CIN back side",
                description="Back image of the CIN",
                required=True,
                accepted_file_types="JPG, JPEG, PNG",
                position=2,
            )
            self.services[slug] = service
            self.documents[slug] = (front_document, back_document)

        self.adult = self.make_citizen(
            "11111111",
            "Adult",
            "Citizen",
            date(1990, 3, 10),
        )
        self.parent = self.make_citizen(
            "22222222",
            "Parent",
            "Citizen",
            date(1980, 5, 12),
        )
        self.minor_one = self.make_citizen(
            None,
            "Minor",
            "One",
            date(2014, 6, 1),
        )
        self.minor_two = self.make_citizen(
            None,
            "Minor",
            "Two",
            date(2016, 7, 2),
        )
        self.single_parent = self.make_citizen(
            "33333333",
            "Single",
            "Parent",
            date(1985, 1, 5),
        )
        self.single_minor = self.make_citizen(
            None,
            "Single",
            "Minor",
            date(2012, 8, 3),
        )
        for child in (self.minor_one, self.minor_two):
            self.add_parent(self.parent, child)
            self.create_birth_record(child)
        self.add_parent(self.single_parent, self.single_minor)
        self.create_birth_record(self.single_minor)
        self.create_birth_record(self.adult)

        self.deceased = self.make_citizen(
            "44444444",
            "Deceased",
            "Parent",
            date(1950, 1, 4),
        )
        self.death_applicant = self.make_citizen(
            "55555555",
            "Death",
            "Applicant",
            date(1990, 4, 3),
        )
        self.add_parent(self.deceased, self.death_applicant)
        self.create_birth_record(self.deceased)
        CivilStatusRecord.objects.create(
            record_type=CivilStatusRecord.RecordType.DEATH,
            citizen=self.deceased,
            event_date=date(2020, 2, 3),
            reference_number="TEST-DEATH-1",
        )
        self.unrelated = self.make_citizen(
            "66666666",
            "Unrelated",
            "Citizen",
            date(1991, 9, 7),
        )
        self.create_birth_record(self.unrelated)

        self.spouse_one = self.make_citizen(
            "77777777",
            "Spouse",
            "One",
            date(1988, 11, 1),
        )
        self.spouse_two = self.make_citizen(
            "88888888",
            "Spouse",
            "Two",
            date(1989, 12, 2),
        )
        FamilyRelationship.objects.create(
            person=self.spouse_one,
            related_person=self.spouse_two,
            relationship_type=FamilyRelationship.RelationshipType.SPOUSE,
        )
        CivilStatusRecord.objects.create(
            record_type=CivilStatusRecord.RecordType.MARRIAGE,
            citizen=self.spouse_one,
            related_citizen=self.spouse_two,
            event_date=date(2015, 8, 9),
            reference_number="TEST-MARRIAGE-1",
        )

    @staticmethod
    def make_citizen(cin, first_name, last_name, date_of_birth):
        return Citizen.objects.create(
            cin=cin,
            first_name=first_name,
            last_name=last_name,
            date_of_birth=date_of_birth,
            place_of_birth="Tunis",
        )

    @staticmethod
    def add_parent(parent, child):
        return FamilyRelationship.objects.create(
            person=parent,
            related_person=child,
            relationship_type=FamilyRelationship.RelationshipType.FATHER,
        )

    @staticmethod
    def create_birth_record(citizen):
        return CivilStatusRecord.objects.create(
            record_type=CivilStatusRecord.RecordType.BIRTH,
            citizen=citizen,
            event_date=citizen.date_of_birth,
            reference_number=f"TEST-BIRTH-{citizen.pk}",
        )

    @staticmethod
    def cin_image(side, extension=".png"):
        signature = (
            b"\xff\xd8\xff"
            if extension in {".jpg", ".jpeg"}
            else b"\x89PNG\r\n\x1a\n"
        )
        return SimpleUploadedFile(
            f"cin-{side}{extension}",
            signature + side.encode("ascii") + b" image bytes",
            content_type=(
                "image/jpeg"
                if extension in {".jpg", ".jpeg"}
                else "image/png"
            ),
        )

    def create_application_and_upload(self, service_slug):
        service = self.services[service_slug]
        self.client.post(reverse("application_create", args=[service_slug]))
        application = Application.objects.filter(
            applicant=self.user,
            service=service,
        ).order_by("-created_at").first()
        for document, side in zip(
            self.documents[service_slug],
            ("front", "back"),
        ):
            uploaded_file = self.cin_image(side)
            UploadedDocument.objects.create(
                application=application,
                required_document=document,
                file=uploaded_file,
                original_name=uploaded_file.name,
                mime_type="image/png",
                size_bytes=uploaded_file.size,
                sha256=f"test-{side}-{application.pk}",
                version=1,
                is_active=True,
                status=UploadedDocument.Status.PENDING,
            )
        return application

    @staticmethod
    def decode_qr_url(qr_bytes):
        import cv2
        import numpy as np

        qr_image = cv2.imdecode(
            np.frombuffer(qr_bytes, dtype=np.uint8),
            cv2.IMREAD_COLOR,
        )
        detector = cv2.QRCodeDetector()
        for scale in (1, 2, 3):
            image = (
                qr_image
                if scale == 1
                else cv2.resize(
                    qr_image,
                    None,
                    fx=scale,
                    fy=scale,
                    interpolation=cv2.INTER_NEAREST,
                )
            )
            decoded_url, _, _ = detector.detectAndDecode(image)
            if decoded_url:
                return decoded_url
        return ""

    def verify_with_cin(self, service_slug, cin, data=None):
        from unittest.mock import patch

        with patch(
            "core.views.extract_cin_candidates",
            return_value={cin},
        ):
            return self.client.post(
                reverse(
                    "verification_result_service",
                    args=[service_slug],
                ),
                data or {},
            )

    def test_adult_birth_certificate_uses_the_uploaded_cins_citizen(self):
        application = self.create_application_and_upload(
            "birth-certificate-extract",
        )

        response = self.verify_with_cin(
            "birth-certificate-extract",
            self.adult.cin,
        )

        self.assertEqual(response.status_code, 302)
        application.refresh_from_db()
        self.assertEqual(application.status, Application.Status.COMPLETED)
        self.assertEqual(
            application.uploaded_documents.filter(is_active=True).count(),
            2,
        )
        self.assertEqual(application.registry_verifications.count(), 3)
        self.assertEqual(
            application.registry_verifications.filter(
                operation=RegistryVerification.Operation.IDENTITY,
            ).count(),
            1,
        )
        self.assertEqual(
            application.registry_verifications.get(
                operation=RegistryVerification.Operation.CIVIL_STATUS,
            ).subject_citizen,
            self.adult,
        )
        self.assertEqual(
            application.registry_verifications.get(
                operation=RegistryVerification.Operation.ELIGIBILITY,
            ).outcome,
            RegistryVerification.Outcome.VALID,
        )
        self.assertEqual(application.generated_documents.count(), 1)
        document = application.generated_documents.first()
        self.assertEqual(document.citizen, self.adult)
        self.assertEqual(
            document.civil_status_record.reference_number,
            f"TEST-BIRTH-{self.adult.pk}",
        )
        self.assertTrue(document.public_reference.startswith("EBAL-BC-"))
        self.assertTrue(document.verification_token)
        pdf_bytes = Path(document.file.path).read_bytes()
        self.assertTrue(pdf_bytes.startswith(b"%PDF-"))
        self.assertGreater(len(pdf_bytes), 10_000)
        fields = dict(_birth_fields(
            self.adult,
            document.civil_status_record,
        ))
        self.assertEqual(fields["الاسم واللقب"], "Adult Citizen")
        self.assertEqual(fields["مكان الولادة"], "Tunis")
        self.assertEqual(fields["جنس المولود (ذكر أو أنثى)"], UNAVAILABLE_VALUE)

        download = self.client.get(
            reverse(
                "generated_certificate_download",
                args=[document.pk],
            )
        )
        self.assertEqual(download.status_code, 200)
        self.assertEqual(
            b"".join(download.streaming_content)[:5],
            b"%PDF-",
        )
        uploaded_cin = application.uploaded_documents.first()
        cin_download = self.client.get(
            reverse("citizen_document_download", args=[uploaded_cin.pk])
        )
        self.assertEqual(cin_download.status_code, 200)
        self.assertEqual(
            b"".join(cin_download.streaming_content)[:8],
            b"\x89PNG\r\n\x1a\n",
        )
        page = self.client.get(
            reverse(
                "verification_result_service",
                args=["birth-certificate-extract"],
            ),
            {"application_id": application.pk},
        )
        self.assertContains(
            page,
            reverse(
                "application_review_service",
                args=["birth-certificate-extract"],
            ),
        )
        self.assertNotContains(
            page,
            reverse("generated_certificate_download", args=[document.pk]),
        )
        review_url = reverse(
            "application_review_service",
            args=["birth-certificate-extract"],
        )
        review = self.client.get(
            review_url,
            {"application_id": application.pk},
        )
        self.assertEqual(review.status_code, 200)
        self.assertContains(review, "Review your Birth certificate extract request.")
        self.assertContains(review, "10/03/1990")
        self.assertContains(review, "Confirm and continue")
        self.assertNotContains(
            review,
            reverse("generated_certificate_download", args=[document.pk]),
        )
        complete_url = reverse(
            "application_complete_service",
            args=["birth-certificate-extract"],
        )
        confirm = self.client.post(
            complete_url,
            {"application_id": application.pk},
        )
        self.assertRedirects(
            confirm,
            f"{complete_url}?application_id={application.pk}&reviewed=1",
        )
        complete = self.client.get(
            confirm.url,
        )
        self.assertEqual(complete.status_code, 200)
        self.assertContains(complete, "Your Birth certificate extract is ready.")
        self.assertContains(
            complete,
            reverse("generated_certificate_download", args=[document.pk]),
        )
        self.assertContains(
            complete,
            reverse(
                "public_certificate_verification",
                args=[document.verification_token],
            ),
        )
        self.client.post(
            reverse(
                "verification_result_service",
                args=["birth-certificate-extract"],
            ),
            {"application_id": application.pk},
        )
        self.assertEqual(application.generated_documents.count(), 1)

    def test_review_and_complete_are_bound_to_the_owning_applicant(self):
        application = self.create_application_and_upload(
            "birth-certificate-extract",
        )
        self.verify_with_cin(
            "birth-certificate-extract",
            self.adult.cin,
        )
        other_user = User.objects.create_user(
            email="certificate.other@example.com",
            password="Other!2026",
        )
        self.client.force_login(other_user)
        review_url = reverse(
            "application_review_service",
            args=["birth-certificate-extract"],
        )
        complete_url = reverse(
            "application_complete_service",
            args=["birth-certificate-extract"],
        )
        self.assertEqual(
            self.client.get(
                review_url,
                {"application_id": application.pk},
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(
                complete_url,
                {"application_id": application.pk},
            ).status_code,
            404,
        )

    def test_review_and_complete_redirect_when_verification_has_not_passed(self):
        application = self.create_application_and_upload(
            "birth-certificate-extract",
        )
        review_url = reverse(
            "application_review_service",
            args=["birth-certificate-extract"],
        )
        complete_url = reverse(
            "application_complete_service",
            args=["birth-certificate-extract"],
        )
        review = self.client.get(
            review_url,
            {"application_id": application.pk},
        )
        self.assertRedirects(
            review,
            f"{reverse('verification_result_service', args=['birth-certificate-extract'])}?application_id={application.pk}",
        )
        complete = self.client.get(
            complete_url,
            {"application_id": application.pk, "reviewed": "1"},
        )
        self.assertRedirects(
            complete,
            f"{reverse('verification_result_service', args=['birth-certificate-extract'])}?application_id={application.pk}",
        )

    def test_birth_certificate_qr_verifies_publicly_without_private_details(self):
        application = self.create_application_and_upload(
            "birth-certificate-extract",
        )
        self.verify_with_cin(
            "birth-certificate-extract",
            self.adult.cin,
        )
        document = application.generated_documents.get()
        verify_path = reverse(
            "public_certificate_verification",
            kwargs={"token": document.verification_token},
        )
        qr_bytes = build_verification_qr_png(
            f"http://testserver{verify_path}"
        )
        decoded_url = self.decode_qr_url(qr_bytes)
        self.assertEqual(decoded_url, f"http://testserver{verify_path}")

        response = self.client.get(verify_path)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "VALID")
        self.assertContains(response, document.public_reference)
        self.assertContains(response, "Birth certificate extract")
        self.assertContains(response, "not an official Tunisian government")
        self.assertNotContains(response, self.adult.cin)
        self.assertNotContains(response, "Adult Citizen")
        self.assertNotContains(response, "<dd>Tunis</dd>")

        second_application = self.create_application_and_upload(
            "birth-certificate-extract",
        )
        self.verify_with_cin(
            "birth-certificate-extract",
            self.adult.cin,
        )
        second_document = second_application.generated_documents.get()
        self.assertNotEqual(
            document.public_reference,
            second_document.public_reference,
        )
        self.assertNotEqual(
            document.verification_token,
            second_document.verification_token,
        )
        second_verify_path = reverse(
            "public_certificate_verification",
            kwargs={"token": second_document.verification_token},
        )
        second_qr_bytes = build_verification_qr_png(
            f"http://testserver{second_verify_path}"
        )
        second_decoded_url = self.decode_qr_url(second_qr_bytes)
        self.assertEqual(
            second_decoded_url,
            f"http://testserver{second_verify_path}",
        )
        self.assertContains(self.client.get(second_verify_path), "VALID")

    def test_public_certificate_verification_reports_invalid_revoked_and_missing(self):
        application = self.create_application_and_upload(
            "birth-certificate-extract",
        )
        self.verify_with_cin(
            "birth-certificate-extract",
            self.adult.cin,
        )
        document = application.generated_documents.get()

        invalid = self.client.get(
            reverse(
                "public_certificate_verification",
                kwargs={"token": "not-a-real-token"},
            )
        )
        self.assertContains(invalid, "UNAVAILABLE")
        self.assertNotContains(invalid, "Adult Citizen")

        document.revoked_at = timezone.now()
        document.save(update_fields=["revoked_at"])
        revoked = self.client.get(
            reverse(
                "public_certificate_verification",
                kwargs={"token": document.verification_token},
            )
        )
        self.assertContains(revoked, "REVOKED")
        self.assertEqual(
            self.client.get(
                reverse(
                    "generated_certificate_download",
                    args=[document.pk],
                )
            ).status_code,
            404,
        )

        document.revoked_at = None
        document.save(update_fields=["revoked_at"])
        document.file.delete(save=False)
        unavailable = self.client.get(
            reverse(
                "public_certificate_verification",
                kwargs={"token": document.verification_token},
            )
        )
        self.assertContains(unavailable, "UNAVAILABLE")
        self.assertEqual(
            self.client.get(
                reverse(
                    "generated_certificate_download",
                    args=[document.pk],
                )
            ).status_code,
            404,
        )
        result_page = self.client.get(
            reverse(
                "verification_result_service",
                args=["birth-certificate-extract"],
            ),
            {"application_id": application.pk},
        )
        self.assertContains(result_page, "Unavailable")
        self.assertNotContains(
            result_page,
            reverse("generated_certificate_download", args=[document.pk]),
        )

    def test_birth_pdf_renders_registry_arabic_values_without_transliteration(self):
        self.adult.first_name = "ياسين"
        self.adult.last_name = "بلحوت"
        self.adult.gender = Citizen.Gender.MALE
        self.adult.save()
        birth_record = self.adult.civil_status_records.get(
            record_type=CivilStatusRecord.RecordType.BIRTH,
        )

        fields = dict(_birth_fields(self.adult, birth_record))
        self.assertEqual(fields["الاسم واللقب"], "ياسين بلحوت")
        self.assertEqual(
            fields["جنس المولود (ذكر أو أنثى)"],
            "ذكر",
        )
        self.assertEqual(
            fields["اسم الأب ولقبه وحرفته وجنسيته"],
            UNAVAILABLE_VALUE,
        )

        pdf_bytes = render_birth_certificate_pdf(
            self.adult,
            birth_record,
            "http://testserver/verify/preview-token/",
            "EBAL-BC-2026-PREVIEW",
        )
        self.assertTrue(pdf_bytes.startswith(b"%PDF-"))

    def test_yassine_birth_certificate_uses_the_registered_citizen_and_parent_records(self):
        yassine = self.make_citizen(
            "12345678",
            "Yassine",
            "Belhout",
            date(2004, 5, 15),
        )
        yassine.gender = Citizen.Gender.MALE
        yassine.save()
        father = self.make_citizen(
            "22345678",
            "Mohamed",
            "Belhout",
            date(1978, 7, 14),
        )
        mother = self.make_citizen(
            "32345678",
            "Souad",
            "Ayadi",
            date(1980, 3, 22),
        )
        FamilyRelationship.objects.create(
            person=father,
            related_person=yassine,
            relationship_type=FamilyRelationship.RelationshipType.FATHER,
        )
        FamilyRelationship.objects.create(
            person=mother,
            related_person=yassine,
            relationship_type=FamilyRelationship.RelationshipType.MOTHER,
        )
        birth_record = self.create_birth_record(yassine)
        application = self.create_application_and_upload(
            "birth-certificate-extract",
        )

        self.verify_with_cin(
            "birth-certificate-extract",
            yassine.cin,
        )

        certificate = application.generated_documents.get()
        self.assertEqual(certificate.citizen, yassine)
        self.assertEqual(certificate.civil_status_record, birth_record)
        self.assertTrue(certificate.file.name.lower().endswith(".pdf"))
        fields = dict(_birth_fields(yassine, birth_record))
        self.assertEqual(fields["الاسم واللقب"], "Yassine Belhout")
        self.assertEqual(fields["تاريخ الولادة"], "15/05/2004")
        self.assertEqual(fields["مكان الولادة"], "Tunis")
        self.assertEqual(fields["جنس المولود (ذكر أو أنثى)"], "ذكر")
        self.assertTrue(fields["اسم الأب ولقبه وحرفته وجنسيته"].startswith(
            "Mohamed Belhout — "
        ))
        self.assertTrue(fields["اسم الأم ولقبها وحرفتها وجنسيتها"].startswith(
            "Souad Ayadi — "
        ))

    def test_completed_legacy_birth_document_is_upgraded_only_from_valid_evidence(self):
        application = self.create_application_and_upload(
            "birth-certificate-extract",
        )
        self.verify_with_cin(
            "birth-certificate-extract",
            self.adult.cin,
        )
        document = application.generated_documents.get()
        document.file.save(
            "legacy-certificate.txt",
            ContentFile(b"Legacy simulated certificate"),
            save=False,
        )
        document.citizen = None
        document.civil_status_record = None
        document.public_reference = None
        document.verification_token = None
        document.save()
        old_file_name = document.file.name

        result_url = reverse(
            "verification_result_service",
            args=["birth-certificate-extract"],
        )
        first_response = self.client.get(
            result_url,
            {"application_id": application.pk},
        )
        document.refresh_from_db()
        public_reference = document.public_reference
        verification_token = document.verification_token
        self.assertEqual(first_response.status_code, 200)
        self.assertContains(
            first_response,
            reverse(
                "application_review_service",
                args=["birth-certificate-extract"],
            ),
        )
        self.assertNotContains(
            first_response,
            reverse("generated_certificate_download", args=[document.pk]),
        )
        self.assertTrue(document.file.name.lower().endswith(".pdf"))
        self.assertEqual(document.citizen, self.adult)
        self.assertIsNotNone(document.civil_status_record_id)
        self.assertTrue(public_reference)
        self.assertTrue(verification_token)
        self.assertFalse(
            document.file.storage.exists(old_file_name),
        )

        self.client.get(result_url, {"application_id": application.pk})
        document.refresh_from_db()
        self.assertEqual(document.public_reference, public_reference)
        self.assertEqual(document.verification_token, verification_token)
        self.assertEqual(application.generated_documents.count(), 1)

    def test_completed_legacy_birth_document_is_not_upgraded_for_replaced_cin_images(self):
        application = self.create_application_and_upload(
            "birth-certificate-extract",
        )
        self.verify_with_cin(
            "birth-certificate-extract",
            self.adult.cin,
        )
        document = application.generated_documents.get()
        document.file.save(
            "legacy-certificate.txt",
            ContentFile(b"Legacy simulated certificate"),
            save=False,
        )
        document.citizen = None
        document.civil_status_record = None
        document.public_reference = None
        document.verification_token = None
        document.save()
        front_upload = application.uploaded_documents.get(
            required_document=self.documents[
                "birth-certificate-extract"
            ][0],
        )
        front_upload.version += 1
        front_upload.save(update_fields=["version"])

        response = self.client.get(
            reverse(
                "verification_result_service",
                args=["birth-certificate-extract"],
            ),
            {"application_id": application.pk},
        )

        self.assertEqual(response.status_code, 200)
        document.refresh_from_db()
        self.assertTrue(document.file.name.lower().endswith(".txt"))
        self.assertIsNone(document.public_reference)
        self.assertIsNone(document.verification_token)

    def test_another_citizen_cannot_download_a_generated_certificate(self):
        application = self.create_application_and_upload(
            "birth-certificate-extract",
        )
        self.verify_with_cin(
            "birth-certificate-extract",
            self.adult.cin,
        )
        document = application.generated_documents.get()
        other_user = User.objects.create_user(
            email="another.citizen@example.com",
            password="Another!2026",
        )
        self.client.force_login(other_user)

        response = self.client.get(
            reverse(
                "generated_certificate_download",
                args=[document.pk],
            )
        )
        self.assertEqual(response.status_code, 404)

    def test_minor_birth_requires_a_parent_cin_and_selects_the_linked_child(self):
        application = self.create_application_and_upload(
            "birth-certificate-extract",
        )

        response = self.verify_with_cin(
            "birth-certificate-extract",
            self.single_parent.cin,
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            self.single_minor.pk,
            {choice["id"] for choice in response.context["subject_choices"]},
        )
        response = self.client.post(
            reverse(
                "verification_result_service",
                args=["birth-certificate-extract"],
            ),
            {"subject_id": str(self.single_minor.pk)},
        )
        self.assertEqual(response.status_code, 302)
        application.refresh_from_db()
        self.assertEqual(application.status, Application.Status.COMPLETED)
        self.assertEqual(
            application.registry_verifications.get(
                operation=RegistryVerification.Operation.CIVIL_STATUS,
            ).subject_citizen,
            self.single_minor,
        )
        self.assertTrue(
            application.registry_verifications.filter(
                operation=RegistryVerification.Operation.FAMILY_RELATIONSHIP,
                outcome=RegistryVerification.Outcome.VALID,
            ).exists()
        )

    def test_multiple_minor_children_require_an_explicit_subject_selection(self):
        application = self.create_application_and_upload(
            "birth-certificate-extract",
        )
        url = reverse(
            "verification_result_service",
            args=["birth-certificate-extract"],
        )

        from unittest.mock import patch

        with patch(
            "core.views.extract_cin_candidates",
            return_value={self.parent.cin},
        ):
            response = self.client.post(url)
        self.assertEqual(response.status_code, 200)
        choices = response.context["subject_choices"]
        self.assertEqual(
            {choice["id"] for choice in choices},
            {self.parent.pk, self.minor_one.pk, self.minor_two.pk},
        )
        application.refresh_from_db()
        self.assertFalse(application.generated_documents.exists())

        response = self.client.post(
            url,
            {"subject_id": str(self.minor_two.pk)},
        )
        self.assertEqual(response.status_code, 302)
        application.refresh_from_db()
        self.assertEqual(application.status, Application.Status.COMPLETED)
        self.assertEqual(
            application.registry_verifications.get(
                operation=RegistryVerification.Operation.CIVIL_STATUS,
            ).subject_citizen,
            self.minor_two,
        )

    def test_stale_identity_result_is_recomputed_after_extraction_rule_change(self):
        application = self.create_application_and_upload(
            "birth-certificate-extract",
        )
        uploads = {
            upload.required_document.name: upload
            for upload in application.uploaded_documents.filter(is_active=True)
        }
        front = uploads["CIN front side"]
        back = uploads["CIN back side"]
        RegistryVerification.objects.create(
            application=application,
            operation=RegistryVerification.Operation.IDENTITY,
            outcome=RegistryVerification.Outcome.MANUAL_REVIEW,
            details={
                "front_uploaded_document_id": front.pk,
                "front_version": front.version,
                "back_uploaded_document_id": back.pk,
                "back_version": back.version,
                "candidate_count": 2,
                "message": "OCR found multiple candidates.",
            },
        )

        from unittest.mock import patch

        with patch(
            "core.views.extract_cin_candidates",
            return_value={self.adult.cin},
        ) as extract:
            response = self.client.post(
                reverse(
                    "verification_result_service",
                    args=["birth-certificate-extract"],
                )
            )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(extract.call_count, 1)
        latest_identity = application.registry_verifications.filter(
            operation=RegistryVerification.Operation.IDENTITY,
        ).first()
        self.assertEqual(latest_identity.outcome, RegistryVerification.Outcome.VALID)
        self.assertEqual(
            latest_identity.details["cin_extraction_version"],
            CIN_EXTRACTION_VERSION,
        )

    def test_unreadable_cin_stays_manual_review_without_generation(self):
        application = self.create_application_and_upload(
            "birth-certificate-extract",
        )
        from unittest.mock import patch

        with patch("core.views.extract_cin_candidates", return_value=set()):
            response = self.client.post(
                reverse(
                    "verification_result_service",
                    args=["birth-certificate-extract"],
                )
            )

        self.assertEqual(response.status_code, 302)
        application.refresh_from_db()
        self.assertEqual(application.status, Application.Status.MANUAL_REVIEW)
        self.assertFalse(application.generated_documents.exists())
        self.assertEqual(
            application.registry_verifications.get(
                operation=RegistryVerification.Operation.IDENTITY,
            ).outcome,
            RegistryVerification.Outcome.MANUAL_REVIEW,
        )
        self.assertEqual(
            application.uploaded_documents.filter(
                is_active=True,
                verifications__status="manual_review",
            ).distinct().count(),
            2,
        )
        self.assertEqual(
            application.uploaded_documents.first().verifications.first().status,
            "manual_review",
        )
        upload_page = self.client.get(
            reverse(
                "document_upload_service",
                args=["birth-certificate-extract"],
            )
        )
        self.assertEqual(upload_page.context["application"].pk, application.pk)
        self.assertContains(upload_page, "Upload both CIN sides")

    def test_start_verification_without_saved_images_explains_what_is_missing(self):
        service_slug = "birth-certificate-extract"
        self.client.post(reverse("application_create", args=[service_slug]))
        response = self.client.post(
            reverse("verification_result_service", args=[service_slug]),
            follow=True,
        )
        application = Application.objects.get(
            applicant=self.user,
            service=self.services[service_slug],
        )
        self.assertEqual(
            application.status,
            Application.Status.CORRECTION_REQUIRED,
        )
        self.assertContains(response, "Both front and back images")
        self.assertContains(response, "Choose both images and submit the upload form")
        self.assertNotContains(response, ">Start verification")

    def test_cin_missing_from_registry_is_retained_for_manual_review(self):
        application = self.create_application_and_upload(
            "birth-certificate-extract",
        )
        response = self.verify_with_cin(
            "birth-certificate-extract",
            "12345678",
            data={"confirm": "yes"},
        )
        self.assertEqual(response.status_code, 302)
        response = self.client.get(response.url)
        application.refresh_from_db()
        self.assertEqual(
            application.status,
            Application.Status.MANUAL_REVIEW,
        )
        self.assertContains(
            response,
            "The detected CIN number is not available in the citizen registry",
        )
        self.assertContains(response, "Please contact the administration.")
        self.assertEqual(
            application.registry_verifications.get(
                operation=RegistryVerification.Operation.IDENTITY,
            ).outcome,
            RegistryVerification.Outcome.MANUAL_REVIEW,
        )
        self.assertEqual(
            application.uploaded_documents.filter(is_active=True).count(),
            2,
        )
        self.assertContains(
            response,
            "You do not need to upload them again unless the municipality requests it.",
        )
        self.assertFalse(application.generated_documents.exists())

    def test_verification_stays_bound_to_the_application_that_was_opened(self):
        application = self.create_application_and_upload(
            "birth-certificate-extract",
        )
        newer_empty_application = Application.objects.create(
            applicant=self.user,
            service=self.services["birth-certificate-extract"],
            status=Application.Status.DOCUMENTS_PENDING,
        )

        response = self.verify_with_cin(
            "birth-certificate-extract",
            self.adult.cin,
            data={"application_id": str(application.pk)},
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn(f"application_id={application.pk}", response.url)
        application.refresh_from_db()
        newer_empty_application.refresh_from_db()
        self.assertEqual(application.status, Application.Status.COMPLETED)
        self.assertEqual(
            newer_empty_application.status,
            Application.Status.DOCUMENTS_PENDING,
        )
        result_page = self.client.get(response.url)
        self.assertContains(result_page, application.reference_number)

    def test_death_certificate_requires_parent_or_child_relationship(self):
        application = self.create_application_and_upload(
            "death-certificate-extract",
        )
        response = self.verify_with_cin(
            "death-certificate-extract",
            self.death_applicant.cin,
        )
        self.assertEqual(response.status_code, 302)
        application.refresh_from_db()
        self.assertEqual(application.status, Application.Status.COMPLETED)
        self.assertEqual(
            application.registry_verifications.get(
                operation=RegistryVerification.Operation.FAMILY_RELATIONSHIP,
            ).outcome,
            RegistryVerification.Outcome.VALID,
        )
        self.assertEqual(
            application.registry_verifications.get(
                operation=RegistryVerification.Operation.CIVIL_STATUS,
            ).subject_citizen,
            self.deceased,
        )

        rejected = self.create_application_and_upload(
            "death-certificate-extract",
        )
        response = self.verify_with_cin(
            "death-certificate-extract",
            self.unrelated.cin,
        )
        self.assertEqual(response.status_code, 302)
        rejected.refresh_from_db()
        self.assertEqual(rejected.status, Application.Status.REJECTED)
        self.assertFalse(rejected.generated_documents.exists())
        self.assertEqual(
            rejected.registry_verifications.get(
                operation=RegistryVerification.Operation.ELIGIBILITY,
            ).outcome,
            RegistryVerification.Outcome.INVALID,
        )
        self.assertEqual(
            rejected.registry_verifications.get(
                operation=RegistryVerification.Operation.FAMILY_RELATIONSHIP,
            ).outcome,
            RegistryVerification.Outcome.INVALID,
        )

    def test_marriage_certificate_is_available_to_either_spouse(self):
        application = self.create_application_and_upload(
            "marriage-certificate-extract",
        )
        response = self.verify_with_cin(
            "marriage-certificate-extract",
            self.spouse_two.cin,
        )

        self.assertEqual(response.status_code, 302)
        application.refresh_from_db()
        self.assertEqual(application.status, Application.Status.COMPLETED)
        self.assertEqual(
            application.registry_verifications.get(
                operation=RegistryVerification.Operation.CIVIL_STATUS,
            ).details["record_reference"],
            "TEST-MARRIAGE-1",
        )
        self.assertEqual(
            application.registry_verifications.get(
                operation=RegistryVerification.Operation.FAMILY_RELATIONSHIP,
            ).outcome,
            RegistryVerification.Outcome.VALID,
        )
        certificate = Path(
            application.generated_documents.first().file.path
        ).read_text(encoding="utf-8")
        self.assertIn("Spouse 1: Spouse One", certificate)
        self.assertIn("Spouse 2: Spouse Two", certificate)

    def test_both_cin_side_images_are_required_together(self):
        service_slug = "birth-certificate-extract"
        service = self.services[service_slug]
        self.client.post(reverse("application_create", args=[service_slug]))
        application = Application.objects.filter(
            applicant=self.user,
            service=service,
        ).order_by("-created_at").first()

        response = self.client.post(
            reverse("document_upload_service", args=[service_slug]),
            {
                "front_file": self.cin_image("front"),
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            UploadedDocument.objects.filter(application=application).exists()
        )
        self.assertContains(response, "Upload CIN front side")
        self.assertContains(response, "Upload CIN back side")
        self.assertContains(response, "This field is required")

    def test_jpg_and_jpeg_cin_images_are_accepted(self):
        service_slug = "birth-certificate-extract"
        self.client.post(reverse("application_create", args=[service_slug]))
        from unittest.mock import patch

        with patch(
            "core.views.extract_cin_candidates",
            return_value={self.adult.cin},
        ):
            response = self.client.post(
                reverse("document_upload_service", args=[service_slug]),
                {
                    "front_file": self.cin_image("front", ".jpg"),
                    "back_file": self.cin_image("back", ".jpeg"),
                },
            )
        self.assertEqual(response.status_code, 302)
        application = Application.objects.filter(
            applicant=self.user,
            service=self.services[service_slug],
        ).order_by("-created_at").first()
        self.assertEqual(
            set(
                application.uploaded_documents.filter(is_active=True)
                .values_list("mime_type", flat=True)
            ),
            {"image/jpeg"},
        )

    def test_uploading_unregistered_cin_saves_images_for_manual_review(self):
        service_slug = "birth-certificate-extract"
        self.client.post(reverse("application_create", args=[service_slug]))
        from unittest.mock import patch

        with patch(
            "core.views.extract_cin_candidates",
            return_value={"12345678"},
        ) as extract:
            response = self.client.post(
                reverse("document_upload_service", args=[service_slug]),
                {
                    "front_file": self.cin_image("front"),
                    "back_file": self.cin_image("back"),
                },
                follow=True,
            )

        application = Application.objects.get(
            applicant=self.user,
            service=self.services[service_slug],
        )
        self.assertEqual(extract.call_count, 1)
        self.assertEqual(
            application.uploaded_documents.filter(is_active=True).count(),
            2,
        )
        self.assertEqual(
            application.status,
            Application.Status.MANUAL_REVIEW,
        )
        self.assertContains(
            response,
            "The detected CIN number is not available in the citizen registry",
        )
        self.assertContains(response, "Please contact the administration.")

    def test_unreadable_images_go_to_manual_review_instead_of_server_error(self):
        service_slug = "birth-certificate-extract"
        self.client.post(reverse("application_create", args=[service_slug]))
        from unittest.mock import patch

        with patch(
            "core.views.extract_cin_candidates",
            side_effect=ValueError("not a readable image"),
        ):
            response = self.client.post(
                reverse("document_upload_service", args=[service_slug]),
                {
                    "front_file": self.cin_image("front"),
                    "back_file": self.cin_image("back"),
                },
            )
        self.assertEqual(response.status_code, 302)
        application = Application.objects.get(
            applicant=self.user,
            service=self.services[service_slug],
        )
        self.assertEqual(
            application.status,
            Application.Status.MANUAL_REVIEW,
        )
        response = self.client.get(response.url)
        self.assertContains(response, "could not read one or both CIN images")

    def test_wrong_side_image_requires_correction_without_ocr(self):
        service_slug = "birth-certificate-extract"
        self.client.post(reverse("application_create", args=[service_slug]))
        message = (
            "The uploaded image appears to show the CIN back side, "
            "not the expected front side."
        )

        with patch(
            "core.views.extract_cin_candidates",
            side_effect=CINImageValidationError("wrong_side", message),
        ) as extract:
            response = self.client.post(
                reverse("document_upload_service", args=[service_slug]),
                {
                    "front_file": self.cin_image("front"),
                    "back_file": self.cin_image("back"),
                },
            )

        application = Application.objects.get(
            applicant=self.user,
            service=self.services[service_slug],
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(application.status, Application.Status.CORRECTION_REQUIRED)
        self.assertEqual(extract.call_count, 1)
        self.assertEqual(
            application.registry_verifications.get(
                operation=RegistryVerification.Operation.IDENTITY,
            ).outcome,
            RegistryVerification.Outcome.INVALID,
        )
        self.assertContains(self.client.get(response.url), message)

    def test_uncertain_image_classification_routes_to_manual_review(self):
        service_slug = "birth-certificate-extract"
        self.client.post(reverse("application_create", args=[service_slug]))
        message = "The CIN image is too unclear to classify reliably."

        with patch(
            "core.views.extract_cin_candidates",
            side_effect=CINImageValidationError("uncertain", message),
        ):
            response = self.client.post(
                reverse("document_upload_service", args=[service_slug]),
                {
                    "front_file": self.cin_image("front"),
                    "back_file": self.cin_image("back"),
                },
            )

        application = Application.objects.get(
            applicant=self.user,
            service=self.services[service_slug],
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(application.status, Application.Status.MANUAL_REVIEW)
        self.assertEqual(
            application.registry_verifications.get(
                operation=RegistryVerification.Operation.IDENTITY,
            ).outcome,
            RegistryVerification.Outcome.MANUAL_REVIEW,
        )
        self.assertContains(self.client.get(response.url), message)

    def test_cin_upload_page_shows_both_image_previews(self):
        application = self.create_application_and_upload(
            "birth-certificate-extract",
        )
        response = self.client.get(
            reverse(
                "document_upload_service",
                args=["birth-certificate-extract"],
            )
        )
        self.assertContains(response, 'id="id_front_file"')
        self.assertContains(response, 'id="id_back_file"')
        self.assertContains(response, 'id="cin-front-preview"')
        self.assertContains(response, 'id="cin-back-preview"')
        self.assertContains(response, "Both images are required")

        front = application.uploaded_documents.get(
            required_document__name="CIN front side",
            is_active=True,
        )
        preview = self.client.get(
            reverse("citizen_document_preview", args=[front.pk])
        )
        self.assertEqual(preview.status_code, 200)
        self.assertEqual(preview["Content-Type"], "image/png")
        self.assertIn("inline", preview["Content-Disposition"])
        b"".join(preview.streaming_content)

    def test_ocr_processes_the_front_and_back_images_independently(self):
        from unittest.mock import patch

        application = self.create_application_and_upload(
            "birth-certificate-extract",
        )
        documents = {
            upload.required_document.name: upload
            for upload in application.uploaded_documents.filter(is_active=True)
        }

        sequence = []

        def prepare(image, side):
            sequence.append(("validate", side))
            return object()

        def recognize(image, side, ocr_engine=None, prepared_image=None):
            sequence.append(("ocr", side))
            detection = OCRDetection(
                text=self.adult.cin,
                confidence=0.98,
                polygon=[
                    [380, 150],
                    [520, 150],
                    [520, 180],
                    [380, 180],
                ],
            )
            fields = _extract_fields(side, [detection], 1000, 500)
            return {
                "detected_text": [{"text": self.adult.cin}],
                "fields": fields,
            }, {}

        with (
            patch("core.certificate_workflows._new_ocr_engine") as new_engine,
            patch(
                "core.certificate_workflows._prepare_cin_image",
                side_effect=prepare,
            ),
            patch(
                "core.certificate_workflows.recognize_cin",
                side_effect=recognize,
            ),
        ):
            new_engine.return_value = object()
            candidates = extract_cin_candidates(
                documents["CIN front side"],
                documents["CIN back side"],
            )

        self.assertEqual(candidates, {self.adult.cin})
        self.assertEqual(
            Citizen.objects.filter(cin__in=candidates).get(),
            self.adult,
        )
        self.assertEqual(
            sequence,
            [
                ("validate", "front"),
                ("validate", "back"),
                ("ocr", "front"),
                ("ocr", "back"),
            ],
        )

    def test_only_front_region_candidates_are_returned_for_manual_review(self):
        from unittest.mock import patch

        application = self.create_application_and_upload(
            "birth-certificate-extract",
        )
        documents = {
            upload.required_document.name: upload
            for upload in application.uploaded_documents.filter(is_active=True)
        }

        def recognize(image, side, ocr_engine=None, prepared_image=None):
            number_texts = (
                ("12345678", "87654321")
                if side == "front"
                else ("11112222",)
            )
            detections = [
                OCRDetection(
                    text=text,
                    confidence=0.98,
                    polygon=[
                        [380, 150],
                        [520, 150],
                        [520, 180],
                        [380, 180],
                    ],
                )
                for text in number_texts
            ]
            return {
                "detected_text": [
                    {"text": detection.text}
                    for detection in detections
                ],
                "fields": _extract_fields(side, detections, 1000, 500),
            }, {}

        with (
            patch("core.certificate_workflows._new_ocr_engine"),
            patch(
                "core.certificate_workflows._prepare_cin_image",
                side_effect=lambda image, side: object(),
            ),
            patch(
                "core.certificate_workflows.recognize_cin",
                side_effect=recognize,
            ),
        ):
            candidates = extract_cin_candidates(
                documents["CIN front side"],
                documents["CIN back side"],
            )

        self.assertEqual(candidates, {"12345678", "87654321"})

    def test_multiple_marriage_records_require_record_selection(self):
        second_spouse = self.make_citizen(
            "99999999",
            "Spouse",
            "Three",
            date(1990, 1, 1),
        )
        FamilyRelationship.objects.create(
            person=self.spouse_one,
            related_person=second_spouse,
            relationship_type=FamilyRelationship.RelationshipType.SPOUSE,
        )
        CivilStatusRecord.objects.create(
            record_type=CivilStatusRecord.RecordType.MARRIAGE,
            citizen=self.spouse_one,
            related_citizen=second_spouse,
            event_date=date(2018, 5, 6),
            reference_number="TEST-MARRIAGE-2",
        )
        application = self.create_application_and_upload(
            "marriage-certificate-extract",
        )
        url = reverse(
            "verification_result_service",
            args=["marriage-certificate-extract"],
        )
        from unittest.mock import patch

        with patch(
            "core.views.extract_cin_candidates",
            return_value={self.spouse_one.cin},
        ):
            response = self.client.post(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["subject_choices"]), 2)
        self.assertFalse(application.generated_documents.exists())
