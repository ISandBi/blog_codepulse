from django.urls import reverse

from apps.errores import ReglaDeNegocio
from apps.usuarios.tests.base import ConUsuarios
from apps.verificacion import services


class Verificacion(ConUsuarios):
    datos = {"motivo": "Organizo reuniones", "descripcion": "Mentor", "estado": "aprobada", "verificado": "1"}

    def test_nadie_se_verifica_solo(self):
        self.client.force_login(self.lector)
        self.client.post(reverse("verificacion:solicitar"), self.datos)
        self.client.post(reverse("usuarios:perfil"), {"nombre": "Eli", "verificado": "1"})
        s = self.lector.verificaciones.get()
        url = reverse("panel:resolver_verificacion", args=[s.pk])
        self.assertEqual(self.client.post(url, {"decision": "aprobar"}).status_code, 403)
        self.lector.refresh_from_db()
        self.assertEqual((s.estado, self.lector.verificado), ("pendiente", False))

    def test_aprobar_revocar_e_historial(self):
        s = services.solicitar(usuario=self.lector, motivo="m", descripcion="d")
        with self.assertRaises(ReglaDeNegocio):
            services.solicitar(usuario=self.lector, motivo="m", descripcion="d")
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse("panel:verificaciones")), "Verificar perfil")
        self.client.post(reverse("panel:resolver_verificacion", args=[s.pk]), {"decision": "aprobar"})
        self.assertContains(self.client.get(reverse("usuarios:publico", args=["eli"])), "Perfil verificado")
        self.client.post(reverse("panel:revocar", args=[self.lector.pk]))
        self.lector.refresh_from_db()
        self.assertFalse(self.lector.verificado)
        self.assertEqual(self.lector.verificaciones.count(), 2)
        self.client.force_login(self.lector)
        self.assertContains(self.client.get(reverse("verificacion:solicitar")), "Revocada")
