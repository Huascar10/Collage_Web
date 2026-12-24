# ASSET MANIFEST — Proyecto «Nuestra Historia»

Inventario oficial y actualizado de los **41 recursos gráficos** definidos para la identidad visual **Hand-Drawn Scrapbook** de *Nuestra Historia*.

- **Última actualización:** 2026-12-23 (Fase 4)
- **Directorio raíz de assets:** `static/assets/`
- **Resumen de estado:** **42 / 42 recursos gráficos completados e integrados** (**0 pendientes**) + **1 efecto sonoro real recortado (`0–1.488 s`)**
  - 14 originales verificados de Nano Banana (conservados intactos)
  - 9 recursos ilustrados/renovados con Nano Banana en Fase 4 (`paper-main.webp`, `paper-main-mobile.webp`, `paper-butter.webp`, `paper-pink.webp`, `paper-lavender.webp`, `stamp-heart.png`, `stamp-flower.png`, `friendship-ribbon.png`, `washi-tape-pink.png`)
  - 15 artesanales de papelería/marcos/cintas/trazos (Pillow + NumPy, conservando ventanas Polaroid exactas)
  - 4 ilustraciones complejas (Canva + recorte alfa QA: `cat-sleeping`, `cat-peeking`, `flowers-corner`, `leaf-sprig`)
- **Complementos vectoriales, tipográficos y sonoros:** ornamentos SVG dibujados a mano (`app/templates/components/ornaments.html`), iconos SVG (`app/templates/components/icons.html`), 14 archivos tipográficos locales `.woff2` SIL OFL en `static/fonts/` y `static/assets/sfx/page-flip.mp3` (recorte lossless de los primeros `1.488 s` de `Music/freesound_community-rustling-paper-46380.mp3`).

---

## 1. Branding e Identidad (`static/assets/branding/`)

| # | Recurso | Ruta completa | Dimensiones | Formato | Peso | Método | Estado e integración |
|---|---|---|---|---|---|---|---|
| 1 | `cover-social.webp` | `static/assets/branding/cover-social.webp` | 1200×630 px | WebP (RGB) | 100.2 KB (102,576 B) | Nano Banana (original) | **Completado · Integrado** (`og:image`, Twitter Card, `/compartir`) |
| 2 | `logo-symbol.png` | `static/assets/branding/logo-symbol.png` | 1024×1024 px | PNG (RGBA) | 468.9 KB (480,127 B) | Nano Banana (original) | **Completado · Integrado** (cabecera, portada, login, contraportadas 3D, base PWA) |

---

## 2. Stickers e Ilustraciones (`static/assets/stickers/`)

