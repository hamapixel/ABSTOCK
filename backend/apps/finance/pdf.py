from io import BytesIO
from xml.sax.saxutils import escape
from django.utils import timezone
from reportlab.lib.pagesizes import A4,A5,landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate,Paragraph,Table,TableStyle,Spacer,Image
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.styles import ParagraphStyle
from apps.documents.models import Branding
from apps.accounts.services import get_shop

def money(v): return f"{v:,.0f}".replace(","," ")+" FCFA"
def document(title,rows,notes,paper="A4",orientation="portrait",receipt_style=False):
    out=BytesIO();size=A4 if paper=="A4" else A5
    if orientation=="landscape": size=landscape(size)
    styles=getSampleStyleSheet();shop=get_shop()
    def p(s,style="Normal"): return Paragraph(escape(str(s)),styles[style])
    width=size[0]-84
    story=[p(shop.name,"Title"),p(shop.address),p(shop.phone),Spacer(1,10),p(title,"Heading1")]
    if receipt_style:
        normal=styles["Normal"];normal.fontSize=12 if paper=="A4" else 11;normal.leading=normal.fontSize+3;normal.textColor=colors.HexColor("#182337")
        styles["Heading1"].fontSize=16;styles["Heading1"].leading=19
        styles.add(ParagraphStyle("ReceiptName",parent=normal,fontName="Helvetica-Bold",fontSize=15,leading=18))
        styles.add(ParagraphStyle("ReceiptValue",parent=normal,fontName="Helvetica-Bold",alignment=TA_RIGHT))
        info=[p(shop.name,"ReceiptName")]+[p(v) for v in (shop.address,shop.phone) if v]
        logo=Branding.objects.filter(pk=1).values_list("logo",flat=True).first()
        story=[]
        if logo:
            im=Image(BytesIO(bytes(logo)));factor=min(55/im.imageWidth,45/im.imageHeight);im.drawWidth=im.imageWidth*factor;im.drawHeight=im.imageHeight*factor
            header=Table([[im,info]],colWidths=[65,width-65],hAlign="LEFT")
            header.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"MIDDLE"),("LEFTPADDING",(0,0),(-1,-1),0),("TOPPADDING",(0,0),(-1,-1),0),("BOTTOMPADDING",(0,0),(-1,-1),0)]))
            story.append(header)
        else: story.extend(info)
        story.extend([Spacer(1,8),p(title,"Heading1")])
    table=Table([[p(k),p(v,"ReceiptValue" if receipt_style and k=="Montant" else "Normal")] for k,v in rows],colWidths=[width*(.37 if receipt_style else .58),width*(.63 if receipt_style else .42)],hAlign="LEFT")
    table.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"TOP"),("ROWBACKGROUNDS",(0,0),(-1,-1),[colors.HexColor("#f1f5f9"),colors.white]),("BOTTOMPADDING",(0,0),(-1,-1),5),("TOPPADDING",(0,0),(-1,-1),5)]))
    story.extend([table,Spacer(1,10),*[p(n) for n in notes]])
    SimpleDocTemplate(out,pagesize=size,leftMargin=36,rightMargin=36,topMargin=30,bottomMargin=30,title=title).build(story)
    return out.getvalue()
def render(s,start,end,paper,orientation):
    labels=[("Ventes nettes","sales"),("Coût marchandises vendues","cost"),("Bénéfice brut","gross_profit"),("Dépenses nettes","expenses"),("Bénéfice net estimé","net_profit"),("Encaissements ventes","sale_paid"),("Recouvrement clients","debt_collected"),("Versements rapides","deposits"),("Annulations de versements","deposit_cancellations"),("Remboursements clients","refunds"),("Achats","purchases"),("Règlements achats initiaux","purchase_paid"),("Règlements fournisseurs ultérieurs","supplier_paid"),("Total entrées d’argent","incoming"),("Total sorties d’argent","outgoing"),("Flux net","cash_flow"),("Créances clients actuelles","customer_debt"),("Dettes fournisseurs actuelles","supplier_debt")]
    dates=f"{start:%d/%m/%Y} — {end:%d/%m/%Y}" if start else "Toutes les dates"
    return document("Situation financière · "+dates,[(label,money(s[k])) for label,k in labels],["Flux enregistré, hors fonds de caisse initial, apports et retraits non enregistrés. Bénéfice estimé hors ajustements de stock manuels et autres charges non saisies. Les corrections sont imputées à leur date réelle. Versements rapides hors ventes détaillées : aucune marge ni variation de stock calculée."],paper,orientation)
def render_entry(obj):
    rows=[("Référence",obj.reference),("Date",timezone.localtime(obj.created_at).strftime("%d/%m/%Y %H:%M")),("Montant",money(obj.amount)),("Mode",obj.payment_mode),("Motif",obj.note),("Utilisateur",obj.actor.username)]
    if obj.purchase_id: rows.extend([("Achat",obj.purchase.reference),("Fournisseur",obj.purchase.supplier.name)])
    if obj.original_id: rows.append(("Dépense annulée",obj.original.reference))
    return document(obj.get_kind_display(),rows,[],paper="A5")
