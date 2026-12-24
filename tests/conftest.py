"""Fixtures compartidas para la suite de pruebas de Nuestra Historia."""
import re
from io import BytesIO

import pytest
from PIL import Image

from app import create_app
from app.extensions import db
from app.services import create_user, ensure_default_categories, reset_ip_rate_limits


@pytest.fixture()
def app(tmp_path):
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    application = create_app(
        "testing",
        config_overrides={
            "LOCAL_UPLOAD_DIR": str(upload_dir),
            "STORAGE_BACKEND": "local",
        },
    )
    with application.app_context():
        db.create_all()
        ensure_default_categories()
        reset_ip_rate_limits()
        yield application
        db.session.remove()
        db.drop_all()
        reset_ip_rate_limits()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def users(app):
    with app.app_context():
        admin = create_user(
            username="admin_test",
            display_name="Admin Test",
            email="admin@example.test",
            password="AdminPassword123!",
            role="admin",
        )
        m1 = create_user(
            username="amigo1",
            display_name="Amigo Uno",
            email="uno@example.test",
            password="MemberOnePass123!",
            role="member",
        )
        m2 = create_user(
            username="amigo2",
            display_name="Amigo Dos",
            email="dos@example.test",
            password="MemberTwoPass123!",
            role="member",
        )
        return {"admin": admin.id, "member1": m1.id, "member2": m2.id}


def extract_csrf(html_bytes: bytes) -> str:
    html = html_bytes.decode("utf-8", errors="ignore")
    match = re.search(r'<meta\s+name="csrf-token"\s+content="([^"]+)"', html)
    if match:
        return match.group(1)
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert match, "No se encontró csrf_token en la respuesta HTML"
    return match.group(1)


def login_as(client, username: str, password: str):
    page = client.get("/iniciar-sesion")
    token = extract_csrf(page.data)
    return client.post(
        "/iniciar-sesion",
        data={
            "csrf_token": token,
            "identifier": username,
            "password": password,
        },
        follow_redirects=True,
    )


def logout(client):
    page = client.get("/mi-cuenta")
    token = extract_csrf(page.data)
    return client.post("/cerrar-sesion", data={"csrf_token": token}, follow_redirects=True)


def make_test_image_bytes(fmt: str = "PNG", size: tuple[int, int] = (240, 180), color=(247, 228, 161)) -> bytes:
    img = Image.new("RGB", size, color=color)
    buf = BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()
