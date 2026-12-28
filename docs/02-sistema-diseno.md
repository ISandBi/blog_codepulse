# Sistema de diseño inicial

## 1. Idea visual: "el pulso"

Luz, color y profundidad en lugar de imágenes de código. Intensidad por jerarquía:

| Nivel | Dónde | Recurso |
|-------|-------|---------|
| Alto | Login y registro | Escenario oscuro con tres luces animadas |
| Medio | Botones, barra, paneles | Degradados y resplandor al interactuar |
| Bajo | Listados y lectura | Dos luces tenues; el texto no se mueve |

La definición exacta de los tokens está en `static/css/tokens.css`.

## 2. Color y degradados

| Token | Claro | Oscuro |
|-------|-------|--------|
| `--fondo` | #FDFCFF | #100D14 |
| `--superficie` | #F4EFF9 | #1A1323 |
| `--texto` | #100D14 | #F4F0F7 |
| `--texto-suave` | #5E5468 | #BCB0C7 |
| `--enlace` | #7028A0 | #C99CF0 |
| `--acento` | #922B58 | #EF8FB8 |

| Degradado | Valor claro → oscuro | Uso |
|-----------|----------------------|-----|
| `--grad-marca` | #7028A0–#922B58 → #8B3FC7–#A8336A | Botones, avatar, contador |
| `--grad-titulo` | morado–rosa, variantes claras en oscuro | Solo encabezados destacados |
| `--grad-barra` | negro–morado profundo | Barra superior |
| `--grad-superficie` | lavanda–rosado → morado muy oscuro | Paneles y hover |
| `--luz-morada`, `--luz-rosa` | radiales translúcidos | Ambiente |

## 3. Tipografía

| Familia | Uso |
|---------|-----|
| **Sora** 600/700 | Títulos y marca |
| **Manrope** 600/700 | Navegación, botones, etiquetas |
| **Inter** 400/600 | Lectura y texto |

Escala: 14, 16, 18, 20 px; títulos fluidos de 24–32 px y 28–44 px. Lectura a 18–19 px con interlineado 1.7 y máximo 68 caracteres. Las fuentes se alojan en el proyecto.

## 4. Pantallas (móvil primero)

Navegación inferior según el rol:

| Rol | Pestañas |
|-----|----------|
| Lector | Inicio · Ser autor · Perfil |
| Autor | Inicio · Escribir · Mis textos · Perfil |
| Admin | Inicio · Escribir · Panel (contador) · Perfil |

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

## 5. Movimiento

| Token | Valor | Uso |
|-------|-------|-----|
| `--rapido` | 120 ms | Presionar |
| `--medio` | 220 ms | Hover, foco, pestañas |
| `--entrada` | 480 ms | Contenido, avisos, cambio de página |
| `--ambiente-a`, `--ambiente-b` | 22 s, 31 s | Deriva de las luces |
| `--latido` | 9 s | Pulso del escenario |
| `--curva-salida` | cubic-bezier(.22, 1, .36, 1) | Entradas |
| `--curva-suave` | cubic-bezier(.45, 0, .25, 1) | Ambiente y color |

### Microinteracciones

| Componente | Respuesta |
|------------|-----------|
| Botón | Cambia el degradado, sube 1 px y se hunde al presionar; gira un indicador al enviar |
| Campo | Borde y halo al enfocar; verde o rosa al validar |
| Navegación | El icono sube; la pestaña activa brilla |
| Publicación | Se ilumina el fondo sin mover el texto |
| Estado pendiente | El icono respira |
| Aviso y diálogo | Aparecen con un desplazamiento corto |
| Línea de pulso | Un destello la recorre |

Reglas: solo se animan `transform` y `opacity` en bucles continuos; sin rebotes; con `prefers-reduced-motion` no hay animaciones y todo sigue funcionando. La transición entre páginas usa View Transitions y, donde el navegador no la admite, se navega normal.

## 6. Autenticación

El escenario es oscuro en los dos temas; el panel del formulario sí cambia (claro u oscuro). El registro invierte la iluminación para que el rosa tome protagonismo.

## 7. Componentes y accesibilidad

- Áreas táctiles de al menos 44 px.
- Foco visible con teclado.
- Los estados llevan texto e icono, no solo color.
- Contraste AA en texto, también sobre los degradados.

## 8. Modo claro y oscuro

1. La primera vez se sigue la preferencia del sistema.
2. El selector guarda la elección en `localStorage`.
3. Un script mínimo en `<head>` aplica `data-tema` antes de pintar.
4. El CSS cambia los tokens; los componentes no se duplican.
