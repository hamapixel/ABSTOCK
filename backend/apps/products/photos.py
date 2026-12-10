from io import BytesIO
from PIL import Image, ImageOps, UnidentifiedImageError

def prepare_photo(upload):
    try:
        with Image.open(upload) as im:
            if im.format not in ("JPEG","PNG","WEBP") or im.width*im.height>16_000_000 or getattr(im,"is_animated",False):
                raise ValueError("Image JPG, PNG ou WEBP fixe, 16 mégapixels maximum.")
            im.load()
            im=ImageOps.exif_transpose(im)
            im.thumbnail((1200,1200))
            rgba=im.convert("RGBA")
            background=Image.new("RGB",rgba.size,"white")
            background.paste(rgba,mask=rgba.getchannel("A"))
            out=BytesIO()
            background.save(out,format="JPEG",quality=85,optimize=True)
            return out.getvalue()
    except (UnidentifiedImageError,OSError,Image.DecompressionBombError) as exc:
        raise ValueError("Image invalide ou trop grande.") from exc
