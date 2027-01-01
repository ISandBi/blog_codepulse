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
- **Fotos de perfil y de grupo** con revisión: nadie más las ve hasta que un administrador las aprueba.
- **Filtro de groserías** y botón de **reportar** contenido, perfiles y grupos.
- **Fecha de nacimiento** privada, con edad mínima de 13 años.
- **Cuentas confirmadas por un administrador** (sin servicios de correo): mientras tanto solo se puede leer.
- **Actualización automática** cada pocos segundos, sin recargar la página ni borrar lo que se está escribiendo.
- **Recuperación de contraseña** por correo, opcional.
- **Avisos** dentro del sitio y **moderadores** de plataforma para fotos y reportes.
- Límites de envío, **aviso de privacidad** y eliminación de la propia cuenta.
- Móvil primero, modo claro y oscuro, animaciones que respetan "reducir movimiento".

## Actualizar una instalación anterior

Haz antes una copia de `db.sqlite3`.

```bash
git pull
pip install -r requirements.txt
python manage.py migrate
```

En Windows con entorno virtual, usa `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` y `.\.venv\Scripts\python.exe manage.py migrate`.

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
| `DJANGO_MEDIA_ROOT` | Carpeta de las fotos subidas (`media/` por defecto) |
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

Sigue la [guía de producción](docs/05-produccion.md).

## Cómo modificarlo

| Quiero cambiar | Dónde |
|----------------|-------|
| Una regla (quién puede qué) | `apps/*/services.py` y `apps/permisos.py` |
| Un campo | `apps/*/models.py`, luego `python manage.py makemigrations` |
| Una pantalla | `templates/` |
| Colores | `static/css/tokens.css` |
| Palabras prohibidas | `apps/moderacion/palabras.txt` (reinicia el servidor) |

Después de cualquier cambio, ejecuta las pruebas.

## Límites de esta versión

- Las imágenes explícitas no se detectan solas (requeriría IA): cada foto la revisa una persona.
- El filtro de groserías solo conoce su lista. Para lo demás están los reportes.
- La edad y el permiso de madre, padre o tutor los declara la persona; no se comprueban.
- El aviso de privacidad es un borrador: pide que lo revise alguien que conozca la ley.
- Sin servidor de correo, en producción no hay recuperación de contraseña: la restablece un superusuario. En desarrollo el enlace sale en la consola.
- El administrador confirma la cuenta, pero no se comprueba automáticamente que el correo sea de quien se registró.
- Promover a admin desde el panel no da acceso a `/django-admin/`.
- Sin me gusta, etiquetas, imágenes dentro de textos, mensajería privada ni avisos por correo.

## Documentación

- [Análisis y arquitectura](docs/01-analisis-arquitectura.md)
- [Sistema de diseño](docs/02-sistema-diseno.md)
- [Ampliación social](docs/03-ampliacion-social.md)
- [Fotos, moderación y fecha de nacimiento](docs/04-moderacion.md)
- [Publicar en un servidor](docs/05-produccion.md)
