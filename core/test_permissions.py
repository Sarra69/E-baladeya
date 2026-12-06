
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.test import RequestFactory, TestCase
from django.urls import reverse

from .models import (
    Application,
    MunicipalService,
    Profile,
    User,
)
from .permissions import administrator_required


class PermissionTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        password = "Test!SecurePassword2026"

        cls.citizen = User.objects.create_user(
            email="citizen.rbac@example.com",
            password=password,
        )

        Profile.objects.create(
            user=cls.citizen,
            role=Profile.Role.CITIZEN,
        )

        cls.employee = User.objects.create_user(
            email="employee.rbac@example.com",
            password=password,
        )

        Profile.objects.create(
            user=cls.employee,
            role=Profile.Role.EMPLOYEE,
        )

        cls.administrator = User.objects.create_user(
            email="administrator.rbac@example.com",
            password=password,
        )

        Profile.objects.create(
            user=cls.administrator,
            role=Profile.Role.ADMINISTRATOR,
        )

        cls.superuser = User.objects.create_superuser(
            email="superuser.rbac@example.com",
            password=password,
        )

        cls.staff_citizen = User.objects.create_user(
            email="staff.rbac@example.com",
            password=password,
            is_staff=True,
        )

        Profile.objects.create(
            user=cls.staff_citizen,
            role=Profile.Role.CITIZEN,
        )

        cls.no_profile = User.objects.create_user(
            email="no.profile@example.com",
            password=password,
        )

    # TEST 1: Anonymous dashboard access

    def test_anonymous_dashboard_redirects_to_login(self):

        response = self.client.get(reverse("dashboard"))

        self.assertRedirects(
            response,
            "/login/?next=/dashboard/",
        )

    # TEST 2: Anonymous employee portal access

    def test_anonymous_administration_redirects_to_login(self):

        response = self.client.get(
            reverse("employee_dashboard")
        )

        self.assertRedirects(
            response,
            "/login/?next=/administration/",
        )

    # TEST 3: Citizen dashboard access

    def test_citizen_can_access_dashboard(self):

        self.client.force_login(self.citizen)

        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 200)

    def test_dashboard_greeting_uses_logged_in_citizens_name(self):

        citizen = User.objects.create_user(
            email="yassine.belhout@example.com",
            password="Test!SecurePassword2026",
            first_name="YASSINE",
            last_name="BELHOUT",
        )
        Profile.objects.create(
            user=citizen,
            role=Profile.Role.CITIZEN,
        )

        self.client.force_login(citizen)
        response = self.client.get(reverse("dashboard"))

        self.assertContains(response, "Good morning, Yassine.")
        self.assertNotContains(response, "Good morning, Yosser.")

    def test_new_citizen_dashboard_shows_zero_counts_not_sample_statistics(self):
        self.client.force_login(self.citizen)

        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["active_requests"], 0)
        self.assertEqual(response.context["completed_requests"], 0)
        self.assertEqual(response.context["action_required_requests"], 0)
        self.assertContains(
            response,
            "You have not submitted any requests yet.",
        )
        self.assertNotContains(response, "REQ-2026-00124")

    def test_dashboard_counts_and_recent_requests_are_scoped_to_logged_in_user(self):
        service = MunicipalService.objects.create(
            name="Dashboard Test Service",
            slug="dashboard-test-service",
            category="Test",
            category_slug="test",
            description="Used to test citizen dashboard statistics.",
        )
        other_user = User.objects.create_user(
            email="other.dashboard@example.com",
            password="Test!SecurePassword2026",
        )
        Profile.objects.create(
            user=other_user,
            role=Profile.Role.CITIZEN,
        )
        own_applications = [
            Application.objects.create(
                applicant=self.citizen,
                service=service,
                status=Application.Status.DOCUMENTS_PENDING,
            ),
            Application.objects.create(
                applicant=self.citizen,
                service=service,
                status=Application.Status.COMPLETED,
            ),
            Application.objects.create(
                applicant=self.citizen,
                service=service,
                status=Application.Status.CORRECTION_REQUIRED,
            ),
            Application.objects.create(
                applicant=self.citizen,
                service=service,
                status=Application.Status.ADDITIONAL_DOCUMENTS_REQUIRED,
            ),
        ]
        other_application = Application.objects.create(
            applicant=other_user,
            service=service,
            status=Application.Status.COMPLETED,
        )

        self.client.force_login(self.citizen)
        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["active_requests"], 1)
        self.assertEqual(response.context["completed_requests"], 1)
        self.assertEqual(response.context["action_required_requests"], 2)
        self.assertEqual(
            {item.pk for item in response.context["recent_applications"]},
            {application.pk for application in own_applications},
        )
        self.assertNotIn(
            other_application.pk,
            {item.pk for item in response.context["recent_applications"]},
        )
        for application in own_applications:
            self.assertContains(response, application.reference_number)
        self.assertNotContains(response, other_application.reference_number)
        correction_application = own_applications[2]
        self.assertContains(
            response,
            f"?application_id={correction_application.pk}",
        )

    # TEST 4: Citizen employee portal restriction

    def test_citizen_cannot_access_administration(self):

        self.client.force_login(self.citizen)

        response = self.client.get(
            reverse("employee_dashboard")
        )

        self.assertEqual(response.status_code, 403)

    # TEST 5: Citizen employee request restriction

    def test_citizen_cannot_access_employee_request_detail(self):

        self.client.force_login(self.citizen)

        response = self.client.get(
            reverse("employee_application_detail")
        )

        self.assertEqual(response.status_code, 403)

    # TEST 6: Employee portal access

    def test_employee_can_access_administration(self):

        self.client.force_login(self.employee)

        response = self.client.get(
            reverse("employee_dashboard")
        )

        self.assertEqual(response.status_code, 200)

    # TEST 7: Employee analytics access

    def test_employee_can_access_analytics(self):

        self.client.force_login(self.employee)

        response = self.client.get(reverse("analytics"))

        self.assertEqual(response.status_code, 200)

    # TEST 8: Administrator portal access

    def test_profile_administrator_can_access_administration(self):

        self.client.force_login(self.administrator)

        response = self.client.get(
            reverse("employee_dashboard")
        )

        self.assertEqual(response.status_code, 200)

    # TEST 9: Superuser portal access

    def test_superuser_can_access_administration(self):

        self.client.force_login(self.superuser)

        response = self.client.get(
            reverse("employee_dashboard")
        )

        self.assertEqual(response.status_code, 200)

    # TEST 10: Django staff flag does not grant employee access

    def test_is_staff_alone_does_not_grant_employee_access(self):

        self.client.force_login(self.staff_citizen)

        response = self.client.get(
            reverse("employee_dashboard")
        )

        self.assertEqual(response.status_code, 403)

    # TEST 11: Missing profile does not grant access

    def test_user_without_profile_cannot_access_administration(self):

        self.client.force_login(self.no_profile)

        response = self.client.get(
            reverse("employee_dashboard")
        )

        self.assertEqual(response.status_code, 403)

    # TEST 12: Employee cannot access administrator-only view

    def test_employee_cannot_use_administrator_only_view(self):

        request = RequestFactory().get("/test-admin/")
        request.user = self.employee

        protected_view = administrator_required(
            lambda request: HttpResponse("Allowed")
        )

        with self.assertRaises(PermissionDenied):
            protected_view(request)

    # TEST 13: Administrator can access administrator-only view

    def test_administrator_can_use_administrator_only_view(self):

        request = RequestFactory().get("/test-admin/")
        request.user = self.administrator

        protected_view = administrator_required(
            lambda request: HttpResponse("Allowed")
        )

        response = protected_view(request)

        self.assertEqual(response.status_code, 200)

    def test_citizen_cannot_view_another_citizens_application(self):

        service = MunicipalService.objects.create(
            name="Ownership Test Service",
            slug="ownership-test-service",
            category="Test",
            category_slug="test",
            description="Test service",
        )

        application = Application.objects.create(
            applicant=self.citizen,
            service=service,
            status=Application.Status.DRAFT,
        )

        other_citizen = User.objects.create_user(
            email="other.citizen@example.com",
            password="Test!SecurePassword2026",
            first_name="Other",
            last_name="Citizen",
        )
        Profile.objects.create(
            user=other_citizen,
            role=Profile.Role.CITIZEN,
        )

        self.client.force_login(other_citizen)

        response = self.client.get(
            reverse(
                "citizen_application_detail",
                kwargs={"application_id": application.pk},
            )
        )

        self.assertEqual(response.status_code, 404)
