from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.texto import normalizar


class Grupo(models.Model):
    class Acceso(models.TextChoices):
        PUBLICO = "publico", "Público: cualquiera puede unirse"
        PRIVADO = "privado", "Privado: se necesita aprobación"

    class Color(models.TextChoices):
        VIOLETA = "violeta", "Violeta"
        ROSA = "rosa", "Rosa oscuro"
        NOCHE = "noche", "Noche"
        AURORA = "aurora", "Aurora"

    nombre = models.CharField(max_length=60)
    slug = models.CharField("identificador", max_length=30, unique=True)
    descripcion = models.TextField("descripción", max_length=300)
    acceso = models.CharField(max_length=10, choices=Acceso.choices, default=Acceso.PUBLICO)
    color = models.CharField("identidad visual", max_length=10, choices=Color.choices, default=Color.VIOLETA)
    activo = models.BooleanField(default=True)
    foto = models.ForeignKey("moderacion.Foto", null=True, blank=True, editable=False, on_delete=models.SET_NULL, related_name="+")
    creador = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="grupos_creados")
    creado_en = models.DateTimeField(auto_now_add=True)
    busqueda = models.TextField(editable=False, blank=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre

    def save(self, *args, **kwargs):
        self.busqueda = normalizar(self.nombre, self.slug, self.descripcion)
        super().save(*args, **kwargs)

    @property
    def es_privado(self):
        return self.acceso == self.Acceso.PRIVADO


class Membresia(models.Model):
    class Rol(models.TextChoices):
        PROPIETARIO = "propietario", "Propietario"
        MODERADOR = "moderador", "Moderador"
        INTEGRANTE = "integrante", "Integrante"

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="membresias")
    grupo = models.ForeignKey(Grupo, on_delete=models.CASCADE, related_name="membresias")
    rol = models.CharField(max_length=12, choices=Rol.choices, default=Rol.INTEGRANTE)
    unida_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["unida_en"]
        constraints = [
            models.UniqueConstraint(fields=["usuario", "grupo"], name="una_membresia_por_grupo"),
            models.UniqueConstraint(fields=["grupo"], condition=Q(rol="propietario"), name="un_propietario_por_grupo"),
        ]

    @property
    def modera(self):
        return self.rol in (self.Rol.PROPIETARIO, self.Rol.MODERADOR)


class SolicitudIngreso(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        APROBADA = "aprobada", "Aprobada"
        RECHAZADA = "rechazada", "Rechazada"

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="solicitudes_ingreso")
    grupo = models.ForeignKey(Grupo, on_delete=models.CASCADE, related_name="solicitudes")
    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.PENDIENTE)
    creada_en = models.DateTimeField(auto_now_add=True)
    revisada_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    resuelta_en = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["creada_en"]
        constraints = [
            models.UniqueConstraint(
                fields=["usuario", "grupo"], condition=Q(estado="pendiente"), name="un_ingreso_pendiente"
            )
        ]


class Discusion(models.Model):
    grupo = models.ForeignKey(Grupo, on_delete=models.CASCADE, related_name="discusiones")
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="discusiones")
    titulo = models.CharField("título", max_length=120)
    contenido = models.TextField(max_length=5000)
    oculta = models.BooleanField(default=False)
    creada_en = models.DateTimeField(auto_now_add=True)
    modificada_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-modificada_en"]
        indexes = [models.Index(fields=["grupo", "oculta", "-modificada_en"])]


class Respuesta(models.Model):
    discusion = models.ForeignKey(Discusion, on_delete=models.CASCADE, related_name="respuestas")
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="respuestas")
    contenido = models.TextField("respuesta", max_length=3000)
    oculta = models.BooleanField(default=False)
    creada_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["creada_en"]
