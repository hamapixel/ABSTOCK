from decimal import Decimal
from apps.finance.pdf import document,money

def render(data,paper,orientation):
    s=data["finance"];stock=data["stock"]
    dates=f"{data['start']:%d/%m/%Y} — {data['end']:%d/%m/%Y}" if data["start"] else "Toutes les dates"
    rows=[("Ventes nettes",money(Decimal(s["sales"]))),("Nombre de ventes enregistrées (annulations incluses)",str(data["sales_count"])),("Bénéfice brut",money(Decimal(s["gross_profit"]))),("Bénéfice net estimé",money(Decimal(s["net_profit"]))),("Encaissements",money(Decimal(s["incoming"]))),("Versements rapides",money(Decimal(s["deposits"]))),("Annulations de versements",money(Decimal(s["deposit_cancellations"]))),("Décaissements",money(Decimal(s["outgoing"]))),("Flux net enregistré",money(Decimal(s["cash_flow"]))),("Achats",money(Decimal(s["purchases"]))),("Créances clients actuelles",money(Decimal(s["customer_debt"]))),("Dettes fournisseurs actuelles",money(Decimal(s["supplier_debt"]))),("Valeur stock actuel (coût)",money(Decimal(stock["value"]))),("Produits actifs",str(stock["products"])),("Ruptures / stock faible",f"{stock['out']} / {stock['low']}")]
    rows.append(("Classement des produits","CA initial avant retours / avoirs"))
    rows.extend((p["name"],money(Decimal(p["revenue"]))) for p in data["top"])
    return document("Rapport commercial · "+dates,rows,["Les soldes et le stock sont actuels, hors filtre de période. Le classement est établi sur les lignes de ventes initiales, après remises mais avant retours et avoirs. Le flux net ne représente pas un solde de caisse. Bénéfice estimé hors charges non saisies et ajustements manuels de stock. Versements rapides sans marge ni mouvement de stock."],paper,orientation)
