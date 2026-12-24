# ASSET USAGE MAP — Nuestra Historia

Inventario actualizado de los **41 recursos gráficos oficiales** de *Nuestra Historia* (ver `ASSET_MANIFEST.md`), además de los iconos PWA derivados y las pistas de música ambiental previstas.

- **Resumen actual:** **39 recursos gráficos disponibles e integrados** (14 originales de Nano Banana + 21 artesanales de papelería/texturas/marcos/cintas con Pillow/NumPy + 4 ilustraciones complejas generadas con Canva y auditadas con recorte alfa) · **2 sellos postales pendientes** (`stamp-heart.png`, `stamp-flower.png`) para Nano Banana al reiniciarse la cuota · **3 pistas de música pendientes**.

---

## 1. Branding e Identidad (`static/assets/branding/`)

| Recurso | Ruta | Sección / Uso en la web | Estado | Integración |
|---|---|---|---|---|
| `logo-symbol.png` | `static/assets/branding/logo-symbol.png` | Cabecera, portada, login, banner PWA y fuente de iconos PWA | **Disponible (Nano Banana)** | Integrado en `base.html`, `welcome.html`, `login.html` |
| `cover-social.webp` | `static/assets/branding/cover-social.webp` | Metadatos Open Graph (`og:image`), Twitter Card y vista previa WhatsApp en `/compartir` | **Disponible (Nano Banana)** | Integrado en `base.html` y `public/share.html` |

---

## 2. Stickers e Ilustraciones (`static/assets/stickers/`)

| Recurso | Ruta | Sección / Uso en la web | Estado | Integración |
|---|---|---|---|---|
| `heart-butter.png` | `static/assets/stickers/heart-butter.png` | Estadísticas de portada y banner de Favoritos compartidos | **Disponible (Nano Banana)** | Integrado en `welcome.html` y `favorites.html` |
| `heart-pink.png` | `static/assets/stickers/heart-pink.png` | Bloque «¿Por qué guardamos este momento?» y Favoritos personales | **Disponible (Nano Banana)** | Integrado en `memory_detail.html` y `favorites.html` |
| `flower-daisy.png` | `static/assets/stickers/flower-daisy.png` | Ornamento esquina superior derecha de portada y página 429 | **Disponible (Nano Banana)** | Integrado en `welcome.html` y `errors/429.html` |
| `flower-bouquet.png` | `static/assets/stickers/flower-bouquet.png` | Pie de página global y estado vacío de Línea del tiempo | **Disponible (Nano Banana)** | Integrado en `base.html` y `timeline.html` |
| `butterfly-yellow.png` | `static/assets/stickers/butterfly-yellow.png` | Polaroid de portada, encabezado de Línea del tiempo y error 500 | **Disponible (Nano Banana)** | Integrado en `welcome.html`, `timeline.html`, `errors/500.html` |
| `star-yellow.png` | `static/assets/stickers/star-yellow.png` | Portada y sección Favoritos | **Disponible (Nano Banana)** | Integrado en `welcome.html` y `favorites.html` |
| `bow-yellow.png` | `static/assets/stickers/bow-yellow.png` | Revelación de «Sorpréndeme con un recuerdo» | **Disponible (Nano Banana)** | Integrado en `surprise.html` |
| `camera-vintage.png` | `static/assets/stickers/camera-vintage.png` | Galería, subida de fotos, Polaroid sin foto y estado vacío del muro | **Disponible (Nano Banana)** | Integrado en `gallery.html`, `form.html`, `memory_card.html`, `feed.html`, `welcome.html` |
| `envelope-love.png` | `static/assets/stickers/envelope-love.png` | Sección de comentarios, portada vacía y página 403 | **Disponible (Nano Banana)** | Integrado en `memory_detail.html`, `welcome.html`, `errors/403.html` |
| `paper-plane.png` | `static/assets/stickers/paper-plane.png` | Modal compartir/QR, pantalla `/offline`, búsqueda vacía y página 404 | **Disponible (Nano Banana)** | Integrado en `modals.html`, `offline.html`, `feed.html`, `errors/404.html` |
| `sparkle-set.png` | `static/assets/stickers/sparkle-set.png` | Portada y encabezado de «Sorpréndeme con un recuerdo» | **Disponible (Nano Banana)** | Integrado en `welcome.html` y `surprise.html` |
| `leaf-sprig.png` | `static/assets/stickers/leaf-sprig.png` | Acento botánico en encabezado de Línea del tiempo | **Disponible (Canva + recorte alfa QA)** | Integrado en `timeline.html` |

