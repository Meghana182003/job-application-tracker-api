from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from .models import JobApplication

User = get_user_model()


class AuthTests(APITestCase):
    def test_register_and_login_returns_tokens(self):
        res = self.client.post(
            "/api/register/",
            {"username": "maggie", "email": "m@example.com", "password": "StrongPass#123"},
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertNotIn("password", res.data)

        res = self.client.post(
            "/api/token/", {"username": "maggie", "password": "StrongPass#123"}
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("access", res.data)
        self.assertIn("refresh", res.data)

    def test_weak_password_is_rejected(self):
        res = self.client.post(
            "/api/register/", {"username": "x", "email": "x@example.com", "password": "12345678"}
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_applications_require_login(self):
        res = self.client.get("/api/applications/")
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


class ApplicationTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("maggie", password="StrongPass#123")
        self.other = User.objects.create_user("other", password="StrongPass#123")
        self.client.force_authenticate(self.user)

    def make(self, **kw):
        data = {
            "company": "Acme",
            "role": "Python Developer",
            "applied_date": "2026-12-01",
        }
        data.update(kw)
        return self.client.post("/api/applications/", data)

    def test_create_sets_owner_and_default_status(self):
        res = self.make()
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["status"], "applied")
        self.assertEqual(JobApplication.objects.get().owner, self.user)

    def test_invalid_status_is_rejected(self):
        res = self.make(status="ghosted")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_user_only_sees_own_applications(self):
        JobApplication.objects.create(
            owner=self.other, company="Secret", role="QA", applied_date="2026-12-02"
        )
        self.make()
        res = self.client.get("/api/applications/")
        self.assertEqual(res.data["count"], 1)
        self.assertEqual(res.data["results"][0]["company"], "Acme")

    def test_cannot_touch_another_users_application(self):
        theirs = JobApplication.objects.create(
            owner=self.other, company="Secret", role="QA", applied_date="2026-12-02"
        )
        self.assertEqual(
            self.client.get(f"/api/applications/{theirs.id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.delete(f"/api/applications/{theirs.id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_update_status(self):
        app_id = self.make().data["id"]
        res = self.client.patch(f"/api/applications/{app_id}/", {"status": "interview"})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["status"], "interview")

    def test_filter_by_status_and_search(self):
        self.make(company="Acme", status="interview")
        self.make(company="Globex", status="rejected")
        res = self.client.get("/api/applications/?status=interview")
        self.assertEqual(res.data["count"], 1)
        res = self.client.get("/api/applications/?search=globex")
        self.assertEqual(res.data["results"][0]["company"], "Globex")

    def test_pagination(self):
        for i in range(12):
            self.make(company=f"Company {i}")
        res = self.client.get("/api/applications/")
        self.assertEqual(res.data["count"], 12)
        self.assertEqual(len(res.data["results"]), 10)
        self.assertIsNotNone(res.data["next"])

    def test_summary_counts(self):
        self.make(status="applied")
        self.make(status="applied")
        self.make(status="offer")
        res = self.client.get("/api/applications/summary/")
        self.assertEqual(res.data, {"applied": 2, "offer": 1})

    def test_csv_export(self):
        self.make(company="Acme")
        res = self.client.get("/api/applications/export/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res["Content-Type"], "text/csv")
        body = res.content.decode()
        self.assertTrue(body.startswith("company,role,status"))
        self.assertIn("Acme", body)
