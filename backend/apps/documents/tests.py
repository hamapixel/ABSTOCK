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

    def test_complete_missing_branding_preserves_document(self):
        from apps.accounts.models import SecurityEvent
        from .models import Branding
        sale=self.client.post("/api/v1/sales/",{"request_id":str(uuid4()),"paid":"100","tendered":"100","payment_mode":"ESPECES","customer_name":"Client","lines":[self.line()]},format="json")
        self.assertEqual(sale.status_code,201,sale.data)
        obj=Document.objects.get(sale_id=sale.data["id"])
        original=(obj.reference,obj.issued_at,obj.total,obj.snapshot,obj.sale_id)
        self.assertFalse(obj.logo)
        for field in ("logo","header"):
            buf=BytesIO();Image.new("RGB",(100,30),"blue").save(buf,format="PNG")
            r=self.client.post(f"/api/v1/documents/settings/{field}/",{"file":SimpleUploadedFile("image.png",buf.getvalue())},format="multipart")
            self.assertEqual(r.status_code,200,r.data)
        url=f"/api/v1/documents/{obj.pk}/branding/"
        self.assertEqual(self.client.post(url,{},format="json").status_code,400)
        r=self.client.post(url,{"confirm":True},format="json")
        self.assertEqual(r.status_code,200,r.data)
        self.assertTrue(r.data["has_logo"]);self.assertTrue(r.data["has_header"])
        obj.refresh_from_db()
        self.assertEqual((obj.reference,obj.issued_at,obj.total,obj.snapshot,obj.sale_id),original)
        initial_logo=bytes(obj.logo)
        self.assertIn(b"/Subtype /Image",self.client.get(f"/api/v1/documents/{obj.pk}/pdf/").content)
        Branding.objects.filter(pk=1).update(logo=None)
        self.assertEqual(self.client.post(url,{"confirm":True},format="json").status_code,200)
        obj.refresh_from_db();self.assertEqual(bytes(obj.logo),initial_logo)
        self.assertEqual(SecurityEvent.objects.filter(action="document_branding_complete").count(),1)
        self.assertEqual(Sale.objects.count(),1);self.assertEqual(Movement.objects.count(),1)
        self.client.logout()
        self.assertIn(self.client.post(url,{"confirm":True},format="json").status_code,[401,403])

    def test_pdf_numeric_headers_match_amount_alignment(self):
        from unittest.mock import patch
        from reportlab.lib.enums import TA_RIGHT
        from reportlab.platypus import Table
        from .pdf import render
        r=self.client.post("/api/v1/documents/",self.offer("PROFORMA"),format="json")
        self.assertEqual(r.status_code,201,r.data)
        doc=Document.objects.get(pk=r.data["id"])
        for paper in ("A4","A5"):
            for orientation in ("portrait","landscape"):
                with patch("apps.documents.pdf.Table",wraps=Table) as factory:
                    pdf=render(doc,paper,orientation)
                    self.assertTrue(pdf.startswith(b"%PDF"))
                    table=next(c.args[0] for c in factory.call_args_list if c.kwargs.get("repeatRows")==1)
                    for col in (2,3,4):
                        self.assertEqual(table[0][col].style.alignment,TA_RIGHT)
                        self.assertEqual(table[1][col].style.alignment,TA_RIGHT)

    def test_login_logo_public_read_only_and_private_branding(self):
        from .models import Branding
        from django.test import Client
        public=Client()
        url="/api/v1/auth/logo/"
        self.assertEqual(public.get(url).status_code,404)
        self.assertFalse(Branding.objects.exists())
        for field in ("logo","header"):
            buf=BytesIO();Image.new("RGB",(100,30),"blue" if field=="logo" else "red").save(buf,format="PNG")
            response=self.client.post(f"/api/v1/documents/settings/{field}/",{"file":SimpleUploadedFile("image.png",buf.getvalue())},format="multipart")
            self.assertEqual(response.status_code,200,response.data)
        logo=bytes(Branding.objects.get(pk=1).logo)
        result=public.get(url)
        self.assertEqual(result.status_code,200)
        self.assertEqual(result.content,logo)
        self.assertEqual(result["Content-Type"],"image/jpeg")
        self.assertEqual(result["X-Content-Type-Options"],"nosniff")
        self.assertIn("no-store",result["Cache-Control"])
        self.assertEqual(public.head(url).status_code,200)
        self.assertEqual(public.post(url).status_code,405)
        self.assertEqual(public.delete(url).status_code,405)
        for path in ("documents/settings/","documents/settings/logo/","documents/settings/header/","documents/"):
            self.assertIn(public.get("/api/v1/"+path).status_code,[401,403])
        self.assertEqual(bytes(Branding.objects.get(pk=1).logo),logo)
        self.client.delete("/api/v1/documents/settings/logo/")
        self.assertEqual(public.get(url).status_code,404)

    def test_compact_invoice_fifteen_lines_a5(self):
        import re
        from reportlab.platypus import Table
        from unittest.mock import patch
        from .pdf import render
        for field in ("logo","header"):
            buf=BytesIO();Image.new("RGB",(240,60),"blue").save(buf,format="PNG")
            r=self.client.post(f"/api/v1/documents/settings/{field}/",{"file":SimpleUploadedFile("image.png",buf.getvalue())},format="multipart")
            self.assertEqual(r.status_code,200,r.data)
        body={"request_id":str(uuid4()),"paid":"100","tendered":"100","payment_mode":"ESPECES","customer_name":"Client","customer_phone":"76000000","lines":[self.line() for _ in range(15)]}
        r=self.client.post("/api/v1/sales/",body,format="json")
        self.assertEqual(r.status_code,201,r.data)
        doc=Document.objects.get(sale_id=r.data["id"])
        self.assertEqual(len(doc.snapshot["rows"]),15)
        original=doc.snapshot.copy()
        with patch("apps.documents.pdf.Table",wraps=Table) as factory:
            pdf=render(doc,"A5","portrait",printed_by="admin")
            self.assertEqual(len(re.findall(rb"/Type\s*/Page\b",pdf)),1)
            table=next(c.args[0] for c in factory.call_args_list if c.kwargs.get("repeatRows")==1)
            self.assertEqual(len(table),16)
            self.assertGreaterEqual(table[1][0].style.fontSize,10)
            self.assertGreaterEqual(table[1][4].style.fontSize,10)
        doc.refresh_from_db();self.assertEqual(doc.snapshot,original)
    def test_long_multiline_document_preserves_all_rows(self):
        import re
        from .pdf import render
        body=self.offer("QUOTE",lines=[self.line() for _ in range(60)])
        r=self.client.post("/api/v1/documents/",body,format="json")
        self.assertEqual(r.status_code,201,r.data)
        doc=Document.objects.get(pk=r.data["id"])
        pdf=render(doc,"A5","portrait",printed_by="admin")
        self.assertGreater(len(re.findall(rb"/Type\s*/Page\b",pdf)),1)
        self.assertEqual(len(doc.snapshot["rows"]),60)

    def test_invoice_header_readable_in_four_formats(self):
        from unittest.mock import patch
        from reportlab.platypus import Paragraph
        from reportlab.lib import colors
        from .pdf import render
        response=self.client.patch("/api/v1/shop/",{"name":"QuincaPro","address":"Sogoniko","phone":"76000000","email":"contact@example.com"},format="json")
        self.assertEqual(response.status_code,200)
        body={"request_id":str(uuid4()),"paid":"100","tendered":"100","payment_mode":"ESPECES","customer_name":"Client","customer_phone":"76000001","lines":[self.line()]}
        r=self.client.post("/api/v1/sales/",body,format="json")
        self.assertEqual(r.status_code,201,r.data)
        doc=Document.objects.get(sale_id=r.data["id"])
        for paper,title_size,meta_size in (("A5",18,12),("A4",24,13)):
            for orientation in ("portrait","landscape"):
                with self.subTest(paper=paper,orientation=orientation),patch("apps.documents.pdf.Paragraph",wraps=Paragraph) as factory:
                    data=render(doc,paper,orientation)
                    self.assertTrue(data.startswith(b"%PDF"))
                    styles={c.args[0]:c.args[1] for c in factory.call_args_list}
                    for label in ("QuincaPro","FACTURE"):
                        self.assertEqual(styles[label].fontSize,title_size)
                        self.assertEqual(styles[label].fontName,"Helvetica-Bold")
                        self.assertEqual(styles[label].textColor,colors.black)
                    for label in ("Sogoniko","76000000 · contact@example.com",doc.reference,"Client : Client","Tél. : 76000001","Paiement : Espèces"):
                        self.assertEqual(styles[label].fontSize,meta_size)
                        self.assertEqual(styles[label].textColor,colors.black)
                    self.assertEqual(styles[doc.reference].fontName,"Helvetica-Bold")
                    self.assertEqual(styles["Paiement : Espèces"].fontName,"Helvetica-Bold")
