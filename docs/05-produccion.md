# Publicar CodePulse

Guía para un servidor Ubuntu propio con nginx, Gunicorn, PostgreSQL y Redis.

## 1. Lo que tienes que conseguir

| Qué | Para qué |
|-----|----------|
| Servidor (VPS) y dominio | Alojar el sitio |
| Servicio de correo SMTP (opcional) | Solo para recuperar contraseñas |
| Lugar para respaldos **fuera del servidor** | Sobrevivir a la pérdida del disco |

## 2. Instalar

```bash
sudo apt install python3-venv postgresql redis-server nginx certbot python3-certbot-nginx git
sudo adduser --system --group --home /srv/codepulse codepulse
sudo -u codepulse git clone https://github.com/ISandBi/blog_codepulse.git /srv/codepulse
cd /srv/codepulse
sudo -u codepulse python3 -m venv .venv
sudo -u codepulse .venv/bin/pip install -r requirements-prod.txt
sudo -u postgres createuser codepulse --pwprompt
sudo -u postgres createdb codepulse -O codepulse
sudo -u postgres psql -d codepulse -c "CREATE EXTENSION IF NOT EXISTS pg_trgm"
sudo usermod -aG codepulse www-data     # nginx lee las fotos
```

## 3. Configurar `/etc/codepulse.env`

Sin comillas ni `export`. Protégelo y enlázalo para que los comandos de `manage.py` también lo lean:

```bash
sudo chown root:codepulse /etc/codepulse.env && sudo chmod 640 /etc/codepulse.env
sudo ln -s /etc/codepulse.env /srv/codepulse/.env
```

```
DJANGO_SECRET_KEY=(genera una larga y aleatoria)
DJANGO_ALLOWED_HOSTS=tudominio.com
DJANGO_CSRF_TRUSTED_ORIGINS=https://tudominio.com
DJANGO_DETRAS_DE_PROXY=1
DB_NAME=codepulse
DB_USER=codepulse
DB_PASSWORD=...
DB_HOST=127.0.0.1
REDIS_URL=redis://127.0.0.1:6379/0
FOTOS_X_ACCEL=/fotos-privadas/
EMAIL_HOST=...
EMAIL_HOST_USER=...
EMAIL_HOST_PASSWORD=...
DEFAULT_FROM_EMAIL=CodePulse <no-responder@tudominio.com>
RESPONSABLE_DATOS=...
DIRECCION_RESPONSABLE=...
CORREO_PRIVACIDAD=...
```

## 4. Arrancar

```bash
sudo -u codepulse .venv/bin/python manage.py migrate
sudo -u codepulse .venv/bin/python manage.py collectstatic --noinput
sudo -u codepulse .venv/bin/python manage.py createsuperuser
```

Copia `deploy/codepulse.service`, `deploy/nginx.conf` y `deploy/codepulse_proxy.conf` a las rutas que indica cada archivo, pide el certificado con `certbot` y activa el servicio. Comprueba `https://tudominio.com/salud/`.

Sin Redis, ejecuta además `manage.py createcachetable`.

Probé la aplicación con nginx, Gunicorn, PostgreSQL y Redis, pero no estos pasos de instalación en un servidor nuevo.

## 5. Mantenerlo

- **Respaldos:** programa a diario `python manage.py respaldar /var/respaldos/codepulse` (cron o timer) y copia la carpeta fuera del servidor. Restaurar: `pg_restore -d codepulse base.dump` y descomprimir `fotos.tar.gz` en `media/`. Ensaya la restauración.
- **Monitoreo:** apunta un monitor externo a `/salud/` y revisa `journalctl -u codepulse`.
- **Actualizar:** respaldo, `git pull`, instalar requisitos, `migrate`, `collectstatic`, reiniciar el servicio.

## Fotos en S3 (solo con varios servidores)

Define `S3_BUCKET` (depósito **privado**), `S3_REGION`, `S3_ENDPOINT_URL` si no es AWS, y `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY`. Deja vacía `FOTOS_X_ACCEL`. `respaldar` no copia las fotos guardadas en S3: activa el versionado del depósito.

## Cuánto aguanta

Prueba del 1 de enero de 2027 con 5,000 cuentas, 20,000 textos y 30,000 respuestas, en una máquina de **2 núcleos** que también generaba la carga:

| Peticiones simultáneas | Páginas por segundo | Mediana | 95 % |
|---|---|---|---|
| 10 | 97 | 40–140 ms | 250 ms |
| 50 | 107 | 400–500 ms | 1.1 s |

Fueron solo lecturas, sin nginx ni fotos y con una misma sesión. No equivale a un número de usuarios conectados. Repítela en tu servidor:

```bash
python scripts/prueba_carga.py http://127.0.0.1:8000 correo@dominio.com "contraseña" -c 20 -s 30
```

## Actualización automática

Cada pestaña visible pregunta cada 7 u 8 segundos a `/cambios/`, y solo vuelve a pedir la página si alguien modificó algo. En la misma máquina de 2 núcleos, `/cambios/` respondió unas 900 peticiones por segundo.

Con actividad constante casi cada consulta termina pidiendo la página. A unas 100 páginas por segundo, el cálculo da cerca de **700 pestañas visibles a la vez** como límite de esa máquina (estimación, no medida). Para subirlo: más núcleos, o aumentar `CADA` en `static/js/vivo.js`.

## Lo que todavía no incluye

CDN, varios servidores (solo queda preparado el almacenamiento S3), cola de tareas persistente y alertas automáticas. Los correos de recuperación salen en un hilo aparte: si el servidor se reinicia, la persona pide el enlace otra vez.
