from io import BytesIO
from xml.sax.saxutils import escape
from decimal import Decimal
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4,A5,landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,Image,KeepTogether
from django.utils import timezone

def money(v):
    return f"{Decimal(v):,.0f}".replace(","," ")

def quantity(v):
    return format(Decimal(v).normalize(),"f").replace(".",",")

def render(doc,paper="A4",orientation="portrait",printed_by=""):
    page=A4 if paper=="A4" else A5
    if orientation=="landscape": page=landscape(page)
    out=BytesIO()
    small=paper=="A5"
    margin=(7 if small else 10)*mm
    pdf=SimpleDocTemplate(out,pagesize=page,rightMargin=margin,leftMargin=margin,topMargin=margin,bottomMargin=12*mm,title=doc.reference,author=doc.snapshot["shop"]["name"])
    width=page[0]-2*margin-12
    fs=10 if small else 11
    normal=ParagraphStyle("normal",fontName="Helvetica",fontSize=fs,leading=fs+2,textColor=colors.HexColor("#182337"),splitLongWords=True)
    bold=ParagraphStyle("bold",parent=normal,fontName="Helvetica-Bold")
    right=ParagraphStyle("right",parent=normal,alignment=TA_RIGHT)
    right_bold=ParagraphStyle("right_bold",parent=bold,alignment=TA_RIGHT)
    # Print typography is in points, independent of browser zoom.
    header_fs=12 if small else 13
    title=ParagraphStyle("title",parent=bold,fontSize=18 if small else 24,leading=20 if small else 27,spaceAfter=2,textColor=colors.black)
    doc_title=ParagraphStyle("doc_title",parent=title,alignment=TA_RIGHT)
    header_meta=ParagraphStyle("header_meta",parent=normal,fontSize=header_fs,leading=header_fs+2,textColor=colors.black)
    header_bold=ParagraphStyle("header_bold",parent=header_meta,fontName="Helvetica-Bold")
    header_right=ParagraphStyle("header_right",parent=header_meta,alignment=TA_RIGHT)
    header_right_bold=ParagraphStyle("header_right_bold",parent=header_bold,alignment=TA_RIGHT)
    sub=ParagraphStyle("sub",parent=normal,textColor=colors.HexColor("#263343"))
    white=ParagraphStyle("white",parent=bold,textColor=colors.white)
    white_right=ParagraphStyle("white_right",parent=white,alignment=TA_RIGHT)
    total_bold=ParagraphStyle("total_bold",parent=right_bold,fontSize=fs+1,leading=fs+3)
    def p(v,style=normal):
        return Paragraph(escape(str(v if v is not None else "")).replace("\n","<br/>"),style)
    def img(raw,w,h):
        picture=Image(BytesIO(bytes(raw)))
        scale=min(w/picture.imageWidth,h/picture.imageHeight)
        picture.drawWidth=picture.imageWidth*scale;picture.drawHeight=picture.imageHeight*scale
        picture.hAlign="CENTER"
        return picture
    def plain_table(rows,widths):
        t=Table(rows,colWidths=widths,hAlign="LEFT")
        t.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),0),("RIGHTPADDING",(0,0),(-1,-1),4),("TOPPADDING",(0,0),(-1,-1),1),("BOTTOMPADDING",(0,0),(-1,-1),1)]))
        return t
    s=doc.snapshot;shop=s["shop"];story=[]
    if doc.header:
        story.extend([img(doc.header,width,(15 if small else 22)*mm),Spacer(1,2*mm)])
    info=[p(shop["name"],title)]
    for value in (shop.get("slogan"),shop.get("address")," · ".join(x for x in (shop.get("phone"),shop.get("email")) if x)," · ".join(f"{k.upper()} : {shop[k]}" for k in ("nif","rccm") if shop.get(k))):
        if value: info.append(p(value,header_meta))
    label={"INVOICE":"FACTURE","QUOTE":"DEVIS","PROFORMA":"FACTURE PROFORMA"}[doc.kind]
    identity=[p(label,doc_title),p(doc.reference,header_right_bold),p(timezone.localtime(doc.issued_at).strftime("%d/%m/%Y à %H:%M"),header_right)]
    if s.get("sale_reference"): identity.append(p(s["sale_reference"],header_right))
    if s.get("valid_until"): identity.append(p("Valable jusqu'au : "+s["valid_until"],header_right))
    if doc.logo:
        logo_width=18*mm if small else 24*mm
        story.append(plain_table([[img(doc.logo,logo_width-3*mm,logo_width-3*mm),info,identity]],[logo_width,width*.56-logo_width,width*.44]))
    else:
        story.append(plain_table([[info,identity]],[width*.56,width*.44]))
    story.append(Spacer(1,2*mm))
    payment_labels={"ESPECES":"Espèces","MOBILE":"Mobile Money","VIREMENT":"Virement","CHEQUE":"Chèque"}
    client=[p("Client : "+(doc.customer_name or "Client comptant"),header_bold)]
    if s.get("customer_phone"): client.append(p("Tél. : "+s["customer_phone"],header_meta))
    details=[]
    if s.get("payment_mode"): details.append(p("Paiement : "+payment_labels.get(s["payment_mode"],s["payment_mode"]),header_right_bold))
    if doc.kind!="INVOICE": details.append(p("Document non encaissé",header_right))
    story.append(plain_table([[client,details]],[width*.57,width*.43]))
    story.append(Spacer(1,2*mm))
    rows=[[p(x,white if i<2 else white_right) for i,x in enumerate(("Désignation","Qté / unité","P.U.","Remise","Montant"))]]
    for line in s["rows"]:
        rows.append([p(line["name"]),p(quantity(line["quantity"])+" "+line["unit"]),p(money(line["price"]),right),p(money(line["discount"]),right),p(money(line["total"]),right_bold)])
    table=Table(rows,colWidths=[width*x for x in (.35,.18,.15,.13,.19)],repeatRows=1,hAlign="LEFT")
    pad=1.7 if small else 3
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#203653")),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#f1f5f9")]),("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),3),("RIGHTPADDING",(0,0),(-1,-1),3),("TOPPADDING",(0,0),(-1,-1),pad),("BOTTOMPADDING",(0,0),(-1,-1),pad),("LINEBELOW",(0,1),(-1,-1),.25,colors.HexColor("#dbe2ea"))]))
    story.extend([table,Spacer(1,2.5*mm)])
    # One compact summary; all amounts remain exact and wrap rather than clip.
    values=[("Sous-total",s["subtotal"]),("Remises",s["discount"]),("TOTAL FCFA",doc.total)]
    if doc.kind=="INVOICE": values.extend([("Payé FCFA",s["paid"]),("Reste FCFA",s["remaining"])])
    def totals(items):
        t=Table([[p(k,bold),p(money(v),total_bold if k in ("TOTAL FCFA","Reste FCFA") else right_bold)] for k,v in items],colWidths=[width*.245,width*.245],hAlign="LEFT")
        t.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),4),("RIGHTPADDING",(0,0),(-1,-1),4),("TOPPADDING",(0,0),(-1,-1),2),("BOTTOMPADDING",(0,0),(-1,-1),2),("LINEBELOW",(0,0),(-1,-1),.25,colors.HexColor("#dbe2ea"))]))
        for i,(k,v) in enumerate(items):
            if k in ("TOTAL FCFA","Reste FCFA"): t.setStyle(TableStyle([("BACKGROUND",(0,i),(-1,i),colors.HexColor("#e2e8f0"))]))
        return t
    left=totals(values[:2]);right_totals=totals(values[2:])
    summary=Table([[left,right_totals]],colWidths=[width*.5,width*.5],hAlign="LEFT")
    summary.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),0),("RIGHTPADDING",(0,0),(-1,-1),0),("TOPPADDING",(0,0),(-1,-1),0),("BOTTOMPADDING",(0,0),(-1,-1),0)]))
    story.append(KeepTogether([summary]))
    for caption,key in (("Observation","note"),("Conditions","terms"),("","footer")):
        if s.get(key): story.extend([Spacer(1,1.5*mm),p((caption+": " if caption else "")+s[key],sub)])
    if printed_by:
        story.extend([Spacer(1,2*mm),p("Édité par : "+printed_by+" · "+timezone.localtime().strftime("%d/%m/%Y %H:%M"),sub)])
    def page_footer(canvas,d):
        canvas.saveState();canvas.setFont("Helvetica",9 if small else 10);canvas.setFillColor(colors.HexColor("#263343"))
        canvas.drawString(margin,6*mm,doc.reference);canvas.drawRightString(page[0]-margin,6*mm,f"Page {d.page}")
        canvas.restoreState()
    pdf.build(story,onFirstPage=page_footer,onLaterPages=page_footer)
    return out.getvalue()
