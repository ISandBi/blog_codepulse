import io
import shutil
import tempfile
from datetime import date

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from PIL import Image

from apps.grupos import services as grupos
from apps.moderacion.filtro import contiene_groserias
from apps.moderacion.models import Foto, Reporte
from apps.usuarios.models import Usuario
from apps.usuarios.tests.base import PASSWORD, ConUsuarios


def imagen(formato="JPEG", nombre="a.jpg", tam=(900, 600)):
    salida = io.BytesIO()
    exif = Image.Exif()
    exif[0x010E] = "dato privado"
    Image.new("RGB", tam, "purple").save(salida, formato, exif=exif)
    return SimpleUploadedFile(nombre, salida.getvalue())


class ConMedia(ConUsuarios):
    def setUp(self):
        cache.clear()
        carpeta = tempfile.mkdtemp()
        ajuste = override_settings(MEDIA_ROOT=carpeta)
        ajuste.enable()
        self.addCleanup(shutil.rmtree, carpeta, True)
        self.addCleanup(ajuste.disable)

    def registro(self, **extra):
        datos = {"nombre": "Nuevo", "alias": "nuevo", "email": "n@x.mx", "password": PASSWORD, "fecha_nacimiento": "2000-05-10", "acepto": "on"}
        return self.client.post(reverse("usuarios:registro"), datos | extra)

    def subir(self, usuario, archivo=None, url=None):
        self.client.force_login(usuario)
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(url or reverse("moderacion:foto_perfil"), {"foto": archivo or imagen()})


class Fotos(ConMedia):
    def test_pendiente_solo_la_ven_quien_la_sube_y_el_admin(self):
        self.subir(self.lector)
        foto = Foto.objects.get()
        url = reverse("moderacion:foto", args=[foto.pk])
        self.assertIsNone(Usuario.objects.get(pk=self.lector.pk).foto)
        self.assertEqual(self.client.get(url).status_code, 200)
        self.client.force_login(self.autor)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(url).status_code, 200)
        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 302)

    def test_se_regenera_cuadrada_y_sin_metadatos(self):
        self.subir(self.lector)
        with Image.open(Foto.objects.get().archivo.path) as guardada:
            self.assertEqual((guardada.format, guardada.size), ("WEBP", (512, 512)))
            self.assertFalse(guardada.getexif())

    def test_aprobar_publica_y_solo_el_admin_puede(self):
        self.subir(self.lector)
        foto = Foto.objects.get()
        url = reverse("panel:resolver_foto", args=[foto.pk])
        self.assertEqual(self.client.post(url, {"decision": "aprobar"}).status_code, 403)
        self.client.force_login(self.admin)
        self.client.post(url, {"decision": "aprobar"})
        self.assertEqual(Usuario.objects.get(pk=self.lector.pk).foto_id, foto.pk)
        self.client.force_login(self.autor)
        self.assertEqual(self.client.get(reverse("moderacion:foto", args=[foto.pk])).status_code, 200)

    def test_rechazar_borra_el_archivo(self):
        self.subir(self.lector)
        foto = Foto.objects.get()
        nombre = foto.archivo.name
        self.client.force_login(self.admin)
        self.client.post(reverse("panel:resolver_foto", args=[foto.pk]), {"decision": "rechazar"})
        self.assertFalse(foto.archivo.storage.exists(nombre))
        self.assertIsNone(Usuario.objects.get(pk=self.lector.pk).foto)

    def test_archivo_que_no_es_imagen_o_de_otro_formato(self):
        self.subir(self.lector, SimpleUploadedFile("a.jpg", b"<svg onload=x>"))
        self.subir(self.lector, imagen("GIF", "a.gif"))
        self.assertFalse(Foto.objects.exists())

    def test_quitar_vuelve_al_icono(self):
        self.subir(self.admin)
        self.client.post(reverse("moderacion:foto_perfil"), {"accion": "quitar"})
        self.assertFalse(Foto.objects.exists())
        self.assertIsNone(Usuario.objects.get(pk=self.admin.pk).foto)

    def test_solo_el_propietario_cambia_la_foto_del_grupo(self):
        grupo = grupos.crear(usuario=self.autor, nombre="Python", slug="python", descripcion="Grupo", acceso="publico", color="violeta")
        url = reverse("moderacion:foto_grupo", args=[grupo.slug])
        self.subir(self.lector, url=url)
        self.assertFalse(Foto.objects.exists())
        self.subir(self.autor, url=url)
        self.assertEqual(Foto.objects.get().para_grupo, grupo)

    def test_crear_grupo_con_foto(self):
        self.client.force_login(self.autor)
        self.client.post(reverse("grupos:nuevo"), {"nombre": "Rust", "slug": "rust", "descripcion": "Grupo", "acceso": "publico", "color": "rosa", "foto": imagen()})
        self.assertEqual(Foto.objects.get().para_grupo.nombre, "Rust")

    def test_registro_con_foto(self):
        self.assertRedirects(self.registro(foto=imagen()), "/")
        self.assertEqual(Foto.objects.get().para_usuario.alias, "nuevo")


