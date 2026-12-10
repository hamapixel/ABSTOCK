from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.lib.pagesizes import A5
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle
from reportlab.lib import colors
from django.utils import timezone
from apps.accounts.services import get_shop

def render(obj):
    out=BytesIO();styles=getSampleStyleSheet();shop=get_shop()
    def p(x,style="Normal"): return Paragraph(escape(str(x)),styles[style])
    def money(v): return f"{v:,.0f}".replace(","," ")+" FCFA"
    story=[p(shop.name,"Title"),p(shop.address),p(shop.phone),Spacer(1,10),p(obj.get_kind_display().upper(),"Heading1"),p(obj.reference),p("Vente : "+obj.sale.reference),p("Client : "+(obj.sale.customer_name or "Client comptant")),p("Date : "+timezone.localtime(obj.created_at).strftime("%d/%m/%Y %H:%M")),p("Utilisateur : "+obj.actor.username),Spacer(1,10)]
    for label,v in (("Encaissement",obj.collected),("Montant crédité",obj.credit),("Remboursement",obj.refunded)):
        story.append(p(label+" : "+money(v)))
    if obj.payment_mode: story.append(p("Mode : "+obj.payment_mode))
    story.append(p("Motif : "+obj.reason))
    for r in obj.rows:
        story.append(p(r["name"]+" · "+r["quantity"]+" "+r["unit"]+" · "+("Remis en stock" if r["restock"] else "Non remis en stock")))
    SimpleDocTemplate(out,pagesize=A5,title=obj.reference).build(story)
    return out.getvalue()
