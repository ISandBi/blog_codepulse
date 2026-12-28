from django.contrib.auth.mixins import UserPassesTestMixin


class SoloAdmin(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.es_admin


class SoloAutor(UserPassesTestMixin):
    """Autores y administradores."""

    def test_func(self):
        return self.request.user.puede_publicar
