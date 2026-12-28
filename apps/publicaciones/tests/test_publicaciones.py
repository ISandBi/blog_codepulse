from django.urls import reverse

from apps.errores import ReglaDeNegocio
from apps.publicaciones import services
from apps.publicaciones.models import Publicacion
from apps.usuarios.tests.base import ConUsuarios


class Ciclo(ConUsuarios):
    def enviar(self, **extra):
        datos = {"usuario": self.autor, "titulo": "Original", "contenido": "Texto", "enviar": True} | extra
        return services.guardar(**datos)

    def aprobar(self, publicacion, admin=None):
        r = publicacion.revisiones.first()
        services.resolver(revision=r, admin=admin or self.admin, aprobar=True, version=r.version)
        publicacion.refresh_from_db()

    def ver(self, usuario, publicacion):
        self.client.force_login(usuario)
        return self.client.get(reverse("publicaciones:detalle", args=[publicacion.pk]))

    def test_lo_de_un_autor_no_se_ve_hasta_aprobarlo(self):
        p = self.enviar()
        self.assertEqual(self.ver(self.lector, p).status_code, 404)
        self.aprobar(p)
        self.assertContains(self.ver(self.lector, p), "Original")

    def test_un_admin_publica_directo(self):
        p = self.enviar(usuario=self.admin)
        self.assertContains(self.ver(self.lector, p), "Original")

    def test_al_editar_se_conserva_lo_aprobado(self):
        p = self.enviar()
        self.aprobar(p)
        self.enviar(publicacion=p, titulo="Cambiado")
        self.assertContains(self.ver(self.lector, p), "Original")
        self.assertNotContains(self.ver(self.lector, p), "Cambiado")
        self.aprobar(p)
        self.assertContains(self.ver(self.lector, p), "Cambiado")

    def test_rechazo_con_comentario_y_reenvio(self):
        p = self.enviar()
        r = p.revisiones.get()
        services.resolver(revision=r, admin=self.admin, aprobar=False, version=r.version, comentario="Falta detalle")
        self.client.force_login(self.autor)
        self.assertContains(self.client.get(reverse("publicaciones:mis_textos")), "Falta detalle")
        self.enviar(publicacion=p, titulo="Corregido")
        self.assertEqual(p.revisiones.count(), 2)

    def test_pendiente_no_se_edita_sin_retirar(self):
        p = self.enviar()
        with self.assertRaises(ReglaDeNegocio):
            self.enviar(publicacion=p, titulo="Otro")
        services.retirar(publicacion=p, usuario=self.autor)
        self.enviar(publicacion=p, titulo="Otro")

    def test_no_se_aprueba_un_texto_que_cambio(self):
        p = self.enviar()
        leida = p.revisiones.get().version
        services.retirar(publicacion=p, usuario=self.autor)
        self.enviar(publicacion=p, contenido="Otra cosa")
        with self.assertRaises(ReglaDeNegocio):
            services.resolver(revision=p.revisiones.get(), admin=self.admin, aprobar=True, version=leida)

    def test_no_se_resuelve_dos_veces(self):
        p = self.enviar()
        r = p.revisiones.get()
        self.aprobar(p)
        with self.assertRaises(ReglaDeNegocio):
            services.resolver(revision=r, admin=self.admin2, aprobar=False, version=r.version)

    def test_nadie_edita_lo_ajeno_cambiando_la_url(self):
        p = self.enviar()
        for usuario in (self.autor2, self.admin):
            self.client.force_login(usuario)
            url = reverse("publicaciones:editar", args=[p.pk])
            self.assertEqual(self.client.get(url).status_code, 404)
            self.assertEqual(self.client.post(url, {"titulo": "x", "contenido": "x"}).status_code, 404)

    def test_un_lector_no_publica(self):
        self.client.force_login(self.lector)
        url = reverse("publicaciones:escribir")
        self.assertEqual(self.client.post(url, {"titulo": "x", "contenido": "x", "accion": "enviar"}).status_code, 403)
        self.assertFalse(Publicacion.objects.exists())

    def test_un_autor_no_aprueba(self):
        p = self.enviar()
        self.client.force_login(self.autor)
        url = reverse("panel:resolver_texto", args=[p.revisiones.get().pk])
        self.assertEqual(self.client.post(url, {"decision": "aprobar", "version": 1}).status_code, 403)

    def test_eliminar_oculta_y_se_restaura(self):
        p = self.enviar(usuario=self.admin)
        self.client.force_login(self.admin2)
        url = reverse("panel:eliminar", args=[p.pk])
        self.assertEqual(self.client.get(url).status_code, 405)
        self.client.post(url, {"eliminada": "1"})
        self.assertEqual(self.ver(self.lector, p).status_code, 404)
        self.client.force_login(self.admin)
        self.client.post(url, {"eliminada": "0"})
        self.assertEqual(self.ver(self.lector, p).status_code, 200)

    def test_el_html_del_usuario_se_escapa(self):
        p = self.enviar(usuario=self.admin, contenido="<script>alert(1)</script>")
        respuesta = self.ver(self.lector, p)
        self.assertNotContains(respuesta, "<script>alert(1)</script>")
        self.assertContains(respuesta, "&lt;script&gt;")

    def test_flujo_del_editor_y_pantallas(self):
        self.client.force_login(self.autor)
        url = reverse("publicaciones:escribir")
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertContains(self.client.post(url, {"titulo": "", "contenido": ""}), "obligatorio")
        self.client.post(url, {"titulo": "B", "contenido": "C", "accion": "guardar"})
        p = Publicacion.objects.get()
        editar = reverse("publicaciones:editar", args=[p.pk])
        self.client.post(editar, {"titulo": "B2", "contenido": "C", "accion": "enviar"})
        self.assertContains(self.client.get(editar), "Retirar y editar")
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse("panel:textos")), "B2")
        self.assertContains(self.client.get(reverse("panel:publicaciones")), "B2")
