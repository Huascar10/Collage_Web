"""Pruebas de Fase 5: Introducción cinematográfica (El libro de los tres mosqueteros)."""
from pathlib import Path


def test_phase5_story_intro_markup_and_single_audio_instance(client):
    resp = client.get("/")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)

    # Recursos de Fase 5 cargados correctamente
    assert "/static/css/intro.css" in html
    assert "/static/js/story-intro.js" in html

    # Escena 1: libro cerrado físico con portada oficial
    assert 'id="nhIntroOverlay"' in html
    assert 'id="nhIntroBookRig"' in html
    assert 'id="nhBookSpine3d"' in html
    assert 'id="nhIntroCoverHinge"' in html
    assert "Nuestra Historia" in html
    assert "Huáscar, Hallima y Melanie." in html

    # Escena 3: narrativa y los tres protagonistas
    assert "La historia de los tres mosqueteros" in html
    assert "Toda gran historia comienza de alguna manera." in html
    assert "HUÁSCAR" in html
    assert "HALLIMA" in html
    assert "MELANIE" in html
    assert 'data-protagonist="huascar"' in html
    assert 'data-protagonist="jalima"' in html
    assert 'data-protagonist="melanie"' in html

    # Escena 4: invitación artesanal y botón de entrada
    assert "Y aunque todavía quedan muchas páginas por escribir" in html
    assert "¿Entramos a nuestra historia?" in html
    assert 'id="nhIntroEnterBtn"' in html
    assert "Abrir nuestra historia" in html

    # Accesibilidad: botón de saltar y versión prefers-reduced-motion
    assert 'id="nhIntroSkipBtn"' in html
    assert "Saltar introducción" in html
    assert 'id="nhIntroReduced"' in html

    # Integridad de sonido: UNA sola instancia de <audio> global (no duplicada)
    assert html.count('id="ambientAudio"') == 1
    assert html.count("<audio") == 1


def test_phase5_intro_assets_served_and_precached_in_sw(client):
    css_resp = client.get("/static/css/intro.css")
    assert css_resp.status_code == 200
    assert "prefers-reduced-motion" in css_resp.get_data(as_text=True)

    js_resp = client.get("/static/js/story-intro.js")
    assert js_resp.status_code == 200
    js_body = js_resp.get_data(as_text=True)
    assert "nh_story_intro_seen_v1" in js_body
    assert "sessionStorage" in js_body
    assert "runArticulatedTurn" in js_body

    sw_body = client.get("/sw.js").get_data(as_text=True)
    assert "/static/css/intro.css" in sw_body
    assert "/static/js/story-intro.js" in sw_body


def test_protagonist_photo_slots_never_invent_fake_photos(app, tmp_path):
    from app.utils.assets import get_protagonist_photos

    # Sin carpeta static/protagonists dedicada -> devuelve None (usa marco ilustrado artesanal)
    with app.app_context():
        photos = get_protagonist_photos()
        assert {"huascar", "hallima", "melanie"}.issubset(photos.keys())
        for slug, val in photos.items():
            if val is not None:
                # Si el usuario agregó realmente una foto, el archivo debe existir en disco
                rel = val.removeprefix("/static/")
                assert (Path(app.static_folder) / rel).is_file()

    # Con una carpeta temporal que contiene una foto real de prueba -> se auto-detecta sin tocar BD
    fake_static = tmp_path / "static"
    protagonists_dir = fake_static / "protagonists"
    protagonists_dir.mkdir(parents=True)
    (protagonists_dir / "huascar.webp").write_bytes(b"RIFF" + b"\x00" * 300)

    original_static = app.static_folder
    try:
        app.static_folder = str(fake_static)
        with app.app_context():
            detected = get_protagonist_photos()
            assert detected["huascar"] == "/static/protagonists/huascar.webp"
            assert detected["jalima"] is None
            assert detected["melanie"] is None
    finally:
        app.static_folder = original_static
