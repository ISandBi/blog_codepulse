from django.test import TestCase

from apps.usuarios.models import Rol, Usuario

PASSWORD = "Pulso-seguro-2026"


class ConUsuarios(TestCase):
    @classmethod
    def setUpTestData(cls):
        def crear(nombre, rol):
            return Usuario.objects.create_user(f"{nombre.lower()}@x.mx", nombre, PASSWORD, rol=rol)

        cls.admin = crear("Ada", Rol.ADMIN)
        cls.admin2 = crear("Beto", Rol.ADMIN)
        cls.autor = crear("Carla", Rol.AUTOR)
        cls.autor2 = crear("Dani", Rol.AUTOR)
        cls.lector = crear("Eli", Rol.LECTOR)
