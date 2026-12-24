"""Pruebas de Fase 2, 3 y 4: audio real desde Music/, SFX recortado 0-2s, libro anclado al lomo, ambientación segura y assets Nano Banana."""
import io
from datetime import date
from pathlib import Path

from PIL import Image
from werkzeug.datastructures import FileStorage


def test_real_music_discovery_excludes_sfx_and_streams_range(client):
    resp = client.get("/api/v1/music")
    assert resp.status_code == 200
    data = resp.get_json()

    assert data["available"] is True
    assert len(data["tracks"]) >= 1
    # El archivo de efecto de pasar hoja en Music/ NO debe aparecer como canción en el reproductor musical
    for track in data["tracks"]:
        assert "rustling-paper" not in track["filename"].lower()
        assert "page-flip" not in track["filename"].lower()

    track = data["tracks"][0]
    assert track["url"].startswith("/media/music/")

    full = client.get(track["url"])
    assert full.status_code == 200
    assert full.mimetype in ("audio/mpeg", "audio/mp3")

    partial = client.get(track["url"], headers={"Range": "bytes=0-1023"})
    assert partial.status_code == 206
    assert len(partial.data) == 1024


def test_trimmed_page_flip_sfx_0_to_2_seconds_and_original_intact(client):
    original = Path("Music/freesound_community-rustling-paper-46380.mp3")
    trimmed = Path("static/assets/sfx/page-flip.mp3")
    assert original.is_file() and original.stat().st_size == 129600, "El audio original en Music/ debe permanecer intacto"
    assert trimmed.is_file() and trimmed.stat().st_size == 29760, "El recorte debe tener exactamente 62 frames (1.488s = 29760 B)"

    resp = client.get("/api/v1/sfx")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["available"] is True
    assert data["effects"].get("page-flip") == "/static/assets/sfx/page-flip.mp3"

    audio_resp = client.get("/static/assets/sfx/page-flip.mp3")
    assert audio_resp.status_code == 200
    assert len(audio_resp.data) == 29760


def test_music_route_blocks_traversal_and_non_audio(client):
    assert client.get("/media/music/../run.py").status_code == 404
    assert client.get("/media/music/no-existe.mp3").status_code == 404
    assert client.get("/media/music/archivo.txt").status_code == 404


def test_book_physical_chassis_ambient_layer_and_top_left_sound_dock(client):
    cover_html = client.get("/").get_data(as_text=True)
    assert 'data-book-view="cover"' in cover_html
    assert 'id="bookStage"' in cover_html
    assert 'id="bookPaperBlock"' in cover_html
    assert 'id="ambientPhotosLayer"' in cover_html
    assert 'id="soundDockTrigger"' in cover_html
    assert 'id="soundDockPopover"' in cover_html
    assert 'id="sfxVolume"' in cover_html
    assert "/static/fonts/fonts.css" in cover_html
    assert "fonts.googleapis.com" not in cover_html

    for route in ("/recuerdos", "/historia", "/galeria", "/favoritos", "/sorprendeme", "/compartir", "/iniciar-sesion"):
        html = client.get(route).get_data(as_text=True)
        assert 'data-book-view="spread"' in html, f"{route} debe renderizar en modo spread"
        assert "data-book-left" in html, f"{route} debe tener página izquierda"
        assert "data-book-right" in html, f"{route} debe tener página derecha"
        assert 'id="bookPaperBlock"' in html
        assert "book-edge-stack--left" in html
        assert "book-spine-valley" in html
        assert 'id="ambientPhotosLayer"' in html
        assert 'id="albumPlayer"' in html
        assert 'id="ambientAudio"' in html
        assert "book-navigator.js" in html


def test_ambient_background_photos_strictly_public_only(app, client, users):
    """Seguridad Fase 4: las fotos ambientales SOLO incluyen recuerdos publicados; nunca borradores, privados ni eliminados."""
    from app.extensions import db
    from app.models import Memory, MemoryPhoto
    from app.services.media_service import process_and_store_photo

    def _make_photo(mem, color):
        buf = io.BytesIO()
        Image.new("RGB", (320, 240), color).save(buf, format="JPEG")
        buf.seek(0)
        fs = FileStorage(stream=buf, filename="test.jpg", content_type="image/jpeg")
        meta = process_and_store_photo(fs, caption="test", frame_style="classic")
        p = MemoryPhoto(memory_id=mem.id, sort_order=0, **meta)
        db.session.add(p)
        db.session.flush()
        return p

    with app.app_context():
        admin_id = users["admin"]
        pub_mem = Memory(author_id=admin_id, title="Recuerdo Público", event_date=date(2026, 5, 1), description="Visible", status="published")
        draft_mem = Memory(author_id=admin_id, title="Recuerdo Borrador", event_date=date(2026, 5, 2), description="Oculto", status="draft")
        priv_mem = Memory(author_id=admin_id, title="Recuerdo Privado", event_date=date(2026, 5, 3), description="Privado", status="private")
        del_mem = Memory(author_id=admin_id, title="Recuerdo Eliminado", event_date=date(2026, 5, 4), description="Borrado", status="published", is_deleted=True)
        db.session.add_all([pub_mem, draft_mem, priv_mem, del_mem])
        db.session.flush()

        p_pub = _make_photo(pub_mem, (247, 228, 161))
        p_draft = _make_photo(draft_mem, (248, 215, 218))
        p_priv = _make_photo(priv_mem, (183, 201, 168))
        p_del = _make_photo(del_mem, (239, 213, 128))
        db.session.commit()
        pub_id, draft_id, priv_id, del_id = p_pub.id, p_draft.id, p_priv.id, p_del.id

    # Visitante anónimo en /api/v1/ambient-photos y en el HTML de portada
    api_data = client.get("/api/v1/ambient-photos").get_json()
    returned_ids = {item["id"] for item in api_data["items"]}
    assert pub_id in returned_ids
    assert draft_id not in returned_ids
    assert priv_id not in returned_ids
    assert del_id not in returned_ids
    for item in api_data["items"]:
        assert item["thumb_url"].endswith("?variant=thumb")

    html = client.get("/").get_data(as_text=True)
    assert f'data-ambient-photo-id="{pub_id}"' in html
    assert f'data-ambient-photo-id="{draft_id}"' not in html
    assert f'data-ambient-photo-id="{priv_id}"' not in html
    assert f'data-ambient-photo-id="{del_id}"' not in html

    # Confirmar que las rutas de las fotos privadas siguen devolviendo 404 al público
    assert client.get(f"/media/photos/{pub_id}?variant=thumb").status_code == 200
    assert client.get(f"/media/photos/{draft_id}?variant=thumb").status_code == 404
    assert client.get(f"/media/photos/{priv_id}?variant=thumb").status_code == 404
    assert client.get(f"/media/photos/{del_id}?variant=thumb").status_code == 404


def test_all_manifest_assets_mobile_bg_and_local_fonts_present(app):
    from app.utils.assets import get_asset_availability

    with app.app_context():
        avail = get_asset_availability()
        missing = [k for k, ok in avail.items() if not ok]
        assert not missing, f"Recursos faltantes: {missing}"

    assets_root = Path("static/assets")
    image_assets = [p for p in assets_root.rglob("*") if p.is_file() and p.suffix.lower() in (".png", ".webp", ".jpg")]
    assert len(image_assets) == 43, f"Se esperaban 43 recursos gráficos (42 anteriores + cover-social.jpg Open Graph) y se encontraron {len(image_assets)}"

    fonts_dir = Path("static/fonts")
    assert (fonts_dir / "fonts.css").is_file()
    assert len(list(fonts_dir.glob("*.woff2"))) == 14
