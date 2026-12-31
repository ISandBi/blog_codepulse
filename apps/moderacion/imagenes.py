"""Valida y vuelve a generar cada imagen: nunca se guarda el archivo original."""
import io
import uuid

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from PIL import Image, ImageOps, UnidentifiedImageError

PESO_MAXIMO = 5 * 1024 * 1024
PIXELES_MAXIMOS = 40_000_000
FORMATOS = {"JPEG", "PNG", "WEBP"}


def procesar(archivo):
    """Devuelve un cuadrado WEBP de 512 px, sin metadatos (ubicación, cámara...)."""
    if archivo.size > PESO_MAXIMO:
        raise ValidationError("La imagen pesa demasiado. El máximo es 5 MB.")
    try:
        archivo.seek(0)
        imagen = Image.open(archivo)
        if imagen.format not in FORMATOS:
            raise ValidationError("Usa una imagen JPG, PNG o WEBP.")
        if imagen.width * imagen.height > PIXELES_MAXIMOS:
            raise ValidationError("La imagen es demasiado grande. Redúcela e inténtalo de nuevo.")
        imagen = ImageOps.exif_transpose(imagen)
        imagen = ImageOps.fit(imagen.convert("RGB"), (512, 512))
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise ValidationError("El archivo no es una imagen válida.") from None
    salida = io.BytesIO()
    imagen.save(salida, "WEBP", quality=85)
    return ContentFile(salida.getvalue(), name=f"{uuid.uuid4().hex}.webp")
