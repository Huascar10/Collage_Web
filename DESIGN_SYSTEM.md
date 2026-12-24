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

## 9. Experiencia de Libro Abierto, Page-Curl 3D Articulado y Sonido (Fase 3)

Implementados en `static/css/book.css`, `static/js/book-navigator.js`, `static/js/music-player.js` y `static/js/sfx.js`:

- **Libro físico de doble página (`.book-spread-grid`):**
  - **Portada (`body[data-book-view="cover"]`):** Se presenta como cubierta frontal independiente con lomo cosido a la izquierda y canto apilado a la derecha; al entrar al álbum, la cubierta gira en 3D abriendo el libro.
  - **Páginas interiores (`body[data-book-view="spread"]`, `>= 920px`):** Muestran permanentemente dos páginas enfrentadas (`[data-book-left]` y `[data-book-right]`) unidas por un lomo central cosido con sombreado de pliegue, cinta marcapáginas, cantos apilados en ambos extremos y números de folio individuales. En móviles (`< 920px`), colapsa limpiamente a hoja individual legible sin desbordamiento horizontal.
- **Motor 3D Page-Curl Multi-Segmento (`1320ms`, 10 franjas articuladas):**
  - Sustituye la rotación rígida plana por una cadena anidada de 10 segmentos 3D (`transform-style: preserve-3d`) con sombreado C0 continuo sin costuras animados cuadro a cuadro mediante `requestAnimationFrame`.
  - Cinemática física en tres momentos: despegue anticipado del borde exterior (curvatura cóncava), arco cilíndrico cruzando el lomo central (`~50°` de flexión con brillo especular y sombra dinámica en cada segmento + sombras móviles sobre ambas páginas) y asentamiento desacelerado desde el lomo hacia el canto exterior.
  - Reverso real sin efecto espejo: durante el giro en doble página, el dorso de la hoja muestra la página entrante opuesta pixel a pixel, evitando páginas vacías o saltos al finalizar.
- **Sonido orgánico de pasar hoja (`static/js/sfx.js`):**
  - Sintetizador procedural Web Audio API (sin pitidos electrónicos) basado en ruido rosa/blanco filtrado en 4 capas sincronizadas con los `1.32 s` del giro: roce inicial de yema, desplazamiento de aire, crujido fibroso del papel y asentamiento suave. Cancela sonidos previos ante cambios rápidos y acepta archivos reales opcionales en `static/assets/sfx/`.
- **Reproductor musical compacto fijo arriba a la izquierda (`#albumPlayer.sound-dock`):**
  - Anclado con `position: fixed; top: 12px; left: 12px; z-index: 360;` (inmóvil ante el scroll vertical). Contraído muestra un botón circular discreto (`44×44 px`) con disco giratorio y punto de estado; al pulsarlo despliega un panel compacto con reproducir/pausar, progreso, volumen, silenciar, preferencia opcional *«Reanudar música al primer toque»* y los controles independientes del sonido de papel. Se cierra automáticamente al pulsar fuera o presionar `Escape`.
