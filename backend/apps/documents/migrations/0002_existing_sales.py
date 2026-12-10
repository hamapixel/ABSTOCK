from django.db import migrations
from zoneinfo import ZoneInfo

def backfill(apps,schema_editor):
    db=schema_editor.connection.alias
    Sale=apps.get_model("sales","Sale");Document=apps.get_model("documents","Document")
    Sequence=apps.get_model("documents","Sequence");Shop=apps.get_model("accounts","Shop")
    shop=Shop.objects.using(db).filter(pk=1).first()
    identity={k:getattr(shop,k,"QuincaPro" if k=="name" else "") for k in ("name","phone","address","email","nif","rccm","slogan")}
    for sale in Sale.objects.using(db).order_by("created_at","id").iterator(chunk_size=200):
        if Document.objects.using(db).filter(sale_id=sale.pk).exists(): continue
        year=sale.created_at.astimezone(ZoneInfo("Africa/Bamako")).year
        seq,_=Sequence.objects.using(db).get_or_create(kind="INVOICE",year=year)
        seq.last+=1;seq.save(using=db,update_fields=["last"])
        rows=[{"name":l.stock_line.product_name,"unit":l.stock_line.package_name or l.stock_line.unit_name,"quantity":str(l.stock_line.quantity),"price":str(l.unit_price),"discount":str(l.discount),"total":str(l.total)} for l in sale.lines.select_related("stock_line").order_by("id")]
        snapshot={"shop":identity,"footer":"","terms":"","rows":rows,"customer_phone":sale.customer_phone,"subtotal":str(sale.subtotal),"discount":str(sale.discount),"paid":str(sale.paid),"remaining":str(sale.total-sale.paid),"sale_reference":sale.reference,"payment_mode":sale.payment_mode,"note":"","valid_until":None,"legacy":True}
        Document.objects.using(db).create(kind="INVOICE",reference=f"FAC-{year}-{seq.last:06d}",sale_id=sale.pk,customer_name=sale.customer_name,total=sale.total,issued_at=sale.created_at,snapshot=snapshot)

class Migration(migrations.Migration):
    dependencies=[("documents","0001_initial")]
    operations=[migrations.RunPython(backfill,migrations.RunPython.noop)]
