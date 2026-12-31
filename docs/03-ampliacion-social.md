# Ampliación: comunidad social

## Estrategia seguida

1. Datos y permisos, con migraciones que conservan las cuentas y publicaciones existentes.
2. Vistas y reglas de grupos, menciones, búsqueda y verificación.
3. Inicio, navegación, tarjetas y perfiles.
4. Pruebas de permisos, migración y revisión en móvil y escritorio.

## Modelos nuevos

| Modelo | Propósito | Restricción clave |
|--------|-----------|-------------------|
| `Identificador` | Espacio de nombres de `@` | Un nombre no es a la vez de persona y grupo |
| `Grupo` | Nombre, slug, acceso, color, estado | Slug único |
| `Membresia` | Rol interno | Una por persona y grupo; un propietario |
| `SolicitudIngreso` | Ingreso a grupos privados | Una pendiente por persona y grupo |
| `Discusion`, `Respuesta` | Conversaciones | Se ocultan, no se borran |
| `Mencion` | Liga `@texto` con la persona o el grupo por ID | Un destino y un origen |
| `SolicitudVerificacion` | Cada decisión queda en el historial | Una pendiente por persona |

"Sin verificar, pendiente, verificado, rechazada" se deducen de `Usuario.verificado` y de la última solicitud. El número de integrantes se calcula, no se guarda.

## Permisos en grupos

| Acción | No integrante | Integrante | Moderador | Propietario |
|--------|:--:|:--:|:--:|:--:|
| Ver discusiones (público) | Sí | Sí | Sí | Sí |
| Ver discusiones (privado) | No | Sí | Sí | Sí |
| Publicar y responder | No | Sí | Sí | Sí |
| Resolver ingresos, moderar | No | No | Sí | Sí |
| Retirar integrantes | No | No | Sí | Sí |
| Nombrar moderadores, archivar | No | No | No | Sí |

El administrador global puede moderar y administrar cualquier grupo. Ser propietario no da poderes globales.

## Decisiones

- **Crear grupos:** solo autores y administradores, para frenar spam con el registro abierto.
- **Grupos privados:** su nombre y descripción se pueden descubrir; discusiones e integrantes no.
- **Discusiones:** cualquier integrante participa, sin revisión previa. La revisión sigue aplicando a las publicaciones.
- **Nombre de usuario:** fijo, salvo un cambio para cuentas a las que se asignó automáticamente.
- **Imagen de grupo:** color e inicial. La subida de archivos queda para después.
- **Navegación:** Inicio, Explorar, Grupos, Publicar (si tiene permiso), Panel (admin) y Perfil. "Ser autor" pasó al inicio y al perfil.
- **Sin franjas laterales:** tarjetas, avisos y navegación usan borde completo y luz suave.
- **Notificaciones:** `Mencion` ya guarda emisor y destino; aún no se envían avisos.

## Pendiente

- Verificación de correo y protección antispam más sólida.
- El buscador filtra con `LIKE`; con mucho contenido conviene la búsqueda de texto de PostgreSQL.