| # | Recurso | Ruta completa | Dimensiones | Formato | Peso | Método | Estado e integración |
|---|---|---|---|---|---|---|---|
| 3 | `heart-butter.png` | `static/assets/stickers/heart-butter.png` | 1024×1024 px | PNG (RGBA) | 429.8 KB (440,090 B) | Nano Banana (original) | **Completado · Integrado** (`welcome.html`, `favorites.html`) |
| 4 | `heart-pink.png` | `static/assets/stickers/heart-pink.png` | 1024×1024 px | PNG (RGBA) | 339.8 KB (347,938 B) | Nano Banana (original) | **Completado · Integrado** (`memory_detail.html`, `favorites.html`) |
| 5 | `flower-daisy.png` | `static/assets/stickers/flower-daisy.png` | 1024×1024 px | PNG (RGBA) | 611.7 KB (626,384 B) | Nano Banana (original) | **Completado · Integrado** (`welcome.html`, `errors/429.html`) |
| 6 | `flower-bouquet.png` | `static/assets/stickers/flower-bouquet.png` | 1024×1024 px | PNG (RGBA) | 345.6 KB (353,847 B) | Nano Banana (original) | **Completado · Integrado** (`base.html`, `timeline.html`) |
| 7 | `butterfly-yellow.png` | `static/assets/stickers/butterfly-yellow.png` | 1024×1024 px | PNG (RGBA) | 380.5 KB (389,655 B) | Nano Banana (original) | **Completado · Integrado** (`welcome.html`, `timeline.html`, `errors/500.html`) |
| 8 | `star-yellow.png` | `static/assets/stickers/star-yellow.png` | 1024×1024 px | PNG (RGBA) | 280.1 KB (286,780 B) | Nano Banana (original) | **Completado · Integrado** (`welcome.html`, `favorites.html`) |
| 9 | `bow-yellow.png` | `static/assets/stickers/bow-yellow.png` | 1024×1024 px | PNG (RGBA) | 426.9 KB (437,139 B) | Nano Banana (original) | **Completado · Integrado** (`surprise.html`) |
| 10 | `camera-vintage.png` | `static/assets/stickers/camera-vintage.png` | 1024×1024 px | PNG (RGBA) | 423.7 KB (433,824 B) | Nano Banana (original) | **Completado · Integrado** (`gallery.html`, `form.html`, `memory_card.html`, `feed.html`, `welcome.html`) |
| 11 | `envelope-love.png` | `static/assets/stickers/envelope-love.png` | 1024×1024 px | PNG (RGBA) | 429.9 KB (440,195 B) | Nano Banana (original) | **Completado · Integrado** (`memory_detail.html`, `welcome.html`, `feed.html`, `surprise.html`, `errors/403.html`) |
| 12 | `paper-plane.png` | `static/assets/stickers/paper-plane.png` | 1024×1024 px | PNG (RGBA) | 319.0 KB (326,632 B) | Nano Banana (original) | **Completado · Integrado** (`modals.html`, `offline.html`, `feed.html`, `errors/404.html`) |
| 13 | `leaf-sprig.png` | `static/assets/stickers/leaf-sprig.png` | 1024×1024 px | PNG (RGBA) | 262.3 KB (268,549 B) | Canva + recorte alfa QA | **Completado · Integrado** (`timeline.html`) |
| 14 | `sparkle-set.png` | `static/assets/stickers/sparkle-set.png` | 1024×1024 px | PNG (RGBA) | 130.7 KB (133,818 B) | Nano Banana (original) | **Completado · Integrado** (`welcome.html`, `surprise.html`) |

---

## 3. Fondos de Papel (`static/assets/backgrounds/`)

| # | Recurso | Ruta completa | Dimensiones | Formato | Peso | Método | Estado e integración |
|---|---|---|---|---|---|---|---|
| 15 | `paper-main.webp` | `static/assets/backgrounds/paper-main.webp` | 1920×1080 px | WebP (RGB) | 126.1 KB (129,082 B) | **Nano Banana (Fase 4)** | **Completado · Integrado** (fondo principal escritorio 16:9 con marco floral acuarela) |
| 15b | `paper-main-mobile.webp` | `static/assets/backgrounds/paper-main-mobile.webp` | 1080×1920 px | WebP (RGB) | 99.3 KB (101,688 B) | **Nano Banana (Fase 4)** | **Completado · Integrado** (fondo principal vertical 9:16 para móvil Android sin recorte) |
| 16 | `paper-butter.webp` | `static/assets/backgrounds/paper-butter.webp` | 1920×1080 px | WebP (RGB) | 108.2 KB (110,796 B) | **Nano Banana (Fase 4)** | **Completado · Integrado** (`.paper-surface--butter`, `.sound-dock__popover`) |
| 17 | `paper-pink.webp` | `static/assets/backgrounds/paper-pink.webp` | 1920×1080 px | WebP (RGB) | 113.6 KB (116,348 B) | **Nano Banana (Fase 4)** | **Completado · Integrado** (`.paper-surface--pink`) |
| 18 | `paper-lavender.webp` | `static/assets/backgrounds/paper-lavender.webp` | 1920×1080 px | WebP (RGB) | 114.6 KB (117,370 B) | **Nano Banana (Fase 4)** | **Completado · Integrado** (`.paper-surface--lavender` en Sorpréndeme) |
| 19 | `paper-gingham.webp` | `static/assets/backgrounds/paper-gingham.webp` | 1024×1024 px | WebP (RGB) | 8.1 KB (8,314 B) | Procedural Python (Pillow/NumPy) | **Completado · Integrado** (`.site-header`) |

