import sqlite3
import tempfile
from pathlib import Path
from unittest import mock

from django.core import mail
from django.core.management import call_command
from django.test import TestCase, override_settings

from apps.usuarios.segundo_plano import enviar_correo
from apps.usuarios.tests.base import ConUsuarios


class Operacion(TestCase):
    def test_salud_sin_sesion(self):
        self.assertContains(self.client.get("/salud/"), "ok")

    def test_respaldo_de_sqlite_y_limpieza(self):
        with tempfile.TemporaryDirectory() as tmp:
            origen = Path(tmp) / "a.sqlite3"
            sqlite3.connect(origen).execute("create table t(x)").connection.close()
            base = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": origen}}
            destino = Path(tmp) / "respaldos"
            (destino / "codepulse-20000101-000000").mkdir(parents=True)
            with mock.patch("django.conf.settings.DATABASES", base), override_settings(MEDIA_ROOT=tmp + "/nada"):
                call_command("respaldar", str(destino), conservar=1, stdout=mock.Mock())
            [carpeta] = destino.iterdir()
            self.assertTrue((carpeta / "base.sqlite3").stat().st_size)

    @override_settings(CORREO_EN_SEGUNDO_PLANO=True)
    def test_correo_en_segundo_plano(self):
        enviar_correo("Hola", "cuerpo", ["a@x.mx"]).result(timeout=5)
        self.assertEqual(len(mail.outbox), 1)


class Actualizacion(ConUsuarios):
    def version(self):
        return self.client.get("/cambios/").json()["v"]

    def test_sube_solo_cuando_algo_cambia(self):
        self.client.force_login(self.lector)
        antes = self.version()
        self.client.get("/")
        self.assertEqual(self.version(), antes)
        self.client.post("/cuenta/perfil/", {"nombre": "Eli Dos"})
        self.assertGreater(self.version(), antes)

    def test_exige_sesion(self):
        self.assertEqual(self.client.get("/cambios/").status_code, 302)

    def test_el_refresco_no_marca_avisos_como_leidos(self):
        self.lector.notificaciones.create(texto="Hola", url="/")
        self.client.force_login(self.lector)
        self.client.get("/avisos/", headers={"X-Actualizacion": "1"})
        self.assertTrue(self.lector.notificaciones.filter(leida=False).exists())
