from django.db import migrations, models
import django.db.models.deletion
from django.contrib.postgres.operations import TrigramExtension
from django.contrib.postgres.indexes import GinIndex
import unicodedata

def populate(apps, schema_editor):
    Product = apps.get_model("products","Product")
    db = schema_editor.connection.alias
    batch = []
    for p in Product.objects.using(db).iterator(chunk_size=500):
        text = " ".join(str(getattr(p, f, "") or "") for f in ("name","reference","barcode","category"))
        p.search_text = "".join(c for c in unicodedata.normalize("NFKD",text.casefold()) if not unicodedata.combining(c)).replace("œ","oe").replace("æ","ae")
        batch.append(p)
        if len(batch)==500:
            Product.objects.using(db).bulk_update(batch,["search_text"])
            batch=[]
    if batch: Product.objects.using(db).bulk_update(batch,["search_text"])

class Migration(migrations.Migration):
    dependencies=[("products","0001_initial")]
    operations=[
        TrigramExtension(),
        migrations.AddField(model_name="product",name="search_text",field=models.TextField(default="",editable=False)),
        migrations.RunPython(populate,migrations.RunPython.noop),
        migrations.AddIndex(model_name="product",index=GinIndex(fields=["search_text"],opclasses=["gin_trgm_ops"],name="products_search_trgm")),
        migrations.CreateModel(name="ProductPhoto",fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("content",models.BinaryField(editable=False)),("updated_at",models.DateTimeField(auto_now=True)),
            ("product",models.OneToOneField(on_delete=django.db.models.deletion.CASCADE,related_name="photo",to="products.product")),
        ]),
    ]
