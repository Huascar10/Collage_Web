"""Pruebas completas de Open Graph, Twitter Cards y vista previa optimizada para WhatsApp."""
from datetime import date
from io import BytesIO
from pathlib import Path
import re

from PIL import Image
from werkzeug.datastructures import FileStorage

from app.extensions import db
from app.models import Memory, MemoryPhoto
from app.services.media_service import process_and_store_photo
from tests.conftest import login_as


def _extract_meta(html: str, attr_name: str, attr_val: str) -> str | None:
    pattern = rf'<meta\s+{attr_name}="{re.escape(attr_val)}"\s+content="([^"]*)"'
    match = re.search(pattern, html)
    return match.group(1) if match else None


def test_official_social_cover_meets_whatsapp_requirements(client):
    cover_jpg = Path("static/assets/branding/cover-social.jpg")
    assert cover_jpg.is_file(), "Debe existir static/assets/branding/cover-social.jpg"

    size_bytes = cover_jpg.stat().st_size
    assert 10_000 < size_bytes < 300_000, f"cover-social.jpg debe pesar < 300 KB para WhatsApp (actual: {size_bytes} B)"

    with Image.open(cover_jpg) as img:
        assert img.format == "JPEG"
        assert img.mode == "RGB"
        assert img.size == (1200, 630)
        assert not img.info.get("progressive", False), "Debe ser JPEG baseline para máxima compatibilidad en WhatsApp"

    # Endpoint canónico /og/cover.jpg responde 200 con image/jpeg y cabeceras públicas
    resp = client.get("/og/cover.jpg")
    assert resp.status_code == 200
    assert resp.mimetype == "image/jpeg"
    assert "public" in (resp.headers.get("Cache-Control") or "")
    assert len(resp.data) == size_bytes


def test_all_public_pages_emit_complete_open_graph_and_twitter_tags(client):
    routes = ("/", "/recuerdos", "/historia", "/galeria", "/favoritos", "/sorprendeme", "/compartir")
    for route in routes:
        resp = client.get(route)
        assert resp.status_code == 200, f"Ruta {route} falló"
        html = resp.get_data(as_text=True)

        assert 'prefix="og: https://ogp.me/ns#' in html
        assert '<link rel="canonical"' in html
        assert '<link rel="image_src"' in html

        og_title = _extract_meta(html, "property", "og:title")
        og_desc = _extract_meta(html, "property", "og:description")
        og_image = _extract_meta(html, "property", "og:image")
        og_url = _extract_meta(html, "property", "og:url")

        assert og_title and len(og_title) >= 5, f"og:title faltante en {route}"
        assert og_desc and len(og_desc) >= 15, f"og:description faltante en {route}"
        assert og_url and og_url.endswith(route), f"og:url inesperado en {route}: {og_url}"
        assert og_image and "cover-social.jpg?v=" in og_image, f"og:image debe usar cover-social.jpg versionado en {route}"
        assert _extract_meta(html, "property", "og:image:type") == "image/jpeg"
        assert _extract_meta(html, "property", "og:image:width") == "1200"
        assert _extract_meta(html, "property", "og:image:height") == "630"
        assert _extract_meta(html, "property", "og:image:alt")
        assert _extract_meta(html, "name", "twitter:card") == "summary_large_image"
        assert _extract_meta(html, "name", "twitter:image") == og_image


def test_https_canonical_and_secure_url_from_public_base_or_render_or_proxy(app, client, monkeypatch):
    # 1. PUBLIC_BASE_URL explícito -> genera https:// y og:image:secure_url
    app.config["PUBLIC_BASE_URL"] = "https://nuestrahistoria.example"
    try:
        html = client.get("/").get_data(as_text=True)
        assert _extract_meta(html, "property", "og:url") == "https://nuestrahistoria.example/"
        og_img = _extract_meta(html, "property", "og:image")
        assert og_img and og_img.startswith("https://nuestrahistoria.example/static/assets/branding/cover-social.jpg?v=")
        assert _extract_meta(html, "property", "og:image:secure_url") == og_img
    finally:
        app.config["PUBLIC_BASE_URL"] = ""

    # 2. Fallback automático a RENDER_EXTERNAL_URL en Render
    monkeypatch.setenv("RENDER_EXTERNAL_URL", "https://nuestra-historia.onrender.com/")
    html_render = client.get("/recuerdos").get_data(as_text=True)
    assert _extract_meta(html_render, "property", "og:url") == "https://nuestra-historia.onrender.com/recuerdos"
    assert (_extract_meta(html_render, "property", "og:image:secure_url") or "").startswith(
        "https://nuestra-historia.onrender.com/"
    )
    monkeypatch.delenv("RENDER_EXTERNAL_URL", raising=False)

    # 3. Cabecera X-Forwarded-Proto: https detrás de proxy inverso
    html_proxy = client.get("/", headers={"X-Forwarded-Proto": "https"}).get_data(as_text=True)
    assert (_extract_meta(html_proxy, "property", "og:url") or "").startswith("https://")
    assert (_extract_meta(html_proxy, "property", "og:image:secure_url") or "").startswith("https://")


