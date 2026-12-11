from io import BytesIO
from decimal import Decimal
from xml.sax.saxutils import escape
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4,A5,landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate,Paragraph,Table,TableStyle,Spacer,KeepTogether
from apps.accounts.services import get_shop

def money(v): return f"{Decimal(v):,.0f}".replace(","," ")
def number(v): return format(Decimal(v).normalize(),"f").replace(".",",")

def render(m,paper="A4",orientation="portrait"):
    size=A4 if paper=="A4" else A5
    if orientation=="landscape": size=landscape(size)
    margin=10*mm;out=BytesIO();shop=get_shop()
    pdf=SimpleDocTemplate(out,pagesize=size,leftMargin=margin,rightMargin=margin,topMargin=margin,bottomMargin=15*mm,title=m.reference)
    width=size[0]-2*margin-12
    fs=8 if paper=="A5" else 9
    base=ParagraphStyle("base",fontName="Helvetica",fontSize=fs,leading=fs+3,textColor=colors.HexColor("#182337"),splitLongWords=True)
    bold=ParagraphStyle("bold",parent=base,fontName="Helvetica-Bold")
    right=ParagraphStyle("right",parent=base,alignment=TA_RIGHT)
    head=ParagraphStyle("head",parent=bold,textColor=colors.white)
    head_right=ParagraphStyle("head_right",parent=head,alignment=TA_RIGHT)
    title=ParagraphStyle("title",parent=bold,fontSize=15,leading=19)
    def p(v,style=base): return Paragraph(escape(str(v or "")).replace("\n","<br/>"),style)
    story=[p(shop.name,title),p(" · ".join(x for x in (shop.address,shop.phone) if x)),Spacer(1,4*mm),p("BON D’APPROVISIONNEMENT",title),p(m.reference,bold),p("Date : "+timezone.localtime(m.created_at).strftime("%d/%m/%Y %H:%M")),p("Fournisseur : "+(m.supplier.name if m.supplier else "Non renseigné")),p("Utilisateur : "+m.actor.username),Spacer(1,3*mm)]
    # Historical unit_cost is per base unit, even for a packaged purchase.
    rows=[[p("Produit",head),p("Qté / unité",head),p("Coût / unité de base",head_right),p("Montant FCFA",head_right)]]
    for l in m.lines.all():
        cost=number(l.unit_cost)+" / "+l.unit_name
        rows.append([p(l.product_name),p(number(l.quantity)+" "+(l.package_name or l.unit_name)),p(cost,right),p(money(l.amount),right)])
    table=Table(rows,colWidths=[width*x for x in (.38,.22,.20,.20)],repeatRows=1,hAlign="LEFT")
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#203653")),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#f1f5f9")]),("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),4),("RIGHTPADDING",(0,0),(-1,-1),4),("TOPPADDING",(0,0),(-1,-1),5),("BOTTOMPADDING",(0,0),(-1,-1),5)]))
    story.extend([table,Spacer(1,4*mm)])
    totals=Table([[p(label,bold),p(money(value),right)] for label,value in (("TOTAL FCFA",m.total),("Payé à l’achat FCFA",m.paid),("Reste initial FCFA",m.total-m.paid))],colWidths=[width*.6,width*.4])
    totals.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#e2e8f0")),("LEFTPADDING",(0,0),(-1,-1),4),("RIGHTPADDING",(0,0),(-1,-1),4)]))
    story.append(KeepTogether([totals]))
    story.extend([Spacer(1,2*mm),p("Bon d’origine : les règlements ultérieurs figurent dans Finances.")])
    if m.payment_mode: story.extend([Spacer(1,2*mm),p("Mode : "+m.payment_mode)])
    if m.note: story.extend([Spacer(1,2*mm),p("Observation : "+m.note)])
    def footer(canvas,d):
        canvas.saveState();canvas.setFont("Helvetica",8);canvas.drawString(margin,8*mm,m.reference);canvas.drawRightString(size[0]-margin,8*mm,f"Page {d.page}");canvas.restoreState()
    pdf.build(story,onFirstPage=footer,onLaterPages=footer)
    return out.getvalue()
