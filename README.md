# Nuestra Historia

> *"Tres personas, cientos de recuerdos y una historia que sigue creciendo."*

**Nuestra Historia** es un álbum digital colaborativo tipo *scrapbook* diseñado como un diario personal interactivo para conservar recuerdos, fotografías, notas emotivas, comentarios y hitos cronológicos compartidos entre tres mejores amigos.

---

## Tecnologías principales

- **Backend:** Python 3.14, Flask 3.1, SQLAlchemy 2.1, Flask-Migrate (Alembic), Flask-Login, Flask-WTF (CSRF), Pillow 13.
- **Base de datos:** SQLite para desarrollo local · **Neon PostgreSQL** para producción (`psycopg2-binary`).
- **Frontend:** HTML5 semántico (Jinja2), CSS modular (*Hand-Drawn Scrapbook*), JavaScript vanilla progresivo sin dependencias de pago.
- **PWA y modo offline:** Web App Manifest, Service Worker, IndexedDB y cola de sincronización *read-write* idempotente.
- **Despliegue preparado:** Render (`render.yaml`, Gunicorn) + almacenamiento externo S3-compatible + arquitectura lista para empaquetar APK Android con Capacitor (`capacitor.config.json`).

---

## Requisitos

- Python 3.12 o superior (probado en Python 3.14.7).
- `pip` actualizado.
- Opcional en producción: cuenta gratuita en Neon PostgreSQL, Render y almacenamiento de objetos compatible con S3 (ej. Cloudflare R2 o Backblaze B2).

---

## Instalación local

```powershell
# 1. (Opcional pero recomendado) Crear y activar entorno virtual
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Crear archivo de variables de entorno local
Copy-Item .env.example .env
```

Edita `.env` y define una clave fuerte en `SECRET_KEY` (por ejemplo ejecutando `python -c "import secrets; print(secrets.token_hex(32))"`).

---

## Inicialización de la base de datos

El proyecto incluye migraciones Alembic en `migrations/`. Para crear o actualizar las tablas en SQLite local (o en PostgreSQL cuando definas `DATABASE_URL`):

```powershell
flask --app run db upgrade
flask --app run seed-categories
```

Esto crea la base local en `instance/nuestra_historia.db` e inserta las 6 categorías iniciales del álbum.

---

## Creación segura del administrador principal

No existen contraseñas reales ni credenciales por defecto en el código fuente. Para crear la cuenta del administrador principal:

```powershell
flask --app run init-admin
```

