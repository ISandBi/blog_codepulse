# Etapa 1: análisis y arquitectura

> Documento de la primera versión. Después se quitaron las invitaciones (el registro es abierto) y se agregó lo descrito en [03-ampliacion-social.md](03-ampliacion-social.md).

## 1. Inconsistencias y huecos detectados

| # | Problema | Propuesta | Por qué |
|---|----------|-----------|---------|
| 1 | La comunidad es "privada", pero cualquiera puede registrarse | Registro con **código de invitación** que generan los admins | Sin esto, cualquiera en internet lee todo |
| 2 | Hay que conservar la versión aprobada mientras se revisa una edición, pero `Publicacion` tiene un solo contenido | Separar `Publicacion` y `Revision` | Una sola tabla obliga a duplicar campos o publicaciones |
| 3 | No se define qué significa "eliminar" | Borrado lógico (`eliminada_en`) | Permite recuperar errores |
| 4 | No se define si se puede volver a solicitar tras un rechazo | Sí, siempre que no haya otra pendiente | Simple y suficiente para una comunidad chica |
| 5 | No se define si un admin edita textos ajenos | No: aprueba, rechaza o elimina | El autor conserva la autoría de lo que dice |
| 6 | No hay recuperación de contraseña (requiere correo) | Fuera del MVP; un admin la restablece en `/admin` | Evita configurar un servidor de correo ahora |
| 7 | "Gestionar usuarios" permitiría quedarse sin admins | Impedir quitar el rol al último admin | Evita bloquear la plataforma |

**Decisiones tomadas:** se implementaron las propuestas de la tabla, incluidos el código de invitación y el borrado lógico.

## 2. Requisitos

### Funcionales
- RF1. Registro, inicio y cierre de sesión con correo y contraseña.
- RF2. Perfil básico.
- RF3. Todo el contenido requiere sesión iniciada.
- RF4. Un lector solicita ser autor y consulta el estado.
- RF5. Un admin aprueba o rechaza solicitudes, con comentario opcional.
- RF6. Autores y admins crean borradores y editan lo propio.
- RF7. Lo de un autor pasa por revisión; lo de un admin se publica directo.
- RF8. Editar algo publicado no altera la versión visible hasta su aprobación.
- RF9. Panel propio para pendientes, publicaciones y usuarios.

### No funcionales
- Interfaz en español, diseñada primero para móvil.
- Modo claro y oscuro, con preferencia persistente.
- Contraste WCAG AA (4.5:1 en texto normal).
- Permisos comprobados siempre en el servidor.
- SQLite en desarrollo y PostgreSQL en producción, solo con el ORM.
- Funciona sin JavaScript en los flujos principales.

### Fuera del MVP
Comentarios, me gusta, etiquetas, imágenes, mensajería, seguidores e IA.

## 3. Arquitectura

Monolito modular de Django. Es lo adecuado para este tamaño.

```
Petición → urls → vista (permiso) → formulario (validación)
                        │
                        ├── servicios   (cambian datos y aplican reglas)
                        └── selectores  (consultas de lectura)
                                 │
                              modelos → base de datos
```

Las reglas viven en `services.py`, no en las vistas. Así "aprobar una solicitud" existe en un solo lugar y se prueba sin navegador.

**Versiones:** Python 3.12 o superior y **Django 5.2 LTS**, con soporte de seguridad hasta abril de 2028. Se puede pasar a 6.2 LTS cuando salga (prevista para abril de 2027).

## 4. Modelos y relaciones

```
Usuario 1──N Publicacion 1──N Revision
Usuario 1──N SolicitudAutor
Usuario 1──N Invitacion (creadas por un admin)
```

**Usuario** (modelo propio, desde la primera migración)
`email` (único, identificador), `nombre`, `rol` (LECTOR, AUTOR, ADMIN), `fecha_registro`, `is_active`

**Publicacion**
`autor`, `revision_publicada` (FK opcional), `creada_en`, `modificada_en`, `publicada_en`, `eliminada_en`

**Revision**
`publicacion`, `titulo`, `contenido`, `estado` (BORRADOR, PENDIENTE, PUBLICADA, RECHAZADA), `version`, `revisada_por`, `comentario`, `creada_en`, `modificada_en`, `resuelta_en`

**SolicitudAutor**
`usuario`, `motivo`, `tipo_contenido`, `estado` (PENDIENTE, APROBADA, RECHAZADA), `creada_en`, `revisada_por`, `resuelta_en`, `comentario`

**Invitacion**
`codigo`, `creada_por`, `usada_por`, `expira_en`

Restricciones en base de datos:
- Una sola solicitud pendiente por usuario (`UniqueConstraint` condicional).
- Una sola revisión abierta (borrador o pendiente) por publicación.

### Ciclo de una revisión

```
BORRADOR ──enviar──► PENDIENTE ──aprobar──► PUBLICADA
                         │
                         └──rechazar──► RECHAZADA ──editar──► nuevo BORRADOR
```

La publicación es visible si tiene `revision_publicada` y no está eliminada. Al aprobar una revisión nueva, solo cambia ese puntero.

## 5. Permisos

| Acción | Visitante | Lector | Autor | Admin |
|--------|:--:|:--:|:--:|:--:|
| Registrarse con invitación | Sí | | | |
| Leer publicaciones | No | Sí | Sí | Sí |
| Solicitar ser autor | No | Sí | No | No |
| Crear publicaciones | No | No | Sí | Sí |
| Editar las propias | No | No | Sí | Sí |
| Publicar sin revisión | No | No | No | Sí |
| Resolver solicitudes y revisiones | No | No | No | Sí |
| Eliminar publicaciones | No | No | No | Sí |
| Gestionar usuarios e invitaciones | No | No | No | Sí |

Un autor al que se le retira el permiso vuelve a lector: lo publicado permanece y ya no puede crear ni editar.

## 6. Estructura de directorios

```
blog_codepulse/
├── config/              # settings (según variables de entorno), urls
├── apps/
│   ├── usuarios/        # modelo, registro, perfil, invitaciones
│   ├── publicaciones/   # publicaciones y revisiones
│   ├── solicitudes/     # solicitudes de autor
│   └── panel/           # vistas de administración
│       (según la necesidad: models, forms, views, urls,
│        services, selectors, tests)
├── templates/           # base.html y componentes/
├── static/
│   ├── css/             # tokens, base, componentes, pantallas
│   ├── js/
│   └── fonts/
├── docs/
├── .env.example
├── requirements.txt
└── manage.py
```

## 7. Seguridad

| Riesgo | Medida |
|--------|--------|
| Escalar privilegios enviando `rol` en el formulario | Formularios con `fields` explícitos; el rol solo cambia en un servicio |
| Ver o editar lo ajeno cambiando el ID en la URL | Filtrar la consulta por propietario, no solo ocultar botones |
| XSS | Texto plano con autoescape; sin HTML del usuario y sin `safe` |
| CSRF | Token en todo formulario; acciones solo por POST |
| Dos admins resuelven lo mismo a la vez | Actualizar solo si sigue PENDIENTE, dentro de una transacción |
| Fuerza bruta en el inicio de sesión | Límite de intentos (`django-axes`) |
| Secretos en el repositorio | Variables de entorno; `.env` fuera de git |
| Configuración insegura en producción | `DEBUG=False`, cookies seguras, HTTPS, `check --deploy` |

Además se envía una cabecera `Content-Security-Policy` que solo admite recursos propios.

Los dos administradores se crean por consola con `createsuperuser`, nunca desde el registro.
