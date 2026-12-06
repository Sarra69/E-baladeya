from datetime import date, timedelta
from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from PIL import Image

from core.business_rules import (
    evaluate_dossier_business_rules,
    find_citizen_by_name_or_cin,
    get_document_policy,
    validate_intake_business_rules,
)
from core.i18n import SESSION_LANGUAGE_KEY
from core.models import (
    Application,
    ApplicationField,
    Citizen,
    CivilStatusRecord,
    MunicipalService,
    Profile,
    RequiredDocument,
    UploadedDocument,
    User,
)
from core.verification import SmartDocumentVerificationProvider


def _make_pdf_bytes(text: str) -> bytes:
    """Create a real valid minimal PDF whose stream contains `text`."""
    stream = f"BT /F1 12 Tf 40 750 Td ({text}) Tj ET".encode("latin-1", errors="ignore")
    body = (
        b"%PDF-1.4\n"
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n"
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n"
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n"
        + f"4 0 obj << /Length {len(stream)} >> stream\n".encode("ascii")
        + stream
        + b"\nendstream endobj\n"
        b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n"
        b"trailer << /Root 1 0 R >>\n%%EOF\n"
    )
    return body


@override_settings(VERIFICATION_PROVIDER="smart")
class TunisianBusinessRulesAndVerificationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_services")
        call_command("seed_civil_registry")
        # Add two single adult citizens for valid marriage contract testing
        cls.amine = Citizen.objects.create(
            cin="10000021",
            first_name="Amine",
            last_name="Gharbi",
            date_of_birth=date(1994, 5, 12),
            place_of_birth="Nabeul",
            gender=Citizen.Gender.MALE,
        )
        cls.sarra = Citizen.objects.create(
            cin="10000022",
            first_name="Sarra",
            last_name="Trabelsi",
            date_of_birth=date(1996, 9, 20),
            place_of_birth="Sousse",
            gender=Citizen.Gender.FEMALE,
        )
        cls.user = User.objects.create_user(
            email="rules.citizen@local.test",
            password="RulesPassword!2026",
            first_name="Yomna",
            last_name="Citizen",
        )
        Profile.objects.create(user=cls.user, role=Profile.Role.CITIZEN, cin="10000007")

    def setUp(self):
        self.client = Client(HTTP_HOST="127.0.0.1")
        self.client.force_login(self.user)
        session = self.client.session
        session[SESSION_LANGUAGE_KEY] = "ar"
        session.save()

    # --- 1. Bilingual Citizen Resolver ---

    def test_bilingual_citizen_lookup_arabic_and_latin(self):
        hedi_ar = find_citizen_by_name_or_cin("الهادي بن سالم")
        hedi_en = find_citizen_by_name_or_cin("Hedi Ben Salem")
        hedi_cin = find_citizen_by_name_or_cin("10000001")
        self.assertIsNotNone(hedi_ar)
        self.assertEqual(hedi_ar.pk, hedi_en.pk)
        self.assertEqual(hedi_ar.pk, hedi_cin.pk)
        self.assertIsNone(find_citizen_by_name_or_cin("محسن مناعي"))

    # --- 2. Document Policy Classification ---

    def test_document_policies_distinguish_template_vs_content_vs_visual(self):
        self.assertEqual(get_document_policy("Medical death certificate")["mode"], "template_and_content")
        self.assertEqual(get_document_policy("Death certificate extract")["mode"], "template_and_content")
        self.assertEqual(get_document_policy("Property title (ONPF)")["mode"], "template_and_content")
        self.assertEqual(get_document_policy("Document to legalize")["mode"], "content_only")
        self.assertEqual(get_document_policy("Architectural plans & technical sheet")["mode"], "content_only")
        self.assertEqual(get_document_policy("Signed request specifying date & venue")["mode"], "content_only")
        self.assertEqual(get_document_policy("Passport-size photograph")["mode"], "visual_only")

    # --- 3. Strict Slot Document-Type Enforcement ---

    def test_wrong_document_type_rejected_in_template_and_content_slot(self):
        service = MunicipalService.objects.get(slug="burial-authorization")
        app = Application.objects.create(applicant=self.user, service=service)
        death_extract_slot = service.required_documents.get(name="Death certificate extract")
        med_death_slot = service.required_documents.get(name="Medical death certificate")

        # Upload a BIRTH extract into the DEATH extract slot!
        wrong_birth_pdf = _make_pdf_bytes(
            "REPUBLIQUE TUNISIENNE EBALADIYA-TN-TEMPLATE BIRT-TN-2026-10000001"
        )
        doc1 = UploadedDocument.objects.create(
            application=app,
            required_document=death_extract_slot,
            file=SimpleUploadedFile("wrong_birth.pdf", wrong_birth_pdf, content_type="application/pdf"),
            original_name="wrong_birth.pdf",
            mime_type="application/pdf",
            size_bytes=len(wrong_birth_pdf),
            sha256="a" * 64,
        )
        # Upload a MEDICAL BIRTH cert into the MEDICAL DEATH cert slot!
        wrong_med_pdf = _make_pdf_bytes(
            "REPUBLIQUE TUNISIENNE EBALADIYA-TN-TEMPLATE MEDB-TN-2026-10000006"
        )
        doc2 = UploadedDocument.objects.create(
            application=app,
            required_document=med_death_slot,
            file=SimpleUploadedFile("wrong_med_birth.pdf", wrong_med_pdf, content_type="application/pdf"),
            original_name="wrong_med_birth.pdf",
            mime_type="application/pdf",
            size_bytes=len(wrong_med_pdf),
            sha256="b" * 64,
        )
        provider = SmartDocumentVerificationProvider()
        res1 = provider.verify(doc1, app)
        res2 = provider.verify(doc2, app)
        self.assertEqual(res1.status, "invalid")
        self.assertIn("Wrong document type", res1.checks[0]["message"])
        self.assertEqual(res2.status, "invalid")
        self.assertIn("Wrong document type", res2.checks[0]["message"])

    def test_content_only_slot_accepts_citizen_written_pdf_without_ministry_header(self):
        service = MunicipalService.objects.get(slug="signature-legalization")
        app = Application.objects.create(applicant=self.user, service=service)
        slot = service.required_documents.get(name="Document to legalize")
        letter_pdf = _make_pdf_bytes(
            "Procuration privee signee par Mariem Ben Salem titulaire CIN 10000007 a Tunis."
        )
        doc = UploadedDocument.objects.create(
            application=app,
            required_document=slot,
            file=SimpleUploadedFile("my_letter.pdf", letter_pdf, content_type="application/pdf"),
            original_name="my_letter.pdf",
            mime_type="application/pdf",
            size_bytes=len(letter_pdf),
            sha256="c" * 64,
        )
        res = SmartDocumentVerificationProvider().verify(doc, app)
        # Step 1 & Step 2 pass (status is incomplete only because Applicant CIN isn't uploaded yet)
        self.assertTrue(res.checks[0]["passed"])
        self.assertTrue(res.checks[1]["passed"])

    # --- 4. Step 1 Intrinsic Date Checks + Step 3 Document-Backed Civil-Registry Rules ---

    def _make_dummy_upload(self, app, req_doc, tag="x"):
        return UploadedDocument.objects.create(
            application=app,
            required_document=req_doc,
            file=SimpleUploadedFile(f"{tag}.pdf", b"%PDF-1.4\n", content_type="application/pdf"),
            original_name=f"{tag}.pdf",
            mime_type="application/pdf",
            size_bytes=9,
            sha256=(tag[0] * 64)[:64],
        )

    def test_death_registration_accepts_step1_names_and_enforces_rules_after_upload(self):
        svc = MunicipalService.objects.get(slug="death-registration")
        # Step 1 NEVER rejects based on name alone (supports homonyms — identity verified after file upload!)
        self.assertEqual(validate_intake_business_rules(svc, {"deceased_full_name": "الهادي بن سالم"}, lang="ar"), [])
        self.assertEqual(validate_intake_business_rules(svc, {"deceased_full_name": "محسن مناعي"}, lang="ar"), [])

        # Step 1 still blocks intrinsic impossible future death date
        future = (date.today() + timedelta(days=30)).strftime("%d/%m/%Y")
        errs_future = validate_intake_business_rules(
            svc,
            {"deceased_full_name": "نجاة بن سالم", "death_date_place": f"{future} - تونس"},
            lang="ar",
        )
        self.assertTrue(any("المستقبل" in e for e in errs_future))

        # Step 3 (after uploading CIN/birth + medical death cert):
        hedi_dead = Citizen.objects.get(cin="10000001")
        hedi_alive_homonym = Citizen.objects.create(
            cin="19991111",
            first_name="Hedi",
            last_name="Ben Salem",
            gender="male",
            date_of_birth=date(1975, 4, 12),
            place_of_birth="Sfax",
            occupation="Teacher",
        )
        youssef = Citizen.objects.get(cin="10000006")
        app = Application.objects.create(applicant=self.user, service=svc)
        ApplicationField.objects.create(application=app, field_name="deceased_full_name", value="Hedi Ben Salem")
        med_doc = self._make_dummy_upload(app, svc.required_documents.order_by("position")[0], "a")
        id_doc = self._make_dummy_upload(app, svc.required_documents.order_by("position")[1], "b")
        decl_doc = self._make_dummy_upload(app, svc.required_documents.order_by("position")[2], "c")

        # Uploading already-dead Hedi (10000001) -> BLOCKED in Step 3!
        v_dead = evaluate_dossier_business_rules(
            app,
            [
                {"uploaded": med_doc, "role": "medical_death", "citizens": [hedi_dead], "record": None, "pdf_text": ""},
                {"uploaded": id_doc, "role": "deceased_identity", "citizens": [hedi_dead], "record": None, "pdf_text": ""},
                {"uploaded": decl_doc, "role": "declarant_cin", "citizens": [youssef], "record": None, "pdf_text": ""},
            ],
            lang="ar",
        )
        self.assertTrue(any(v["code"] == "death_already_registered" for v in v_dead))

        # Uploading living homonym Hedi (19991111) with the EXACT SAME NAME -> ALLOWED in Step 3!
        v_homonym = evaluate_dossier_business_rules(
            app,
            [
                {"uploaded": med_doc, "role": "medical_death", "citizens": [hedi_alive_homonym], "record": None, "pdf_text": ""},
                {"uploaded": id_doc, "role": "deceased_identity", "citizens": [hedi_alive_homonym], "record": None, "pdf_text": ""},
                {"uploaded": decl_doc, "role": "declarant_cin", "citizens": [youssef], "record": None, "pdf_text": ""},
            ],
            lang="ar",
        )
        self.assertEqual(v_homonym, [])

    def test_burial_authorization_enforces_living_and_duplicate_checks_after_upload(self):
        from core.models import GeneratedDocument
        from django.utils import timezone

        svc = MunicipalService.objects.get(slug="burial-authorization")
        # Step 1 accepts any name (comparison runs AFTER uploading death extract / medical cert!)
        self.assertEqual(validate_intake_business_rules(svc, {"deceased_full_name": "نجاة بن سالم"}, lang="ar"), [])
        self.assertEqual(validate_intake_business_rules(svc, {"deceased_full_name": "الهادي بن سالم"}, lang="ar"), [])

        hedi = Citizen.objects.get(cin="10000001")
        najet = Citizen.objects.get(cin="10000002")
        youssef = Citizen.objects.get(cin="10000006")

        # 1. Living citizen (Najet) -> BLOCKED in Step 3 after upload
        app_alive = Application.objects.create(applicant=self.user, service=svc)
        ApplicationField.objects.create(application=app_alive, field_name="deceased_full_name", value="نجاة بن سالم")
        docs = list(svc.required_documents.order_by("position"))
        u_med = self._make_dummy_upload(app_alive, docs[0], "d")
        u_ext = self._make_dummy_upload(app_alive, docs[1], "e")
        u_cin = self._make_dummy_upload(app_alive, docs[2], "f")
        v_alive = evaluate_dossier_business_rules(
            app_alive,
            [
                {"uploaded": u_med, "role": "medical_death", "citizens": [najet], "record": None, "pdf_text": ""},
                {"uploaded": u_ext, "role": "death_extract", "citizens": [najet], "record": None, "pdf_text": ""},
                {"uploaded": u_cin, "role": "applicant_cin", "citizens": [youssef], "record": None, "pdf_text": ""},
            ],
            lang="ar",
        )
        self.assertTrue(any(v["code"] == "burial_living_person" for v in v_alive))

        # 2. Deceased citizen (Hedi) -> ALLOWED first time in Step 3
        app_hedi = Application.objects.create(applicant=self.user, service=svc)
        ApplicationField.objects.create(application=app_hedi, field_name="deceased_full_name", value="الهادي بن سالم")
        v_ok = evaluate_dossier_business_rules(
            app_hedi,
            [
                {"uploaded": u_med, "role": "medical_death", "citizens": [hedi], "record": None, "pdf_text": ""},
                {"uploaded": u_ext, "role": "death_extract", "citizens": [hedi], "record": None, "pdf_text": ""},
                {"uploaded": u_cin, "role": "applicant_cin", "citizens": [youssef], "record": None, "pdf_text": ""},
            ],
            lang="ar",
        )
        self.assertEqual(v_ok, [])

        # 3. Once a burial permit is COMPLETED for Hedi, a 2nd burial permit for Hedi is BLOCKED in Step 3
        prior_app = Application.objects.create(applicant=self.user, service=svc, status=Application.Status.COMPLETED)
        ApplicationField.objects.create(application=prior_app, field_name="deceased_full_name", value="الهادي بن سالم")
        gen = GeneratedDocument.objects.create(
            application=prior_app,
            citizen=hedi,
            document_type="Burial authorization",
            delivery_status=GeneratedDocument.DeliveryStatus.AVAILABLE,
        )
        v_dup = evaluate_dossier_business_rules(
            app_hedi,
            [
                {"uploaded": u_med, "role": "medical_death", "citizens": [hedi], "record": None, "pdf_text": ""},
                {"uploaded": u_ext, "role": "death_extract", "citizens": [hedi], "record": None, "pdf_text": ""},
                {"uploaded": u_cin, "role": "applicant_cin", "citizens": [youssef], "record": None, "pdf_text": ""},
            ],
            lang="ar",
        )
        self.assertTrue(any(v["code"] == "burial_already_authorized" for v in v_dup))

        # 4. If the previous burial permit is officially revoked, a new request is ALLOWED again
        gen.revoked_at = timezone.now()
        gen.save(update_fields=["revoked_at"])
        v_rev = evaluate_dossier_business_rules(
            app_hedi,
            [
                {"uploaded": u_med, "role": "medical_death", "citizens": [hedi], "record": None, "pdf_text": ""},
                {"uploaded": u_ext, "role": "death_extract", "citizens": [hedi], "record": None, "pdf_text": ""},
                {"uploaded": u_cin, "role": "applicant_cin", "citizens": [youssef], "record": None, "pdf_text": ""},
            ],
            lang="ar",
        )
        self.assertEqual(v_rev, [])

    def test_marriage_contract_enforces_all_tunisian_csp_rules_after_upload(self):
        svc = MunicipalService.objects.get(slug="marriage-contract")
        docs = list(svc.required_documents.order_by("position"))

        def _check_pair(g_name, b_name, g_cit, b_cit):
            app = Application.objects.create(applicant=self.user, service=svc)
            ApplicationField.objects.create(application=app, field_name="groom_full_name", value=g_name)
            ApplicationField.objects.create(application=app, field_name="bride_full_name", value=b_name)
            u_cin = self._make_dummy_upload(app, docs[0], "m")
            return evaluate_dossier_business_rules(
                app,
                [{"uploaded": u_cin, "role": "spouses_cin", "citizens": [g_cit, b_cit], "record": None, "pdf_text": ""}],
                lang="ar",
            )

        hedi = Citizen.objects.get(cin="10000001")
        najet = Citizen.objects.get(cin="10000002")
        sami = Citizen.objects.get(cin="10000003")
        leila = Citizen.objects.get(cin="10000004")
        youssef = Citizen.objects.get(cin="10000006")
        amina = Citizen.objects.get(first_name="Amina", last_name="Ben Salem")

        # 1. Deceased groom (Hedi) -> blocked
        self.assertTrue(any(v["code"] == "marriage_deceased" for v in _check_pair("الهادي بن سالم", "سارة الطرابلسي", hedi, self.sarra)))
        # 2. Minor bride (Amina) -> blocked (CSP Art. 5)
        self.assertTrue(any(v["code"] == "marriage_minor" for v in _check_pair("أمين الغربي", "أمينة بن سالم", self.amine, amina)))
        # 3. Already married groom (Youssef) -> blocked (CSP Art. 18 polygamy)
        self.assertTrue(any(v["code"] == "marriage_already_married" for v in _check_pair("يوسف بن سالم", "سارة الطرابلسي", youssef, self.sarra)))
        # 4. Close blood relatives (Sami & Leila = siblings) -> blocked
        self.assertTrue(any(v["code"] == "marriage_relatives" for v in _check_pair("سامي بن سالم", "ليلى بن سالم", sami, leila)))
        # 5. Same person -> blocked
        self.assertTrue(any(v["code"] == "marriage_same_person" for v in _check_pair("أمين الغربي", "أمين الغربي", self.amine, self.amine)))
        # 6. Two single unrelated adults (Amine + Sarra) -> ALLOWED!
        self.assertEqual(_check_pair("أمين الغربي", "سارة الطرابلسي", self.amine, self.sarra), [])
        # 7. Widow (Najet) + single adult (Amine) -> ALLOWED!
        self.assertEqual(_check_pair("أمين الغربي", "نجاة بن سالم", self.amine, najet), [])

    def test_birth_registration_blocks_duplicate_newborn_and_future_date(self):
        svc = MunicipalService.objects.get(slug="birth-registration")
        # Step 1 blocks future DOB only
        future = (date.today() + timedelta(days=60)).strftime("%d/%m/%Y")
        errs_fut = validate_intake_business_rules(
            svc, {"newborn_full_name": "ريان بن سالم", "birth_date": future}, lang="ar"
        )
        self.assertTrue(any("المستقبل" in e for e in errs_fut))

        # Step 3 blocks duplicate newborn under the SAME verified parents (Youssef & Mariem -> Adam Ben Salem)
        youssef = Citizen.objects.get(cin="10000006")
        mariem = Citizen.objects.get(cin="10000007")
        app = Application.objects.create(applicant=self.user, service=svc)
        ApplicationField.objects.create(application=app, field_name="newborn_full_name", value="آدم بن سالم")
        ApplicationField.objects.create(application=app, field_name="birth_date", value="19/07/2022")
        docs = list(svc.required_documents.order_by("position"))
        u_med = self._make_dummy_upload(app, docs[0], "n")
        u_par = self._make_dummy_upload(app, docs[1], "p")
        u_mar = self._make_dummy_upload(app, docs[2], "q")
        v_dup = evaluate_dossier_business_rules(
            app,
            [
                {"uploaded": u_med, "role": "medical_birth", "citizens": [youssef, mariem], "record": None, "pdf_text": ""},
                {"uploaded": u_par, "role": "parents_cin", "citizens": [youssef, mariem], "record": None, "pdf_text": ""},
                {"uploaded": u_mar, "role": "marriage_extract", "citizens": [youssef, mariem], "record": None, "pdf_text": ""},
            ],
            lang="ar",
        )
        self.assertTrue(any(v["code"] == "birth_already_registered" for v in v_dup))

    def test_family_book_blocks_unmarried_and_deceased_head_after_upload(self):
        svc = MunicipalService.objects.get(slug="family-book-first-issuance")
        docs = list(svc.required_documents.order_by("position"))
        hedi = Citizen.objects.get(cin="10000001")
        youssef = Citizen.objects.get(cin="10000006")

        def _check_head(name_txt, cit):
            app = Application.objects.create(applicant=self.user, service=svc)
            ApplicationField.objects.create(application=app, field_name="head_of_household", value=name_txt)
            u_cin = self._make_dummy_upload(app, docs[0], "r")
            return evaluate_dossier_business_rules(
                app,
                [{"uploaded": u_cin, "role": "head_of_household_cin", "citizens": [cit], "record": None, "pdf_text": ""}],
                lang="ar",
            )

        # Single citizen Amine -> blocked
        self.assertTrue(any(v["code"] == "family_book_unmarried" for v in _check_head("أمين الغربي", self.amine)))
        # Deceased Hedi -> blocked (Universal Rule U1)
        self.assertTrue(any(v["code"] == "deceased_applicant" for v in _check_head("الهادي بن سالم", hedi)))
        # Married living Youssef -> allowed
        self.assertEqual(_check_head("يوسف بن سالم", youssef), [])

    # --- 5. Step 3 Cross-Document & Flash Message Integration Tests ---

    def test_cross_document_deceased_applicant_and_signer_mismatch(self):
        svc = MunicipalService.objects.get(slug="signature-legalization")
        app = Application.objects.create(applicant=self.user, service=svc)
        doc_slot = svc.required_documents.get(name="Document to legalize")
        cin_slot = svc.required_documents.get(name="Applicant National ID card (CIN)")
        u1 = UploadedDocument.objects.create(
            application=app, required_document=doc_slot,
            file=SimpleUploadedFile("d.pdf", b"%PDF-1.4\n", content_type="application/pdf"),
            original_name="d.pdf", mime_type="application/pdf", size_bytes=9, sha256="1" * 64,
        )
        u2 = UploadedDocument.objects.create(
            application=app, required_document=cin_slot,
            file=SimpleUploadedFile("c.png", b"\x89PNG\r\n\x1a\n", content_type="image/png"),
            original_name="c.png", mime_type="image/png", size_bytes=8, sha256="2" * 64,
        )
        hedi = Citizen.objects.get(cin="10000001")
        youssef = Citizen.objects.get(cin="10000006")
        mariem = Citizen.objects.get(cin="10000007")

        # Deceased applicant (Hedi)
        v_dead = evaluate_dossier_business_rules(
            app,
            [
                {"uploaded": u1, "role": "document_to_legalize", "citizens": [hedi], "record": None, "pdf_text": ""},
                {"uploaded": u2, "role": "applicant_cin", "citizens": [hedi], "record": None, "pdf_text": ""},
            ],
            lang="ar",
        )
        self.assertTrue(any(v["code"] == "deceased_applicant" for v in v_dead))

        # Signer mismatch (Youssef's doc + Mariem's CIN)
        v_mismatch = evaluate_dossier_business_rules(
            app,
            [
                {"uploaded": u1, "role": "document_to_legalize", "citizens": [youssef], "record": None, "pdf_text": ""},
                {"uploaded": u2, "role": "applicant_cin", "citizens": [mariem], "record": None, "pdf_text": ""},
            ],
            lang="ar",
        )
        self.assertTrue(any(v["code"] == "legalization_signer_mismatch" for v in v_mismatch))

    def test_failed_batch_upload_does_not_show_contradictory_success_banner(self):
        svc = MunicipalService.objects.get(slug="burial-authorization")
        app = Application.objects.create(
            applicant=self.user, service=svc, status=Application.Status.DOCUMENTS_PENDING
        )
        req_docs = list(svc.required_documents.filter(required=True).order_by("position"))
        post_data = {"batch_upload": "1", "auto_verify": "1"}
        for idx, rd in enumerate(req_docs):
            # Intentionally upload wrong/unrecognized PDFs
            bad_pdf = _make_pdf_bytes(f"Random Unofficial Notes {idx}")
            post_data[f"doc_{rd.pk}"] = SimpleUploadedFile(
                f"wrong_{idx}.pdf", bad_pdf, content_type="application/pdf"
            )

        resp = self.client.post(
            f"{reverse('document_upload_service', args=[svc.slug])}?application_id={app.pk}",
            data=post_data,
            follow=True,
        )
        html = resp.content.decode("utf-8")
        app.refresh_from_db()
        self.assertEqual(app.status, Application.Status.CORRECTION_REQUIRED)
        self.assertNotIn("تم إيداع جميع الوثائق بنجاح", html)
        self.assertNotIn("Documents uploaded successfully", html)

    # --- 6. Live Civil-Registry Sync on Agent Approval ---

    def test_approving_death_marriage_and_birth_updates_live_civil_registry(self):
        from core.business_rules import get_active_living_spouse, is_citizen_deceased
        from core.workflows import approve_application

        employee = User.objects.create_user(
            email="sync.agent@local.test",
            password="AgentPassword!2026",
            first_name="Agent",
            last_name="Tunis",
        )
        Profile.objects.create(user=employee, role=Profile.Role.EMPLOYEE)

        # 1. Approve Death Registration for Najet (10000002) -> becomes DECEASED in DB!
        najet = Citizen.objects.get(cin="10000002")
        self.assertFalse(is_citizen_deceased(najet))
        death_svc = MunicipalService.objects.get(slug="death-registration")
        death_app = Application.objects.create(
            applicant=self.user, service=death_svc, status=Application.Status.MANUAL_REVIEW
        )
        ApplicationField.objects.create(application=death_app, field_name="deceased_full_name", value="نجاة بن سالم")
        ApplicationField.objects.create(application=death_app, field_name="death_date", value="2026-12-04")
        approve_application(death_app, employee)
        self.assertTrue(is_citizen_deceased(najet))
        # Trying to register Najet's death a 2nd time is now BLOCKED in Step 3 (after uploading her CIN/docs)!
        death_app2 = Application.objects.create(applicant=self.user, service=death_svc)
        ApplicationField.objects.create(application=death_app2, field_name="deceased_full_name", value="نجاة بن سالم")
        u_id = self._make_dummy_upload(death_app2, death_svc.required_documents.order_by("position")[1], "s")
        v_twice = evaluate_dossier_business_rules(
            death_app2,
            [{"uploaded": u_id, "role": "deceased_identity", "citizens": [najet], "record": None, "pdf_text": ""}],
            lang="ar",
        )
        self.assertTrue(any(v["code"] == "death_already_registered" for v in v_twice))

        # 2. Approve Marriage Contract for Amine + Sarra -> become MARRIED in DB!
        self.assertIsNone(get_active_living_spouse(self.amine))
        marr_svc = MunicipalService.objects.get(slug="marriage-contract")
        marr_app = Application.objects.create(
            applicant=self.user, service=marr_svc, status=Application.Status.MANUAL_REVIEW
        )
        ApplicationField.objects.create(application=marr_app, field_name="groom_full_name", value="أمين الغربي")
        ApplicationField.objects.create(application=marr_app, field_name="bride_full_name", value="سارة الطرابلسي")
        ApplicationField.objects.create(application=marr_app, field_name="preferred_date", value="2026-12-10")
        approve_application(marr_app, employee)
        self.assertEqual(get_active_living_spouse(self.amine).pk, self.sarra.pk)
        # Trying to marry Amine a 2nd time is now BLOCKED in Step 3 (CSP Art. 18)!
        marr_app2 = Application.objects.create(applicant=self.user, service=marr_svc)
        ApplicationField.objects.create(application=marr_app2, field_name="groom_full_name", value="أمين الغربي")
        ApplicationField.objects.create(application=marr_app2, field_name="bride_full_name", value="سارة الطرابلسي")
        u_mcin = self._make_dummy_upload(marr_app2, marr_svc.required_documents.order_by("position")[0], "t")
        v_poly = evaluate_dossier_business_rules(
            marr_app2,
            [{"uploaded": u_mcin, "role": "spouses_cin", "citizens": [self.amine, self.sarra], "record": None, "pdf_text": ""}],
            lang="ar",
        )
        self.assertTrue(any(v["code"] == "marriage_already_married" for v in v_poly))

        # 3. Approve Birth Registration -> creates newborn Citizen & BIRTH record in DB!
        birth_svc = MunicipalService.objects.get(slug="birth-registration")
        birth_app = Application.objects.create(
            applicant=self.user, service=birth_svc, status=Application.Status.MANUAL_REVIEW
        )
        ApplicationField.objects.create(application=birth_app, field_name="newborn_full_name", value="ريان بن سالم")
        ApplicationField.objects.create(application=birth_app, field_name="birth_date", value="2026-11-15")
        ApplicationField.objects.create(application=birth_app, field_name="birth_hospital", value="مستشفى شارل نيكول")
        approve_application(birth_app, employee)
        newborn = find_citizen_by_name_or_cin("ريان بن سالم")
        self.assertIsNotNone(newborn)
        self.assertEqual(newborn.date_of_birth, date(2026, 11, 15))
        self.assertTrue(
            CivilStatusRecord.objects.filter(
                citizen=newborn, record_type=CivilStatusRecord.RecordType.BIRTH
            ).exists()
        )