---

## 3. Fondos (`static/assets/backgrounds/`)

| Recurso | Ruta | Sección / Uso en la web | Estado | Integración |
|---|---|---|---|---|
| `paper-main.webp` | `static/assets/backgrounds/paper-main.webp` | Fondo general de toda la aplicación (`body`) | **Disponible (Artesanal Pillow/NumPy)** | Activo vía `--background-paper` y `has-asset-bg-paper-main` |
| `paper-butter.webp` | `static/assets/backgrounds/paper-butter.webp` | Bandas y tarjetas destacadas (`.paper-surface--butter`) | **Disponible (Artesanal Pillow/NumPy)** | Activo vía `--background-butter` |
| `paper-pink.webp` | `static/assets/backgrounds/paper-pink.webp` | Banner de Favoritos personales y avisos cálidos (`.paper-surface--pink`) | **Disponible (Artesanal Pillow/NumPy)** | Activo vía `--background-pink` |
| `paper-lavender.webp` | `static/assets/backgrounds/paper-lavender.webp` | Tarjeta de «Sorpréndeme» y vista `/offline` (`.paper-surface--lavender`) | **Disponible (Artesanal Pillow/NumPy)** | Activo vía `--background-lavender` |
| `paper-gingham.webp` | `static/assets/backgrounds/paper-gingham.webp` | Textura vichy sutil en cabecera superior (`.site-header`) | **Disponible (Artesanal Pillow/NumPy)** | Activo vía `--background-gingham` |

---

## 4. Texturas (`static/assets/textures/`)

| Recurso | Ruta | Sección / Uso en la web | Estado | Integración |
|---|---|---|---|---|
| `torn-paper-edge.png` | `static/assets/textures/torn-paper-edge.png` | Divisores horizontales entre secciones (`.scrapbook-divider`) | **Disponible (Artesanal Pillow/NumPy)** | Activo en portada, favoritos y cuenta |
| `paper-grain.webp` | `static/assets/textures/paper-grain.webp` | Superposición sutil de grano de papel (`mix-blend-mode: multiply`) | **Disponible (Artesanal Pillow/NumPy)** | Activo globalmente en `base.css` |
| `paper-folded.webp` | `static/assets/textures/paper-folded.webp` | Papel con pliegue suave en portada, detalle, timeline, login y modales | **Disponible (Artesanal Pillow/NumPy)** | Activo en `.paper-surface--folded` |

---

## 5. Marcos para Fotografías (`static/assets/frames/`)

| Recurso | Ruta | Sección / Uso en la web | Estado | Integración |
|---|---|---|---|---|
| `frame-polaroid-classic.png` | `static/assets/frames/frame-polaroid-classic.png` | Fotografías Polaroid estilo clásico (ventana central 100% transparente) | **Disponible (Artesanal Pillow/NumPy)** | Activo en tarjetas Polaroid del muro y detalle |
| `frame-polaroid-butter.png` | `static/assets/frames/frame-polaroid-butter.png` | Polaroid de portada y recuerdos destacados con detalle mantequilla | **Disponible (Artesanal Pillow/NumPy)** | Activo en `welcome.html` y tarjetas estilo `butter` |
| `frame-polaroid-pink.png` | `static/assets/frames/frame-polaroid-pink.png` | Polaroids con detalle rosa empolvado (recuerdos y Sorpréndeme) | **Disponible (Artesanal Pillow/NumPy)** | Activo en `surprise.html` y tarjetas estilo `pink` |

---

## 6. Decoraciones de Scrapbook (`static/assets/decorations/`)

