# DESIGN SYSTEM — Nuestra Historia

Guía oficial del sistema visual **Hand-Drawn Scrapbook** (70 % nostálgico · 30 % creativo/divertido) implementado en `static/css/`.

---

## 1. Paleta oficial de colores

| Nombre | Token CSS | HEX | Uso principal |
|---|---|---|---|
| Crema | `--color-cream` | `#FEF4CD` | Fondo global predominante del diario |
| Amarillo mantequilla | `--color-butter` | `#F7E4A1` | Botón primario, etiquetas, cintas washi y acentos cálidos |
| Marfil | `--color-ivory` | `#FFFCEF` | Superficies de tarjetas Polaroid, formularios y modales |
| Dorado suave | `--color-gold` | `#EFD580` | Destacados, hover de botones primarios y foco accesible |
| Rosa empolvado | `--color-pink` | `#F8D7DA` | Favoritos personales, botón «Sorpréndeme» y dedicatorias |
| Verde salvia | `--color-sage` | `#B7C9A8` | Estados de éxito, sincronización, hitos e iconos botánicos |
| Marrón cálido | `--color-brown` | `#795638` | Textos oscuros, bordes artesanales e iconografía SVG (nunca negro puro) |

Derivados de apoyo: `--color-brown-deep` (`#5B3E26`) para títulos de alto contraste y `--color-brown-muted` (`#8E6E52`) para metadatos y fechas secundarias.

---

## 2. Tipografías (100 % locales SIL OFL, cero Arial genérico)

Definidas en `static/css/tokens.css` y servidas localmente desde `static/fonts/fonts.css` (`font-01.woff2` a `font-14.woff2`, con soporte completo `latin` y `latin-ext` para acentos en español y compatibilidad total en Android y modo offline):

- **Caligráfica principal (`--font-script`):** `Caveat` (500, 700). Reservada para títulos de página, nombre del álbum, encabezados de capítulo, pies de Polaroid y frases decorativas.
- **Manuscrita clara de interfaz (`--font-hand`):** `Patrick Hand` (400). Utilizada en navegación, botones, etiquetas, fechas, folios de página, etiquetas de formulario y encabezados de tabla.
- **Editorial cálida (`--font-serif`):** `Lora` (400, 600, 700, italic 400). Utilizada para párrafos de recuerdos, descripciones largas, comentarios, campos de texto y avisos; asegura alta legibilidad sin perder el carácter artesanal del diario.

---

## 3. Tarjetas Polaroid y superficies

- **`.paper-surface`:** Superficie base en marfil (`#FFFCEF`), borde de `1.5px` marrón cálido traslúcido (`--color-brown-line`), esquinas orgánicas (`--radius-md: 16px 19px 17px 15px`) y sombra suave (`--shadow-paper`).
- **`.memory-card`:** Inspirada en fotografías Polaroid pegadas en un diario. Incluye ranura superior `.washi-tape`, ventana fotográfica `.polaroid-frame` (`aspect-ratio: 4/3`), ligera rotación alternada (`±0.25°` a `±0.45°`) que se endereza suavemente al pasar el cursor, bloque destacado de motivo personal y pie con autor/comentarios/favorito.
- **`.memory-card--pending`:** Borde discontinuo ámbar que distingue inequívocamente los recuerdos guardados localmente sin sincronizar.

---

## 4. Botones

Todos los controles interactivos se construyen en HTML + CSS + SVG (nunca usando imágenes completas como botones) y respetan un área táctil mínima de **44 px**:

- `.btn-primary`: Amarillo mantequilla `#F7E4A1` con contorno marrón `#795638` y relieve suave de papel (`0 3px 0`).
- `.btn-pink`: Rosa empolvado `#F8D7DA` para *«Sorpréndeme»* y acciones afectivas.
- `.btn-sage`: Verde salvia suave para sincronización y acciones positivas secundarias.
- `.btn-ghost`: Contorno sutil transparente para acciones de navegación secundaria.
- `.btn-danger`: Tono carmesí suave sobre rosa pálido para eliminaciones (siempre acompañadas de modal de confirmación).

---

## 5. Formularios

- Inputs (`.form-control`, `.form-select`, `.form-textarea`) sobre fondo marfil `#FFFCEF` con foco accesible en halo dorado suave (`rgba(239, 213, 128, 0.5)`).
- Zona de carga múltiple `.upload-dropzone` con arrastrar y soltar, validación inmediata de tipo/tamaño y cuadrícula de vista previa `.upload-preview-grid` con pie de foto individual antes de publicar.

---

## 6. Bordes, sombras, espaciado y animaciones

- **Bordes:** `1.5px solid/dashed` en tonalidades marrón cálido (`rgba(121, 86, 56, 0.28)`), con radios sutilmente asimétricos (`--radius-sm`, `--radius-md`, `--radius-lg`).
- **Sombras:** Teñidas en marrón cálido (`rgba(121, 86, 56, 0.08–0.16)`), jamás grises fríos ni negros duros.
- **Espaciado:** Escala fluida (`--space-1` a `--space-8`, de `0.25rem` a `4.5rem`).
- **Animaciones:** Entrada `gentleFadeUp` (`460ms`), revelación de *Sorpréndeme* (`surpriseReveal`), micro-elevación en tarjetas y respeto automático a `prefers-reduced-motion: reduce`.

---

## 7. Diseño Responsive (Prioridad Android)

