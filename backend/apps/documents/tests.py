from io import BytesIO
from uuid import uuid4
from django.test import TestCase
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient
from PIL import Image
from apps.accounts.services import create_account
from apps.products.models import Product,Unit
from apps.inventory.models import Movement
from apps.sales.models import Sale
from .models import Document

class DocumentsTests(TestCase):
    def setUp(self):
        self.owner=create_account("admin","G7m!q2Vz")
        self.client=APIClient();self.client.force_login(self.owner.user)
        s=self.client.session;s["verified_version"]=self.owner.session_version;s.save()
        self.p=Product.objects.create(name="Câble <test>",reference="CABLE",unit=Unit.objects.get(name="PCS"),purchase_price=100,sale_price=150,quantity=100)
    def line(self): return {"product":self.p.pk,"quantity":"2","unit_price":"150","discount":"10"}
    def offer(self,kind="QUOTE",**extra): return {"request_id":str(uuid4()),"kind":kind,"customer_name":"Client","lines":[self.line()],**extra}
    def test_offer_is_immutable_and_has_no_stock_effect(self):
        body=self.offer()
        r=self.client.post("/api/v1/documents/",body,format="json")
        self.assertEqual(r.status_code,201,r.data)
        self.assertEqual(r.data["total"],"290")
        self.assertTrue(r.data["reference"].startswith("DEV-"))
        self.assertEqual(self.client.post("/api/v1/documents/",body,format="json").status_code,200)
        self.assertFalse(Movement.objects.exists());self.assertFalse(Sale.objects.exists())
        self.p.refresh_from_db();self.assertEqual(self.p.quantity,100)
        self.p.name="Nouveau";self.p.save()
        self.assertEqual(self.client.get(f"/api/v1/documents/{r.data['id']}/").data["snapshot"]["rows"][0]["name"],"Câble <test>")
    def test_invoice_created_once_by_sale(self):
        body={"request_id":str(uuid4()),"paid":"100","tendered":"100","payment_mode":"ESPECES","customer_name":"Client","lines":[self.line()]}
        r=self.client.post("/api/v1/sales/",body,format="json")
        self.assertEqual(r.status_code,201,r.data)
        self.assertEqual(self.client.post("/api/v1/sales/",body,format="json").status_code,200)
        self.assertEqual(Document.objects.count(),1)
        d=self.client.get(f"/api/v1/sales/{r.data['id']}/invoice/").data
        self.assertEqual(d["snapshot"]["remaining"],"190")
        self.assertTrue(d["reference"].startswith("FAC-"))
    def test_proforma_pdf_four_formats(self):
        r=self.client.post("/api/v1/documents/",self.offer("PROFORMA"),format="json")
        self.assertEqual(r.status_code,201,r.data)
        for paper in ("A4","A5"):
            for orientation in ("portrait","landscape"):
                pdf=self.client.get(f"/api/v1/documents/{r.data['id']}/pdf/?paper={paper}&orientation={orientation}&download=1")
                self.assertEqual(pdf.status_code,200)
                self.assertTrue(pdf.content.startswith(b"%PDF"))
                self.assertIn("attachment",pdf["Content-Disposition"])
        self.assertEqual(self.client.get(f"/api/v1/documents/{r.data['id']}/pdf/?paper=A3").status_code,400)
    def test_branding_snapshot_and_security(self):
        buf=BytesIO();Image.new("RGB",(100,30),"blue").save(buf,format="PNG")
        self.assertEqual(self.client.post("/api/v1/documents/settings/logo/",{"file":SimpleUploadedFile("logo.png",buf.getvalue())},format="multipart").status_code,200)
        self.assertEqual(self.client.patch("/api/v1/documents/settings/",{"footer":"Merci"},format="json").status_code,200)
        r=self.client.post("/api/v1/documents/",self.offer(),format="json")
        self.assertTrue(r.data["has_logo"])
        self.client.delete("/api/v1/documents/settings/logo/")
        self.client.patch("/api/v1/documents/settings/",{"footer":"Autre"},format="json")
        self.assertEqual(self.client.get(f"/api/v1/documents/{r.data['id']}/").data["snapshot"]["footer"],"Merci")
        self.assertTrue(Document.objects.get(pk=r.data["id"]).logo)
        self.assertEqual(self.client.get(f"/api/v1/documents/{r.data['id']}/pdf/").status_code,200)
        self.client.logout();self.assertIn(self.client.get("/api/v1/documents/").status_code,[401,403])