| Recurso | Ruta | Sección / Uso en la web | Estado | Integración |
|---|---|---|---|---|
| `washi-tape-yellow.png` | `static/assets/decorations/washi-tape-yellow.png` | Fijación superior en Polaroids, portada, formulario y Sorpréndeme | **Disponible (Artesanal Pillow/NumPy)** | Activo en `.washi-tape--yellow` |
| `washi-tape-pink.png` | `static/assets/decorations/washi-tape-pink.png` | Fijación superior en detalle, login y tarjetas del muro | **Disponible (Artesanal Pillow/NumPy)** | Activo en `.washi-tape--pink` |
| `washi-tape-sage.png` | `static/assets/decorations/washi-tape-sage.png` | Fijación superior en página compartir/QR y tarjetas del muro | **Disponible (Artesanal Pillow/NumPy)** | Activo en `.washi-tape--sage` |
| `label-paper-blank.png` | `static/assets/decorations/label-paper-blank.png` | Etiqueta de fecha rasgada en detalle de recuerdo | **Disponible (Artesanal Pillow/NumPy)** | Activo en `.paper-label` (`memory_detail.html`) |
| `label-butter-blank.png` | `static/assets/decorations/label-butter-blank.png` | Etiqueta de fecha mantequilla en línea del tiempo y Sorpréndeme | **Disponible (Artesanal Pillow/NumPy)** | Activo en `.butter-label` (`timeline.html`, `surprise.html`) |
| `heart-doodle.png` | `static/assets/decorations/heart-doodle.png` | Micro-decoración junto a frase de bienvenida y bloque «¿Por qué guardamos?» | **Disponible (Artesanal Pillow/NumPy)** | Activo en `welcome.html` y `memory_detail.html` |
| `arrow-doodle.png` | `static/assets/decorations/arrow-doodle.png` | Señalización editorial hacia la Polaroid en portada | **Disponible (Artesanal Pillow/NumPy)** | Activo en `welcome.html` |
| `dotted-trail.png` | `static/assets/decorations/dotted-trail.png` | Conector punteado con mariposa en portada, línea del tiempo y `/offline` | **Disponible (Artesanal Pillow/NumPy)** | Activo en `welcome.html`, `timeline.html`, `offline.html` |
| `tiny-sparkles.png` | `static/assets/decorations/tiny-sparkles.png` | Destellos alrededor del título principal en portada | **Disponible (Artesanal Pillow/NumPy)** | Activo en `welcome.html` |
| `friendship-ribbon.png` | `static/assets/decorations/friendship-ribbon.png` | Listón decorativo para cabeceras de capítulos y favoritos compartidos | **Disponible (Artesanal Pillow/NumPy)** | Activo en `.ribbon-heading` (`welcome.html`, `favorites.html`) |
| `stamp-heart.png` | `static/assets/decorations/stamp-heart.png` | Sello postal decorativo en cartas | **Pendiente (Nano Banana)** | Variable CSS `--deco-stamp-heart` y clave `stamp_heart` listas |
| `stamp-flower.png` | `static/assets/decorations/stamp-flower.png` | Sello postal decorativo en línea del tiempo | **Pendiente (Nano Banana)** | Variable CSS `--deco-stamp-flower` y clave `stamp_flower` listas |
| `cat-sleeping.png` | `static/assets/decorations/cat-sleeping.png` | Detalle acogedor descansando en el pie de página global | **Disponible (Canva + recorte alfa QA)** | Integrado en `base.html` |
| `cat-peeking.png` | `static/assets/decorations/cat-peeking.png` | Gatito asomándose sobre la tarjeta de inicio de sesión y formulario de recuerdo | **Disponible (Canva + recorte alfa QA)** | Integrado en `auth/login.html` y `memories/form.html` |
| `flowers-corner.png` | `static/assets/decorations/flowers-corner.png` | Esquina floral superior izquierda en portada y tarjeta de QR | **Disponible (Canva + recorte alfa QA)** | Integrado en `welcome.html` y `share.html` |

---

## 7. Referencia de iconografía (`static/assets/icons/`)

| Recurso | Ruta | Sección / Uso en la web | Estado | Integración |
|---|---|---|---|---|
| `icons-style-reference.png` | `static/assets/icons/icons-style-reference.png` | Guía estética de referencia para los SVG (`components/icons.html`) | **Disponible (solo referencia)** | **No** se carga en producción; vectorizado en iconos SVG ligeros |

---

## 8. Derivados PWA y Música Ambiental

| Recurso | Ruta | Sección | Estado | Notas |
|---|---|---|---|---|
| `icon-192.png`, `icon-512.png`, `icon-maskable-512.png`, `apple-touch-icon.png`, `favicon.ico` | `static/pwa/` | Pestaña del navegador e instalación PWA | **Disponible** | Derivados mecánicamente de `static/assets/branding/logo-symbol.png` sobre `#FEF4CD` |
| `welcome.mp3`, `memories-01.mp3`, `memories-02.mp3` | `static/assets/music/` | Reproductor ambiental | **Pendiente** | Directorio creado vacío; el reproductor se activa automáticamente al añadir pistas reales |
