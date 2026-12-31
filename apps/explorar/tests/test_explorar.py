from django.urls import reverse

from apps.grupos import services as grupos
from apps.menciones.models import Mencion
from apps.publicaciones import services as publicaciones
from apps.usuarios.tests.base import ConUsuarios


class MencionesYBusqueda(ConUsuarios):
    def setUp(self):
        grupos.crear(usuario=self.admin, nombre="Programación", slug="club-python", descripcion="Guías", acceso="publico", color="rosa")
        self.p = publicaciones.guardar(
            usuario=self.admin, titulo="Reunión", enviar=True,
            contenido="Hola @eli y @club-python, no @nadie ni correo@carla.mx <b>x</b>",
        )
        self.client.force_login(self.lector)

    def test_solo_se_registran_las_que_existen(self):
        self.assertEqual(sorted(Mencion.objects.values_list("texto", flat=True)), ["club-python", "eli"])
        r = self.client.get(reverse("publicaciones:detalle", args=[self.p.pk]))
        self.assertContains(r, f'href="{reverse("usuarios:publico", args=["eli"])}">@eli</a>')
        self.assertContains(r, f'href="{reverse("grupos:detalle", args=["club-python"])}">@club-python</a>')
        self.assertContains(r, "&lt;b&gt;x&lt;/b&gt;")
        self.assertNotContains(r, ">@nadie</a>")

    def buscar(self, **datos):
        return self.client.get(reverse("explorar:sugerencias"), datos).json()["resultados"]

    def test_busca_sin_acentos_y_por_categoria(self):
        self.assertEqual({r["tipo"] for r in self.buscar(q="programacion")}, {"Grupo"})
        self.assertEqual({r["tipo"] for r in self.buscar(q="reunion")}, {"Publicación"})
        self.assertEqual(self.buscar(q="@carl", menciones="1")[0]["detalle"], "@carla")
        self.assertEqual(self.buscar(q="reunion", menciones="1"), [])
        self.assertNotIn("@x.mx", str(self.buscar(q="carla")))
        self.assertEqual(self.buscar(q="x.mx"), [])
        self.assertContains(self.client.get(reverse("explorar:inicio"), {"q": "zzzz"}), "Sin resultados")

    def test_lo_no_publicado_no_aparece(self):
        publicaciones.guardar(usuario=self.autor, titulo="Secreto pendiente", contenido="x", enviar=True)
        self.assertEqual(self.buscar(q="secreto"), [])

    def test_exige_sesion(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse("explorar:sugerencias"), {"q": "eli"}).status_code, 302)