def test_dynamic_memory_og_card_landscape_portrait_and_privacy_isolation(app, client, users):
    def _create_memory_with_photo(title: str, status: str, size: tuple[int, int], color: tuple[int, int, int]) -> int:
        mem = Memory(
            author_id=users["admin"],
            title=title,
            event_date=date(2026, 6, 15),
            description="Primera línea del recuerdo.\nSegunda línea con detalles muy especiales.",
            why_keep="Porque no queremos olvidarlo.",
            status=status,
        )
        db.session.add(mem)
        db.session.flush()

        buf = BytesIO()
        Image.new("RGB", size, color).save(buf, format="PNG")
        buf.seek(0)
        fs = FileStorage(stream=buf, filename="photo.png", content_type="image/png")
        meta = process_and_store_photo(fs, caption="Foto", frame_style="classic")
        db.session.add(MemoryPhoto(memory_id=mem.id, sort_order=0, **meta))
        db.session.commit()
        return mem.id

    with app.app_context():
        pub_landscape_id = _create_memory_with_photo("Atardecer en la playa", "published", (1600, 900), (242, 198, 134))
        pub_portrait_id = _create_memory_with_photo("Foto vertical especial", "published", (900, 1600), (183, 201, 168))
        draft_id = _create_memory_with_photo("Borrador secreto", "draft", (1000, 1000), (248, 215, 218))
        private_id = _create_memory_with_photo("Nota privada", "private", (1000, 1000), (239, 213, 128))

    # 1. Recuerdo publicado horizontal -> og:type=article + tarjeta dinámica 1200x630 JPEG < 300 KB
    detail_html = client.get(f"/recuerdos/{pub_landscape_id}").get_data(as_text=True)
    assert _extract_meta(detail_html, "property", "og:type") == "article"
    assert "Atardecer en la playa" in (_extract_meta(detail_html, "property", "og:title") or "")
    og_desc = _extract_meta(detail_html, "property", "og:description") or ""
    assert "\n" not in og_desc
    assert "15 de junio de 2026" in og_desc
    og_img = _extract_meta(detail_html, "property", "og:image") or ""
    assert f"/og/memory/{pub_landscape_id}.jpg?v=" in og_img

    for mid in (pub_landscape_id, pub_portrait_id):
        og_resp = client.get(f"/og/memory/{mid}.jpg")
        assert og_resp.status_code == 200
        assert og_resp.mimetype == "image/jpeg"
        assert len(og_resp.data) < 300_000, "Tarjeta OG dinámica debe pesar < 300 KB para WhatsApp"
        with Image.open(BytesIO(og_resp.data)) as card:
            assert card.format == "JPEG"
            assert card.mode == "RGB"
            assert card.size == (1200, 630)

    # 2. Privacidad: borradores y privados JAMÁS se exponen en /og/memory/<id>.jpg (ni anónimo ni logueado)
    assert client.get(f"/og/memory/{draft_id}.jpg").status_code == 404
    assert client.get(f"/og/memory/{private_id}.jpg").status_code == 404

    login_as(client, "admin_test", "AdminPassword123!")
    draft_resp = client.get(f"/recuerdos/{draft_id}")
    assert draft_resp.status_code == 200
    draft_html = draft_resp.get_data(as_text=True)
    assert _extract_meta(draft_html, "name", "robots") == "noindex, nofollow"
    assert f"/og/memory/{draft_id}.jpg" not in draft_html
    assert "cover-social.jpg" in (_extract_meta(draft_html, "property", "og:image") or "")
    assert client.get(f"/og/memory/{draft_id}.jpg").status_code == 404


def test_share_page_whatsapp_preview_and_robots_txt(client):
    share_html = client.get("/compartir").get_data(as_text=True)
    assert "wa-preview-stage" in share_html
    assert "https://wa.me/?text=" in share_html
    assert "cover-social.jpg" in share_html

    login_html = client.get("/iniciar-sesion").get_data(as_text=True)
    assert _extract_meta(login_html, "name", "robots") == "noindex, nofollow"

    robots = client.get("/robots.txt")
    assert robots.status_code == 200
    assert robots.mimetype == "text/plain"
    body = robots.get_data(as_text=True)
    assert "Allow: /og/" in body
    assert "Disallow: /admin/" in body
    assert "Disallow: /iniciar-sesion" in body
