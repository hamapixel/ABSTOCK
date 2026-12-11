from datetime import timedelta
from decimal import Decimal,localcontext
from django.db.models import F,Sum
from django.db.models.functions import TruncDate
from django.utils import timezone
from apps.finance.services import summary,serialized,during,purchases
from apps.finance.models import Entry
from apps.inventory.views import stock_summary
from apps.inventory.models import StockNotice
from apps.products.models import Product
from apps.sales.models import Sale,SaleLine
from apps.receivables.models import Adjustment
from apps.receivables.services import state

ZERO=Decimal(0)
def alert_query(kind="all",q=""):
    qs=Product.objects.filter(active=True,quantity__lte=F("threshold")).select_related("unit")
    if kind=="out": qs=qs.filter(quantity=0)
    elif kind=="low": qs=qs.filter(quantity__gt=0)
    if q:
        from apps.products.search import normalize_search
        qs=qs.filter(search_text__contains=normalize_search(q))
    return qs.order_by("quantity","name","id")

def alert_row(p):
    return {"id":p.pk,"name":p.name,"reference":p.reference,"quantity":str(p.quantity),"threshold":str(p.threshold),"unit":p.unit.name,"status":"out" if p.quantity==0 else "low"}

def trends(days):
    end=timezone.localdate();start=end-timedelta(days=days-1)
    def groups(qs,field):
        return dict(during(qs,start,end).order_by().annotate(day=TruncDate("created_at")).values("day").annotate(value=Sum(field)).values_list("day","value"))
    sales=groups(Sale.objects.all(),"total");credits=groups(Adjustment.objects.all(),"credit")
    expenses=groups(Entry.objects.filter(kind="EXPENSE"),"amount");reversals=groups(Entry.objects.filter(kind="REVERSAL"),"amount")
    with localcontext() as ctx:
        ctx.prec=60
        return [{"date":d.isoformat(),"sales":str(sales.get(d,ZERO)-credits.get(d,ZERO)),"expenses":str(expenses.get(d,ZERO)-reversals.get(d,ZERO))} for d in (start+timedelta(days=i) for i in range(days))]

def top_products(start,end):
    # Rank initial turnover (after line discounts, before adjustments).
    # Monetary refunds need not be attributable to a product; do not invent an allocation.
    qs=SaleLine.objects.all()
    if start: qs=qs.filter(sale__created_at__date__range=(start,end))
    rows=qs.order_by().values("stock_line__product_id","stock_line__product__name").annotate(revenue=Sum("total")).order_by("-revenue","stock_line__product_id")[:10]
    return [{"id":x["stock_line__product_id"],"name":x["stock_line__product__name"],"revenue":str(x["revenue"])} for x in rows]

def snapshot(start,end,days=7):
    sales=[]
    for s in Sale.objects.prefetch_related("adjustments").order_by("-created_at","-id")[:5]:
        current=state(s)
        sales.append({"id":s.id,"reference":s.reference,"name":s.customer_name or "Client comptant","total":str(current["total"]),"created_at":s.created_at,"cancelled":current["cancelled"]})
    buys=[{"id":p.id,"reference":p.reference,"name":p.supplier.name if p.supplier else "Fournisseur non renseigné","total":str(p.total),"created_at":p.created_at} for p in purchases().select_related("supplier").order_by("-created_at","-id")[:5]]
    return {"start":start,"end":end,"finance":serialized(summary(start,end)),"stock":stock_summary(),"trends":trends(days),"top":top_products(start,end),"alerts":[alert_row(p) for p in alert_query()[:5]],"unread":StockNotice.objects.filter(read_at__isnull=True).count(),"sales_count":during(Sale.objects.all(),start,end).count(),"recent_sales":sales,"recent_purchases":buys}
