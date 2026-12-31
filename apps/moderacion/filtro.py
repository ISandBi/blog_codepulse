"""Filtro de groserías por lista. Detiene lo evidente; los reportes cubren el resto."""
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

from django.core.exceptions import ValidationError

LISTA = Path(__file__).with_name("palabras.txt")
SUSTITUTOS = str.maketrans("013457$", "oieastsss"[:7])


def _simplificar(texto):
    """Minúsculas y sin acentos, pero conservando la ñ ('año' no es 'ano')."""
    texto = unicodedata.normalize("NFC", texto.lower()).replace("ñ", "\0")
    texto = "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))
    return texto.replace("\0", "ñ")


def _comprimir(palabra):
    return re.sub(r"(.)\1+", r"\1", palabra)


@lru_cache
def prohibidas():
    lineas = (l.strip() for l in LISTA.read_text(encoding="utf-8").splitlines())
    palabras = {_simplificar(l) for l in lineas if l and not l.startswith("#")}
    return palabras, {_comprimir(p) for p in palabras}


def contiene_groserias(texto):
    exactas, comprimidas = prohibidas()
    texto = _simplificar(texto)
    texto = re.sub(r"(?<=[a-zñ])@(?=[a-zñ])", "a", texto)  # p@labra, sin tocar @menciones
    for token in re.findall(r"[a-zñ0-9$]+", texto):
        if not re.search("[a-zñ]", token):
            continue
        palabra = token.translate(SUSTITUTOS)
        # "pendeeejo": solo se comprime si hay letras repetidas tres veces o más.
        if palabra in exactas or (re.search(r"(.)\1\1", palabra) and _comprimir(palabra) in comprimidas):
            return True
    return False


class SinGroserias:
    """Mezcla para formularios: revisa todos los campos de texto públicos."""

    def clean(self):
        datos = super().clean()
        for campo, valor in list(datos.items()):
            if campo not in ("password", "email") and isinstance(valor, str) and contiene_groserias(valor):
                self.add_error(campo, ValidationError("Hay lenguaje no permitido. Cámbialo para continuar."))
        return datos
