"""Pruebas de Fase 2 y Fase 3: audio real desde Music/, Range streaming, libro doble página, fuentes locales y 41/41 assets."""
from pathlib import Path


def test_real_music_discovery_and_range_streaming(client):
    resp = client.get("/api/v1/music")
    assert resp.status_code == 200
    data = resp.get_json()

    music_dir = Path("Music")
    real_mp3s = [p for p in music_dir.iterdir() if p.is_file() and p.suffix.lower() == ".mp3"] if music_dir.is_dir() else []
    assert len(real_mp3s) >= 1, "Se esperaba al menos un archivo MP3 real en la carpeta Music/"

    assert data["available"] is True
    assert len(data["tracks"]) >= len(real_mp3s)
    track = data["tracks"][0]
    assert track["filename"] == real_mp3s[0].name
    assert track["url"].startswith("/media/music/")

    # Descarga normal (200) y Range Request (206 Partial Content para seek/progreso en navegadores)
    full = client.get(track["url"])
    assert full.status_code == 200
    assert full.mimetype in ("audio/mpeg", "audio/mp3")

    partial = client.get(track["url"], headers={"Range": "bytes=0-1023"})
    assert partial.status_code == 206
    assert len(partial.data) == 1024


def test_music_route_blocks_traversal_and_non_audio(client):
    assert client.get("/media/music/../run.py").status_code == 404
    assert client.get("/media/music/no-existe.mp3").status_code == 404
    assert client.get("/media/music/archivo.txt").status_code == 404


def test_book_double_page_spread_and_top_left_sound_dock(client):
    # Portada en modo cubierta independiente
    cover_html = client.get("/").get_data(as_text=True)
    assert 'data-book-view="cover"' in cover_html
    assert 'id="bookStage"' in cover_html
    assert 'id="soundDockTrigger"' in cover_html
    assert 'id="soundDockPopover"' in cover_html
    assert 'id="sfxVolume"' in cover_html
    assert "/static/fonts/fonts.css" in cover_html
    assert "fonts.googleapis.com" not in cover_html

    # Secciones interiores en estructura real de doble página (izquierda + derecha)
    for route in ("/recuerdos", "/historia", "/galeria", "/favoritos", "/sorprendeme", "/compartir", "/iniciar-sesion"):
        html = client.get(route).get_data(as_text=True)
        assert 'data-book-view="spread"' in html, f"{route} debe renderizar en modo spread"
        assert "data-book-left" in html, f"{route} debe tener página izquierda"
        assert "data-book-right" in html, f"{route} debe tener página derecha"
        assert 'id="bookStage"' in html
        assert 'id="bookPageSheet"' in html
        assert 'id="bookPageContent"' in html
        assert 'id="albumPlayer"' in html
        assert 'id="ambientAudio"' in html
        assert "book-navigator.js" in html


def test_all_41_manifest_assets_and_local_fonts_present(app):
    from app.utils.assets import get_asset_availability

    with app.app_context():
        avail = get_asset_availability()
        missing = [k for k, ok in avail.items() if not ok]
        assert not missing, f"Recursos faltantes: {missing}"

    assets_root = Path("static/assets")
    all_assets = [p for p in assets_root.rglob("*") if p.is_file()]
    assert len(all_assets) == 41, f"Se esperaban 41 recursos gráficos y se encontraron {len(all_assets)}"

    fonts_dir = Path("static/fonts")
    assert (fonts_dir / "fonts.css").is_file()
    woff2_files = list(fonts_dir.glob("*.woff2"))
    assert len(woff2_files) == 14
