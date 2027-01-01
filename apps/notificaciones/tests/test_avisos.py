from django.urls import reverse

from apps.errores import ReglaDeNegocio
from apps.grupos import services as grupos
from apps.moderacion import services as moderacion
from apps.moderacion.models import Reporte
from apps.publicaciones import services as publicaciones
from apps.usuarios import services as usuarios
from apps.usuarios.models import Usuario
from apps.usuarios.tests.base import ConUsuarios


class Avisos(ConUsuarios):
    def grupo(self, acceso="publico"):
        return grupos.crear(usuario=self.autor, nombre="Python", slug="python", descripcion="x", acceso=acceso, color="rosa")

    def test_respuesta_y_mencion_sin_duplicar(self):
        g = self.grupo()
        grupos.unirse(usuario=self.lector, grupo=g)
        d = grupos.abrir_discusion(usuario=self.autor, grupo=g, titulo="Hola", contenido="x")
        grupos.responder(usuario=self.lector, discusion=d, contenido="@carla mira")
        self.assertEqual(self.autor.notificaciones.count(), 1)
        self.assertEqual(self.lector.notificaciones.count(), 0)

    def test_mencionar_no_filtra_grupos_privados(self):
        grupos.abrir_discusion(usuario=self.autor, grupo=self.grupo("privado"), titulo="Secreto", contenido="@eli")
        self.assertFalse(self.lector.notificaciones.exists())

    def test_se_marcan_como_leidos_al_verlos(self):
        publicaciones.guardar(usuario=self.admin, titulo="Hola", contenido="@eli", enviar=True)
        self.client.force_login(self.lector)
        self.assertContains(self.client.get(reverse("notificaciones:lista")), "te mencionó")
        self.assertFalse(self.lector.notificaciones.filter(leida=False).exists())


class Moderadores(ConUsuarios):
    def moderador(self):
        usuarios.cambiar_moderador(usuario=self.lector, admin=self.admin, es_moderador=True)
        return Usuario.objects.get(pk=self.lector.pk)

    def test_solo_entra_a_fotos_y_reportes(self):
        self.client.force_login(self.moderador())
        codigos = [self.client.get(reverse(f"panel:{n}")).status_code for n in ("fotos", "reportes", "textos", "usuarios")]
        self.assertEqual(codigos, [200, 200, 403, 403])

    def test_no_actua_contra_un_admin(self):
        texto = publicaciones.guardar(usuario=self.admin, titulo="Hola", contenido="x", enviar=True)
        moderacion.reportar(autor=self.autor, tipo="publicacion", objeto_id=texto.pk, motivo="spam")
        with self.assertRaises(ReglaDeNegocio):
            moderacion.resolver_reporte(reporte=Reporte.objects.get(), admin=self.moderador(), retirar=True)
        self.assertEqual(Reporte.objects.get().estado, "pendiente")

    def test_un_lector_no_nombra_moderadores(self):
        self.client.force_login(self.autor)
        self.client.post(reverse("panel:moderador", args=[self.lector.pk]), {"moderador": "1"})
        self.assertFalse(Usuario.objects.get(pk=self.lector.pk).es_moderador)
