from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.validators import RegexValidator
from django.db import IntegrityError, models, transaction
from django.utils import timezone
from django.utils.text import slugify

from apps.texto import normalizar


class Rol(models.TextChoices):
    LECTOR = "lector", "Lector"
    AUTOR = "autor", "Autor"
    ADMIN = "admin", "Administrador"


validar_identificador = RegexValidator(
    r"^[a-z0-9](?:[a-z0-9_-]{1,28})[a-z0-9]$",
    "Usa de 3 a 30 caracteres: minúsculas sin acentos, números, guion o guion bajo.",
)


class Identificador(models.Model):
    """Espacio de nombres de @: un nombre no puede ser a la vez de una persona y de un grupo."""

    nombre = models.CharField(max_length=30, unique=True)


def reservar_identificador(nombre):
    """Aparta un nombre. Lanza IntegrityError si ya está tomado."""
    with transaction.atomic():
        Identificador.objects.create(nombre=nombre)


def identificador_libre(base):
    base = slugify(base)[:24].strip("-_") or "persona"
    if len(base) < 3:
        base = f"{base}-cp"
    candidato, n = base, 1
    while Identificador.objects.filter(nombre=candidato).exists():
        n += 1
        candidato = f"{base}-{n}"
    return candidato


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
    alias = models.CharField("nombre de usuario", max_length=30, unique=True, validators=[validar_identificador])
    alias_fijado = models.BooleanField(default=True)
    # Solo lo cambia el servicio de verificación.
    verificado = models.BooleanField(default=False)
    fecha_nacimiento = models.DateField("fecha de nacimiento", null=True, blank=True)
    foto = models.ForeignKey("moderacion.Foto", null=True, blank=True, editable=False, on_delete=models.SET_NULL, related_name="+")
    # Lo confirma un administrador. Las cuentas anteriores se consideran confirmadas.
    correo_verificado = models.BooleanField("cuenta confirmada", default=True)
    confirmacion_solicitada_en = models.DateTimeField(null=True, blank=True, editable=False)
    acepto_privacidad_en = models.DateTimeField(null=True, blank=True, editable=False)
    es_moderador = models.BooleanField("moderador de la plataforma", default=False)
    busqueda = models.CharField(max_length=120, editable=False, blank=True)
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

    def save(self, *args, **kwargs):
        self.busqueda = normalizar(self.nombre, self.alias)
        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = {*kwargs["update_fields"], "busqueda"}
        with transaction.atomic():
            if self._state.adding:
                if not self.alias:
                    self.alias = identificador_libre(self.nombre)
                    self.alias_fijado = False  # Se asignó solo: puede elegirlo una vez.
                    self.busqueda = normalizar(self.nombre, self.alias)
                reservar_identificador(self.alias)
            super().save(*args, **kwargs)

    @property
    def es_admin(self):
        return self.rol == Rol.ADMIN

    @property
    def puede_moderar_plataforma(self):
        return self.es_admin or self.es_moderador

    @property
    def es_lector(self):
        return self.rol == Rol.LECTOR

    @property
    def puede_publicar(self):
        return self.rol in (Rol.AUTOR, Rol.ADMIN)
