from django.db import migrations

# En PostgreSQL, los índices de trigramas hacen rápido el LIKE '%texto%' del buscador.
TABLAS = ["usuarios_usuario", "grupos_grupo", "publicaciones_revision"]


def crear(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    schema_editor.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    for tabla in TABLAS:
        schema_editor.execute(f"CREATE INDEX IF NOT EXISTS {tabla}_trgm ON {tabla} USING gin (busqueda gin_trgm_ops)")


def borrar(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    for tabla in TABLAS:
        schema_editor.execute(f"DROP INDEX IF EXISTS {tabla}_trgm")


class Migration(migrations.Migration):
    dependencies = [
        ("usuarios", "0004_usuario_acepto_privacidad_en_and_more"),
        ("grupos", "0002_grupo_foto"),
        ("publicaciones", "0003_revision_busqueda"),
    ]
    operations = [migrations.RunPython(crear, borrar)]
