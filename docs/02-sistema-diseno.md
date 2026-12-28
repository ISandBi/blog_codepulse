# Sistema de diseño inicial

## 1. Idea visual: "el pulso"

Una línea de pulso morada marca lo vivo: la pestaña activa, lo nuevo y lo pendiente. El listado es editorial (texto protagonista, separado por líneas finas), no una pila de tarjetas. Las superficies elevadas se reservan para formularios, diálogos y revisión.

## 2. Color

| Token | Claro | Oscuro | Uso |
|-------|-------|--------|-----|
| `--fondo` | #FFFFFF | #100D14 | Página |
| `--superficie` | #F2EEF5 | #1B1522 | Formularios, paneles |
| `--texto` | #100D14 | #F2EEF5 | Texto principal |
| `--texto-suave` | #5E5468 | #B5AABF | Fechas, ayudas |
| `--boton` | #7028A0 | #8B3FC7 | Fondo de botón, texto blanco |
| `--enlace` | #7028A0 | #B980E8 | Enlaces y pestaña activa |
| `--acento` | #922B58 | #E57BA8 | Detalles secundarios |

Ajuste a tu paleta: en modo oscuro, #922B58 como texto sobre #100D14 da 2.49:1 y #8B3FC7 da 3.33:1, por debajo de AA (4.5:1). Por eso el texto usa variantes claras (#E57BA8, 7.09:1; #B980E8, 6.71:1). Los originales se quedan para rellenos.

Los estados llevan siempre texto e icono, nunca solo color.

## 3. Tipografía

- Títulos: **Manrope** 700 y 800.
- Texto e interfaz: **Inter** 400 y 600.
- Fuentes alojadas en el propio proyecto.

| Elemento | Móvil | Escritorio |
|----------|-------|------------|
| Título de artículo | 28px | 40px |
| Título en listado | 21px | 24px |
| Lectura | 18px / 1.7 | 19px / 1.7 |
| Interfaz | 16px | 16px |
| Secundario | 14px | 14px |

Lectura con un máximo de 68 caracteres por línea. Campos de 16px o más para que iOS no haga zoom.

## 4. Pantallas (móvil primero)

Navegación inferior según el rol:

| Rol | Pestañas |
|-----|----------|
| Lector | Inicio · Ser autor · Perfil |
| Autor | Inicio · Escribir · Mis textos · Perfil |
| Admin | Inicio · Escribir · Revisión (contador) · Perfil |

```
INICIO                      ARTÍCULO
┌───────────────────────┐   ┌───────────────────────┐
│ CodePulse        ◐    │   │ ←                ◐    │
├───────────────────────┤   │                       │
│ (A) Ana · hace 2 h    │   │ Título grande en      │
│ Título de la          │   │ dos líneas            │
│ publicación           │   │ (A) Ana · 28 dic      │
│ Dos líneas de extracto│   │ ∿∿∿                   │
│ ───────────────────── │   │ Texto cómodo de leer  │
│ (L) Luis · ayer       │   │ con párrafos bien     │
│ Otro título           │   │ separados...          │
├───────────────────────┤   ├───────────────────────┤
│ Inicio Escribir Perfil│   │ Inicio Escribir Perfil│
└───────────────────────┘   └───────────────────────┘

ESCRIBIR                    REVISIÓN (admin)
┌───────────────────────┐   ┌───────────────────────┐
│ Cancelar     Guardar  │   │ [Textos 3][Permisos 1]│
│ Título                │   │ Título pendiente      │
│ ───────────────────── │   │ Luis · edición        │
│ Escribe aquí...       │   │ Ver cambios  →        │
│                       │   │ ───────────────────── │
│                       │   │ Comentario (opcional) │
│ [ Enviar a revisión ] │   │ [Rechazar] [Aprobar]  │
└───────────────────────┘   └───────────────────────┘
```

En tablet y escritorio la navegación pasa a una barra lateral y el contenido queda centrado.

## 5. Componentes

Barra superior, navegación inferior o lateral, fila de publicación, botones (principal, secundario, peligro), campos con ayuda y error, diálogo de confirmación (`<dialog>`), mensajes, etiqueta de estado, estado vacío y menú de perfil.

- Áreas táctiles de al menos 44px.
- Radio de 6px en controles y 12px en paneles.
- Sombras solo en diálogos y menús.
- Transiciones de 150ms, desactivadas con `prefers-reduced-motion`.
- Foco visible con teclado.

## 6. Modo claro y oscuro

1. La primera vez se sigue la preferencia del sistema.
2. El selector guarda la elección en `localStorage`.
3. Un script mínimo en `<head>` aplica `data-tema` antes de pintar, para evitar el parpadeo.
4. El CSS solo cambia los tokens; los componentes no se duplican.
