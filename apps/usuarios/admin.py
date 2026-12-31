from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import Group

from .models import Usuario

admin.site.unregister(Group)


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    """Solo para restablecer contraseñas. Los roles se cambian desde el panel."""

    ordering = ["email"]
    list_display = ["email", "nombre", "rol", "is_active"]
    search_fields = ["email", "nombre"]
    list_filter = ["rol", "is_active"]
    readonly_fields = ["alias", "verificado", "rol", "is_active", "last_login", "fecha_registro"]
    fieldsets = [(None, {"fields": ["email", "password", "nombre", "alias", "verificado", "rol", "is_active", "last_login", "fecha_registro"]})]
    def has_add_permission(self, request):
        return False  # Las cuentas nacen por invitación o con createsuperuser.

    def has_delete_permission(self, request, obj=None):
        return False
