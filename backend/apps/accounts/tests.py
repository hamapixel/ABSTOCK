import json
import pyotp
from django.test import Client, TestCase
from .models import Profile
from .services import create_account, has_permission

class AuthTests(TestCase):
    def setUp(self):
        self.owner, self.secret = create_account("admin", "G7m!q2Vz", "76123456", Profile.Role.OWNER)
        self.seller, self.seller_secret = create_account("vendeur", "U9v!j2Kx", "70123456")
    def post(self, path, data):
        return self.client.post(path, json.dumps(data), content_type="application/json")
    def sign_in(self, profile, secret, identifier=None):
        return self.post("/api/v1/auth/login/", {"identifier": identifier or profile.user.username,
            "password": "G7m!q2Vz" if profile.role == Profile.Role.OWNER else "U9v!j2Kx", "code": pyotp.TOTP(secret).now()})
    def test_session_requires_both_factors_and_replay_rejected(self):
        self.assertEqual(self.post("/api/v1/auth/login/", {"identifier":"admin","password":"G7m!q2Vz","code":""}).status_code, 400)
        self.assertIsNone(self.client.get("/api/v1/auth/session/").json()["user"])
        self.assertEqual(self.sign_in(self.owner, self.secret, "76 12 34 56").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/auth/session/").json()["user"]["role"], "OWNER")
        self.post("/api/v1/auth/logout/", {})
        self.assertEqual(self.sign_in(self.owner, self.secret).status_code, 400)
    def test_seller_permissions_and_owner_api(self):
        self.assertEqual(self.sign_in(self.seller, self.seller_secret).status_code, 200)
        self.assertEqual(self.client.get("/api/v1/users/").status_code, 403)
        self.assertEqual(self.client.get("/api/v1/shop/").status_code, 403)
        self.assertTrue(has_permission(self.seller.user, "pos.access"))
        self.assertFalse(has_permission(self.seller.user, "profits.view"))
    def test_csrf(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.post("/api/v1/auth/login/", "{}" ,content_type="application/json").status_code, 403)
        csrf = client.get("/api/v1/auth/session/").json()["csrf"]
        result = client.post("/api/v1/auth/login/", json.dumps({"identifier":"admin","password":"G7m!q2Vz","code":pyotp.TOTP(self.secret).now()}),
            content_type="application/json", HTTP_X_CSRFTOKEN=csrf)
        self.assertEqual(result.status_code, 200)
    def test_owner_create_and_revoke_seller(self):
        self.assertEqual(self.sign_in(self.owner, self.secret).status_code, 200)
        created = self.post("/api/v1/users/", {"username":"vendeur2","password":"Q4m!v6Jx","permissions":["products.create"]})
        self.assertEqual(created.status_code, 201)
        self.assertIn("enrollment_key", created.json())
        self.assertNotIn("enrollment_key", self.client.get("/api/v1/users/").json()["results"][0])
        seller_client = Client()
        seller_client.post("/api/v1/auth/login/", json.dumps({"identifier":"vendeur","password":"U9v!j2Kx","code":pyotp.TOTP(self.seller_secret).now()}), content_type="application/json")
        self.assertIsNotNone(seller_client.get("/api/v1/auth/session/").json()["user"])
        response = self.client.patch(f"/api/v1/users/{self.seller.user_id}/", json.dumps({"active":False}), content_type="application/json")
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(seller_client.get("/api/v1/auth/session/").json()["user"])
    def test_throttle(self):
        for _ in range(8):
            self.assertEqual(self.post("/api/v1/auth/login/", {"identifier":"admin","password":"wrong","code":"123456"}).status_code, 400)
        self.assertEqual(self.sign_in(self.owner, self.secret).status_code, 429)
    def test_anonymous_protection_and_shop_validation(self):
        self.assertEqual(self.client.get("/api/v1/users/").status_code, 401)
        self.sign_in(self.owner, self.secret)
        self.assertEqual(self.client.patch("/api/v1/shop/", json.dumps({"name":""}), content_type="application/json").status_code, 400)
        self.assertEqual(self.client.patch("/api/v1/shop/", json.dumps({"name":"Boutique Test"}), content_type="application/json").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/auth/session/").json()["shop"]["name"], "Boutique Test")
