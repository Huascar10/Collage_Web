"""Pruebas de seguridad web: acceso público de solo lectura, CSRF, XSS, open redirect y path traversal."""
import pytest

from app.storage.base import StorageError
from app.storage.local import LocalFilesystemStorage
from tests.conftest import extract_csrf, login_as, logout


def test_public_read_only_access_and_write_blocks(client, users):
    # Visitante puede navegar todas las vistas públicas sin contraseña
    for path in ("/", "/recuerdos", "/historia", "/galeria", "/favoritos", "/sorprendeme", "/compartir"):
        resp = client.get(path)
        assert resp.status_code == 200, f"Falló ruta pública {path}"
        assert resp.headers.get("X-Content-Type-Options") == "nosniff"
        assert resp.headers.get("X-Frame-Options") == "SAMEORIGIN"

    # Visitante bloqueado para crear recuerdos o usar endpoints mutables
    assert client.get("/recuerdos/nuevo").status_code == 302
    assert client.post("/api/v1/memories/sync", json={"client_operation_id": "x"}).status_code in (400, 401)


def test_csrf_protection_enforced(client, users):
    login_as(client, "amigo1", "MemberOnePass123!")
    resp = client.post(
        "/recuerdos/nuevo",
        data={
            "title": "Sin CSRF",
            "event_date": "2026-09-01",
            "description": "Debe ser bloqueado por CSRF.",
        },
    )
    assert resp.status_code == 400


def test_xss_escaped_in_memory_and_comments(client, users):
    login_as(client, "amigo1", "MemberOnePass123!")
    token = extract_csrf(client.get("/recuerdos/nuevo").data)
    payload = "<script>alert('xss')</script>"
    r = client.post(
        "/recuerdos/nuevo",
        data={
            "csrf_token": token,
            "title": f"Título {payload}",
            "event_date": "2026-09-02",
            "description": f"Texto {payload}",
            "status": "published",
        },
        follow_redirects=True,
    )
    html = r.get_data(as_text=True)
    assert "<script>alert('xss')</script>" not in html
    assert "&lt;script&gt;alert(&#39;xss&#39;)&lt;/script&gt;" in html


def test_open_redirect_prevented_on_login(client, users):
    page = client.get("/iniciar-sesion?next=https://evil.example/phish")
    token = extract_csrf(page.data)
    resp = client.post(
        "/iniciar-sesion",
        data={
            "csrf_token": token,
            "identifier": "amigo1",
            "password": "MemberOnePass123!",
            "next": "https://evil.example/phish",
        },
        follow_redirects=False,
    )
    assert resp.status_code == 302
    assert "evil.example" not in resp.headers["Location"]
    assert resp.headers["Location"].endswith("/recuerdos")


def test_storage_path_traversal_blocked(tmp_path):
    storage = LocalFilesystemStorage(tmp_path)
    with pytest.raises(StorageError):
        storage.save("../escape.txt", b"nope")
    with pytest.raises(StorageError):
        storage.read_bytes("../../etc/passwd")
