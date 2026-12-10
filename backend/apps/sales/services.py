from decimal import Decimal
from uuid import uuid4
from django.db import transaction
from rest_framework.exceptions import ValidationError
from apps.accounts.models import Profile
from apps.inventory.services import record,fcfa,digest,MAX_VALUE
from .models import Sale,SaleLine

@transaction.atomic
def checkout(data,actor):
    Profile.objects.select_for_update().get(user=actor)
    fingerprint=digest(data)
    old=Sale.objects.filter(request_id=data["request_id"]).first()
    if old:
        if old.request_hash!=fingerprint: raise ValidationError("Cette référence de validation a déjà été utilisée.")
        return old,False
    subtotal=Decimal(0); discount=Decimal(0); amounts=[]
    for row in data["lines"]:
        gross=fcfa(row["quantity"]*row["unit_price"])
        if row["discount"]>gross: raise ValidationError("Remise supérieure au montant de la ligne.")
        subtotal+=gross;discount+=row["discount"];amounts.append(gross)
        if subtotal>MAX_VALUE: raise ValidationError("Montant trop élevé.")
    total=subtotal-discount
    paid=data["paid"]; tendered=data["tendered"]; mode=data["payment_mode"]
    if paid>total or tendered<paid: raise ValidationError("Montant payé ou reçu invalide.")
    if paid and not mode: raise ValidationError("Mode de paiement obligatoire.")
    if not paid and mode: raise ValidationError("Aucun mode de paiement sans encaissement.")
    if tendered>paid and (mode!="ESPECES" or paid!=total): raise ValidationError("Monnaie possible uniquement pour un paiement intégral en espèces.")
    if paid<total and not data["customer_name"]: raise ValidationError("Nom du client obligatoire pour une vente à crédit.")
    movement,_=record({"request_id":uuid4(),"kind":"OUT","reason":"VENTE","note":"Vente POS","supplier":None,"paid":Decimal(0),"payment_mode":"","lines":[{"product":r["product"],"packaging":r["packaging"],"quantity":r["quantity"]} for r in data["lines"]]},actor,sale=True)
    sale=Sale.objects.create(reference="VTE-"+uuid4().hex[:16].upper(),request_id=data["request_id"],request_hash=fingerprint,movement=movement,customer_name=data["customer_name"],customer_phone=data["customer_phone"],payment_mode=mode,subtotal=subtotal,discount=discount,total=total,paid=paid,tendered=tendered,cost=movement.total,actor=actor)
    stock_lines=list(movement.lines.order_by("id"))
    SaleLine.objects.bulk_create([SaleLine(sale=sale,stock_line=line,unit_price=row["unit_price"],gross=gross,discount=row["discount"],total=gross-row["discount"]) for row,line,gross in zip(data["lines"],stock_lines,amounts)])
    from apps.documents.services import issue_invoice
    issue_invoice(sale)
    return sale,True
