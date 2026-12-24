# ASSET USAGE MAP — Nuestra Historia

Mapa completo de integración de los **41 / 41 recursos gráficos oficiales**, los ornamentos SVG artesanales, las fuentes locales SIL OFL, los iconos PWA, la banda sonora real y el motor procedural de sonido de papel.

- **Resumen actual (Fase 5+):** **43 / 43 recursos gráficos completados e integrados** (**0 pendientes**, incluyendo versión móvil 9:16 del fondo artístico, 9 recursos renovados con Nano Banana y portada social Open Graph JPEG `cover-social.jpg` < 300 KB para WhatsApp) · **14 archivos tipográficos locales** (`Caveat`, `Patrick Hand`, `Lora`) · **1 pista musical real** desde `Music/` · **Sonido real de pasar hoja recortado (`0–1.488 s`)** en `static/assets/sfx/page-flip.mp3`.

---

## 1. Branding e Identidad (`static/assets/branding/`)

| Recurso | Ruta | Sección / Uso en la web | Estado | Integración |
|---|---|---|---|---|
| `logo-symbol.png` | `static/assets/branding/logo-symbol.png` | Cabecera, portada, login, banner PWA, guardas 3D del libro e iconos PWA | **Disponible (Nano Banana)** | `base.html`, `welcome.html`, `login.html`, `book-navigator.js` |
| `cover-social.jpg` | `static/assets/branding/cover-social.jpg` | Portada principal Open Graph (`og:image`), Twitter Card y vista previa WhatsApp (1200×630 JPEG < 300 KB) | **Disponible (Nano Banana)** | `base.html`, `public/share.html`, `/og/cover.jpg` |
| `cover-social.webp` | `static/assets/branding/cover-social.webp` | Copia sincronizada WebP de la portada social oficial (1200×630) | **Disponible (Nano Banana)** | Respaldo sincronizado |

---

## 2. Stickers e Ilustraciones (`static/assets/stickers/`)

| Recurso | Ruta | Sección / Uso en la web | Estado | Integración |
|---|---|---|---|---|
| `heart-butter.png` | `static/assets/stickers/heart-butter.png` | Estadísticas de portada y banner de favoritos | **Disponible (Nano Banana)** | `welcome.html` |
| `heart-pink.png` | `static/assets/stickers/heart-pink.png` | Bloque «¿Por qué guardamos este momento?» y Favoritos personales | **Disponible (Nano Banana)** | `memory_detail.html`, `favorites.html` |
| `flower-daisy.png` | `static/assets/stickers/flower-daisy.png` | Portada y página 429 | **Disponible (Nano Banana)** | `welcome.html`, `errors/429.html` |
| `flower-bouquet.png` | `static/assets/stickers/flower-bouquet.png` | Pie de página global y estado vacío de Línea del tiempo | **Disponible (Nano Banana)** | `base.html`, `timeline.html` |
| `butterfly-yellow.png` | `static/assets/stickers/butterfly-yellow.png` | Polaroid de portada, encabezado de Línea del tiempo y error 500 | **Disponible (Nano Banana)** | `welcome.html`, `timeline.html`, `errors/500.html` |
| `star-yellow.png` | `static/assets/stickers/star-yellow.png` | Portada y sección Favoritos | **Disponible (Nano Banana)** | `welcome.html`, `favorites.html` |
| `bow-yellow.png` | `static/assets/stickers/bow-yellow.png` | Revelación de «Sorpréndeme con un recuerdo» | **Disponible (Nano Banana)** | `surprise.html` |
| `camera-vintage.png` | `static/assets/stickers/camera-vintage.png` | Galería, subida de fotos, Polaroid sin foto y estado vacío del muro | **Disponible (Nano Banana)** | `gallery.html`, `form.html`, `memory_card.html`, `feed.html`, `welcome.html` |
| `envelope-love.png` | `static/assets/stickers/envelope-love.png` | Comentarios, portada vacía, muro, sorpresa sin foto y página 403 | **Disponible (Nano Banana)** | `memory_detail.html`, `welcome.html`, `feed.html`, `surprise.html`, `errors/403.html` |
| `paper-plane.png` | `static/assets/stickers/paper-plane.png` | Modal compartir/QR, pantalla `/offline`, búsqueda vacía y página 404 | **Disponible (Nano Banana)** | `modals.html`, `offline.html`, `feed.html`, `errors/404.html` |
| `sparkle-set.png` | `static/assets/stickers/sparkle-set.png` | Portada y encabezado de «Sorpréndeme» | **Disponible (Nano Banana)** | `welcome.html`, `surprise.html` |
| `leaf-sprig.png` | `static/assets/stickers/leaf-sprig.png` | Acento botánico en encabezado de Línea del tiempo | **Disponible (Canva + QA alfa)** | `timeline.html` |