El comando solicitará interactivamente usuario, nombre visible, correo opcional y contraseña (mínimo 8 caracteres). También acepta variables de entorno (`ADMIN_USERNAME`, `ADMIN_DISPLAY_NAME`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`) para automatizar despliegues sin exponer secretos en el repositorio.

Una vez iniciada la sesión como administrador, podrás crear las **2 cuentas privadas restantes** desde **Administración → Cuentas privadas** (máximo 3 cuentas privadas; no hay registro público).

---

## Ejecución local

```powershell
python run.py
```

Abre en tu navegador: `http://127.0.0.1:5000`

- **Visitantes (enlace / QR):** acceso público de solo lectura sin contraseña en `/`, `/recuerdos`, `/historia`, `/galeria`, `/favoritos`, `/sorprendeme`, `/compartir`.
- **Miembros y administrador:** inicio de sesión privado en `/iniciar-sesion`.

---

## Datos de demostración opcionales (fácilmente eliminables)

Por defecto el álbum inicia limpio, mostrando estados vacíos diseñados especialmente para la experiencia scrapbook. Si deseas probar filtros, comentarios, línea del tiempo y el botón *«Sorpréndeme»* con ejemplos claramente etiquetados como **`[DEMO]`** (sin inventar recuerdos ni fotos reales):

```powershell
# Insertar ejemplos claramente marcados (is_demo=True)
flask --app run seed-demo

# Eliminar todos los ejemplos sin tocar contenido real
flask --app run clear-demo
```

También pueden eliminarse con un clic desde **Administración → Ajustes**.

---

## Variables de entorno

Consulta `.env.example` para la lista completa:

| Variable | Uso | Local | Producción |
|---|---|---|---|
| `APP_ENV` / `FLASK_ENV` | Modo de configuración | `development` | `production` |
| `SECRET_KEY` | Firma de sesiones y CSRF | Aleatoria local | Generada en Render |
| `DATABASE_URL` | URI SQLAlchemy | Vacío (usa SQLite) | URI Neon PostgreSQL (`sslmode=require`) |
| `PUBLIC_BASE_URL` | Dominio canónico para OG/QR | Vacío (auto) | `https://tu-dominio.com` |
| `STORAGE_BACKEND` | Backend de fotografías | `local` | `s3` |
| `LOCAL_UPLOAD_DIR` | Carpeta local de fotos | `instance/uploads` | No usar en Render |
| `S3_*` | Credenciales bucket S3/R2 | Vacío | Bucket externo persistente |
| `SESSION_COOKIE_SECURE` | Cookies solo por HTTPS | `false` | `true` |
| `MAX_PHOTO_SIZE_MB` | Tamaño máx. por fotografía | `10` | `10` |

---

## Modo offline, PWA y futuras limitaciones a considerar

- La aplicación es instalable como PWA (`/manifest.webmanifest`, `/sw.js`, iconos derivados en `static/pwa/`).
- Guarda recuerdos descargados y fotografías consultadas en caché + IndexedDB (`NuestraHistoriaDB`).
- Permite redactar recuerdos **sin conexión** (incluyendo fotografías como `Blob` en IndexedDB) con un `client_operation_id` único para evitar duplicados al reconectar (`POST /api/v1/memories/sync`).
- Los elementos pendientes se muestran explícitamente como **«Pendiente de sincronizar»** y las fotos locales **nunca se borran** si falla la subida.
- **Limitaciones del almacenamiento offline en navegadores:** la cuota de IndexedDB/Cache Storage depende del navegador y del espacio libre del dispositivo (Android Chrome suele otorgar un porcentaje del disco disponible, pero puede limpiar cachés si el teléfono se queda sin almacenamiento o si el usuario borra los datos del sitio). Además, en iOS Safari el almacenamiento offline puede purgarse tras días sin abrir la PWA. Por eso se recomienda sincronizar al recuperar conexión.

### Preparación para Android APK (Capacitor)

El archivo `capacitor.config.json` deja lista la configuración base para envolver la misma aplicación web y API bajo una APK Android en una fase posterior, compartiendo las mismas cuentas, sesiones/API y base de datos.

---

## Navegación 3D tipo libro abierto (Page-Curl articulado) y gestos táctiles

La aplicación funciona como un **libro físico de recuerdos de doble página** sobre la arquitectura Flask existente ([book-navigator.js](static/js/book-navigator.js) y [book.css](static/css/book.css)):

- **Estructura física de doble página con volumen y relieve:** La portada (`/`) se presenta como cubierta frontal de tapa dura; al abrir el álbum (`>= 920 px`), el libro muestra tapas rígidas de encuadernación, bloques laterales de hojas apiladas, lomo central en valle sin línea negra dura y relieve óptico sutil sobre ambas páginas enfrentadas. En móviles (`< 920 px`) se adapta automáticamente a una hoja individual legible sin desbordamiento horizontal.
- **Curvatura real anclada al lomo (`1.36 s`):** El motor articula **12 franjas 3D no uniformes** ancladas estrictamente al eje vertical del lomo de `#bookPaperBlock` (sin `rotateZ` ni desprendimiento): las franjas finas junto al lomo forman la bisagra real mientras el resto de la hoja se curva, muestra su reverso sin efecto espejo con sombreado $C^0$ continuo y se asienta sobre el lado opuesto.
- **Fondo artístico y fotografías ambientales reales:** Fondo artesanal ilustrado con marco floral en acuarela (`paper-main.webp` en escritorio y `paper-main-mobile.webp` en móvil) acompañado por hasta 6 Polaroids ambientales desenfocadas de recuerdos **exclusivamente públicos y publicados** (2 en móvil), servidas en miniatura y sin capturar clics.
- **Sonido real de pasar hoja (`0–1.488 s`):** Usa únicamente los primeros `1.488 s` recortados (`static/assets/sfx/page-flip.mp3`, extraídos sin pérdida de `Music/freesound_community-rustling-paper-46380.mp3`, dejando el archivo original intacto y excluido del reproductor musical), reproducido una sola vez por giro sin bucle y con volumen independiente.
- **Bidireccional y protegido:** Avanzar o retroceder (incluidos los botones Atrás/Adelante del navegador y la barra de folio inferior) aplica el giro correspondiente y bloquea clics rápidos durante la animación para evitar conflictos de estado o sonidos superpuestos.
- **Gestos táctiles en Android/móvil:** Deslizar horizontalmente (`>= 74 px`, ángulo claramente horizontal) pasa a la página siguiente o anterior sin interferir con el scroll vertical, formularios, modales ni galerías.
- **Tipografía local sin dependencias externas:** Todas las fuentes (`Caveat`, `Patrick Hand`, `Lora`, licencia SIL OFL) se sirven localmente desde `static/fonts/` para verse de forma idéntica en escritorio, Android Chrome y modo offline.
- **Accesibilidad:** Respeta automáticamente `prefers-reduced-motion: reduce` manteniendo el cambio de página sin recarga y sin interrumpir la música.

### Cómo probar la experiencia móvil
- En escritorio: abre DevTools (`F12`), activa la barra de dispositivo móvil (*Toggle Device Toolbar*), elige un perfil Android (ej. `390×844` vertical y `844×390` horizontal) y prueba el deslizamiento táctil, el botón compacto de sonido arriba a la izquierda y el lightbox.
- En un teléfono Android en la misma red Wi-Fi: ejecuta `$env:HOST="0.0.0.0"; python run.py` y abre `http://<IP-de-tu-PC>:5000` en Android Chrome.

---

## Música del álbum (arriba a la izquierda) y sonido realista de papel

- **Reproductor compacto fijo:** Ubicado permanentemente en la esquina superior izquierda (`position: fixed; top: 12px; left: 12px;`) sin desplazarse al hacer scroll. Contraído es un botón circular pequeño con disco de vinilo; al pulsarlo despliega el panel con reproducción, progreso, volumen, silencio y controles del sonido de papel, cerrándose al pulsar fuera o con `Escape`.
- **Pista real detectada automáticamente:** El backend descubre archivos de audio reales (`.mp3`, `.ogg`, `.wav`, `.m4a`, `.webm`) en `Music/` (donde reside `denis-pavlov-music-adventure-inspiring-uplifting-motivational-travel-music-654389.mp3`, servido con HTTP Range `206` en `/media/music/<archivo>`) y en `static/assets/music/`.
- **Añadir más pistas:** Basta con copiar nuevos archivos `.mp3` en `Music/` o `static/assets/music/`; el reproductor ([music-player.js](static/js/music-player.js)) habilitará automáticamente los botones de pista anterior/siguiente.
- **Política de autoplay y persistencia:** La música **nunca** inicia automáticamente sin interacción; continúa sin reiniciarse ni duplicarse al pasar páginas. Incluye una casilla opcional (*«Reanudar música al primer toque»*) que respeta las políticas del navegador y recuerda si el usuario pausó explícitamente.
- **Sonido real de pasar hoja (`static/js/sfx.js`):** Reproduce el recorte limpio de `1.488 s` (`static/assets/sfx/page-flip.mp3`) mediante Web Audio API `AudioBuffer`, sincronizado con el inicio del giro, sin bucle, con límite estricto `<= 1.50 s`, encendido y volumen independientes de la música y cancelación inmediata ante clics rápidos.

---

## Pruebas automatizadas

```powershell
pytest -v
```

---

## Estructura del proyecto

```text
Collage Web/
├── app/
│   ├── __init__.py          # Fábrica Flask, cabeceras de seguridad, errores y contexto
│   ├── config.py            # Configuración dev / testing / production
│   ├── extensions.py        # db, migrate, login_manager, csrf
│   ├── cli.py               # init-admin, seed-categories, seed-demo, clear-demo
│   ├── auth/                # Decoradores server-side (member_required, admin_required)
│   ├── models/              # User, Memory, MemoryPhoto, Category, Tag, MemoryTag, Comment, Favorite, TimelineEvent, ActivityLog, SiteSetting
│   ├── routes/              # Blueprints: public, auth, memories, admin, api (v1)
│   ├── services/            # Lógica de negocio desacoplada y validación segura con Pillow
│   ├── storage/             # StorageBackend abstracto, LocalFilesystemStorage y S3CompatibleStorage
│   ├── utils/               # Detección automática de assets pendientes, fechas ES, QR SVG ISO-18004, validaciones
│   └── templates/           # Plantillas Jinja2 (public, memories, auth, admin, components, errors)
├── static/
│   ├── assets/              # Recursos gráficos verificados + carpetas listas para recursos pendientes y music/
│   ├── css/                 # tokens.css, base.css, layout.css, components.css, pages.css
│   ├── js/                  # app.js, memory-form.js, gallery.js, music-player.js, offline-db.js, sync-manager.js, pwa.js
│   ├── pwa/                 # Iconos PWA y favicon derivados de branding/logo-symbol.png
│   ├── manifest.webmanifest
│   └── sw.js
├── migrations/              # Migraciones Alembic (Flask-Migrate)
├── tests/                   # Suite pytest (seguridad, permisos, media, social, offline/PWA, QR)
├── capacitor.config.json
├── render.yaml
├── run.py
├── requirements.txt
├── README.md
├── DESIGN_SYSTEM.md
├── ASSET_USAGE_MAP.md
└── DEPLOYMENT_CHECKLIST.md
```
