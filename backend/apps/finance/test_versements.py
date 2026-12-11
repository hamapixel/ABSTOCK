from decimal import Decimal
from uuid import uuid4
from datetime import timedelta
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from apps.accounts.services import create_account
from apps.sales.models import Sale
from apps.inventory.models import Movement
from .models import Versement

class VersementTests(TestCase):
    def setUp(self):
        owner=create_account("admin","G7m!q2Vz")
        self.client=APIClient();self.client.force_login(owner.user)
        session=self.client.session;session["verified_version"]=owner.session_version;session.save()
        self.url="/api/v1/versements/"
    def payload(self,**extra):
        return {"request_id":str(uuid4()),"kind":"DEPOSIT","amount":"10000","payment_mode":"ESPECES",**extra}
    def post(self,data):
        return self.client.post(self.url,data,format="json")
    def summary(self,period="all"):
        r=self.client.get("/api/v1/finance/summary/",{"period":period})
        self.assertEqual(r.status_code,200,r.data)
        return r.data
    def test_deposit_updates_cash_without_sale_stock_or_profit(self):
        b=self.payload();r=self.post(b)
        self.assertEqual(r.status_code,201,r.data)
        self.assertEqual(r.data["client_name"],"Client indépendant")
        self.assertEqual(self.post(b).status_code,200)
        self.assertEqual(Versement.objects.count(),1)
        self.assertFalse(Sale.objects.exists());self.assertFalse(Movement.objects.exists())
        s=self.summary()
        for k,v in {"incoming":10000,"cash_flow":10000,"deposits":10000,"sales":0,"gross_profit":0,"customer_debt":0}.items():
            self.assertEqual(Decimal(s[k]),v,k)
        journal=self.client.get("/api/v1/finance/journal/",{"period":"all"})
        self.assertEqual(journal.status_code,200,journal.data)
        self.assertEqual(journal.data["results"][0]["event_kind"],"DEPOSIT")
        self.assertEqual(Decimal(journal.data["results"][0]["event_amount"]),10000)
    def test_cancellation_once_and_on_real_date(self):
        r=self.post(self.payload());self.assertEqual(r.status_code,201,r.data);pk=r.data["id"]
        Versement.objects.filter(pk=pk).update(created_at=timezone.now()-timedelta(days=2))
        b={"request_id":str(uuid4()),"kind":"CANCEL","original":pk,"note":"Erreur de saisie"}
        r=self.post(b);self.assertEqual(r.status_code,201,r.data)
        self.assertEqual(self.post(b).status_code,200)
        self.assertEqual(self.post({**b,"request_id":str(uuid4())}).status_code,400)
        self.assertEqual(Versement.objects.count(),2)
        self.assertEqual(Versement.objects.get(pk=pk).amount,10000)
        self.assertEqual(Decimal(self.summary()["cash_flow"]),0)
        s=self.summary("today")
        self.assertEqual(Decimal(s["deposits"]),0);self.assertEqual(Decimal(s["outgoing"]),10000)
        result=self.client.get(self.url,{"period":"all"}).data
        self.assertEqual(Decimal(result["totals"]["net"]),0)
        self.assertTrue(next(x for x in result["results"] if x["id"]==pk)["cancelled"])
    def test_validation_search_and_filter(self):
        b=self.payload(amount="0");r=self.post(b)
        self.assertEqual(r.status_code,400,r.data);self.assertTrue(r.data["rejected"])
        self.assertEqual(self.post({**b,"amount":"100"}).status_code,400)
        for mode,name in [("MOBILE","Amadou"),("ESPECES","Aly")]:
            r=self.post(self.payload(client_name=name,client_phone="76000000",payment_mode=mode))
            self.assertEqual(r.status_code,201,r.data)
        r=self.client.get(self.url,{"q":"Amadou","mode":"MOBILE"})
        self.assertEqual(r.status_code,200,r.data);self.assertEqual(r.data["count"],1)
        self.assertEqual(Decimal(r.data["totals"]["incoming"]),10000)
        r=self.client.get(self.url+"clients/",{"q":"Ama"})
        self.assertEqual(r.status_code,200,r.data)
        self.assertEqual(r.data,[{"customer_name":"Amadou","customer_phone":"76000000"}])
    def test_receipts_and_private_access(self):
        r=self.post(self.payload());self.assertEqual(r.status_code,201,r.data)
        url=self.url+str(r.data["id"])+"/receipt/"
        for paper in ("A4","A5"):
            for orientation in ("portrait","landscape"):
                pdf=self.client.get(url,{"paper":paper,"orientation":orientation})
                self.assertEqual(pdf.status_code,200);self.assertTrue(pdf.content.startswith(b"%PDF"))
        self.client.logout()
        for path in (self.url,self.url+"clients/",url):
            self.assertIn(self.client.get(path).status_code,[401,403])
        self.assertIn(self.post(self.payload()).status_code,[401,403])