---

## 3. Fondos y Texturas (`static/assets/backgrounds/` y `static/assets/textures/`)

| Recurso | Ruta | Sección / Uso en la web | Estado | Integración |
|---|---|---|---|---|
| `paper-main.webp` | `static/assets/backgrounds/paper-main.webp` | Fondo general escritorio 16:9 con marco floral acuarela (`body`) | **Disponible (Nano Banana Fase 4)** | `base.css` (`--background-paper`) |
| `paper-main-mobile.webp` | `static/assets/backgrounds/paper-main-mobile.webp` | Fondo general móvil Android 9:16 con marco floral adaptado (`body`) | **Disponible (Nano Banana Fase 4)** | `base.css` (`--background-paper-mobile`) |
| `paper-butter.webp` | `static/assets/backgrounds/paper-butter.webp` | Superficies destacadas y popover de sonido | **Disponible (Nano Banana Fase 4)** | `base.css`, `book.css` (`--background-butter`) |
| `paper-pink.webp` | `static/assets/backgrounds/paper-pink.webp` | Banner de Favoritos personales y avisos cálidos | **Disponible (Nano Banana Fase 4)** | `base.css` (`--background-pink`) |
| `paper-lavender.webp` | `static/assets/backgrounds/paper-lavender.webp` | Tarjeta de «Sorpréndeme» | **Disponible (Nano Banana Fase 4)** | `base.css` (`--background-lavender`) |
| `paper-gingham.webp` | `static/assets/backgrounds/paper-gingham.webp` | Textura vichy en cabecera superior | **Disponible (Pillow/NumPy)** | `layout.css` (`--background-gingham`) |
| `torn-paper-edge.png` | `static/assets/textures/torn-paper-edge.png` | Divisores horizontales rasgados (`.scrapbook-divider`) | **Disponible (Pillow/NumPy)** | `base.css` |
| `paper-grain.webp` | `static/assets/textures/paper-grain.webp` | Grano fino multiplicado global sobre toda la interfaz | **Disponible (Pillow/NumPy)** | `base.css` (`body::after`) |
| `paper-folded.webp` | `static/assets/textures/paper-folded.webp` | Papel del libro de doble página y caras 3D del Page Curl | **Disponible (Pillow/NumPy)** | `book.css`, `base.css` |

---

## 4. Marcos y Decoraciones (`static/assets/frames/` y `static/assets/decorations/`)

