from django.urls import reverse

from apps.errores import ReglaDeNegocio
from apps.solicitudes import services
from apps.usuarios.models import Rol
from apps.usuarios.tests.base import ConUsuarios


class Solicitudes(ConUsuarios):
    def solicitar(self):
        return services.solicitar(usuario=self.lector, motivo="Quiero", tipo_contenido="Guías")

    def test_aprobar_convierte_en_autor(self):
        self.client.force_login(self.lector)
        url = reverse("solicitudes:ser_autor")
        self.client.post(url, {"motivo": "Quiero", "tipo_contenido": "Guías", "estado": "aprobada"})
        solicitud = self.lector.solicitudes.get()
        self.assertEqual(solicitud.estado, "pendiente")
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse("panel:permisos")), "Guías")
        self.client.post(reverse("panel:resolver_permiso", args=[solicitud.pk]), {"decision": "aprobar"})
        self.lector.refresh_from_db()
        self.assertEqual(self.lector.rol, Rol.AUTOR)

    def test_no_hay_duplicadas_pendientes_y_se_puede_reintentar(self):
        primera = self.solicitar()
        with self.assertRaises(ReglaDeNegocio):
            self.solicitar()
        services.resolver(solicitud=primera, admin=self.admin, aprobar=False, comentario="Aún no")
        self.client.force_login(self.lector)
        self.assertContains(self.client.get(reverse("solicitudes:ser_autor")), "Aún no")
        self.solicitar()

    def test_no_se_resuelve_dos_veces(self):
        s = self.solicitar()
        services.resolver(solicitud=s, admin=self.admin, aprobar=False)
        with self.assertRaises(ReglaDeNegocio):
            services.resolver(solicitud=s, admin=self.admin2, aprobar=True)
        self.lector.refresh_from_db()
        self.assertEqual(self.lector.rol, Rol.LECTOR)
