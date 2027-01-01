# Fotos, moderación y fecha de nacimiento

## Fotos

- Sin foto, las personas muestran el ícono de una persona y los grupos el de varias, siempre en círculo.
- Se pueden elegir al registrarse o crear el grupo, y cambiar o quitar después. En un grupo, solo el propietario o un administrador.
- Solo JPG, PNG o WEBP de hasta 5 MB. La imagen se vuelve a generar como cuadrado WEBP de 512 px, sin metadatos (ubicación, cámara). El archivo original no se guarda.
- Estado **pendiente**: la ven quien la subió y los administradores. **Aprobada**: se muestra en el sitio. **Rechazada**: el archivo se borra.
- Las fotos de un administrador se publican directo.
- No son archivos públicos: se entregan en `/moderacion/foto/<id>/` con sesión iniciada y según permisos.

**Por qué revisión humana:** detectar imágenes explícitas automáticamente requiere IA, excluida del producto.

## Lenguaje

`apps/moderacion/palabras.txt` se compara por palabras completas, sin distinguir mayúsculas ni acentos (la ñ sí cuenta), con sustituciones como `p3nd3jo` y letras repetidas. Se aplica a nombres, alias, publicaciones, grupos, discusiones y respuestas. No es infalible.

## Reportes

Publicaciones, discusiones, respuestas, perfiles y grupos se pueden reportar, solo si la persona puede verlos. El administrador oculta el contenido (en perfiles y grupos, quita la foto) o descarta el reporte, desde **Panel › Reportes**.

## Moderadores de plataforma

Un administrador los nombra en **Panel › Usuarios**. Revisan fotos y reportes, pero no su propia foto ni reportes contra un administrador o contra ellos mismos.

## Fecha de nacimiento

Obligatoria al registrarse (13 años como mínimo). No se muestra a nadie. Las cuentas anteriores la agregan una vez desde su perfil.

## Confirmación de cuentas

Al registrarse, la cuenta queda pendiente y la solicitud aparece en **Panel › Cuentas**. El administrador revisa los datos por su cuenta y la confirma o rechaza. Sin confirmar se puede leer, pero no publicar ni participar. Si se rechaza, la persona puede volver a pedirla desde su perfil.
