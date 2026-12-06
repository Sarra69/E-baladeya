from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from core.models import (
    Application,
    ApplicationEvent,
    EmployeeComment,
    GeneratedDocument,
    MunicipalService,
    Notification,
    Profile,
    RequiredDocument,
    UploadedDocument,
    User,
)
from core.workflows import (
    InvalidStatusTransitionError,
    approve_application,
    reject_application,
)


VALID_PDF = b"%PDF-1.4\n1 0 obj << /Type /Catalog >> endobj\n%%EOF\n"


class EmployeeAndPortalWorkflowTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.password = "SecurePass!2026"

        cls.citizen = User.objects.create_user(
            email="citizen.portal@example.com",
            password=cls.password,
            first_name="Yomna",
            last_name="Citizen",
        )
        Profile.objects.create(
            user=cls.citizen,
            phone="+216 20 111 222",
            cin="12345678",
            municipality="Tunis",
            role=Profile.Role.CITIZEN,
        )

        cls.other_citizen = User.objects.create_user(
            email="other.portal@example.com",
            password=cls.password,
            first_name="Other",
            last_name="Citizen",
        )
        Profile.objects.create(
            user=cls.other_citizen,
            role=Profile.Role.CITIZEN,
        )

        cls.employee = User.objects.create_user(
            email="agent.portal@example.com",
            password=cls.password,
            first_name="Yosser",
            last_name="Kallel",
        )
        Profile.objects.create(
            user=cls.employee,
            municipality="Tunis",
            role=Profile.Role.EMPLOYEE,
        )

        cls.admin = User.objects.create_user(
            email="admin.portal@example.com",
            password=cls.password,
            first_name="Admin",
            last_name="Platform",
        )
        Profile.objects.create(
            user=cls.admin,
            role=Profile.Role.ADMINISTRATOR,
        )

        cls.manual_service = MunicipalService.objects.create(
            name="Business authorization",
            slug="business-authorization",
            category="Local authorizations",
            category_slug="authorizations",
            description="Business authorization test service",
            issuing_authority="Municipal Administration",
            processing_type=MunicipalService.ProcessingType.MANUAL_REVIEW,
        )
        cls.manual_req_doc = RequiredDocument.objects.create(
            service=cls.manual_service,
            name="Commercial registration",
            description="PDF copy",
            required=True,
            accepted_file_types="PDF, JPG, PNG",
        )

        cls.auto_service = MunicipalService.objects.create(
            name="Signature legalization",
            slug="signature-legalization",
            category="Certification",
            category_slug="certification",
            description="Instant signature legalization",
            issuing_authority="Municipal Administration",
            processing_type=MunicipalService.ProcessingType.AUTOMATIC,
        )
        cls.auto_req_doc = RequiredDocument.objects.create(
            service=cls.auto_service,
            name="Signed document",
            description="PDF copy",
            required=True,
            accepted_file_types="PDF",
        )

    def _create_manual_application(self, status=Application.Status.MANUAL_REVIEW):
        app = Application.objects.create(
            applicant=self.citizen,
            service=self.manual_service,
            status=status,
        )
        doc = UploadedDocument(
            application=app,
            required_document=self.manual_req_doc,
            original_name="business-reg.pdf",
            mime_type="application/pdf",
            size_bytes=len(VALID_PDF),
            sha256="b" * 64,
            version=1,
            is_active=True,
            status=UploadedDocument.Status.PENDING,
        )
        doc.file.save("business-reg.pdf", SimpleUploadedFile("business-reg.pdf", VALID_PDF), save=False)
        doc.save()
        return app, doc

    def test_employee_login_redirects_to_administration_portal(self):
        response = self.client.post(
            reverse("login"),
            {"username": self.employee.email, "password": self.password},
        )
        self.assertRedirects(response, reverse("employee_dashboard"))

    def test_employee_queue_shows_real_requests_and_filters(self):
        app, _ = self._create_manual_application(Application.Status.MANUAL_REVIEW)
        self.client.force_login(self.employee)

        response = self.client.get(reverse("employee_dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, app.reference_number)
        self.assertEqual(response.context["awaiting_review"], 1)

        filtered = self.client.get(
            reverse("employee_dashboard"),
            {"status": "rejected"},
        )
        self.assertNotContains(filtered, app.reference_number)

    def test_employee_can_preview_and_download_citizen_document_but_citizen_cannot(self):
        app, doc = self._create_manual_application()

        self.client.force_login(self.citizen)
        self.assertEqual(
            self.client.get(reverse("employee_document_download", args=[doc.pk])).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(reverse("employee_document_preview", args=[doc.pk])).status_code,
            403,
        )

        self.client.force_login(self.employee)
        dl = self.client.get(reverse("employee_document_download", args=[doc.pk]))
        self.assertEqual(dl.status_code, 200)
        dl.close()
        prev = self.client.get(reverse("employee_document_preview", args=[doc.pk]))
        self.assertEqual(prev.status_code, 200)
        prev.close()

    def test_employee_assign_comment_and_request_additional_docs_allows_citizen_reupload(self):
        app, _ = self._create_manual_application()
        self.client.force_login(self.employee)

        # Assign
        resp = self.client.post(reverse("employee_application_assign", args=[app.pk]))
        self.assertEqual(resp.status_code, 302)
        app.refresh_from_db()
        self.assertEqual(app.assigned_employee, self.employee)

        # Public comment sends notification + email
        mail.outbox.clear()
        self.client.post(
            reverse("employee_application_comment", args=[app.pk]),
            {"text": "Please verify your trade name.", "visibility": "public"},
        )
        self.assertEqual(EmployeeComment.objects.filter(application=app).count(), 1)
        self.assertEqual(len(mail.outbox), 1)

        # Request additional documents
        mail.outbox.clear()
        resp = self.client.post(
            reverse("employee_application_request_docs", args=[app.pk]),
            {"reason": "Upload updated tax registration certificate."},
        )
        self.assertEqual(resp.status_code, 302)
        app.refresh_from_db()
        self.assertEqual(app.status, Application.Status.ADDITIONAL_DOCUMENTS_REQUIRED)
        self.assertEqual(len(mail.outbox), 1)

        # Citizen can open document_upload for this exact additional_documents_required application
        self.client.force_login(self.citizen)
        upload_url = f"{reverse('document_upload_service', args=[self.manual_service.slug])}?application_id={app.pk}"
        page = self.client.get(upload_url)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Upload updated tax registration certificate.")

    def test_employee_approval_generates_pdf_with_qr_and_notifies_citizen(self):
        app, _ = self._create_manual_application()
        self.client.force_login(self.employee)
        mail.outbox.clear()

        resp = self.client.post(
            reverse("employee_application_approve", args=[app.pk]),
            {"note": "Approved by Tunis municipal office."},
        )
        self.assertEqual(resp.status_code, 302)

        app.refresh_from_db()
        self.assertEqual(app.status, Application.Status.COMPLETED)
        self.assertIsNotNone(app.decision_at)
        self.assertEqual(len(mail.outbox), 1)
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.citizen,
                application=app,
                notification_type=Notification.NotificationType.COMPLETED,
            ).exists()
        )

        generated = GeneratedDocument.objects.get(application=app)
        self.assertTrue(generated.file.name.endswith(".pdf"))
        self.assertIsNotNone(generated.public_reference)
        self.assertIsNotNone(generated.verification_token)

        # Public QR verification page shows VALID
        qr_resp = self.client.get(
            reverse("public_certificate_verification", args=[generated.verification_token])
        )
        self.assertEqual(qr_resp.status_code, 200)
        self.assertContains(qr_resp, "VALID")

        # Citizen sees tracking detail & can download; other citizen gets 404
        self.client.force_login(self.citizen)
        detail = self.client.get(reverse("citizen_application_detail", args=[app.pk]))
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, app.reference_number)
        self.assertContains(detail, generated.public_reference)
        dl = self.client.get(reverse("generated_certificate_download", args=[generated.pk]))
        self.assertEqual(dl.status_code, 200)
        dl.close()

        self.client.force_login(self.other_citizen)
        self.assertEqual(
            self.client.get(reverse("generated_certificate_download", args=[generated.pk])).status_code,
            404,
        )

    def test_employee_rejection_requires_reason_and_blocks_subsequent_approval(self):
        app, _ = self._create_manual_application()
        self.client.force_login(self.employee)
        mail.outbox.clear()

        # Missing reason does not reject
        self.client.post(reverse("employee_application_reject", args=[app.pk]), {"reason": ""})
        app.refresh_from_db()
        self.assertEqual(app.status, Application.Status.MANUAL_REVIEW)

        # Valid rejection
        self.client.post(
            reverse("employee_application_reject", args=[app.pk]),
            {"reason": "Zoning rules prohibit commercial use on this parcel."},
        )
        app.refresh_from_db()
        self.assertEqual(app.status, Application.Status.REJECTED)
        self.assertIn("Zoning rules", app.rejection_reason)
        self.assertEqual(len(mail.outbox), 1)

        # Transition rejected -> approved must be rejected by state machine
        with self.assertRaises(InvalidStatusTransitionError):
            approve_application(app, self.employee)

    @override_settings(VERIFICATION_PROVIDER="smart")
    def test_smart_verification_provider_scores_and_auto_generates_pdf(self):
        self.client.force_login(self.citizen)
        self.client.post(
            reverse("application_create", args=[self.auto_service.slug]),
            {"document_title": "Rental agreement", "copies_count": "2"},
        )
        app = Application.objects.get(applicant=self.citizen, service=self.auto_service)
        self.assertTrue(app.fields.filter(field_name="document_title").exists())

        self.client.post(
            reverse("document_upload_service", args=[self.auto_service.slug]),
            {
                "required_document_id": self.auto_req_doc.pk,
                "file": SimpleUploadedFile("signed.pdf", VALID_PDF, content_type="application/pdf"),
            },
        )
        resp = self.client.post(
            reverse("verification_result_service", args=[self.auto_service.slug]),
            {"application_id": app.pk},
        )
        self.assertEqual(resp.status_code, 302)
        app.refresh_from_db()
        self.assertEqual(app.status, Application.Status.COMPLETED)
        gen = GeneratedDocument.objects.get(application=app)
        self.assertTrue(gen.file.name.endswith(".pdf"))
        self.assertIsNotNone(gen.verification_token)

    def test_citizen_notifications_profile_and_cancel_draft(self):
        app = Application.objects.create(
            applicant=self.citizen,
            service=self.manual_service,
            status=Application.Status.DOCUMENTS_PENDING,
        )
        notif = Notification.objects.create(
            recipient=self.citizen,
            application=app,
            title="Reminder",
            body="Upload your supporting file.",
        )

        self.client.force_login(self.citizen)

        # Mark notification read
        resp = self.client.get(reverse("citizen_notifications"))
        self.assertContains(resp, "Reminder")
        self.client.post(reverse("mark_notification_read", args=[notif.pk]))
        notif.refresh_from_db()
        self.assertTrue(notif.is_read)

        # Update profile
        self.client.post(
            reverse("citizen_profile"),
            {
                "first_name": "Yomna",
                "last_name": "Updated",
                "phone": "+216 99 000 111",
                "cin": "87654321",
                "municipality": "Sfax",
                "address": "Rue de la République",
            },
        )
        self.citizen.refresh_from_db()
        self.assertEqual(self.citizen.last_name, "Updated")
        self.assertEqual(self.citizen.profile.municipality, "Sfax")

        # Cancel own draft application
        self.client.post(reverse("citizen_application_cancel", args=[app.pk]))
        app.refresh_from_db()
        self.assertEqual(app.status, Application.Status.CANCELLED)

    def test_analytics_csv_export_admin_settings_and_revocation(self):
        app, _ = self._create_manual_application()
        approve_application(app, self.employee, note="OK")
        gen = GeneratedDocument.objects.get(application=app)

        # Employee can view analytics & export CSV, but NOT access admin settings
        self.client.force_login(self.employee)
        analytics_resp = self.client.get(reverse("analytics"))
        self.assertEqual(analytics_resp.status_code, 200)
        self.assertEqual(analytics_resp.context["total_requests"], 1)

        csv_resp = self.client.get(reverse("analytics_export_csv"))
        self.assertEqual(csv_resp.status_code, 200)
        self.assertIn("text/csv", csv_resp["Content-Type"])
        self.assertIn(app.reference_number, csv_resp.content.decode("utf-8"))

        self.assertEqual(self.client.get(reverse("admin_settings")).status_code, 403)

        # Administrator can access settings, update service, and revoke certificate
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("admin_settings")).status_code, 200)

        self.client.post(
            reverse("admin_settings"),
            {
                "action": "update_service",
                "service_id": self.manual_service.pk,
                "processing_type": MunicipalService.ProcessingType.MANUAL_REVIEW,
                "is_active": "0",
            },
        )
        self.manual_service.refresh_from_db()
        self.assertFalse(self.manual_service.is_active)

        self.client.post(reverse("employee_revoke_document", args=[gen.pk]))
        qr_resp = self.client.get(
            reverse("public_certificate_verification", args=[gen.verification_token])
        )
        self.assertContains(qr_resp, "REVOKED")

    def test_multilingual_language_switcher_and_health_check(self):
        health = self.client.get(reverse("health_check"))
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json()["status"], "ok")

        # Switch to French
        self.client.post(reverse("set_language"), {"language": "fr", "next": "/"})
        fr_home = self.client.get(reverse("home"))
        self.assertContains(fr_home, 'lang="fr"')
        self.assertContains(fr_home, "Le portail numérique des")

        # Switch to Arabic (RTL)
        self.client.post(reverse("set_language"), {"language": "ar", "next": "/"})
        ar_home = self.client.get(reverse("home"))
        self.assertContains(ar_home, 'lang="ar" dir="rtl"')
        self.assertContains(ar_home, "البوابة الرقمية")

    def test_admin_can_edit_and_delete_citizens_accounts_and_services_in_db(self):
        from core.models import Citizen, CivilStatusRecord

        # Regular employee cannot POST edits to citizens directory (403) and does not see edit modals
        self.client.force_login(self.employee)
        for tab_name in ("registry", "documents", "accounts"):
            emp_get = self.client.get(reverse("employee_citizens_directory") + f"?tab={tab_name}")
            self.assertEqual(emp_get.status_code, 200)
            self.assertNotContains(emp_get, 'id="editCitizenModal"')
            self.assertNotContains(emp_get, 'name="action" value="delete_citizen"')

        res_forbid = self.client.post(
            reverse("employee_citizens_directory"),
            {"action": "create_citizen", "first_name": "Test", "last_name": "User", "date_of_birth": "1995-01-01"},
        )
        self.assertEqual(res_forbid.status_code, 403)

        # Administrator sees edit/delete modals across all 3 tabs and settings
        self.client.force_login(self.admin)
        for tab_name in ("registry", "documents", "accounts"):
            adm_get = self.client.get(reverse("employee_citizens_directory") + f"?tab={tab_name}")
            self.assertEqual(adm_get.status_code, 200)
        adm_reg = self.client.get(reverse("employee_citizens_directory") + "?tab=registry")
        self.assertContains(adm_reg, 'id="editCitizenModal"')
        adm_acc = self.client.get(reverse("employee_citizens_directory") + "?tab=accounts")
        self.assertContains(adm_acc, 'id="editAccountModal"')
        adm_set = self.client.get(reverse("admin_settings"))
        self.assertEqual(adm_set.status_code, 200)
        self.assertContains(adm_set, 'id="editUserModal"')
        self.assertContains(adm_set, 'id="editServiceModal"')
        self.client.post(
            reverse("employee_citizens_directory"),
            {
                "action": "create_citizen",
                "next_tab": "registry",
                "first_name": "Nadia",
                "last_name": "Mansour",
                "cin": "19998877",
                "gender": "female",
                "date_of_birth": "1992-05-10",
                "place_of_birth": "Sousse",
                "occupation": "Architect",
            },
        )
        cit = Citizen.objects.get(cin="19998877")
        self.assertEqual(cit.first_name, "Nadia")

        self.client.post(
            reverse("employee_citizens_directory"),
            {
                "action": "update_citizen",
                "next_tab": "registry",
                "citizen_id": cit.pk,
                "first_name": "Nadia-Updated",
                "last_name": "Mansour",
                "cin": "19998877",
                "gender": "female",
                "date_of_birth": "1992-05-10",
                "place_of_birth": "Monastir",
                "occupation": "Lead Architect",
                "vital_status": "deceased",
                "death_date": "2025-11-01",
            },
        )
        cit.refresh_from_db()
        self.assertEqual(cit.first_name, "Nadia-Updated")
        self.assertEqual(cit.place_of_birth, "Monastir")
        death_rec = CivilStatusRecord.objects.get(
            citizen=cit, record_type=CivilStatusRecord.RecordType.DEATH
        )
        self.assertEqual(death_rec.status, CivilStatusRecord.Status.REGISTERED)

        # Even if an issued GeneratedDocument references the death record (PROTECT FK),
        # switching back from deceased -> alive voids the death record cleanly so citizen becomes alive.
        cert_app = Application.objects.create(applicant=self.citizen, service=MunicipalService.objects.first())
        cert_doc = GeneratedDocument.objects.create(
            application=cert_app,
            citizen=cit,
            civil_status_record=death_rec,
            document_type="Death certificate",
            delivery_status=GeneratedDocument.DeliveryStatus.AVAILABLE,
        )
        self.client.post(
            reverse("employee_citizens_directory"),
            {
                "action": "update_citizen",
                "next_tab": "registry",
                "citizen_id": cit.pk,
                "first_name": "Nadia-Updated",
                "last_name": "Mansour",
                "cin": "19998877",
                "gender": "female",
                "date_of_birth": "1992-05-10",
                "place_of_birth": "Monastir",
                "occupation": "Lead Architect",
                "vital_status": "alive",
                "death_date": "",
            },
        )
        cit.refresh_from_db()
        death_rec.refresh_from_db()
        self.assertTrue(cit.is_alive)
        self.assertEqual(death_rec.status, CivilStatusRecord.Status.VOID)
        # Clean up linked GeneratedDocument so delete_citizen at end of test can hard-delete cit
        cert_doc.delete()
        cert_app.delete()

        # Admin can edit platform account in real DB
        self.client.post(
            reverse("employee_citizens_directory"),
            {
                "action": "update_account",
                "next_tab": "accounts",
                "user_id": self.citizen.pk,
                "first_name": "EditedCitizen",
                "last_name": self.citizen.last_name,
                "email": self.citizen.email,
                "cin": "12345678",
                "phone": "22111333",
                "role": Profile.Role.CITIZEN,
                "is_active": "1",
            },
        )
        self.citizen.refresh_from_db()
        self.assertEqual(self.citizen.first_name, "EditedCitizen")
        self.assertEqual(self.citizen.profile.cin, "12345678")

        # Admin can add & delete a marriage CivilStatusRecord (auto-linking spouse)
        spouse = Citizen.objects.create(
            cin="19998878",
            first_name="Karim",
            last_name="Trabelsi",
            gender="male",
            date_of_birth="1990-02-14",
            place_of_birth="Tunis",
            occupation="Engineer",
        )
        self.client.post(
            reverse("employee_citizens_directory"),
            {
                "action": "create_civil_record",
                "next_tab": "documents",
                "record_type": CivilStatusRecord.RecordType.MARRIAGE,
                "citizen_id": cit.pk,
                "related_citizen_id": spouse.pk,
                "event_date": "2019-07-20",
                "reference_number": "ADMIN-MAR-TEST-01",
            },
        )
        mar_rec = CivilStatusRecord.objects.get(reference_number="ADMIN-MAR-TEST-01")
        self.client.post(
            reverse("employee_citizens_directory"),
            {"action": "delete_civil_record", "next_tab": "documents", "record_id": mar_rec.pk},
        )
        self.assertFalse(CivilStatusRecord.objects.filter(pk=mar_rec.pk).exists())

        # Admin can edit and delete MunicipalService & Users from admin settings in real DB
        extra_svc = MunicipalService.objects.create(
            name="Temp Municipal Permit",
            slug="temp-municipal-permit",
            category="Local authorizations",
            category_slug="local-authorizations",
            description="Temporary test service",
            fee="2.000 TND",
            processing_type=MunicipalService.ProcessingType.MANUAL_REVIEW,
            is_active=True,
        )
        self.client.post(
            reverse("admin_settings"),
            {
                "action": "update_service",
                "service_id": extra_svc.pk,
                "service_name": "Updated Municipal Permit",
                "category_slug": "urbanism",
                "description": "Updated description",
                "fee": "5.000 TND",
                "processing_type": MunicipalService.ProcessingType.AUTOMATIC,
                "is_active": "1",
            },
        )
        extra_svc.refresh_from_db()
        self.assertEqual(extra_svc.name, "Updated Municipal Permit")
        self.assertEqual(extra_svc.fee, "5.000 TND")
        self.assertEqual(extra_svc.processing_type, MunicipalService.ProcessingType.AUTOMATIC)

        self.client.post(
            reverse("admin_settings"),
            {"action": "delete_service", "service_id": extra_svc.pk},
        )
        self.assertFalse(MunicipalService.objects.filter(pk=extra_svc.pk).exists())

        temp_user = User.objects.create_user(email="temp.del@example.com", password="TempPassword!123")
        Profile.objects.get_or_create(user=temp_user)
        self.client.post(
            reverse("admin_settings"),
            {
                "action": "update_user_details",
                "user_id": temp_user.pk,
                "first_name": "TempEdited",
                "last_name": "User",
                "email": "temp.del@example.com",
                "cin": "11223344",
                "phone": "55111222",
                "role": Profile.Role.EMPLOYEE,
            },
        )
        temp_user.refresh_from_db()
        self.assertEqual(temp_user.first_name, "TempEdited")
        self.assertEqual(temp_user.profile.role, Profile.Role.EMPLOYEE)
        self.client.post(
            reverse("admin_settings"),
            {"action": "delete_user", "user_id": temp_user.pk},
        )
        self.assertFalse(User.objects.filter(pk=temp_user.pk).exists())

        # Delete created citizen from real DB
        self.client.post(
            reverse("employee_citizens_directory"),
            {"action": "delete_citizen", "next_tab": "registry", "citizen_id": cit.pk},
        )
        self.assertFalse(Citizen.objects.filter(pk=cit.pk).exists())
