# CodePulse

Plataforma privada de publicaciones para una comunidad de software. Django con plantillas y CSS propios, sin IA dentro del producto.

## Qué hace

- **Registro abierto y gratuito**; el contenido solo se ve con sesión iniciada.
- Roles de plataforma: **lector**, **autor** y **administrador**.
- Publicaciones de autores con revisión; la versión aprobada sigue visible mientras se revisa una edición.
- **Grupos** públicos y privados, con propietario, moderadores, discusiones y respuestas.
- **Menciones** `@persona` y `@grupo` con autocompletado.
- **Buscador** de publicaciones, personas y grupos, sin importar acentos.
- **Perfiles verificados** por un administrador, con historial de decisiones.
- Móvil primero, modo claro y oscuro, animaciones que respetan "reducir movimiento".

## Actualizar una instalación anterior

```bash
git pull
python manage.py migrate
```

Haz antes una copia de `db.sqlite3`. Las cuentas existentes reciben un nombre de usuario automático, que pueden cambiar una vez desde su perfil. Las invitaciones se eliminan.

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

Abre http://127.0.0.1:8000. Cualquiera puede crear su cuenta desde la pantalla de entrada.

## Variables de entorno

| Variable | Para qué |
|----------|----------|
| `DJANGO_DEBUG` | `1` solo en tu máquina. En producción, `0` o vacía |
| `DJANGO_SECRET_KEY` | Obligatoria en producción |
| `DJANGO_ALLOWED_HOSTS` | Dominios, separados por comas |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Por ejemplo `https://tudominio.com` |
| `DJANGO_DETRAS_DE_PROXY` | `1` si un proxy pone el HTTPS |
| `DJANGO_SSL_REDIRECT` | `0` para no redirigir a HTTPS |
| `REGISTROS_POR_HORA` | Cuentas nuevas por hora desde una IP (20 por defecto) |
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
- El correo no se verifica al registrarse, así que el registro abierto puede atraer cuentas falsas. El freno por IP es básico y, detrás de un proxy, todos comparten la misma IP.
- Sin me gusta, etiquetas, imágenes, mensajería privada ni notificaciones.

## Documentación

- [Análisis y arquitectura](docs/01-analisis-arquitectura.md)
- [Sistema de diseño](docs/02-sistema-diseno.md)
- [Ampliación social](docs/03-ampliacion-social.md)