---

## 4. Texturas de Papel (`static/assets/textures/`)

| # | Recurso | Ruta completa | Dimensiones | Formato | Peso | Método | Estado e integración |
|---|---|---|---|---|---|---|---|
| 20 | `torn-paper-edge.png` | `static/assets/textures/torn-paper-edge.png` | 1920×180 px | PNG (RGBA) | 162.6 KB (166,515 B) | Procedural Python (Pillow/NumPy) | **Completado · Integrado** (`.scrapbook-divider`) |
| 21 | `paper-grain.webp` | `static/assets/textures/paper-grain.webp` | 1024×1024 px | WebP (RGB) | 4.6 KB (4,700 B) | Procedural Python (Pillow/NumPy) | **Completado · Integrado** (`body::after` con `mix-blend-mode: multiply`) |
| 22 | `paper-folded.webp` | `static/assets/textures/paper-folded.webp` | 1920×1080 px | WebP (RGB) | 8.9 KB (9,152 B) | Procedural Python (Pillow/NumPy) | **Completado · Integrado** (hojas del libro `.book-page-sheet`, `.curl-face`, `.paper-surface--folded`) |

---

## 5. Marcos para Fotografías (`static/assets/frames/`)

Todos los marcos poseen exterior y ventana central **100 % transparentes** (`alpha = 0`), sin fotografías ficticias.

| # | Recurso | Ruta completa | Dimensiones | Formato | Peso | Método | Estado e integración |
|---|---|---|---|---|---|---|---|
| 23 | `frame-polaroid-classic.png` | `static/assets/frames/frame-polaroid-classic.png` | 1200×1400 px | PNG (RGBA) | 260.4 KB (266,646 B) | Procedural Python (Pillow/NumPy) | **Completado · Integrado** (`.polaroid-frame--classic`) |
| 24 | `frame-polaroid-butter.png` | `static/assets/frames/frame-polaroid-butter.png` | 1200×1400 px | PNG (RGBA) | 300.2 KB (307,437 B) | Procedural Python (Pillow/NumPy) | **Completado · Integrado** (`.polaroid-frame--butter`, portada) |
| 25 | `frame-polaroid-pink.png` | `static/assets/frames/frame-polaroid-pink.png` | 1200×1400 px | PNG (RGBA) | 271.5 KB (277,967 B) | Procedural Python (Pillow/NumPy) | **Completado · Integrado** (`.polaroid-frame--pink`, collage portada, Sorpréndeme) |

---

## 6. Decoraciones de Scrapbook (`static/assets/decorations/`)

