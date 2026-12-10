from io import BytesIO
from django.test import TestCase
from rest_framework.test import APIClient
from django.core.files.uploadedfile import SimpleUploadedFile
from openpyxl import Workbook
from apps.accounts.services import create_account
from .models import Product, Unit, OpeningMovement, Packaging
from .views import HEADERS

class ProductTests(TestCase):
    def setUp(self):
        self.owner=create_account("admin","G7m!q2Vz")
        self.client=APIClient()
        self.client.force_login(self.owner.user)
        session=self.client.session
        session["verified_version"]=self.owner.session_version
        session.save()
        self.unit=Unit.objects.get(name="PCS")
    def row(self,name="Vis",**extra):
        return {"name":name,"unit":self.unit.id,"purchase_price":"100","sale_price":"150","quantity":"10","threshold":"2",**extra}
    def test_batch_atomic_and_opening(self):
        r=self.client.post("/api/v1/products/batch/",{"rows":[self.row(),self.row("Clou")]},format="json")
        self.assertEqual(r.status_code,201,r.data)
        self.assertEqual(OpeningMovement.objects.count(),2)
        self.assertEqual(Product.objects.count(),2)
        r=self.client.post("/api/v1/products/batch/",{"rows":[self.row("Autre"),self.row("vis")]},format="json")
        self.assertEqual(r.status_code,400)
        self.assertEqual(Product.objects.count(),2)
    def test_duplicate_in_batch(self):
        r=self.client.post("/api/v1/products/batch/",{"rows":[self.row(),self.row("vis")]},format="json")
        self.assertEqual(r.status_code,400)
        self.assertFalse(Product.objects.exists())
    def test_quantity_and_package(self):
        self.assertEqual(self.client.post("/api/v1/products/",self.row(quantity="1.5"),format="json").status_code,400)
        r=self.client.post("/api/v1/products/",self.row(packagings=[{"name":"Boîte","factor":"100","purchase_price":"9000","sale_price":"12000"}]),format="json")
        self.assertEqual(r.status_code,201,r.data)
        p=Product.objects.get()
        self.assertEqual(p.quantity,10)
        pkg=Packaging.objects.get()
        r=self.client.patch(f"/api/v1/products/{p.pk}/",{"packagings":[{"id":pkg.pk,"name":"Boîte","factor":"100","purchase_price":"9100","sale_price":"12500"}]},format="json")
        self.assertEqual(r.status_code,200,r.data)
        self.assertEqual(Packaging.objects.count(),1)
        self.assertEqual(self.client.patch(f"/api/v1/products/{p.pk}/",{"quantity":99},format="json").status_code,400)
    def test_archive_and_search(self):
        r=self.client.post("/api/v1/products/",self.row(),format="json")
        self.assertEqual(r.status_code,201,r.data)
        self.assertEqual(self.client.get("/api/v1/products/?q=vis").data["count"],1)
        self.assertEqual(self.client.patch(f"/api/v1/products/{r.data['id']}/",{"active":False},format="json").status_code,200)
        self.assertEqual(self.client.get("/api/v1/products/").data["count"],0)
        self.assertEqual(self.client.get("/api/v1/products/?state=archived").data["count"],1)
    def test_excel_preview_no_write(self):
        wb=Workbook(); ws=wb.active; ws.append(HEADERS); ws.append(["Vis",None,None,"PCS",100,150,10,2,None,None])
        buf=BytesIO(); wb.save(buf)
        upload=SimpleUploadedFile("produits.xlsx",buf.getvalue())
        r=self.client.post("/api/v1/products/import-preview/",{"file":upload},format="multipart")
        self.assertEqual(r.status_code,200,r.data)
        self.assertTrue(r.data["valid"])
        self.assertFalse(Product.objects.exists())
        self.assertEqual(self.client.post("/api/v1/products/batch/",{"rows":r.data["rows"]},format="json").status_code,201)
        self.assertEqual(self.client.get("/api/v1/products/export/").status_code,200)
    def test_unauthenticated(self):
        self.client.logout()
        self.assertIn(self.client.get("/api/v1/products/").status_code,[401,403])
