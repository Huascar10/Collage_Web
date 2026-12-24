"""Pruebas de API offline/sincronización idempotente, conflictos, PWA, música y generador QR."""
from io import BytesIO
from sqlalchemy import select

from app.extensions import db
from app.models import Memory
from app.utils.qr import generate_qr_matrix, generate_qr_svg
from tests.conftest import extract_csrf, login_as, make_test_image_bytes


def test_pwa_endpoints_health_and_music_status(client):
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.get_json()["database"] == "connected"

    manifest = client.get("/manifest.webmanifest")
    assert manifest.status_code == 200
    assert manifest.get_json()["short_name"] == "Nuestra Historia"

    sw = client.get("/sw.js")
    assert sw.status_code == 200
    assert sw.headers.get("Service-Worker-Allowed") == "/"

    assert client.get("/offline").status_code == 200

    # Música real descubierta automáticamente desde Music/ (sin falsificar pistas)
    music = client.get("/api/v1/music").get_json()
    assert isinstance(music["tracks"], list)
    assert music["available"] is (len(music["tracks"]) > 0)
    for track in music["tracks"]:
        assert track["url"].startswith(("/media/music/", "/static/assets/music/"))

    # Efecto sonoro real de pasar página presente en static/assets/sfx/page-flip.mp3 (recorte 0–2s)
    sfx = client.get("/api/v1/sfx").get_json()
    assert sfx["available"] is True
    assert sfx["effects"].get("page-flip") == "/static/assets/sfx/page-flip.mp3"


def test_offline_sync_idempotency_and_conflict_detection(app, client, users):
    login_as(client, "amigo1", "MemberOnePass123!")
    token = extract_csrf(client.get("/recuerdos/nuevo").data)
    op_id = "op-offline-unique-123456"

    # 1. Primera sincronización (con foto local desde la cola) -> 201 created
    r1 = client.post(
        "/api/v1/memories/sync",
        data={
            "client_operation_id": op_id,
            "title": "Recuerdo creado sin conexión",
            "event_date": "2026-08-01",
            "description": "Escrito durante un viaje sin cobertura.",
            "why_keep": "Para probar la sincronización offline.",
            "photos": [(BytesIO(make_test_image_bytes("PNG")), "offline.png", "image/png")],
            "photo_captions": ["Foto guardada localmente"],
        },
        headers={"X-CSRFToken": token},
        content_type="multipart/form-data",
    )
    assert r1.status_code == 201
    data1 = r1.get_json()
    assert data1["deduplicated"] is False
    mem_id = data1["memory"]["id"]
    assert len(data1["memory"]["photos"]) == 1

    # 2. Reintento con mismo client_operation_id -> 200 deduplicated, sin crear duplicados
    r2 = client.post(
        "/api/v1/memories/sync",
        data={
            "client_operation_id": op_id,
            "title": "Recuerdo creado sin conexión",
            "event_date": "2026-08-01",
            "description": "Escrito durante un viaje sin cobertura.",
        },
        headers={"X-CSRFToken": token},
        content_type="multipart/form-data",
    )
    assert r2.status_code == 200
    assert r2.get_json()["deduplicated"] is True

    with app.app_context():
        count = db.session.query(Memory.id).filter(Memory.client_operation_id == op_id).count()
        assert count == 1

    # 3. Detección básica de conflicto (409) al enviar expected_updated_at obsoleto
    r_conflict = client.patch(
        f"/api/v1/memories/{mem_id}",
        json={"title": "Título en conflicto", "expected_updated_at": "2020-01-01T00:00:00+00:00"},
        headers={"X-CSRFToken": token},
    )
    assert r_conflict.status_code == 409


def test_qr_encoder_and_open_graph_metadata(client):
    matrix = generate_qr_matrix("https://ejemplo.local/nuestra-historia")
    size = len(matrix)
    assert size in (21, 25, 29, 33, 37, 41, 45, 49, 53, 57)
    # Comprobar patrón finder 7x7 esquina superior izquierda
    assert matrix[0][0] is True and matrix[0][6] is True and matrix[6][0] is True
    assert matrix[1][1] is False and matrix[3][3] is True

    svg = generate_qr_svg("https://ejemplo.local/")
    assert svg.startswith("<svg") and "#795638" in svg

    qr_resp = client.get("/api/v1/qr.svg?path=/recuerdos")
    assert qr_resp.status_code == 200
    assert qr_resp.mimetype == "image/svg+xml"

    welcome_html = client.get("/").get_data(as_text=True)
    assert 'property="og:image"' in welcome_html
    assert "cover-social.webp" in welcome_html
    assert 'property="og:title"' in welcome_html
