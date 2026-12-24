# ASSET GENERATION REPORT — Proyecto «Nuestra Historia»

Informe técnico y de control de calidad de la fase de producción gráfica para **Nuestra Historia**.

- **Fecha del informe:** 2026-12-23
- **Motor de generación utilizado:** Nano Banana (`image-generator`)
- **Pipeline de post-procesado y QA:** Python 3.14 + Pillow 13.0.0 + NumPy 2.5.4 (recorte alfa con descontaminación de bordes, recorte/redimensionado Lanczos, codificación WebP, verificación de integridad, hashes SHA-256 y hojas de control visual).

---

## 1. Resumen cuantitativo

| Métrica | Cantidad | Porcentaje |
|---|---:|---:|
| **Total de recursos solicitados** | **41** | 100.0% |
| **Generados y verificados correctamente** | **14** | 34.1% |
| **Pendientes (bloqueados por cuota del modelo)** | **27** | 65.9% |
| **Archivos corruptos, vacíos o duplicados** | **0** | 0.0% |

### Desglose por categoría

| Carpeta | Solicitados | Verificados | Pendientes |
|---|---:|---:|---:|
| `static/assets/branding/` | 2 | 2 | 0 |
| `static/assets/icons/` | 1 | 1 | 0 |
| `static/assets/stickers/` | 12 | 11 | 1 |
| `static/assets/backgrounds/` | 5 | 0 | 5 |
| `static/assets/textures/` | 3 | 0 | 3 |
| `static/assets/frames/` | 3 | 0 | 3 |
| `static/assets/decorations/` | 15 | 0 | 15 |
| **Total** | **41** | **14** | **27** |

---

## 2. Problemas encontrados

### 2.1 Agotamiento de cuota del generador Nano Banana (bloqueo principal)
- **Error exacto devuelto por Nano Banana:** `RESOURCE_EXHAUSTED` (HTTP 429): *"You have exhausted your capacity on this model. Your quota will reset after 4h57m43s."* (confirmado 36 segundos después mediante reintento individual con cuenta regresiva exacta: `4h57m7s`).
- **Momento del corte:** Tras completar 15 invocaciones exitosas de generación de imagen (los 3 activos iniciales de branding/iconos + 11 stickers, con un ajuste de tamaño en `heart-butter`), al intentar generar el sticker #12 (`leaf-sprig.png`).
- **Decisión de control de calidad:** En estricto cumplimiento de las reglas del proyecto (*«Utiliza el modelo de generación de imágenes Nano Banana»*, *«No sustituyas recursos individuales por una imagen combinada»*, *«Si un recurso no puede generarse correctamente, no inventes que se completó. Registra el problema y déjalo pendiente»*), **no se sintetizaron ilustraciones artificiales de relleno ni se recortaron partes de imágenes existentes**. Los 27 archivos restantes permanecen limpiamente registrados como `pendiente` para generarse con Nano Banana en cuanto se restablezca la cuota (~5 horas desde el corte).

### 2.2 Incidencias detectadas y corregidas durante el control de calidad visual
1. **Triángulos blancos residuales en uniones estrechas de `flower-bouquet.png`:** Al inspeccionar una ampliación al 100% sobre fondo oscuro de contraste, se detectaron pequeños huecos triangulares cerrados entre los tallos y la base de los pétalos que no alcanzaban el umbral inicial de blanco puro. Se ajustó la segmentación de huecos internos (`hole_min_val=230, hole_max_chroma=14, hole_min_area=3`) y se verificó visualmente su limpieza total sin afectar ningún pétalo ni hoja.
2. **Protección de brillos marfil en `flower-daisy.png`:** Al probar el umbral más permisivo anterior en `flower-daisy.png`, se detectó en el zoom de QA una perforación diminuta en el brillo marfil del pétalo superior izquierdo. Se revirtió inmediatamente a un umbral estricto de neutralidad (`hole_min_val=245, hole_max_chroma=5, hole_min_area=8`) y se confirmó en un nuevo zoom que todos los pétalos quedaron 100% opacos.
3. **Ojetes laterales de `camera-vintage.png`:** Se identificaron dos pequeños huecos internos en las anillas metálicas laterales de la correa; se aplicó un filtro espacial (`x < 260` o `x > 760`) para hacer transparentes ambos ojetes sin perforar el cristal blanco del flash ni los reflejos del lente.
4. **Relación de aspecto exacta de `cover-social.webp`:** Nano Banana produjo la portada en `1344×756` (16:9). Se realizó un recorte vertical centrado de 25 px arriba y 25 px abajo (`1344×706`) seguido de reescalado Lanczos a **1200×630 px** exactos, conservando íntegramente las flores de esquina, los marcos Polaroid y toda la tipografía sin deformación.

