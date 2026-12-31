from django.db import migrations, models
from django.utils.text import slugify

import apps.usuarios.models
from apps.texto import normalizar


def asignar_alias(apps_, schema_editor):
    """Da un @nombre a las cuentas que ya existían. Podrán elegirlo una vez."""
    Usuario = apps_.get_model("usuarios", "Usuario")
    Identificador = apps_.get_model("usuarios", "Identificador")
    for usuario in Usuario.objects.order_by("pk"):
        base = slugify(usuario.nombre)[:24].strip("-_") or "persona"
        if len(base) < 3:
            base = f"{base}-cp"
        alias, n = base, 1
        while Identificador.objects.filter(nombre=alias).exists():
            n += 1
            alias = f"{base}-{n}"
        Identificador.objects.create(nombre=alias)
        usuario.alias, usuario.alias_fijado = alias, False
        usuario.busqueda = normalizar(usuario.nombre, alias)
        usuario.save(update_fields=["alias", "alias_fijado", "busqueda"])


class Migration(migrations.Migration):
    dependencies = [("usuarios", "0001_initial")]

    operations = [
        migrations.CreateModel(
            name="Identificador",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("nombre", models.CharField(max_length=30, unique=True)),
            ],
        ),
        migrations.DeleteModel(name="Invitacion"),
        migrations.AddField("usuario", "alias", models.CharField(max_length=30, null=True)),
        migrations.AddField("usuario", "alias_fijado", models.BooleanField(default=True)),
        migrations.AddField("usuario", "verificado", models.BooleanField(default=False)),
        migrations.AddField("usuario", "busqueda", models.CharField(blank=True, editable=False, max_length=120)),
        migrations.RunPython(asignar_alias, migrations.RunPython.noop),
        migrations.AlterField(
            "usuario",
            "alias",
            models.CharField(
                max_length=30,
                unique=True,
                validators=[apps.usuarios.models.validar_identificador],
                verbose_name="nombre de usuario",
            ),
        ),
    ]