| Recurso | Ruta | Sección / Uso en la web | Estado | Integración |
|---|---|---|---|---|
| `frame-polaroid-classic.png` | `static/assets/frames/frame-polaroid-classic.png` | Fotografías Polaroid estilo marfil | **Disponible (Pillow/NumPy)** | `components.css` |
| `frame-polaroid-butter.png` | `static/assets/frames/frame-polaroid-butter.png` | Polaroid de portada y recuerdos estilo mantequilla | **Disponible (Pillow/NumPy)** | `pages.css`, `components.css` |
| `frame-polaroid-pink.png` | `static/assets/frames/frame-polaroid-pink.png` | Collage de portada, Sorpréndeme y recuerdos estilo rosa | **Disponible (Pillow/NumPy)** | `book.css`, `components.css` |
| `washi-tape-yellow.png` | `static/assets/decorations/washi-tape-yellow.png` | Fijación en Polaroids, portada, galería y Sorpréndeme | **Disponible (Pillow/NumPy)** | `components.css`, `book.css` |
| `washi-tape-pink.png` | `static/assets/decorations/washi-tape-pink.png` | Fijación en detalle, login, galería, tarjetas y Polaroids ambientales | **Disponible (Nano Banana Fase 4)** | `components.css`, `book.css` |
| `washi-tape-sage.png` | `static/assets/decorations/washi-tape-sage.png` | Fijación en QR, línea del tiempo, galería y muro | **Disponible (Pillow/NumPy)** | `components.css`, `book.css` |
| `label-paper-blank.png` | `static/assets/decorations/label-paper-blank.png` | Etiqueta de fecha rasgada en tarjetas, detalle y contadores | **Disponible (Pillow/NumPy)** | `components.css`, `feed.html`, `memory_detail.html`, `gallery.html` |
| `label-butter-blank.png` | `static/assets/decorations/label-butter-blank.png` | Etiqueta mantequilla en portada, línea del tiempo y Sorpréndeme | **Disponible (Pillow/NumPy)** | `welcome.html`, `timeline.html`, `surprise.html` |
| `stamp-heart.png` | `static/assets/decorations/stamp-heart.png` | Sello postal corazón en portada, detalle, favoritos, galería, sorpresa, QR y login | **Disponible (Nano Banana Fase 4)** | `welcome.html`, `memory_detail.html`, `favorites.html`, `gallery.html`, `surprise.html`, `share.html`, `login.html` |
| `stamp-flower.png` | `static/assets/decorations/stamp-flower.png` | Sello postal margarita en muro, línea del tiempo, galería, favoritos y cuenta | **Disponible (Nano Banana Fase 4)** | `feed.html`, `timeline.html`, `gallery.html`, `favorites.html`, `account.html` |
| `cat-sleeping.png` | `static/assets/decorations/cat-sleeping.png` | Gatito durmiendo en pie de página global | **Disponible (Canva + QA alfa)** | `base.html` |
| `cat-peeking.png` | `static/assets/decorations/cat-peeking.png` | Gatito asomándose en login y formulario de recuerdos | **Disponible (Canva + QA alfa)** | `auth/login.html`, `memories/form.html` |
| `flowers-corner.png` | `static/assets/decorations/flowers-corner.png` | Esquina floral superior izquierda en portada y QR | **Disponible (Canva + QA alfa)** | `welcome.html`, `share.html` |
| `heart-doodle.png` | `static/assets/decorations/heart-doodle.png` | Micro-acento en portada, tarjetas y motivo personal | **Disponible (Pillow/NumPy)** | `welcome.html`, `memory_detail.html`, `memory_card.html` |
| `arrow-doodle.png` | `static/assets/decorations/arrow-doodle.png` | Señalización editorial hacia la Polaroid en portada | **Disponible (Pillow/NumPy)** | `welcome.html` |
| `dotted-trail.png` | `static/assets/decorations/dotted-trail.png` | Conector punteado en portada, línea del tiempo y `/offline` | **Disponible (Pillow/NumPy)** | `welcome.html`, `timeline.html`, `offline.html` |
| `tiny-sparkles.png` | `static/assets/decorations/tiny-sparkles.png` | Destellos en portada y tarjetas del muro | **Disponible (Pillow/NumPy)** | `welcome.html`, `memory_card.html` |
| `friendship-ribbon.png` | `static/assets/decorations/friendship-ribbon.png` | Listón artesanal en capítulos de portada, línea del tiempo y favoritos | **Disponible (Nano Banana Fase 4)** | `welcome.html`, `timeline.html`, `favorites.html` |

---

## 5. Iconografía, Ornamentos SVG, Tipografías Locales, Audio y PWA

| Recurso | Ruta | Sección / Uso | Estado | Notas |
|---|---|---|---|---|
| `icons-style-reference.png` | `static/assets/icons/icons-style-reference.png` | Guía visual para `components/icons.html` | **Disponible (solo referencia)** | No se carga en producción |
| `sketch_divider`, `corner_bracket` | `app/templates/components/ornaments.html` | Divisores y esquinas dibujadas a mano en hojas del libro | **Disponible (SVG artesanal)** | Integrado en portada y todas las páginas dobles |
| `fonts.css` + `font-01..14.woff2` | `static/fonts/` | Tipografía global (`Caveat`, `Patrick Hand`, `Lora`) | **Disponible (SIL OFL local)** | 100 % offline y consistente en Android Chrome |
| Iconos PWA (`icon-192..512`, `favicon.ico`) | `static/pwa/` | Instalación PWA y pestaña del navegador | **Disponible** | Derivados de `logo-symbol.png` |
| `denis-pavlov-music-adventure-inspiring-uplifting-motivational-travel-music-654389.mp3` | `Music/` | Reproductor musical fijo arriba a la izquierda | **Disponible (audio real)** | Servido en `/media/music/<archivo>` con soporte HTTP Range `206` |
| `page-flip.mp3` (recortado `0–1.488 s`) | `static/assets/sfx/page-flip.mp3` | Sonido real de pasar página sincronizado con el Page Flip | **Disponible (recorte real de `Music/freesound_community-rustling-paper-46380.mp3`)** | 62 frames CBR 160 kbps / 24 kHz (`29.1 KB`), sin bucle, corte estricto `<= 1.5 s` en `sfx.js`; original intacto en `Music/` |
