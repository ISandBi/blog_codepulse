# CodePulse

Plataforma privada de publicaciones para una comunidad de software. Django con plantillas y CSS propios, sin IA dentro del producto.

## Qué hace

- Registro con **código de invitación** (un solo uso, vence en 7 días).
- Tres roles: **lector**, **autor** y **administrador**.
- El lector solicita ser autor; un admin aprueba o rechaza.
- Los textos de autores pasan por revisión. Al editar uno publicado, la versión aprobada sigue visible.
- Panel con pendientes, publicaciones (borrado recuperable), usuarios e invitaciones.
- Móvil primero, modo claro y oscuro, degradados y animaciones que respetan "reducir movimiento".

## Instalación

Requiere Python 3.12 o superior.

```bash
git clone https://github.com/ISandBi/blog_codepulse.git
cd blog_codepulse
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # Windows: copy .env.example .env
python manage.py migrate
python manage.py createsuperuser   # repite para el segundo admin
python manage.py runserver
```

Abre http://127.0.0.1:8000, entra como admin y crea invitaciones en **Panel → Invitaciones**.

## Variables de entorno

| Variable | Para qué |
|----------|----------|
| `DJANGO_DEBUG` | `1` solo en tu máquina. En producción, `0` o vacía |
| `DJANGO_SECRET_KEY` | Obligatoria en producción |
| `DJANGO_ALLOWED_HOSTS` | Dominios, separados por comas |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Por ejemplo `https://tudominio.com` |
| `DJANGO_DETRAS_DE_PROXY` | `1` si un proxy pone el HTTPS |
| `DJANGO_SSL_REDIRECT` | `0` para no redirigir a HTTPS |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | PostgreSQL. Sin `DB_NAME` se usa SQLite |

Para generar la clave:

```bash
python -c "import secrets; print(secrets.token_urlsafe(60))"
```

## Pruebas

```bash
python manage.py test apps
```

## Publicarlo

Falta elegir dónde alojarlo. Lo mínimo:

1. `DJANGO_DEBUG=0`, clave secreta, dominios y HTTPS.
2. `pip install gunicorn "psycopg[binary]"` si usas PostgreSQL.
3. `python manage.py migrate && python manage.py collectstatic --noinput`
4. `gunicorn config.wsgi`
5. Revisa con `python manage.py check --deploy` y programa respaldos de la base de datos.

## Cómo modificarlo

| Quiero cambiar | Dónde |
|----------------|-------|
| Una regla (quién puede qué) | `apps/*/services.py` y `apps/permisos.py` |
| Un campo | `apps/*/models.py`, luego `python manage.py makemigrations` |
| Una pantalla | `templates/` |
| Colores | `static/css/tokens.css` |

Después de cualquier cambio, ejecuta las pruebas.

## Límites de esta versión

- No hay recuperación de contraseña por correo. Un superusuario la restablece en `/django-admin/` o con `python manage.py changepassword correo@dominio.com`.
- Promover a admin desde el panel no da acceso a `/django-admin/`.
- Sin comentarios, me gusta, etiquetas ni imágenes.

## Documentación

- [Análisis y arquitectura](docs/01-analisis-arquitectura.md)
- [Sistema de diseño](docs/02-sistema-diseno.md)
