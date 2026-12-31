from django.db import migrations, models

from apps.texto import normalizar


def indexar(apps_, schema_editor):
    Revision = apps_.get_model("publicaciones", "Revision")
    for revision in Revision.objects.iterator():
        revision.busqueda = normalizar(revision.titulo, revision.contenido)
        revision.save(update_fields=["busqueda"])


class Migration(migrations.Migration):
    dependencies = [("publicaciones", "0002_initial")]

    operations = [
        migrations.AddField("revision", "busqueda", models.TextField(blank=True, editable=False)),
        migrations.RunPython(indexar, migrations.RunPython.noop),
    ]