| # | Recurso | Ruta completa | Dimensiones | Formato | Peso | Método | Estado e integración |
|---|---|---|---|---|---|---|---|
| 26 | `washi-tape-yellow.png` | `static/assets/decorations/washi-tape-yellow.png` | 1024×320 px | PNG (RGBA) | 87.6 KB (89,719 B) | Procedural Python (Pillow/NumPy) | **Completado · Integrado** (`.washi-tape--yellow`, `.gallery-tile__tape--yellow`) |
| 27 | `washi-tape-pink.png` | `static/assets/decorations/washi-tape-pink.png` | 1024×320 px | PNG (RGBA) | 233.0 KB (238,613 B) | **Nano Banana (Fase 4 + QA alfa)** | **Completado · Integrado** (`.washi-tape--pink`, `.gallery-tile__tape--pink`, Polaroids ambientales) |
| 28 | `washi-tape-sage.png` | `static/assets/decorations/washi-tape-sage.png` | 1024×320 px | PNG (RGBA) | 106.3 KB (108,868 B) | Procedural Python (Pillow/NumPy) | **Completado · Integrado** (`.washi-tape--sage`, `.gallery-tile__tape--sage`) |
| 29 | `label-paper-blank.png` | `static/assets/decorations/label-paper-blank.png` | 1024×380 px | PNG (RGBA) | 202.5 KB (207,408 B) | Procedural Python (Pillow/NumPy) | **Completado · Integrado** (`.paper-label` en fechas y encabezados) |
| 30 | `label-butter-blank.png` | `static/assets/decorations/label-butter-blank.png` | 1024×380 px | PNG (RGBA) | 138.9 KB (142,217 B) | Procedural Python (Pillow/NumPy) | **Completado · Integrado** (`.butter-label` en portada, historia y Sorpréndeme) |
| 31 | `stamp-heart.png` | `static/assets/decorations/stamp-heart.png` | 1024×1024 px | PNG (RGBA) | 994.9 KB (1,018,728 B) | **Nano Banana (Fase 4 + QA alfa)** | **Completado · Integrado** (`welcome.html`, `memory_detail.html`, `favorites.html`, `surprise.html`, `share.html`, `gallery.html`, `login.html`) |
| 32 | `stamp-flower.png` | `static/assets/decorations/stamp-flower.png` | 1024×1024 px | PNG (RGBA) | 911.3 KB (933,133 B) | **Nano Banana (Fase 4 + QA alfa)** | **Completado · Integrado** (`feed.html`, `timeline.html`, `gallery.html`, `favorites.html`, `account.html`) |
| 33 | `cat-sleeping.png` | `static/assets/decorations/cat-sleeping.png` | 1024×1024 px | PNG (RGBA) | 589.0 KB (603,112 B) | Canva + recorte alfa QA | **Completado · Integrado** (`base.html` pie de página) |
| 34 | `cat-peeking.png` | `static/assets/decorations/cat-peeking.png` | 1024×1024 px | PNG (RGBA) | 688.2 KB (704,742 B) | Canva + recorte alfa QA | **Completado · Integrado** (`auth/login.html`, `memories/form.html`) |
| 35 | `flowers-corner.png` | `static/assets/decorations/flowers-corner.png` | 1024×1024 px | PNG (RGBA) | 466.3 KB (477,510 B) | Canva + recorte alfa QA | **Completado · Integrado** (`welcome.html`, `share.html`) |
| 36 | `heart-doodle.png` | `static/assets/decorations/heart-doodle.png` | 512×512 px | PNG (RGBA) | 4.2 KB (4,350 B) | Procedural Python (Pillow/NumPy) | **Completado · Integrado** (`welcome.html`, `memory_detail.html`, `memory_card.html`) |
| 37 | `arrow-doodle.png` | `static/assets/decorations/arrow-doodle.png` | 512×512 px | PNG (RGBA) | 2.1 KB (2,187 B) | Procedural Python (Pillow/NumPy) | **Completado · Integrado** (`welcome.html`) |
| 38 | `dotted-trail.png` | `static/assets/decorations/dotted-trail.png` | 1024×360 px | PNG (RGBA) | 2.8 KB (2,879 B) | Procedural Python (Pillow/NumPy) | **Completado · Integrado** (`welcome.html`, `timeline.html`, `offline.html`) |
| 39 | `tiny-sparkles.png` | `static/assets/decorations/tiny-sparkles.png` | 512×512 px | PNG (RGBA) | 3.8 KB (3,898 B) | Procedural Python (Pillow/NumPy) | **Completado · Integrado** (`welcome.html`, `memory_card.html`) |
| 40 | `friendship-ribbon.png` | `static/assets/decorations/friendship-ribbon.png` | 1024×320 px | PNG (RGBA) | 338.1 KB (346,214 B) | **Nano Banana (Fase 4 + QA alfa)** | **Completado · Integrado** (`.ribbon-heading` en portada, historia y favoritos) |

---

## 7. Referencia de Iconografía (`static/assets/icons/`)

| # | Recurso | Ruta completa | Dimensiones | Formato | Peso | Método | Estado e integración |
|---|---|---|---|---|---|---|---|
| 41 | `icons-style-reference.png` | `static/assets/icons/icons-style-reference.png` | 1152×864 px | PNG (RGB) | 970.4 KB (993,650 B) | Nano Banana (original) | **Completado · Solo guía visual** (vectorizado en `components/icons.html`; no se incrusta en producción) |
