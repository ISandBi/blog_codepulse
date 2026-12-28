from django.urls import reverse

from apps.errores import ReglaDeNegocio
from apps.publicaciones import services as publicaciones
from apps.usuarios import services
from apps.usuarios.models import Invitacion, Rol, Usuario

from .base import PASSWORD, ConUsuarios


class Registro(ConUsuarios):
    def datos(self, codigo, email="Nuevo@X.mx"):
        return {"codigo": codigo, "nombre": "Nuevo", "email": email, "password": PASSWORD}

    def test_con_invitacion_crea_un_lector_aunque_envie_otro_rol(self):
        inv = Invitacion.objects.create(creada_por=self.admin)
        datos = self.datos(inv.codigo) | {"rol": "admin", "is_staff": "1"}
        self.assertRedirects(self.client.post(reverse("usuarios:registro"), datos), "/")
        nuevo = Usuario.objects.get(email="nuevo@x.mx")
        self.assertEqual(nuevo.rol, Rol.LECTOR)
        self.assertFalse(nuevo.is_staff)

    def test_el_codigo_sirve_una_sola_vez(self):
        inv = Invitacion.objects.create(creada_por=self.admin)
        services.registrar_con_invitacion(codigo=inv.codigo, email="a@x.mx", nombre="A", password=PASSWORD)
        with self.assertRaises(ReglaDeNegocio):
            services.registrar_con_invitacion(codigo=inv.codigo, email="b@x.mx", nombre="B", password=PASSWORD)
        self.assertFalse(Usuario.objects.filter(email="b@x.mx").exists())

    def test_sin_codigo_valido_no_hay_cuenta(self):
        respuesta = self.client.post(reverse("usuarios:registro"), self.datos("inventado"))
        self.assertContains(respuesta, "no es válido")
        self.assertFalse(Usuario.objects.filter(email="nuevo@x.mx").exists())


class Acceso(ConUsuarios):
    def test_todo_requiere_sesion(self):
        for nombre in ["publicaciones:inicio", "panel:textos", "usuarios:perfil", "solicitudes:ser_autor"]:
            respuesta = self.client.get(reverse(nombre))
            self.assertEqual(respuesta.status_code, 302, nombre)
            self.assertIn("/cuenta/entrar/", respuesta.url)

    def test_entra_con_mayusculas_en_el_correo(self):
        respuesta = self.client.post(reverse("usuarios:entrar"), {"username": "ELI@x.mx", "password": PASSWORD})
        self.assertRedirects(respuesta, "/")

    def test_recordar_sesion(self):
        datos = {"username": "eli@x.mx", "password": PASSWORD}
        self.client.post(reverse("usuarios:entrar"), datos)
        self.assertTrue(self.client.session.get_expire_at_browser_close())
        self.client.logout()
        self.client.post(reverse("usuarios:entrar"), datos | {"recordar": "on"})
        self.assertFalse(self.client.session.get_expire_at_browser_close())

    def test_bloquea_tras_cinco_fallos(self):
        url = reverse("usuarios:entrar")
        for _ in range(5):
            self.client.post(url, {"username": "eli@x.mx", "password": "mala"})
        respuesta = self.client.post(url, {"username": "eli@x.mx", "password": PASSWORD})
        self.assertEqual(respuesta.status_code, 429)

    def test_cabecera_de_seguridad(self):
        self.assertIn("default-src 'self'", self.client.get(reverse("usuarios:entrar"))["Content-Security-Policy"])


class Gestion(ConUsuarios):
    def test_nunca_quedan_cero_admins(self):
        services.cambiar_rol(usuario=self.admin2, rol=Rol.LECTOR, admin=self.admin)
        with self.assertRaises(ReglaDeNegocio):
            services.cambiar_rol(usuario=self.admin, rol=Rol.LECTOR, admin=self.admin)
        with self.assertRaises(ReglaDeNegocio):
            services.cambiar_estado_de_cuenta(usuario=self.admin, activo=False, admin=self.admin)

    def test_quitar_permiso_retira_envios_pendientes(self):
        p = publicaciones.guardar(usuario=self.autor, titulo="T", contenido="C", enviar=True)
        services.cambiar_rol(usuario=self.autor, rol=Rol.LECTOR, admin=self.admin)
        self.assertEqual(p.revisiones.get().estado, "borrador")

    def test_nadie_mas_que_un_admin_gestiona(self):
        for usuario in (self.lector, self.autor):
            self.client.force_login(usuario)
            for url in ["panel:textos", "panel:permisos", "panel:usuarios", "panel:publicaciones", "panel:invitaciones"]:
                self.assertEqual(self.client.get(reverse(url)).status_code, 403, url)
            self.assertEqual(self.client.post(reverse("panel:rol", args=[usuario.pk]), {"rol": "admin"}).status_code, 403)
            self.assertEqual(self.client.post(reverse("panel:invitaciones")).status_code, 403)
            usuario.refresh_from_db()
            self.assertNotEqual(usuario.rol, Rol.ADMIN)

    def test_el_perfil_no_permite_cambiar_el_rol(self):
        self.client.force_login(self.lector)
        self.client.post(reverse("usuarios:perfil"), {"nombre": "Eli B", "rol": "admin"})
        self.lector.refresh_from_db()
        self.assertEqual((self.lector.nombre, self.lector.rol), ("Eli B", Rol.LECTOR))

    def test_pantallas_del_panel_abren(self):
        Invitacion.objects.create(creada_por=self.admin)
        self.client.force_login(self.admin)
        for url in ["panel:textos", "panel:permisos", "panel:usuarios", "panel:publicaciones", "panel:invitaciones", "usuarios:password"]:
            self.assertEqual(self.client.get(reverse(url)).status_code, 200, url)


class DjangoAdmin(ConUsuarios):
    def test_superusuario_puede_restablecer_contrasenas(self):
        jefe = Usuario.objects.create_superuser("jefe@x.mx", "Jefe", PASSWORD)
        self.client.force_login(jefe)
        for nombre, args in [
            ("admin:usuarios_usuario_changelist", []),
            ("admin:usuarios_usuario_change", [self.lector.pk]),
            ("admin:auth_user_password_change", [self.lector.pk]),
        ]:
            self.assertEqual(self.client.get(reverse(nombre, args=args)).status_code, 200, nombre)
