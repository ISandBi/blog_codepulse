import unicodedata


def normalizar(*partes):
    """Minúsculas y sin acentos, para que 'programacion' encuentre 'Programación'."""
    texto = " ".join(p for p in partes if p)
    return "".join(c for c in unicodedata.normalize("NFKD", texto.lower()) if not unicodedata.combining(c))
