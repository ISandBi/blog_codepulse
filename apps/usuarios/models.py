import secrets
from datetime import timedelta

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone


class Rol(models.TextChoices):
    LECTOR = "lector", "Lector"
    AUTOR = "autor", "Autor"
    ADMIN = "admin", "Administrador"


class UsuarioManager(BaseUserManager):
    use_in_migrations = True

    def get_by_natural_key(self, email):
        return self.get(email=email.strip().lower())

    def create_user(self, email, nombre, password=None, **extra):
        if not email:
            raise ValueError("El correo es obligatorio.")
        usuario = self.model(email=email.strip().lower(), nombre=nombre, **extra)
        usuario.set_password(password)
        usuario.save(using=self._db)
        return usuario

    def create_superuser(self, email, nombre, password=None, **extra):
        extra.update(rol=Rol.ADMIN, is_staff=True, is_superuser=True)
        return self.create_user(email, nombre, password, **extra)


class Usuario(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField("correo electrónico", unique=True)
    nombre = models.CharField(max_length=60)
    rol = models.CharField(max_length=10, choices=Rol.choices, default=Rol.LECTOR)
    fecha_registro = models.DateTimeField(default=timezone.now)
    is_active = models.BooleanField("activo", default=True)
    is_staff = models.BooleanField("acceso a django-admin", default=False)

    objects = UsuarioManager()

    USERNAME_FIELD = "email"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS = ["nombre"]

    class Meta:
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre

    @property
    def es_admin(self):
        return self.rol == Rol.ADMIN

    @property
    def es_lector(self):
        return self.rol == Rol.LECTOR

    @property
    def puede_publicar(self):
        return self.rol in (Rol.AUTOR, Rol.ADMIN)

    @property
    def inicial(self):
        return self.nombre[:1].upper()


def generar_codigo():
    return secrets.token_urlsafe(9)


def fecha_de_expiracion():
    return timezone.now() + timedelta(days=7)


class Invitacion(models.Model):
    codigo = models.CharField(max_length=20, unique=True, default=generar_codigo)
    creada_por = models.ForeignKey(Usuario, on_delete=models.PROTECT, related_name="invitaciones")
    usada_por = models.OneToOneField(
        Usuario, null=True, blank=True, on_delete=models.SET_NULL, related_name="invitacion_usada"
    )
    usada_en = models.DateTimeField(null=True, blank=True)
    creada_en = models.DateTimeField(auto_now_add=True)
    expira_en = models.DateTimeField(default=fecha_de_expiracion)

    class Meta:
        ordering = ["-creada_en"]

    @property
    def vigente(self):
        return self.usada_en is None and self.expira_en > timezone.now()
