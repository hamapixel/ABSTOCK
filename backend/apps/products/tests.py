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

    def test_accent_search_and_update_index(self):
        r=self.client.post("/api/v1/products/",self.row("Équerre métallique",category="Électricité"),format="json")
        self.assertEqual(r.status_code,201,r.data)
        for q in ("equerre","ÉQUERRE","electricite"):
            self.assertEqual(self.client.get("/api/v1/products/",{"q":q}).data["count"],1)
        self.assertEqual(self.client.patch(f"/api/v1/products/{r.data['id']}/",{"name":"Câble"},format="json").status_code,200)
        self.assertEqual(self.client.get("/api/v1/products/",{"q":"cable"}).data["count"],1)
        self.assertEqual(self.client.get("/api/v1/products/",{"q":"equerre"}).data["count"],0)
    def test_product_photo(self):
        from PIL import Image
        r=self.client.post("/api/v1/products/",self.row(),format="json")
        url=f"/api/v1/products/{r.data['id']}/photo/"
        buf=BytesIO();Image.new("RGB",(20,20),"red").save(buf,format="PNG")
        self.assertEqual(self.client.post(url,{"file":SimpleUploadedFile("photo.png",buf.getvalue())},format="multipart").status_code,200)
        photo=self.client.get(url)
        self.assertEqual(photo["Content-Type"],"image/jpeg")
        self.assertTrue(self.client.get("/api/v1/products/").data["results"][0]["has_photo"])
        self.assertEqual(self.client.post(url,{"file":SimpleUploadedFile("fake.png",b"<svg/>")},format="multipart").status_code,400)
        self.assertEqual(self.client.delete(url).status_code,200)
        self.assertEqual(self.client.get(url).status_code,404)
    def update_preview(self,product,price=200,unit="PCS"):
        wb=Workbook();ws=wb.active;ws.append(HEADERS)
        ws.append([product.name,product.reference,None,unit,100,price,9999,2,None,None])
        buf=BytesIO();wb.save(buf)
        return self.client.post("/api/v1/products/import-preview/",{"file":SimpleUploadedFile("update.xlsx",buf.getvalue()),"mode":"update"},format="multipart")
    def test_excel_update_explicit_and_stock_unchanged(self):
        self.client.post("/api/v1/products/",self.row(),format="json")
        p=Product.objects.get()
        preview=self.update_preview(p)
        self.assertTrue(preview.data["valid"],preview.data)
        p.refresh_from_db();self.assertEqual(p.sale_price,150)
        body={"rows":preview.data["rows"],"token":preview.data["token"]}
        self.assertEqual(self.client.post("/api/v1/products/excel-update/",body,format="json").status_code,400)
        body["confirm"]=True
        r=self.client.post("/api/v1/products/excel-update/",body,format="json")
        self.assertEqual(r.status_code,200,r.data)
        p.refresh_from_db();self.assertEqual(p.sale_price,200);self.assertEqual(p.quantity,10)
        self.assertEqual(OpeningMovement.objects.count(),1)
        self.assertEqual(self.client.post("/api/v1/products/excel-update/",body,format="json").status_code,409)
    def test_excel_update_rejects_changed_unit_and_tampering(self):
        self.client.post("/api/v1/products/",self.row(),format="json")
        p=Product.objects.get()
        self.assertFalse(self.update_preview(p,unit="Kg").data["valid"])
        preview=self.update_preview(p)
        rows=preview.data["rows"];rows[0]["sale_price"]="999"
        r=self.client.post("/api/v1/products/excel-update/",{"rows":rows,"token":preview.data["token"],"confirm":True},format="json")
        self.assertEqual(r.status_code,409)
        p.refresh_from_db();self.assertEqual(p.sale_price,150)
