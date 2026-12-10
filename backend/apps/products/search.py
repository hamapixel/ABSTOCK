import unicodedata

def normalize_search(value):
    value = unicodedata.normalize("NFKD", str(value or "").casefold())
    return "".join(c for c in value if not unicodedata.combining(c)).replace("œ","oe").replace("æ","ae")

def product_search(product):
    return normalize_search(" ".join(str(getattr(product, field, "") or "") for field in ("name","reference","barcode","category")))
