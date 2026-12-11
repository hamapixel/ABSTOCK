from decimal import Decimal
from uuid import uuid4
from datetime import timedelta
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from apps.accounts.services import create_account
from apps.products.models import Product,Unit,OpeningMovement
from apps.sales.models import Sale
from apps.inventory.models import StockNotice

class DashboardTests(TestCase):
    def setUp(self):
        self.owner=create_account("admin","G7m!q2Vz")
        self.client=APIClient();self.client.force_login(self.owner.user)
        session=self.client.session;session["verified_version"]=self.owner.session_version;session.save()
        self.unit=Unit.objects.get(name="PCS")
        self.p=Product.objects.create(name="Vis",reference="VIS",unit=self.unit,purchase_price=100,sale_price=200,quantity=100,threshold=5)
        OpeningMovement.objects.create(product=self.p,quantity=100,unit_cost=100,actor=self.owner.user)
    def sale(self):
        r=self.client.post("/api/v1/sales/",{"request_id":str(uuid4()),"customer_name":"Client","customer_phone":"76000000","paid":"1000","tendered":"1000","payment_mode":"ESPECES","lines":[{"product":self.p.pk,"quantity":"10","unit_price":"200","discount":"0"}]},format="json")
        self.assertEqual(r.status_code,201,r.data);return r.data
    def dashboard(self,**params):
        r=self.client.get("/api/v1/dashboard/",params);self.assertEqual(r.status_code,200,r.data);return r.data
    def test_finance_stock_consistency_and_recent(self):
        self.sale()
        d=self.dashboard(period="today")
        f=self.client.get("/api/v1/finance/summary/",{"period":"today"}).data
        for k,v in d["finance"].items(): self.assertEqual(Decimal(v),Decimal(f[k]),k)
        self.assertEqual(d["stock"],self.client.get("/api/v1/stock/summary/").data)
        self.assertEqual(d["stock"]["value"],"9000")
        self.assertEqual(d["sales_count"],1)
        self.assertEqual(d["top"][0]["revenue"],"2000")
        self.assertEqual(d["recent_sales"][0]["total"],"2000")
        self.assertEqual(d["unread"],StockNotice.objects.filter(read_at__isnull=True).count())
    def test_daily_trends_with_refund_and_expenses(self):
        s=self.sale()
        Sale.objects.filter(pk=s["id"]).update(created_at=timezone.now()-timedelta(days=1))
        r=self.client.post(f"/api/v1/receivables/sales/{s['id']}/adjust/",{"request_id":str(uuid4()),"version":0,"kind":"REFUND","amount":"200","reason":"Test","payment_mode":"ESPECES"},format="json")
        self.assertEqual(r.status_code,201,r.data)
        r=self.client.post("/api/v1/finance/entries/",{"request_id":str(uuid4()),"kind":"EXPENSE","amount":"300","category":"LOYER","payment_mode":"ESPECES","note":"Test"},format="json")
        self.assertEqual(r.status_code,201,r.data)
        d=self.dashboard(period="today",days="30")
        self.assertEqual(len(d["trends"]),30)
        self.assertEqual(d["trends"][-2]["sales"],"2000")
        self.assertEqual(d["trends"][-1]["sales"],"-200")
        self.assertEqual(d["trends"][-1]["expenses"],"300")
        self.assertEqual(d["finance"]["sales"],"-200")
        self.assertEqual(d["top"],[])
        self.assertEqual(d["recent_sales"][0]["total"],"1800")
    def test_current_alerts_include_new_products_exclude_archived(self):
        for name,qty,active in [("Écrou",0,True),("Clou",2,True),("Archive",0,False)]:
            Product.objects.create(name=name,reference=name,unit=self.unit,purchase_price=0,sale_price=0,quantity=qty,threshold=3,active=active)
        d=self.dashboard()
        self.assertEqual(d["stock"]["out"],1);self.assertEqual(d["stock"]["low"],1)
        self.assertEqual(len(d["alerts"]),2)
        r=self.client.get("/api/v1/dashboard/alerts/",{"kind":"out","q":"ecrou"})
        self.assertEqual(r.status_code,200,r.data);self.assertEqual(r.data["count"],1)
        self.assertEqual(r.data["results"][0]["status"],"out")
        r=self.client.get("/api/v1/dashboard/alerts/",{"kind":"low"})
        self.assertEqual(r.data["count"],1)
    def test_empty_and_invalid_filters(self):
        d=self.dashboard()
        self.assertEqual(len(d["trends"]),7)
        self.assertTrue(all(row["sales"]=="0" and row["expenses"]=="0" for row in d["trends"]))
        self.assertEqual(self.client.get("/api/v1/dashboard/",{"days":"100"}).status_code,400)
        self.assertEqual(self.client.get("/api/v1/dashboard/",{"period":"custom","start":"2026-12-10","end":"2026-12-01"}).status_code,400)
    def test_pdf_and_access(self):
        for paper in ("A4","A5"):
            for orientation in ("portrait","landscape"):
                r=self.client.get("/api/v1/dashboard/report/",{"paper":paper,"orientation":orientation})
                self.assertEqual(r.status_code,200);self.assertTrue(r.content.startswith(b"%PDF"))
        self.client.logout()
        for url in ("dashboard/","dashboard/alerts/","dashboard/report/"):
            self.assertIn(self.client.get("/api/v1/"+url).status_code,[401,403])