---

## 3. Control de transparencia y canal alfa

Todos los **12 recursos transparentes verificados** (`logo-symbol.png` y 11 stickers) fueron auditados automática y visualmente sobre dos superficies de control: tablero de ajedrez gris oscuro (para delatar halos blancos) y fondo crema oficial `#FEF4CD` (para simular la aplicación real).

| Asset | Modo | Esquinas `alpha=0` | % Transparente | % Semitransparente (AA) | Observación QA |
|---|---|---|---:|---:|---|
| `branding/logo-symbol.png` | RGBA | Sí | 83.48% | 1.96% | Corona floral y hueco central 100% transparentes; pétalos íntegros. |
| `stickers/heart-butter.png` | RGBA | Sí | 74.88% | 0.25% | Borde marrón cálido suave, sin halo. |
| `stickers/heart-pink.png` | RGBA | Sí | 81.00% | 0.22% | Borde limpio, detalles crema internos intactos. |
| `stickers/flower-daisy.png` | RGBA | Sí | 69.69% | 0.64% | Pétalos marfil 100% opacos; pequeñas hendiduras entre pétalos limpias. |
| `stickers/flower-bouquet.png` | RGBA | Sí | 87.90% | 0.96% | Huecos interiores entre tallos, hojas y lazo rosa completamente transparentes. |
| `stickers/butterfly-yellow.png` | RGBA | Sí | 83.29% | 0.36% | Antenas finas y contorno de alas íntegros, sin halo. |
| `stickers/star-yellow.png` | RGBA | Sí | 85.64% | 0.23% | Silueta limpia y centrada. |
| `stickers/bow-yellow.png` | RGBA | Sí | 79.03% | 0.39% | Pliegues y caídas de cinta con bordes limpios. |
| `stickers/camera-vintage.png` | RGBA | Sí | 79.90% | 0.22% | Anillas laterales recortadas; cuerpo, lente y flash 100% opacos. |
| `stickers/envelope-love.png` | RGBA | Sí | 73.98% | 0.25% | Sobresaliente definición en esquinas y sello de corazón. |
| `stickers/paper-plane.png` | RGBA | Sí | 84.14% | 0.24% | Puntas afiladas sin recortes ni halos. |
| `stickers/sparkle-set.png` | RGBA | Sí | 94.92% | 0.29% | Tres destellos independientes con bordes descontaminados. |

### Estrategia técnica preparada para la transparencia de los recursos pendientes
- **Marcos Polaroid (`frame-polaroid-classic.png`, `frame-polaroid-butter.png`, `frame-polaroid-pink.png`) y papeles sin contorno oscuro (`torn-paper-edge.png`, `label-paper-blank.png`, `label-butter-blank.png`, `washi-tape-*.png`):** Al ser elementos de papel marfil/crema sin contorno marrón cerrado, cuando se restablezca la cuota de Nano Banana se generarán sobre un **fondo plano uniforme azul pizarra oscuro (`#2D4F6C`) sin sombras**, tanto fuera del marco como dentro de la ventana fotográfica central de los Polaroid. Así el script de matting podrá extraer con precisión matemática tanto el exterior como la ventana interior transparente (`alpha = 0`) sin confundir nunca el marfil `#FFFCEF` con el fondo.

---

## 4. Imágenes que necesitan revisión manual

