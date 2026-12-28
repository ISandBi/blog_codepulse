"""Carga un archivo .env sencillo (CLAVE=valor) sin dependencias externas."""
import os
from pathlib import Path


def cargar_env(ruta=Path(__file__).resolve().parent.parent / ".env"):
    if not ruta.exists():
        return
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, valor = linea.split("=", 1)
        os.environ.setdefault(clave.strip(), valor.strip().strip("\"'"))
