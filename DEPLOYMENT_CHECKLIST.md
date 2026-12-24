# DEPLOYMENT CHECKLIST — Nuestra Historia

Lista técnica de verificación para llevar **Nuestra Historia** a producción usando **Neon PostgreSQL**, **Render** (plan gratuito) y almacenamiento externo persistente de fotografías.

> **Importante:** No se han configurado credenciales de producción ni se ha modificado infraestructura externa. Ejecuta estos pasos cuando estés listo para desplegar.

---

## 1. Base de datos de producción (Neon PostgreSQL)

- [ ] Crear cuenta/proyecto gratuito en [Neon](https://neon.tech) eligiendo la región más cercana a los usuarios.
- [ ] Copiar la cadena de conexión PostgreSQL con SSL obligatorio (`?sslmode=require`).
- [ ] Confirmar que el prefijo sea `postgresql://` (la aplicación normaliza `postgres://` automáticamente si fuera necesario).
- [ ] Verificar desde la consola de Neon que el pooling / auto-suspend del plan gratuito funciona con `pool_pre_ping=True` (ya activado en `app/config.py`).

## 2. Almacenamiento externo de fotografías (Obligatorio antes de Render)

> **Advertencia crítica:** El sistema de archivos de Render es **efímero** (se reinicia en cada deploy o hibernación). **Nunca** uses `STORAGE_BACKEND=local` en Render para fotografías reales.

- [ ] Elegir un proveedor gratuito compatible con S3 (recomendados: **Cloudflare R2** — 10 GB gratis sin cargos de egreso, **Backblaze B2** o **Supabase Storage S3**).
- [ ] Crear un bucket privado (la entrega de imágenes pasa por `/media/photos/<id>` para respetar privacidad de borradores/recuerdos privados).
- [ ] Generar clave de acceso (`S3_ACCESS_KEY_ID` y `S3_SECRET_ACCESS_KEY`) con permisos mínimos solo sobre ese bucket.
- [ ] Añadir `boto3` a `requirements.txt` cuando actives `STORAGE_BACKEND=s3`.
- [ ] Probar subida, lectura de miniatura y eliminación contra el bucket antes de compartir el enlace.

## 3. Servicio web en Render

- [ ] Subir el repositorio a GitHub (`https://github.com/Huascar10/Collage_Web.git`) verificando que `.env` e `instance/` **no** estén incluidos (`.gitignore` ya los excluye).
- [ ] Crear un nuevo **Web Service** en Render (o importar `render.yaml`).
- [ ] Confirmar comando de build:
  ```bash
  pip install -r requirements.txt && flask --app run db upgrade && flask --app run seed-categories
  ```
- [ ] Confirmar comando de arranque:
  ```bash
  gunicorn run:app --bind 0.0.0.0:$PORT --workers 2 --threads 4 --timeout 120
  ```
- [ ] Verificar el endpoint de salud: `GET /api/v1/health` (debe responder `200 OK` y `"database": "connected"`).

## 4. Variables de entorno en Render

Configurar únicamente desde el panel seguro de Render (nunca en el repositorio):

- [ ] `APP_ENV=production`
- [ ] `FLASK_ENV=production`
- [ ] `SECRET_KEY` (clave criptográfica aleatoria de al menos 64 caracteres hexadecimales)
- [ ] `DATABASE_URL` (cadena de Neon PostgreSQL con `sslmode=require`)
- [ ] `SESSION_COOKIE_SECURE=true`
- [ ] `PUBLIC_BASE_URL` (URL definitiva con `https://`, sin barra final)
- [ ] `STORAGE_BACKEND=s3`
- [ ] `S3_BUCKET_NAME`, `S3_ENDPOINT_URL`, `S3_REGION`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`

## 5. Dominio, HTTPS y vista previa de WhatsApp

- [ ] Confirmar que el sitio responde únicamente sobre **HTTPS** (necesario para Service Worker, PWA instalable, Web Share API y cookies seguras).
- [ ] Configurar `PUBLIC_BASE_URL` con el dominio definitivo (ej. `https://nuestrahistoria.onrender.com` o dominio personalizado; si queda vacío en Render se toma `RENDER_EXTERNAL_URL` automáticamente).
- [ ] Verificar que `https://<tu-dominio>/static/assets/branding/cover-social.jpg` y `https://<tu-dominio>/og/cover.jpg` devuelven `200 OK`, `image/jpeg`, `1200×630` y peso `< 300 KB`.
- [ ] Probar compartir el enlace en WhatsApp (si cambiaste textos o imagen después de una prueba previa, recuerda que WhatsApp cachea la vista previa; añade `?v=2` temporalmente o revisa el hash `?v=` automático en `og:image`).
- [ ] Descargar e imprimir/compartir el código QR definitivo desde `/compartir` una vez activo el dominio final.

## 6. Migraciones y cuenta inicial de administrador

- [ ] Confirmar en los logs de deploy que `flask --app run db upgrade` y `flask --app run seed-categories` finalizaron sin errores.
- [ ] Ejecutar una única vez en la shell de Render (o localmente apuntando temporalmente a `DATABASE_URL` de Neon):
  ```bash
  flask --app run init-admin
  ```
- [ ] Iniciar sesión con la cuenta administradora en `/iniciar-sesion` y crear las **2 cuentas privadas de los amigos** desde **Administración → Cuentas privadas**.
- [ ] Confirmar que no existen datos de demostración activos (`flask --app run clear-demo`).

## 7. Comprobación de persistencia y seguridad post-despliegue

- [ ] Publicar un recuerdo de prueba con fotografía real.
- [ ] Reiniciar manualmente el servicio en Render y comprobar que el recuerdo (Neon) y la fotografía (bucket S3) siguen intactos.
- [ ] Crear un recuerdo en estado **borrador** con foto y confirmar desde una ventana incógnita que:
  - No aparece en `/recuerdos`, `/galeria`, `/historia` ni `/sorprendeme`.
  - Su URL `/media/photos/<id>` devuelve `404` a visitantes anónimos.
- [ ] Verificar que la app ofrece instalación PWA en Chrome Android y abre `/offline` al activar modo avión.

## 8. Copias de seguridad

- [ ] Configurar respaldos periódicos de Neon PostgreSQL (`pg_dump` mensual o snapshots/branching de Neon).
- [ ] Activar versionado o copia periódica del bucket de fotografías (R2/B2) para proteger los recuerdos originales ante borrados accidentales.

## 9. Fase futura: APK Android con Capacitor

- [ ] Instalar Node.js + `@capacitor/core`, `@capacitor/cli` y `@capacitor/android`.
- [ ] Actualizar `server.url` en `capacitor.config.json` con tu dominio HTTPS de producción.
- [ ] Ejecutar `npx cap sync android` y compilar la APK firmada en Android Studio. La APK reutilizará exactamente el mismo backend Flask, API `/api/v1/*`, cuentas privadas y almacenamiento.