1. **`static/assets/branding/cover-social.webp`** — Revisar si la proporción y ubicación del marco Polaroid vacío de la derecha coincide con el espacio que desean reservar para insertar la fotografía real de los tres amigos.
2. **`static/assets/branding/logo-symbol.png`** — Validar si el nivel de detalle de la corona floral resulta suficientemente legible al reducirlo a 32×32 px (favicon); si se requiere máxima simplicidad a 16×16 px, se recomienda derivar un recorte centrado solo de los tres corazones entrelazados para el favicon pequeño manteniendo el emblema completo para cabecera y PWA/app icon.
3. **`static/assets/icons/icons-style-reference.png`** — Aprobar el grosor de línea y el estilo de los 15 iconos (especialmente el pequeño corazón amarillo en *Calendario* y el humo en *Inicio*) antes de vectorizarlos en SVG en una fase futura.
4. **Los 27 recursos marcados como `pendiente`** — Requerirán generación y revisión visual completa una vez restablecida la cuota de Nano Banana.

---

## 5. Verificación de identidad visual y posibles desviaciones

La auditoría programática de color y revisión visual sobre los 14 recursos verificados confirma **coherencia total con la dirección artística Hand-Drawn Scrapbook**:

- **Sustitución del negro por marrón cálido (`#795638`):** **0.000%** de píxeles negros puros (`R,G,B < 25`) en los 14 archivos verificados.
- **Ausencia de colores neón o saturación agresiva:** Entre **0.000% y 0.107%** de píxeles con saturación > 75% en toda la colección verificada.
- **Dominio de crema y amarillo mantequilla:** Todas las piezas respetan estrictamente `#FEF4CD`, `#F7E4A1`, `#FFFCEF`, `#EFD580`, `#F8D7DA`, `#B7C9A8` y `#795638`.
- **Ortografía y texto accidental:**
  - `cover-social.webp`: *"Nuestra Historia"* y *"Tres personas, cientos de recuerdos y una historia que sigue creciendo."* verificados letra por letra (cero erratas, tildes y puntuación exactas).
  - `icons-style-reference.png`: 15 de 15 etiquetas en español verificadas con tildes y `ñ` exactas (*Fotografía, Corazón, Música, Configuración, Añadir*).
  - `logo-symbol.png` y los 11 stickers: cero texto accidental, cero marcas de agua, cero recortes de bordes.
- **Anclas de continuidad para el lote pendiente:** Se conservan `nuestra_historia_emblem_1798069240562.jpg` y `nuestra_historia_og_cover_1798069234465.jpg` como imágenes de referencia directa para pasar a Nano Banana al generar los 27 recursos pendientes, asegurando continuidad exacta de trazo, acuarela y paleta.

---

## 6. Recomendaciones de optimización

1. **Entrega web en WebP con transparencia (opcional en fase frontend):** Los 12 PNG transparentes están optimizados con `optimize=True, compress_level=9` (entre 130 KB y 611 KB a 1024×1024 px). Para producción web (donde la mayoría de stickers se mostrarán entre 64 px y 256 px), se recomienda mantener estos PNG 1024×1024 como **archivos maestros** y servir variantes WebP con canal alfa (o `srcset` a 512 px / 256 px), reduciendo el peso transferido en torno a un 70–85% sin pérdida perceptible.
2. **Compresión sin pérdida adicional de PNG:** En futuras iteraciones puede aplicarse `oxipng` o `pngquant` (calidad 90–95) si se desea reducir el peso de los PNG maestros en disco sin alterar sus dimensiones 1024×1024.
3. **Exclusión de la lámina de iconos del bundle de producción:** `static/assets/icons/icons-style-reference.png` pesa 970.4 KB y es exclusivamente una referencia estética de diseño; no debe cargarse en el navegador del usuario final (los iconos reales serán SVG ligeros < 1 KB cada uno).
4. **Orden recomendado de reanudación tras restablecer la cuota de Nano Banana (~5 h):**
   - **Lote A (1 + 8 = 9 imágenes):** `leaf-sprig.png` + los 5 fondos (`backgrounds/*.webp`) + las 3 texturas (`textures/*`).
   - **Lote B (3 imágenes):** Los 3 marcos Polaroid (`frames/*.png`) sobre fondo azul pizarra plano para corte alfa exacto exterior e interior.
   - **Lote C (15 imágenes, en sublotes de 5):** Las 15 decoraciones de `decorations/*.png` usando el emblema y la portada como referencia visual.
