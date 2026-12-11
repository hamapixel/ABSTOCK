from uuid import uuid4
from django.test import TestCase
from rest_framework.test import APIClient
from apps.accounts.services import create_account
from apps.products.models import Product,Unit,OpeningMovement,Packaging
from apps.inventory.models import Balance,Movement
from apps.sales.models import Sale
from .models import Adjustment

class ReceivablesTests(TestCase):
    def setUp(self):
        self.owner=create_account("admin","G7m!q2Vz")
        self.client=APIClient();self.client.force_login(self.owner.user)
        s=self.client.session;s["verified_version"]=self.owner.session_version;s.save()
        self.p=Product.objects.create(name="Vis",reference="VIS",unit=Unit.objects.get(name="PCS"),purchase_price=100,sale_price=150,quantity=100)
        OpeningMovement.objects.create(product=self.p,quantity=100,unit_cost=100,actor=self.owner.user)
        self.pkg=Packaging.objects.create(product=self.p,name="Boîte",factor=10,purchase_price=1000,sale_price=1500)
    def sell(self,paid="1000",name="Client",phone="76000000"):
        r=self.client.post("/api/v1/sales/",{"request_id":str(uuid4()),"customer_name":name,"customer_phone":phone,"payment_mode":"ESPECES" if paid!="0" else "","paid":paid,"tendered":paid,"lines":[{"product":self.p.pk,"packaging":self.pkg.pk,"quantity":"2","unit_price":"1500","discount":"100"}]},format="json")
        self.assertEqual(r.status_code,201,r.data)
        return r.data
    def body(self,kind,version=0,**extra):
        return {"request_id":str(uuid4()),"version":version,"kind":kind,"reason":"Test","payment_mode":"ESPECES",**extra}
    def adjust(self,s,b):
        return self.client.post(f"/api/v1/receivables/sales/{s['id']}/adjust/",b,format="json")
    def detail(self,s):
        return self.client.get(f"/api/v1/receivables/sales/{s['id']}/").data
    def test_payment_bound_and_idempotence(self):
        s=self.sell()
        bad=self.body("PAYMENT",amount="1901")
        r=self.adjust(s,bad);self.assertEqual(r.status_code,400,r.data);self.assertTrue(r.data["rejected"])
        bad["amount"]="1900";self.assertEqual(self.adjust(s,bad).status_code,400)
        b=self.body("PAYMENT",amount="950")
        r=self.adjust(s,b);self.assertEqual(r.status_code,201,r.data)
        self.assertEqual(self.adjust(s,b).status_code,200)
        self.assertEqual(self.detail(s)["current"]["remaining"],"950")
        self.assertEqual(Adjustment.objects.count(),1)
        self.assertEqual(Sale.objects.get(pk=s["id"]).paid,1000)
        self.assertEqual(self.client.get(f"/api/v1/sales/{s['id']}/").data["remaining"],"950")
        self.assertTrue(self.client.get(f"/api/v1/receivables/operations/{r.data['id']}/receipt/").content.startswith(b"%PDF"))
    def test_returns_reduce_debt_then_refund_and_preserve_cost(self):
        s=self.sell();line=s["lines"][0]["id"]
        b=self.body("RETURN",payment_mode="",lines=[{"line":line,"quantity":"1","restock":True}])
        preview=self.client.post(f"/api/v1/receivables/sales/{s['id']}/preview/",{**b,"payment_mode":"ESPECES"},format="json")
        self.assertEqual(preview.status_code,200,preview.data);self.assertEqual(preview.data["credit"],"1450")
        r=self.adjust(s,b);self.assertEqual(r.status_code,201,r.data)
        self.assertEqual(self.detail(s)["current"]["remaining"],"450")
        self.p.refresh_from_db();self.assertEqual(self.p.quantity,90)
        self.assertEqual(Balance.objects.get(product=self.p).value,9000)
        r=self.adjust(s,self.body("CANCEL",1,restock=True));self.assertEqual(r.status_code,201,r.data)
        self.assertEqual(r.data["refunded"],"1000")
        current=self.detail(s)["current"]
        self.assertTrue(current["cancelled"]);self.assertEqual(current["remaining"],"0");self.assertEqual(current["profit"],"0")
        self.p.refresh_from_db();self.assertEqual(self.p.quantity,100)
        self.assertEqual(Balance.objects.get(product=self.p).value,10000)
        self.assertEqual(self.adjust(s,self.body("CANCEL",2)).status_code,400)
        self.assertEqual(Sale.objects.count(),1)
    def test_return_quantity_and_stale_version(self):
        s=self.sell();line=s["lines"][0]["id"]
        self.assertEqual(self.adjust(s,self.body("RETURN",lines=[{"line":line,"quantity":"3"}])).status_code,400)
        self.assertEqual(self.adjust(s,self.body("PAYMENT",version=1,amount="10")).status_code,400)
        self.p.refresh_from_db();self.assertEqual(self.p.quantity,80)
        self.assertFalse(Adjustment.objects.exists())
    def test_refund_without_stock(self):
        s=self.sell()
        r=self.adjust(s,self.body("REFUND",amount="500"));self.assertEqual(r.status_code,201,r.data)
        self.assertEqual(self.detail(s)["current"]["remaining"],"1900")
        self.p.refresh_from_db();self.assertEqual(self.p.quantity,80)
        self.assertEqual(Movement.objects.count(),1)
    def test_groups_and_permissions(self):
        s=self.sell();self.sell(name="client");self.sell(name="Client",phone="")
        r=self.client.get("/api/v1/receivables/clients/")
        self.assertEqual(r.status_code,200,r.data);self.assertEqual(r.data["count"],2);self.assertEqual(r.data["total_debt"],"5700")
        self.assertEqual(sorted(x["count"] for x in r.data["results"]),[1,2])
        key=next(x["client_key"] for x in r.data["results"] if x["count"]==2)
        r=self.client.get("/api/v1/receivables/sales/",{"client":key});self.assertEqual(r.data["count"],2)
        self.client.logout()
        self.assertIn(self.client.get("/api/v1/receivables/clients/").status_code,[401,403])

    def test_damaged_return_does_not_restore_stock(self):
        s=self.sell(paid="2900");line=s["lines"][0]["id"]
        r=self.adjust(s,self.body("RETURN",lines=[{"line":line,"quantity":"1","restock":False}]))
        self.assertEqual(r.status_code,201,r.data)
        self.assertEqual(r.data["refunded"],"1450")
        self.p.refresh_from_db();self.assertEqual(self.p.quantity,80)
        self.assertEqual(self.detail(s)["current"]["cost"],"2000")
        self.assertEqual(Movement.objects.count(),1)

    def test_sales_pagination_keeps_stable_order(self):
        ids=[]
        for i in range(26):
            r=self.client.post("/api/v1/sales/",{"request_id":str(uuid4()),"customer_name":"Pagination","paid":"150","tendered":"150","payment_mode":"ESPECES","lines":[{"product":self.p.pk,"quantity":"1","unit_price":"150","discount":"0"}]},format="json")
            self.assertEqual(r.status_code,201,r.data);ids.append(r.data["id"])
        url="/api/v1/receivables/sales/"
        first=self.client.get(url,{"page":1,"q":"Pagination"})
        second=self.client.get(url,{"page":2,"q":"Pagination"})
        self.assertEqual(first.status_code,200,first.data);self.assertEqual(second.status_code,200,second.data)
        self.assertEqual(first.data["count"],26)
        self.assertEqual(len(first.data["results"]),25);self.assertEqual(len(second.data["results"]),1)
        self.assertEqual([s["id"] for s in first.data["results"]+second.data["results"]],list(reversed(ids)))
        self.assertIsNotNone(first.data["next"]);self.assertIsNone(second.data["next"])
