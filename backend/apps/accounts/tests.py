import json
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import Client, TestCase
from .models import Profile
from .services import create_account, has_permission

class AuthTests(TestCase):
    def setUp(self):
        self.owner = create_account("admin", "G7m!q2Vz", "76123456")
    def post(self, path, data, client=None):
        return (client or self.client).post(path, json.dumps(data), content_type="application/json")
    def sign_in(self, identifier="admin", password="G7m!q2Vz", client=None):
        return self.post("/api/v1/auth/login/", {"identifier":identifier,"password":password}, client)
    def test_login_without_otp_and_logout(self):
        self.assertEqual(self.sign_in("76 12 34 56").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/auth/session/").json()["user"]["role"], "OWNER")
        self.assertEqual(self.post("/api/v1/auth/logout/", {}).status_code, 200)
        self.assertIsNone(self.client.get("/api/v1/auth/session/").json()["user"])
        self.assertEqual(self.sign_in().status_code, 200)
    def test_no_second_owner_or_seller_api(self):
        with self.assertRaises(ValidationError):
            create_account("autre", "U9v!j2Kx")
        self.sign_in()
        self.assertEqual(self.client.get("/api/v1/users/").status_code, 404)
        self.assertEqual(self.post("/api/v1/users/", {}).status_code, 404)
        self.assertTrue(has_permission(self.owner.user, "products.create"))
    def test_legacy_seller_cannot_connect(self):
        user = User.objects.create_user(username="vendeur", password="U9v!j2Kx")
        Profile.objects.create(user=user, role=Profile.Role.SELLER)
        self.assertEqual(self.sign_in("vendeur","U9v!j2Kx").status_code, 400)
        self.assertFalse(has_permission(user, "pos.access"))
        self.client.force_login(user)
        self.assertIsNone(self.client.get("/api/v1/auth/session/").json()["user"])
    def test_csrf(self):
        client=Client(enforce_csrf_checks=True)
        self.assertEqual(client.post("/api/v1/auth/login/", "{}", content_type="application/json").status_code, 403)
        csrf=client.get("/api/v1/auth/session/").json()["csrf"]
        result=client.post("/api/v1/auth/login/", json.dumps({"identifier":"admin","password":"G7m!q2Vz"}), content_type="application/json", HTTP_X_CSRFTOKEN=csrf)
        self.assertEqual(result.status_code, 200)
    def test_throttle(self):
        for _ in range(8):
            self.assertEqual(self.sign_in(password="wrong").status_code, 400)
        self.assertEqual(self.sign_in().status_code, 429)
    def test_session_revoked(self):
        self.sign_in()
        self.owner.session_version += 1
        self.owner.save(update_fields=["session_version"])
        self.assertIsNone(self.client.get("/api/v1/auth/session/").json()["user"])
    def test_anonymous_protection_and_shop_validation(self):
        self.assertEqual(self.client.get("/api/v1/shop/").status_code, 401)
        self.sign_in()
        self.assertEqual(self.client.patch("/api/v1/shop/", json.dumps({"name":""}), content_type="application/json").status_code, 400)
        self.assertEqual(self.client.patch("/api/v1/shop/", json.dumps({"name":"Boutique Test"}), content_type="application/json").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/auth/session/").json()["shop"]["name"], "Boutique Test")
