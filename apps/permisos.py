from django.contrib.auth.mixins import UserPassesTestMixin


class SoloAdmin(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.es_admin


class SoloModerador(UserPassesTestMixin):
    """Administradores y moderadores: revisan fotos y reportes."""

    def test_func(self):
        return self.request.user.puede_moderar_plataforma


class SoloAutor(UserPassesTestMixin):
    """Autores y administradores."""

    def test_func(self):
        return self.request.user.puede_publicar
