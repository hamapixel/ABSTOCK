from decimal import Decimal
from uuid import uuid4
from datetime import timedelta
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from apps.accounts.services import create_account
from apps.products.models import Product,Unit,OpeningMovement
from apps.inventory.models import Supplier,Movement
from apps.sales.models import Sale
from .models import Entry

class FinanceTests(TestCase):
    def setUp(self):
        self.owner=create_account("admin","G7m!q2Vz")
        self.client=APIClient();self.client.force_login(self.owner.user)
        session=self.client.session;session["verified_version"]=self.owner.session_version;session.save()
        self.p=Product.objects.create(name="Vis",reference="VIS",unit=Unit.objects.get(name="PCS"),purchase_price=100,sale_price=200,quantity=100)
        OpeningMovement.objects.create(product=self.p,quantity=100,unit_cost=100,actor=self.owner.user)
        self.supplier=Supplier.objects.create(name="Grossiste")
    def sale(self,paid="1000"):
        r=self.client.post("/api/v1/sales/",{"request_id":str(uuid4()),"customer_name":"Client","customer_phone":"76000000","paid":paid,"tendered":paid,"payment_mode":"ESPECES","lines":[{"product":self.p.pk,"quantity":"10","unit_price":"200","discount":"0"}]},format="json")
        self.assertEqual(r.status_code,201,r.data);return r.data
    def purchase(self):
        r=self.client.post("/api/v1/stock/movements/",{"request_id":str(uuid4()),"kind":"IN","reason":"ACHAT","supplier":self.supplier.pk,"paid":"500","payment_mode":"ESPECES","lines":[{"product":self.p.pk,"quantity":"20","unit_cost":"100"}]},format="json")
        self.assertEqual(r.status_code,201,r.data);return r.data
    def body(self,kind,**extra):
        return {"request_id":str(uuid4()),"kind":kind,"payment_mode":"ESPECES","note":"Test finance",**extra}
    def entry(self,b):
        return self.client.post("/api/v1/finance/entries/",b,format="json")
    def summary(self,period="all"):
        r=self.client.get("/api/v1/finance/summary/",{"period":period});self.assertEqual(r.status_code,200,r.data);return r.data
    def adj(self,s,**data):
        r=self.client.post(f"/api/v1/receivables/sales/{s['id']}/adjust/",{"request_id":str(uuid4()),"reason":"Test","payment_mode":"ESPECES",**data},format="json")
        self.assertEqual(r.status_code,201,r.data);return r.data
    def test_profit_and_cash_are_distinct(self):
        sale=self.sale();purchase=self.purchase()
        self.adj(sale,kind="PAYMENT",version=0,amount="600")
        self.adj(sale,kind="REFUND",version=1,amount="200")
        r=self.entry(self.body("EXPENSE",amount="300",category="LOYER"));self.assertEqual(r.status_code,201,r.data)
        r=self.entry(self.body("SUPPLIER",purchase=purchase["id"],expected="1500",amount="700"));self.assertEqual(r.status_code,201,r.data)
        s=self.summary()
        expected={"sales":"1800","cost":"1000","gross_profit":"800","expenses":"300","net_profit":"500","incoming":"1600","outgoing":"1700","cash_flow":"-100","customer_debt":"400","supplier_debt":"800"}
        for k,v in expected.items(): self.assertEqual(Decimal(s[k]),Decimal(v),k)
        journal=self.client.get("/api/v1/finance/journal/",{"period":"all"})
        self.assertEqual(journal.status_code,200,journal.data);self.assertEqual(journal.data["count"],6)
        rows=journal.data["results"]
        self.assertEqual(sum(Decimal(x["event_amount"]) for x in rows if x["event_direction"]=="IN"),1600)
        self.assertEqual(sum(Decimal(x["event_amount"]) for x in rows if x["event_direction"]=="OUT"),1700)
    def test_supplier_bounds_recovery_and_current_balance(self):
        p=self.purchase()
        b=self.body("SUPPLIER",purchase=p["id"],expected="1500",amount="1501")
        r=self.entry(b);self.assertEqual(r.status_code,400,r.data);self.assertTrue(r.data["rejected"])
        b["amount"]="1500";self.assertEqual(self.entry(b).status_code,400)
        b=self.body("SUPPLIER",purchase=p["id"],expected="1500",amount="1000")
        r=self.entry(b);self.assertEqual(r.status_code,201,r.data)
        self.assertEqual(self.entry(b).status_code,200)
        self.assertEqual(self.entry(self.body("SUPPLIER",purchase=p["id"],expected="1500",amount="1")).status_code,400)
        self.assertEqual(Entry.objects.count(),1)
        self.assertEqual(Movement.objects.get(pk=p["id"]).paid,500)
        r=self.client.get("/api/v1/suppliers/");self.assertEqual(Decimal(r.data["results"][0]["debt"]),500)
        r=self.client.get("/api/v1/stock/purchases/");self.assertEqual(Decimal(r.data["totals"]["remaining"]),500)
        self.assertEqual(Decimal(r.data["results"][0]["paid"]),1500)
        r=self.client.get("/api/v1/finance/debts/");self.assertEqual(Decimal(r.data["results"][0]["remaining"]),500)
        r=self.entry(self.body("SUPPLIER",purchase=p["id"],expected="500",amount="500"));self.assertEqual(r.status_code,201,r.data)
        self.assertEqual(self.client.get("/api/v1/finance/debts/").data["count"],0)
    def test_expense_reversal_only_once(self):
        r=self.entry(self.body("EXPENSE",amount="300",category="LOYER"));self.assertEqual(r.status_code,201,r.data)
        original=r.data["id"]
        b=self.body("REVERSAL",original=original)
        r=self.entry(b);self.assertEqual(r.status_code,201,r.data)
        self.assertEqual(self.entry(b).status_code,200)
        self.assertEqual(self.entry(self.body("REVERSAL",original=original)).status_code,400)
        s=self.summary();self.assertEqual(Decimal(s["expenses"]),0);self.assertEqual(Decimal(s["cash_flow"]),0)
        self.assertEqual(Entry.objects.count(),2)
    def test_period_uses_event_date_not_original_sale(self):
        sale=self.sale();Sale.objects.filter(pk=sale["id"]).update(created_at=timezone.now()-timedelta(days=40))
        self.adj(sale,kind="PAYMENT",version=0,amount="500")
        s=self.summary("today");self.assertEqual(Decimal(s["sales"]),0);self.assertEqual(Decimal(s["incoming"]),500);self.assertEqual(Decimal(s["customer_debt"]),500)
        self.assertEqual(self.client.get("/api/v1/finance/summary/",{"period":"custom","start":"2026-12-10","end":"2026-12-01"}).status_code,400)
    def test_report_receipt_permissions(self):
        r=self.entry(self.body("EXPENSE",amount="100",category="AUTRE"));self.assertEqual(r.status_code,201,r.data)
        for paper in ("A4","A5"):
            for orientation in ("portrait","landscape"):
                response=self.client.get("/api/v1/finance/report/",{"period":"all","paper":paper,"orientation":orientation})
                self.assertEqual(response.status_code,200);self.assertTrue(response.content.startswith(b"%PDF"))
        url=f"/api/v1/finance/entries/{r.data['id']}/receipt/"
        self.assertTrue(self.client.get(url).content.startswith(b"%PDF"))
        self.client.logout()
        for path in (url,"/api/v1/finance/summary/","/api/v1/finance/journal/","/api/v1/finance/debts/"):
            self.assertIn(self.client.get(path).status_code,[401,403])
