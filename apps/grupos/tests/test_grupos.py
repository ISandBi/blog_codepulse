from django.urls import reverse

from apps.errores import ReglaDeNegocio
from apps.grupos import services
from apps.grupos.models import Membresia
from apps.usuarios.tests.base import ConUsuarios


class GruposPrivados(ConUsuarios):
    def setUp(self):
        self.grupo = services.crear(
            usuario=self.autor, nombre="Club secreto", slug="club-secreto",
            descripcion="Privado", acceso="privado", color="rosa",
        )
        self.discusion = services.abrir_discusion(
            usuario=self.autor, grupo=self.grupo, titulo="Plan interno", contenido="Detalle reservado"
        )

    def test_quien_no_pertenece_no_ve_ni_escribe(self):
        self.client.force_login(self.lector)
        detalle = self.client.get(reverse("grupos:detalle", args=["club-secreto"]))
        self.assertContains(detalle, "Grupo privado")
        self.assertNotContains(detalle, "Plan interno")
        url = reverse("grupos:discusion", args=[self.discusion.pk])
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url, {"contenido": "hola"}).status_code, 404)
        self.client.post(reverse("grupos:detalle", args=["club-secreto"]), {"titulo": "x", "contenido": "x"})
        self.assertEqual(self.grupo.discusiones.count(), 1)
        for ruta in [reverse("publicaciones:inicio"), reverse("explorar:inicio") + "?q=plan"]:
            self.assertNotContains(self.client.get(ruta), "Plan interno")

    def test_solicitar_aprobar_y_participar(self):
        self.client.force_login(self.lector)
        self.client.post(reverse("grupos:unirse", args=["club-secreto"]))
        solicitud = self.grupo.solicitudes.get()
        url = reverse("grupos:ingreso", args=[solicitud.pk])
        self.client.post(url, {"decision": "aprobar"})  # no puede aprobarse a sí mismo
        self.assertFalse(Membresia.objects.filter(usuario=self.lector).exists())
        self.client.force_login(self.autor)
        self.assertContains(self.client.get(reverse("grupos:detalle", args=["club-secreto"])), "Solicitudes de ingreso")
        self.client.post(url, {"decision": "aprobar"})
        self.client.force_login(self.lector)
        ruta = reverse("grupos:discusion", args=[self.discusion.pk])
        self.client.post(ruta, {"contenido": "Gracias"})
        self.assertContains(self.client.get(ruta), "Gracias")

    def test_roles_internos_no_dan_poder_global(self):
        # Ser propietario de un grupo no convierte a nadie en administrador.
        self.client.force_login(self.autor)
        self.assertEqual(self.client.get(reverse("panel:usuarios")).status_code, 403)

    def test_integrante_no_modera_y_nadie_expulsa_al_propietario(self):
        services.crear(usuario=self.admin, nombre="Otro", slug="otro", descripcion="d", acceso="publico", color="noche")
        miembro = Membresia.objects.create(usuario=self.lector, grupo=self.grupo)
        dueno = self.grupo.membresias.get(rol="propietario")
        with self.assertRaises(ReglaDeNegocio):
            services.ocultar(elemento=self.discusion, actor=self.lector)
        with self.assertRaises(ReglaDeNegocio):
            services.cambiar_rol(miembro=miembro, rol="moderador", actor=self.lector)
        with self.assertRaises(ReglaDeNegocio):
            services.cambiar_rol(miembro=miembro, rol="propietario", actor=self.autor)
        with self.assertRaises(ReglaDeNegocio):
            services.expulsar(miembro=dueno, actor=self.admin)
        with self.assertRaises(ReglaDeNegocio):
            services.abandonar(usuario=self.autor, grupo=self.grupo)

    def test_lector_no_crea_grupos(self):
        with self.assertRaises(ReglaDeNegocio):
            services.crear(usuario=self.lector, nombre="X", slug="equis", descripcion="d", acceso="publico", color="rosa")

    def test_pantallas(self):
        self.client.force_login(self.autor)
        for url in [
            reverse("grupos:lista"), reverse("grupos:nuevo"), reverse("grupos:detalle", args=["club-secreto"]),
            reverse("grupos:discusion", args=[self.discusion.pk]), reverse("publicaciones:inicio"),
            reverse("usuarios:publico", args=["dani"]), reverse("usuarios:perfil"),
        ]:
            self.assertEqual(self.client.get(url).status_code, 200, url)
        respuesta = self.client.post(
            reverse("grupos:nuevo"),
            {"nombre": "Python", "slug": "python-mx", "descripcion": "d", "acceso": "publico", "color": "violeta"},
        )
        self.assertRedirects(respuesta, reverse("grupos:detalle", args=["python-mx"]))
        repetido = self.client.post(
            reverse("grupos:nuevo"),
            {"nombre": "Eli", "slug": "eli", "descripcion": "d", "acceso": "publico", "color": "violeta"},
        )
        self.assertContains(repetido, "ya está en uso")
