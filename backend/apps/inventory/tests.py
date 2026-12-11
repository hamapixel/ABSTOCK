from uuid import uuid4
from decimal import Decimal
from django.test import TestCase
from rest_framework.test import APIClient
from apps.accounts.services import create_account
from apps.products.models import Product, Unit, Packaging, OpeningMovement
from .models import Movement, Balance, Supplier

class InventoryTests(TestCase):
    def setUp(self):
        self.owner=create_account("admin","G7m!q2Vz")
        self.client=APIClient()
        self.client.force_login(self.owner.user)
        session=self.client.session
        session["verified_version"]=self.owner.session_version
        session.save()
        self.unit=Unit.objects.get(name="PCS")
        self.product=Product.objects.create(name="Vis",reference="VIS",unit=self.unit,purchase_price=100,sale_price=150,quantity=100)
        OpeningMovement.objects.create(product=self.product,quantity=100,unit_cost=100,actor=self.owner.user)
        self.package=Packaging.objects.create(product=self.product,name="Boîte",factor=100,purchase_price=20000,sale_price=25000)
    def payload(self,kind="IN",lines=None,**extra):
        return {"request_id":str(uuid4()),"kind":kind,"reason":{"IN":"ACHAT","OUT":"CASSE","COUNT":"INVENTAIRE"}[kind],"lines":lines or [{"product":self.product.pk,"quantity":"1","packaging":self.package.pk,"unit_cost":"20000"}],"paid":"0","payment_mode":"","supplier":None,**extra}
    def post(self,body):
        return self.client.post("/api/v1/stock/movements/",body,format="json")
    def test_purchase_conversion_average_idempotence(self):
        body=self.payload(paid="20000",payment_mode="ESPECES")
        r=self.post(body)
        self.assertEqual(r.status_code,201,r.data)
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity,200)
        self.assertEqual(self.product.purchase_price,150)
        self.assertEqual(Balance.objects.get(product=self.product).value,30000)
        self.assertEqual(self.post(body).status_code,200)
        self.assertEqual(Movement.objects.count(),1)
        body["note"]="changed"
        self.assertEqual(self.post(body).status_code,400)
        self.assertEqual(self.client.get("/api/v1/stock/summary/").data["value"],"30000")
    def test_outgoing_atomic_repeated_product(self):
        body=self.payload("OUT",[{"product":self.product.pk,"quantity":"60"},{"product":self.product.pk,"quantity":"60"}])
        self.assertEqual(self.post(body).status_code,400)
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity,100)
        self.assertFalse(Movement.objects.exists())
        self.assertFalse(Balance.objects.exists())
        body=self.payload("OUT",[{"product":self.product.pk,"quantity":"100"}])
        self.assertEqual(self.post(body).status_code,201)
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity,0)
        self.assertEqual(Balance.objects.get(product=self.product).value,0)
    def test_count_requires_current_stock(self):
        self.assertEqual(self.post(self.payload("COUNT",[{"product":self.product.pk,"quantity":"80","expected":"99"}])).status_code,400)
        r=self.post(self.payload("COUNT",[{"product":self.product.pk,"quantity":"80","expected":"100"}]))
        self.assertEqual(r.status_code,201,r.data)
        self.assertEqual(r.data["lines"][0]["delta"],"-20.000")
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity,80)
    def test_supplier_credit_and_overpayment(self):
        supplier=Supplier.objects.create(name="Grossiste")
        self.assertEqual(self.post(self.payload()).status_code,400)
        self.assertEqual(self.post(self.payload(supplier=supplier.pk,paid="20001",payment_mode="ESPECES")).status_code,400)
        r=self.post(self.payload(supplier=supplier.pk,paid="5000",payment_mode="ESPECES"))
        self.assertEqual(r.status_code,201,r.data)
        self.assertEqual(r.data["remaining"],"15000")
        response=self.client.get("/api/v1/suppliers/")
        self.assertEqual(response.status_code,200,response.data)
        self.assertEqual(response.data["results"][0]["debt"],"15000")
    def test_historical_cost_survives_catalog_edit(self):
        self.product.purchase_price=999
        self.product.save()
        self.assertEqual(self.client.get("/api/v1/stock/summary/").data["value"],"10000")
        r=self.post(self.payload("OUT",[{"product":self.product.pk,"quantity":"10"}]))
        self.assertEqual(r.status_code,201,r.data)
        self.assertEqual(r.data["total"],"1000")
    def test_permissions(self):
        self.client.logout()
        self.assertIn(self.client.get("/api/v1/stock/summary/").status_code,[401,403])
        self.assertIn(self.post(self.payload()).status_code,[401,403])

    def test_supplier_pagination_is_ordered(self):
        import warnings
        from django.core.paginator import UnorderedObjectListWarning
        for index in range(30,0,-1):
            Supplier.objects.create(name=f"Fournisseur {index:02d}")
        with warnings.catch_warnings():
            warnings.simplefilter("error",UnorderedObjectListWarning)
            first=self.client.get("/api/v1/suppliers/?page=1")
            second=self.client.get("/api/v1/suppliers/?page=2")
        self.assertEqual(first.status_code,200)
        self.assertEqual(second.status_code,200)
        names=[item["name"] for item in first.data["results"]+second.data["results"]]
        self.assertEqual(names,[f"Fournisseur {i:02d}" for i in range(1,31)])

    def test_notices_persist_and_read(self):
        from .models import StockNotice
        body=self.payload("OUT",[{"product":self.product.pk,"quantity":"100"}])
        r=self.post(body)
        self.assertEqual(r.status_code,201,r.data)
        self.assertEqual(self.post(body).status_code,200)
        self.assertEqual(StockNotice.objects.count(),2)
        data=self.client.get("/api/v1/stock/notifications/").data
        self.assertEqual(data["unread"],2)
        self.assertEqual(self.client.post("/api/v1/stock/notifications/read/",{"ids":[data["results"][0]["id"]]},format="json").data["unread"],1)
    def test_count_excel_preview_and_stale_stock(self):
        from io import BytesIO
        from openpyxl import Workbook,load_workbook
        from django.core.files.uploadedfile import SimpleUploadedFile
        from .extras import COUNT_HEADERS
        template=self.client.get("/api/v1/stock/count-template/")
        self.assertEqual(template.status_code,200)
        book=load_workbook(BytesIO(template.content))
        self.assertEqual(list(next(book.active.values)),COUNT_HEADERS)
        book.close()
        wb=Workbook();ws=wb.active;ws.append(COUNT_HEADERS)
        ws.append(["VIS","Vis","PCS","100","80"])
        buf=BytesIO();wb.save(buf)
        def preview():
            return self.client.post("/api/v1/stock/count-preview/",{"file":SimpleUploadedFile("count.xlsx",buf.getvalue())},format="multipart")
        p=preview()
        self.assertTrue(p.data["valid"],p.data)
        self.assertFalse(Movement.objects.exists())
        line=p.data["lines"][0]
        self.assertEqual(line["delta"],"-20.000")
        self.assertEqual(self.post(self.payload("OUT",[{"product":self.product.pk,"quantity":"10"}])).status_code,201)
        self.assertFalse(preview().data["valid"])
        self.assertEqual(self.post(self.payload("COUNT",[{"product":line["product"],"quantity":line["quantity"],"expected":line["expected"]}])).status_code,400)
    def test_export_movements(self):
        from io import BytesIO
        from openpyxl import load_workbook
        r=self.post(self.payload("OUT",[{"product":self.product.pk,"quantity":"1"}]))
        self.assertEqual(r.status_code,201,r.data)
        export=self.client.get("/api/v1/stock/export/?kind=OUT")
        self.assertEqual(export.status_code,200)
        wb=load_workbook(BytesIO(export.content))
        self.assertEqual(wb.sheetnames,["Mouvements","Articles"])
        self.assertEqual(list(wb["Mouvements"].values)[1][0],r.data["reference"])
        self.assertEqual(list(wb["Articles"].values)[1][1],"Vis")
        wb.close()

    def test_purchase_list_filters_and_totals(self):
        from django.utils import timezone
        from datetime import timedelta
        supplier=Supplier.objects.create(name="Grossiste")
        a=self.post(self.payload(supplier=supplier.pk,paid="5000",payment_mode="MOBILE"))
        self.assertEqual(a.status_code,201,a.data)
        b=self.post(self.payload(paid="20000",payment_mode="ESPECES"))
        self.assertEqual(b.status_code,201,b.data)
        Movement.objects.filter(pk=b.data["id"]).update(created_at=timezone.now()-timedelta(days=40))
        self.assertEqual(self.post(self.payload("OUT",[{"product":self.product.pk,"quantity":"1"}])).status_code,201)
        url="/api/v1/stock/purchases/"
        r=self.client.get(url);self.assertEqual(r.status_code,200,r.data);self.assertEqual(r.data["count"],2)
        self.assertEqual(r.data["totals"],{"total":"40000","paid":"25000","remaining":"15000"})
        r=self.client.get(url,{"period":"today","mode":"MOBILE","supplier":supplier.pk,"q":"Vis"});self.assertEqual(r.data["count"],1)
        self.assertEqual(r.data["totals"]["remaining"],"15000")
        self.assertEqual(self.client.get(url,{"period":"custom","start":"2026-12-10","end":"2026-12-01"}).status_code,400)
    def test_purchase_pdf_formats_and_access(self):
        r=self.post(self.payload(paid="20000",payment_mode="ESPECES"));self.assertEqual(r.status_code,201,r.data)
        url=f"/api/v1/stock/purchases/{r.data['id']}/pdf/"
        for paper in ("A4","A5"):
            for orientation in ("portrait","landscape"):
                pdf=self.client.get(url,{"paper":paper,"orientation":orientation,"download":"1"})
                self.assertEqual(pdf.status_code,200);self.assertTrue(pdf.content.startswith(b"%PDF"))
                self.assertIn("attachment",pdf["Content-Disposition"])
        self.assertEqual(self.client.get(url,{"paper":"A3"}).status_code,400)
        self.client.logout();self.assertIn(self.client.get(url).status_code,[401,403])
