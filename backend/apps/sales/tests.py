from uuid import uuid4
from django.test import TestCase
from rest_framework.test import APIClient
from apps.accounts.services import create_account
from apps.products.models import Product,Unit,Packaging,OpeningMovement
from apps.inventory.models import Movement,Balance,StockNotice
from .models import Sale

class SalesTests(TestCase):
    def setUp(self):
        self.owner=create_account("admin","G7m!q2Vz")
        self.client=APIClient();self.client.force_login(self.owner.user)
        s=self.client.session;s["verified_version"]=self.owner.session_version;s.save()
        self.p=Product.objects.create(name="Vis",reference="VIS",unit=Unit.objects.get(name="PCS"),purchase_price=100,sale_price=150,quantity=100)
        OpeningMovement.objects.create(product=self.p,quantity=100,unit_cost=100,actor=self.owner.user)
        self.pkg=Packaging.objects.create(product=self.p,name="Boîte",factor=10,purchase_price=1000,sale_price=1500)
    def body(self,**extra):
        return {"request_id":str(uuid4()),"paid":"1400","tendered":"2000","payment_mode":"ESPECES","lines":[{"product":self.p.id,"packaging":self.pkg.id,"quantity":"1","unit_price":"1500","discount":"100"}],**extra}
    def post(self,b): return self.client.post("/api/v1/sales/",b,format="json")
    def test_sale_cost_change_idempotence(self):
        b=self.body();r=self.post(b)
        self.assertEqual(r.status_code,201,r.data)
        self.assertEqual(r.data["total"],"1400");self.assertEqual(r.data["profit"],"400");self.assertEqual(r.data["change"],"600")
        self.p.refresh_from_db();self.assertEqual(self.p.quantity,90)
        self.assertEqual(Balance.objects.get(product=self.p).value,9000)
        self.assertEqual(self.post(b).status_code,200);self.assertEqual(Sale.objects.count(),1);self.assertEqual(Movement.objects.count(),1)
        b["customer_name"]="Autre";self.assertEqual(self.post(b).status_code,400)
    def test_credit_requires_customer_and_rejects_overpayment(self):
        self.assertEqual(self.post(self.body(paid="0",tendered="0",payment_mode="")).status_code,400)
        self.assertEqual(self.post(self.body(paid="1401")).status_code,400)
        r=self.post(self.body(customer_name="Client",paid="700",tendered="700"))
        self.assertEqual(r.status_code,201,r.data);self.assertEqual(r.data["remaining"],"700")
    def test_atomic_insufficient_stock(self):
        b=self.body(paid="0",tendered="0",payment_mode="",customer_name="Client",lines=[{"product":self.p.id,"quantity":"50","unit_price":"150"},{"product":self.p.id,"quantity":"60","unit_price":"150"}])
        self.assertEqual(self.post(b).status_code,400)
        self.p.refresh_from_db();self.assertEqual(self.p.quantity,100)
        self.assertFalse(Sale.objects.exists());self.assertFalse(Movement.objects.exists());self.assertFalse(StockNotice.objects.exists())
    def test_discount_and_manual_sale_blocked(self):
        b=self.body();b["lines"][0]["discount"]="1501";self.assertEqual(self.post(b).status_code,400)
        r=self.client.post("/api/v1/stock/movements/",{"request_id":str(uuid4()),"kind":"OUT","reason":"VENTE","lines":[{"product":self.p.id,"quantity":"1"}]},format="json")
        self.assertEqual(r.status_code,400)
    def test_history_and_permissions(self):
        r=self.post(self.body());self.assertEqual(r.status_code,201,r.data)
        self.assertEqual(self.client.get("/api/v1/sales/").data["count"],1)
        self.assertEqual(self.client.get(f"/api/v1/sales/{r.data['id']}/").status_code,200)
        self.client.logout();self.assertIn(self.client.get("/api/v1/sales/").status_code,[401,403])

    def test_rejected_request_cannot_later_create_sale(self):
        from .models import SaleRejection
        b=self.body(paid="1401")
        r=self.post(b)
        self.assertEqual(r.status_code,400)
        self.assertTrue(r.data["rejected"])
        b["paid"]="1400"
        self.assertEqual(self.post(b).status_code,400)
        self.assertEqual(SaleRejection.objects.count(),1)
        self.assertFalse(Sale.objects.exists())
        self.assertFalse(Movement.objects.exists())
        self.p.refresh_from_db()
        self.assertEqual(self.p.quantity,100)
        b["request_id"]=str(uuid4())
        self.assertEqual(self.post(b).status_code,201)
    def test_rejected_stock_request_stays_rejected_after_replenishment(self):
        b=self.body(paid="0",tendered="0",payment_mode="",customer_name="Client",lines=[{"product":self.p.pk,"quantity":"101","unit_price":"150"}])
        self.assertTrue(self.post(b).data["rejected"])
        self.p.quantity=200;self.p.save(update_fields=["quantity"])
        self.assertTrue(self.post(b).data["rejected"])
        self.assertFalse(Sale.objects.exists())