class Nacimiento(ConMedia):
    def test_obligatoria_y_con_edad_minima(self):
        hoy = date.today()
        for valor in ["", hoy.replace(year=hoy.year - 10, day=1).isoformat(), "1800-01-01"]:
            self.assertEqual(self.registro(fecha_nacimiento=valor).status_code, 200, valor)
        self.assertFalse(Usuario.objects.filter(email="n@x.mx").exists())

    def test_cuenta_anterior_la_registra_una_sola_vez(self):
        self.client.force_login(self.lector)
        url = reverse("usuarios:nacimiento")
        self.client.post(url, {"fecha_nacimiento": "1999-01-02"})
        self.client.post(url, {"fecha_nacimiento": "1980-01-02"})
        self.assertEqual(Usuario.objects.get(pk=self.lector.pk).fecha_nacimiento, date(1999, 1, 2))

    def test_no_aparece_en_el_perfil_publico(self):
        self.registro(fecha_nacimiento="1997-03-14")
        self.client.force_login(self.lector)
        respuesta = self.client.get(reverse("usuarios:publico", args=["nuevo"]))
        self.assertNotContains(respuesta, "1997")


class Groserias(ConMedia):
    def test_filtro(self):
        for texto in ["eres un pendejo", "PENDEEEJOOO", "qué m1erda", "p3nd3jo", "c@bron"]:
            self.assertTrue(contiene_groserias(texto), texto)
        for texto in ["el año pasado", "computadora y disputa", "reputación", "hola @carla", "versión 3.0 en 2026", "coma"]:
            self.assertFalse(contiene_groserias(texto), texto)

    def test_se_aplica_al_registro_y_a_los_grupos(self):
        self.assertContains(self.registro(nombre="Puto"), "lenguaje no permitido")
        self.client.force_login(self.autor)
        respuesta = self.client.post(reverse("grupos:nuevo"), {"nombre": "Mierda", "slug": "club-x", "descripcion": "x", "acceso": "publico", "color": "rosa"})
        self.assertContains(respuesta, "lenguaje no permitido")


class Reportes(ConMedia):
    def setUp(self):
        super().setUp()
        self.grupo = grupos.crear(usuario=self.autor, nombre="Cerrado", slug="cerrado", descripcion="x", acceso="privado", color="rosa")
        self.discusion = grupos.abrir_discusion(usuario=self.autor, grupo=self.grupo, titulo="Hola", contenido="Texto")
        self.url = reverse("moderacion:reportar", args=["discusion", self.discusion.pk])

    def test_no_se_reporta_lo_que_no_se_puede_ver(self):
        self.client.force_login(self.lector)
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_reportar_y_ocultar(self):
        self.client.force_login(self.admin)
        self.client.post(self.url, {"motivo": "lenguaje"})
        self.client.post(self.url, {"motivo": "lenguaje"})
        self.assertEqual(Reporte.objects.count(), 1)
        self.assertContains(self.client.get(reverse("panel:reportes")), "Hola")
        self.client.post(reverse("panel:resolver_reporte", args=[Reporte.objects.get().pk]), {"decision": "retirar"})
        self.discusion.refresh_from_db()
        self.assertTrue(self.discusion.oculta)
