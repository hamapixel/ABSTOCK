import runpy
from unittest.mock import patch
from django.test import SimpleTestCase,RequestFactory
from django.core.exceptions import ImproperlyConfigured
from django.http import JsonResponse
from apps.core.middleware import PrivateApiMiddleware
from config import settings as base

class ProductionTests(SimpleTestCase):
    def load(self,host="quincapro.example.com",secret="K4x!mZ8vQp7sR2wN"*4,password="secure-password-for-test"):
        with patch.dict("os.environ",{"PUBLIC_HOST":host}),patch.object(base,"SECRET_KEY",secret),patch.dict(base.DATABASES["default"],{"PASSWORD":password}):
            return runpy.run_module("config.production")
    def test_production_is_secure(self):
        cfg=self.load()
        self.assertFalse(cfg["DEBUG"])
        self.assertTrue(cfg["SESSION_COOKIE_SECURE"])
        self.assertTrue(cfg["CSRF_COOKIE_SECURE"])
        self.assertTrue(cfg["SECURE_SSL_REDIRECT"])
        self.assertEqual(cfg["CSRF_TRUSTED_ORIGINS"],["https://quincapro.example.com"])
        self.assertNotIn("*",cfg["ALLOWED_HOSTS"])
    def test_bad_production_configuration_refused(self):
        for kwargs in ({"host":"https://example.com"},{"secret":"weak"},{"password":"local_dev_only_change_me"}):
            with self.subTest(**kwargs),self.assertRaises(ImproperlyConfigured):
                self.load(**kwargs)
    def test_private_api_not_cacheable(self):
        middleware=PrivateApiMiddleware(lambda request:JsonResponse({"test":True}))
        response=middleware(RequestFactory().get("/api/v1/sales/"))
        self.assertIn("no-store",response["Cache-Control"])
        self.assertIn("private",response["Cache-Control"])
