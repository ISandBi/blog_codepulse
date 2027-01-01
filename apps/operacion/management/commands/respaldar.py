"""Copia la base de datos y las fotos locales en una carpeta con fecha."""
import os
import shutil
import sqlite3
import subprocess
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone


class Command(BaseCommand):
    help = "Respalda la base de datos y las fotos. Ejemplo: manage.py respaldar /var/respaldos"

    def add_arguments(self, parser):
        parser.add_argument("destino")
        parser.add_argument("--conservar", type=int, default=14, help="cuántos respaldos guardar")

    def handle(self, destino, conservar, **opciones):
        os.umask(0o077)  # Contiene datos personales: solo quien respalda puede leerlo.
        raiz = Path(destino)
        carpeta = raiz / f"codepulse-{timezone.localtime():%Y%m%d-%H%M%S}"
        carpeta.mkdir(parents=True)
        base = settings.DATABASES["default"]
        if base["ENGINE"].endswith("sqlite3"):
            origen, copia = sqlite3.connect(base["NAME"]), sqlite3.connect(carpeta / "base.sqlite3")
            with copia:
                origen.backup(copia)
            origen.close()
            copia.close()
        else:
            entorno = os.environ | {"PGPASSWORD": base["PASSWORD"]}
            orden = ["pg_dump", "--format=custom", f"--file={carpeta / 'base.dump'}"]
            for opcion, clave in (("--host", "HOST"), ("--port", "PORT"), ("--username", "USER")):
                if base[clave]:
                    orden.append(f"{opcion}={base[clave]}")
            if subprocess.run([*orden, base["NAME"]], env=entorno).returncode:
                shutil.rmtree(carpeta)
                raise CommandError("pg_dump falló; no se creó el respaldo.")
        if Path(settings.MEDIA_ROOT).is_dir():
            shutil.make_archive(str(carpeta / "fotos"), "gztar", settings.MEDIA_ROOT)
        for viejo in sorted(raiz.glob("codepulse-*"))[:-conservar] if conservar > 0 else []:
            shutil.rmtree(viejo)
        self.stdout.write(f"Respaldo creado en {carpeta}")
