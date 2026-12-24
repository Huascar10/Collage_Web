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

## Música ambiental

El reproductor está integrado y respeta estrictamente las restricciones de *autoplay* del navegador (solo inicia tras interacción del usuario). Coloca tus pistas instrumentales originales en `static/assets/music/`:

- `welcome.mp3`
- `memories-01.mp3`
- `memories-02.mp3`

Mientras no existan archivos reales, el reproductor muestra discretamente *«Música ambiental: próximamente»* sin falsificar reproducción ni generar errores 404.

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
