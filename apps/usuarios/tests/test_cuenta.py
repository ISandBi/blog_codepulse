import re

from django.core import mail
from django.core.cache import cache
from django.urls import reverse

from apps.grupos import services as grupos
from apps.grupos.models import Membresia
from apps.publicaciones import services as publicaciones
from apps.publicaciones.models import Publicacion
from apps.usuarios.models import Usuario

from .base import PASSWORD, ConUsuarios


class Base(ConUsuarios):
    def setUp(self):
        cache.clear()

    def enlace(self):
        return re.search(r"http://testserver(\S+)", mail.outbox[-1].body).group(1)


class Confirmacion(Base):
    def registrar(self):
        self.client.post(reverse("usuarios:registro"), {
            "nombre": "Nuevo", "alias": "nuevo", "email": "n@x.mx", "password": PASSWORD,
            "fecha_nacimiento": "2000-05-10", "acepto": "on",
        })
        return Usuario.objects.get(email="n@x.mx")

    def grupo(self):
        grupo = grupos.crear(usuario=self.autor, nombre="Python", slug="python", descripcion="x", acceso="publico", color="rosa")
        return reverse("grupos:unirse", args=[grupo.slug])

    def resolver(self, persona, decision):
        self.client.force_login(self.admin)
        self.client.post(reverse("panel:resolver_confirmacion", args=[persona.pk]), {"decision": decision})
        persona.refresh_from_db()
        self.client.force_login(persona)

    def test_sin_confirmar_lee_pero_no_participa(self):
        persona, url = self.registrar(), self.grupo()
        self.assertEqual(mail.outbox, [])
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.post(url).status_code, 403)
        self.resolver(persona, "aprobar")
        self.assertEqual(self.client.post(url).status_code, 302)

    def test_rechazada_puede_volver_a_pedirla(self):
        persona = self.registrar()
        self.resolver(persona, "rechazar")
        self.assertFalse(persona.correo_verificado)
        self.client.post(reverse("usuarios:solicitar_confirmacion"))
        persona.refresh_from_db()
        self.assertIsNotNone(persona.confirmacion_solicitada_en)

    def test_nadie_se_confirma_solo(self):
        persona = self.registrar()
        self.client.post(reverse("panel:resolver_confirmacion", args=[persona.pk]), {"decision": "aprobar"})
        persona.refresh_from_db()
        self.assertFalse(persona.correo_verificado)


class Recuperacion(Base):
    def test_recuperar_contrasena(self):
        self.client.post(reverse("usuarios:recuperar"), {"email": "eli@x.mx"})
        url = self.client.get(self.enlace()).url
        nueva = "Otra-clave-muy-segura-77"
        self.client.post(url, {"new_password1": nueva, "new_password2": nueva})
        self.assertTrue(Usuario.objects.get(pk=self.lector.pk).check_password(nueva))

    def test_no_revela_si_el_correo_existe(self):
        respuesta = self.client.post(reverse("usuarios:recuperar"), {"email": "nadie@x.mx"})
        self.assertRedirects(respuesta, reverse("usuarios:recuperar_enviado"))
        self.assertEqual(mail.outbox, [])


class Limites(Base):
    def test_frena_los_envios_repetidos(self):
        grupo = grupos.crear(usuario=self.autor, nombre="Python", slug="python", descripcion="x", acceso="publico", color="rosa")
        self.client.force_login(self.autor)
        url = reverse("grupos:detalle", args=[grupo.slug])
        codigos = [self.client.post(url, {"titulo": "a", "contenido": "b"}).status_code for _ in range(11)]
        self.assertEqual((codigos[9], codigos[10]), (302, 429))


class Privacidad(Base):
    def test_aviso_publico(self):
        self.assertContains(self.client.get(reverse("privacidad")), "ARCO")

    def test_eliminar_exige_la_contrasena(self):
        self.client.force_login(self.lector)
        self.client.post(reverse("usuarios:eliminar"), {"password": "mal"})
        self.assertTrue(Usuario.objects.get(pk=self.lector.pk).is_active)

    def test_eliminar_borra_datos_y_hereda_el_grupo(self):
        grupo = grupos.crear(usuario=self.autor, nombre="Python", slug="python", descripcion="x", acceso="publico", color="rosa")
        grupos.unirse(usuario=self.lector, grupo=grupo)
        publicaciones.guardar(usuario=self.autor, titulo="Borrador", contenido="x", enviar=False)
        self.client.force_login(self.autor)
        self.client.post(reverse("usuarios:eliminar"), {"password": PASSWORD})
        persona = Usuario.objects.get(pk=self.autor.pk)
        self.assertEqual((persona.nombre, persona.is_active, persona.fecha_nacimiento), ("Cuenta eliminada", False, None))
        self.assertNotIn("carla", persona.email)
        self.assertFalse(Publicacion.objects.filter(autor=persona).exists())
        self.assertEqual(Membresia.objects.get(grupo=grupo).usuario, self.lector)
        self.assertEqual(Membresia.objects.get(grupo=grupo).rol, "propietario")

    def test_el_ultimo_admin_no_se_puede_eliminar(self):
        Usuario.objects.filter(pk=self.admin2.pk).update(is_active=False)
        self.client.force_login(self.admin)
        self.client.post(reverse("usuarios:eliminar"), {"password": PASSWORD})
        self.assertTrue(Usuario.objects.get(pk=self.admin.pk).is_active)
