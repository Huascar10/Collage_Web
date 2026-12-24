"""Pruebas de creación, edición, borrado, permisos de recuerdos y validación segura de fotografías."""
from io import BytesIO
from sqlalchemy import select

from app.extensions import db
from app.models import Memory, MemoryPhoto
from tests.conftest import extract_csrf, login_as, logout, make_test_image_bytes


def test_create_memory_with_multiple_photos_and_visibility(app, client, users):
    login_as(client, "amigo1", "MemberOnePass123!")
    form_page = client.get("/recuerdos/nuevo")
    assert form_page.status_code == 200
    token = extract_csrf(form_page.data)

    img1 = make_test_image_bytes("JPEG", (400, 300), (247, 228, 161))
    img2 = make_test_image_bytes("PNG", (300, 420), (248, 215, 218))

    resp = client.post(
        "/recuerdos/nuevo",
        data={
            "csrf_token": token,
            "title": "Atardecer en la montaña",
            "event_date": "2026-06-15",
            "description": "Caminamos hasta el mirador y compartimos café caliente.",
            "why_keep": "Fue uno de los días más bonitos del año.",
            "photo_note": "Luz dorada de las seis de la tarde",
            "tags": "montaña, atardecer, café",
            "status": "published",
            "frame_style": "butter",
            "photos": [
                (BytesIO(img1), "mirador.jpg", "image/jpeg"),
                (BytesIO(img2), "cafe.png", "image/png"),
            ],
            "photo_captions": ["Vista del valle", "Nuestros termos"],
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp.status_code == 200
    body = resp.get_data(as_text=True)
    assert "Atardecer en la montaña" in body
    assert "Vista del valle" in body

    with app.app_context():
        mem = db.session.scalar(select(Memory).where(Memory.title == "Atardecer en la montaña"))
        assert mem is not None
        assert len(mem.visible_photos) == 2
        photo_id = mem.visible_photos[0].id
        mem_id = mem.id

    # Las fotos de un recuerdo publicado son visibles públicamente (original y miniatura)
    logout(client)
    assert client.get(f"/media/photos/{photo_id}").status_code == 200
    assert client.get(f"/media/photos/{photo_id}?variant=thumb").status_code == 200
    assert client.get(f"/recuerdos/{mem_id}").status_code == 200


def test_reject_invalid_non_image_upload(app, client, users):
    login_as(client, "amigo1", "MemberOnePass123!")
    token = extract_csrf(client.get("/recuerdos/nuevo").data)

    fake_jpg = BytesIO(b"<html>not a real jpeg image</html>")
    resp = client.post(
        "/recuerdos/nuevo",
        data={
            "csrf_token": token,
            "title": "Intento archivo falso",
            "event_date": "2026-06-16",
            "description": "Probando validación de contenido real.",
            "photos": [(fake_jpg, "malicioso.jpg", "image/jpeg")],
        },
        content_type="multipart/form-data",
    )
    assert resp.status_code == 400
    assert "no es una imagen válida" in resp.get_data(as_text=True).lower()


def test_edit_own_prevent_other_and_admin_override(app, client, users):
    login_as(client, "amigo1", "MemberOnePass123!")
    token = extract_csrf(client.get("/recuerdos/nuevo").data)
    client.post(
        "/recuerdos/nuevo",
        data={
            "csrf_token": token,
            "title": "Recuerdo de Amigo Uno",
            "event_date": "2026-05-01",
            "description": "Historia original.",
            "status": "published",
        },
        follow_redirects=True,
    )
    with app.app_context():
        mem = db.session.scalar(select(Memory).where(Memory.title == "Recuerdo de Amigo Uno"))
        mem_id = mem.id

    # Amigo Uno puede editar su recuerdo
    edit_page = client.get(f"/recuerdos/{mem_id}/editar")
    assert edit_page.status_code == 200
    token = extract_csrf(edit_page.data)
    r_edit = client.post(
        f"/recuerdos/{mem_id}/editar",
        data={
            "csrf_token": token,
            "title": "Recuerdo de Amigo Uno (actualizado)",
            "event_date": "2026-05-01",
            "description": "Historia actualizada por su autor.",
            "status": "published",
        },
        follow_redirects=True,
    )
    assert r_edit.status_code == 200
    assert "actualizado" in r_edit.get_data(as_text=True)
    logout(client)

    # Amigo Dos NO puede editar ni eliminar recuerdo ajeno
    login_as(client, "amigo2", "MemberTwoPass123!")
    assert client.get(f"/recuerdos/{mem_id}/editar").status_code == 403
    token2 = extract_csrf(client.get("/recuerdos").data)
    assert client.post(f"/recuerdos/{mem_id}/eliminar", data={"csrf_token": token2}).status_code == 403
    logout(client)

    # Admin SÍ puede editar y eliminar cualquier recuerdo
    login_as(client, "admin_test", "AdminPassword123!")
    token_adm = extract_csrf(client.get(f"/recuerdos/{mem_id}/editar").data)
    del_resp = client.post(
        f"/recuerdos/{mem_id}/eliminar",
        data={"csrf_token": token_adm},
        follow_redirects=True,
    )
    assert del_resp.status_code == 200
    assert client.get(f"/recuerdos/{mem_id}").status_code == 404


def test_draft_memory_and_its_photo_hidden_from_public(app, client, users):
    login_as(client, "amigo1", "MemberOnePass123!")
    token = extract_csrf(client.get("/recuerdos/nuevo").data)
    img = make_test_image_bytes("PNG")
    client.post(
        "/recuerdos/nuevo",
        data={
            "csrf_token": token,
            "title": "Borrador Secreto",
            "event_date": "2026-07-01",
            "description": "No debe verse en público todavía.",
            "status": "draft",
            "submit_action": "draft",
            "photos": [(BytesIO(img), "borrador.png", "image/png")],
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    with app.app_context():
        mem = db.session.scalar(select(Memory).where(Memory.title == "Borrador Secreto"))
        photo = db.session.scalar(select(MemoryPhoto).where(MemoryPhoto.memory_id == mem.id))
        mem_id, photo_id = mem.id, photo.id

    # El autor sí ve su borrador y su foto
    assert client.get(f"/recuerdos/{mem_id}").status_code == 200
    assert client.get(f"/media/photos/{photo_id}").status_code == 200
    logout(client)

    # Visitante público NO ve el borrador en muro, detalle, galería, sorpresa ni /media/photos/
    assert "Borrador Secreto" not in client.get("/recuerdos").get_data(as_text=True)
    assert client.get(f"/recuerdos/{mem_id}").status_code == 404
    assert client.get(f"/media/photos/{photo_id}").status_code == 404
    assert "Borrador Secreto" not in client.get("/sorprendeme").get_data(as_text=True)