- **Móvil (`< 980px`):** Cabecera compacta + barra de pestañas fija inferior (`.mobile-bottom-nav`: Inicio, Recuerdos, Historia, Galería, Sorpresa) + menú lateral desplegable para Favoritos, QR, Mi Cuenta y Admin. `overflow-x: clip` evita cualquier desbordamiento horizontal.
- **Tablet (`560px–980px`):** Muro a 2 columnas, galería masonry a 2 columnas y formularios adaptativos.
- **Escritorio (`>= 980px`):** Navegación horizontal completa en cabecera, muro a 3 columnas, línea del tiempo alternada a izquierda/derecha y galería masonry a 3 columnas.

---

## 8. Iconografía, stickers y texturas

### Iconos SVG (`app/templates/components/icons.html`)
Implementados como macros SVG ligeras con trazo redondeado (`stroke-width: 1.9`, marrón cálido `currentColor`) fieles a la lámina guía `static/assets/icons/icons-style-reference.png` (la lámina guía **no** se incrusta en producción).

### Uso de stickers verificados
Colocados con moderación en puntos emocionales clave (portada, encabezados de sección, estados vacíos, pie de página y tarjetas de motivo personal), siempre con `pointer-events: none` para no obstruir clics ni lectura.

### Texturas, fondos y recursos pendientes (auto-activación sin reconstrucción)
Todas las variables CSS oficiales ya están declaradas en `static/css/tokens.css`:

```css
--background-paper: url("/static/assets/backgrounds/paper-main.webp");
--background-butter: url("/static/assets/backgrounds/paper-butter.webp");
--background-pink: url("/static/assets/backgrounds/paper-pink.webp");
--texture-torn-edge: url("/static/assets/textures/torn-paper-edge.png");
--texture-paper-grain: url("/static/assets/textures/paper-grain.webp");
--texture-paper-folded: url("/static/assets/textures/paper-folded.webp");
--frame-polaroid-classic: url("/static/assets/frames/frame-polaroid-classic.png");
--frame-polaroid-butter: url("/static/assets/frames/frame-polaroid-butter.png");
--frame-polaroid-pink: url("/static/assets/frames/frame-polaroid-pink.png");
--deco-washi-yellow: url("/static/assets/decorations/washi-tape-yellow.png");
--deco-washi-pink: url("/static/assets/decorations/washi-tape-pink.png");
--deco-washi-sage: url("/static/assets/decorations/washi-tape-sage.png");
```

`app/utils/assets.py` comprueba automáticamente qué archivos existen en `static/assets/` e inyecta clases `has-asset-*` en `<html>`. Mientras un archivo falte, se aplica el fallback artesanal en crema/marfil sin errores 404; en cuanto se deposite el archivo final en su carpeta, se activa automáticamente sin modificar código ni plantillas.

---

## 9. Experiencia de Libro Físico, Page-Curl Anclado al Lomo, Fondo Artístico y Ambientación (Fase 4)

Implementados en `static/css/book.css`, `static/js/book-navigator.js`, `static/js/music-player.js`, `static/js/sfx.js` y `app/services/memory_service.py`:

- **Capas visuales jerárquicas:**
  1. **Fondo artístico Nano Banana (`paper-main.webp` 16:9 en escritorio y `paper-main-mobile.webp` 9:16 en móvil):** papel algodón crema con marco floral en acuarela adaptado a cada proporción sin deformar ni recortar esquinas.
  2. **Grano fino sutil (`paper-grain.webp`, `opacity: 0.13`).**
  3. **Fotografías ambientales reales (`#ambientPhotosLayer`, `z-index: 1`, `pointer-events: none`):** hasta 6 miniaturas Polaroid reales (4 en pantallas medianas, 2 en móvil) con desenfoque suave (`blur(1.15px)`), opacidad moderada y rotaciones asimétricas parcialmente ocultas tras el libro; obtenidas exclusivamente de recuerdos `published` y no eliminados.
  4. **Libro físico abierto (`.site-main`, `z-index: 10`):** cubierta rígida de encuadernación visible, bloques laterales de hojas apiladas (`.book-edge-stack--left/right`), depresión orgánica del lomo central (`.book-spine-valley`, sin línea negra dura) y relieve óptico sutil en reposo sobre ambas páginas.
  5. **Navegación, controles y reproductor compacto fijo arriba a la izquierda (`z-index: 200–400`).**
- **Motor 3D Page-Curl Anclado al Lomo (`1360 ms`, 12 franjas no uniformes):**
  - Anclado exactamente al bloque físico de papel (`#bookPaperBlock`) y bloqueado verticalmente al eje del lomo (`translateZ(0.5px)`, sin `rotateZ`) para eliminar por completo cualquier separación o flotación en la bisagra central.
  - Franjas más estrechas junto al lomo (`3.5 %`, `4.5 %`, `6 %`) que reproducen el radio de flexión de una hoja cosida al lomo + sombreado $C^0$ continuo armonizado con la sombra del valle central + sombra de contacto continua (`.curl-spine-contact`).
- **Sonido real de pasar página (`static/assets/sfx/page-flip.mp3`, `1.488 s`):**
  - Recorte exacto sin pérdida (62 frames MPEG CBR = `1.488 s`) de los primeros ~1.5 segundos de `Music/freesound_community-rustling-paper-46380.mp3`, aislando únicamente el primer roce limpio de papel (archivo original conservado intacto y excluido del reproductor musical).
  - Reproducido vía Web Audio API `AudioBuffer` una sola vez por giro, sin bucle, con corte estricto `<= 1.50 s`, micro-fade de salida y cancelación inmediata ante cambios rápidos.
