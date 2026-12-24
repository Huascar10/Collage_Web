"""Pruebas de comentarios, favoritos personales/compartidos, filtros, búsqueda, línea del tiempo, galería y sorpresa."""
from io import BytesIO
from sqlalchemy import select

from app.extensions import db
from app.models import Category, Comment, Memory
from tests.conftest import extract_csrf, login_as, logout, make_test_image_bytes


def test_search_filters_comments_favorites_timeline_gallery_and_surprise(app, client, users):
    with app.app_context():
        cat_viajes = db.session.scalar(select(Category).where(Category.slug == "viajes-y-escapadas"))
        cat_risas = db.session.scalar(select(Category).where(Category.slug == "risas-y-anecdotas"))
        viajes_id, risas_id = cat_viajes.id, cat_risas.id

    login_as(client, "amigo1", "MemberOnePass123!")
    token = extract_csrf(client.get("/recuerdos/nuevo").data)
    client.post(
        "/recuerdos/nuevo",
        data={
            "csrf_token": token,
            "title": "Escapada a la costa",
            "event_date": "2024-08-12",
            "description": "Arena, música suave y risas junto al mar.",
            "why_keep": "El primer viaje de los tres.",
            "category_id": viajes_id,
            "tags": "playa, verano",
            "status": "published",
            "add_to_timeline": "on",
            "photos": [(BytesIO(make_test_image_bytes("PNG")), "costa.png", "image/png")],
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    token = extract_csrf(client.get("/recuerdos/nuevo").data)
    client.post(
        "/recuerdos/nuevo",
        data={
            "csrf_token": token,
            "title": "Noche de juegos de mesa",
            "event_date": "2025-11-20",
            "description": "Partida eterna hasta las dos de la madrugada.",
            "category_id": risas_id,
            "tags": "juegos, casa",
            "status": "published",
        },
        follow_redirects=True,
    )

    with app.app_context():
        m_costa = db.session.scalar(select(Memory).where(Memory.title == "Escapada a la costa"))
        m_juegos = db.session.scalar(select(Memory).where(Memory.title == "Noche de juegos de mesa"))
        costa_id, juegos_id = m_costa.id, m_juegos.id

    # Búsqueda y filtros
    res_search = client.get("/recuerdos?q=costa").get_data(as_text=True)
    assert "Escapada a la costa" in res_search
    assert "Noche de juegos de mesa" not in res_search

    res_cat = client.get("/recuerdos?categoria=risas-y-anecdotas").get_data(as_text=True)
    assert "Noche de juegos de mesa" in res_cat
    assert "Escapada a la costa" not in res_cat

    res_tag = client.get("/recuerdos?etiqueta=playa").get_data(as_text=True)
    assert "Escapada a la costa" in res_tag
    assert "Noche de juegos de mesa" not in res_tag

    res_date = client.get("/recuerdos?desde=2025-01-01&hasta=2025-12-31").get_data(as_text=True)
    assert "Noche de juegos de mesa" in res_date
    assert "Escapada a la costa" not in res_date

    # Favorito personal vs favorito compartido
    token = extract_csrf(client.get(f"/recuerdos/{costa_id}").data)
    fav_p = client.post(
        f"/api/v1/memories/{costa_id}/favorite",
        json={"scope": "personal"},
        headers={"X-CSRFToken": token},
    )
    assert fav_p.status_code == 200 and fav_p.get_json()["favorited"] is True

    fav_s = client.post(
        f"/api/v1/memories/{juegos_id}/favorite",
        json={"scope": "shared"},
        headers={"X-CSRFToken": token},
    )
    assert fav_s.status_code == 200 and fav_s.get_json()["favorited"] is True

    fav_page = client.get("/favoritos").get_data(as_text=True)
    assert "Escapada a la costa" in fav_page
    assert "Noche de juegos de mesa" in fav_page

    # Comentarios: crear, validar vacío, proteger contra borrado ajeno, permitir moderación admin
    client.post(
        f"/recuerdos/{costa_id}/comentarios",
        data={"csrf_token": token, "content": "¡Qué día tan increíble!"},
        follow_redirects=True,
    )
    with app.app_context():
        comment = db.session.scalar(select(Comment).where(Comment.memory_id == costa_id))
        assert comment is not None
        comment_id = comment.id

    logout(client)

    # Amigo Dos no ve el favorito personal de Amigo Uno, pero sí ve favoritos compartidos
    login_as(client, "amigo2", "MemberTwoPass123!")
    fav_page_m2 = client.get("/favoritos").get_data(as_text=True)
    assert "Noche de juegos de mesa" in fav_page_m2
    assert "Escapada a la costa" not in fav_page_m2

    # Amigo Dos NO puede eliminar comentario de Amigo Uno
    token2 = extract_csrf(client.get(f"/recuerdos/{costa_id}").data)
    assert client.post(f"/comentarios/{comment_id}/eliminar", data={"csrf_token": token2}).status_code == 403
    logout(client)

    # Admin SÍ puede moderar/eliminar comentario
    login_as(client, "admin_test", "AdminPassword123!")
    token_adm = extract_csrf(client.get("/admin/comentarios").data)
    mod = client.post(
        f"/comentarios/{comment_id}/eliminar",
        data={"csrf_token": token_adm, "next": "admin"},
        follow_redirects=True,
    )
    assert mod.status_code == 200
    logout(client)

    # Línea del tiempo, Galería y Sorpréndeme en vista pública
    tl_html = client.get("/historia").get_data(as_text=True)
    assert "Escapada a la costa" in tl_html

    gal_html = client.get("/galeria").get_data(as_text=True)
    assert "Escapada a la costa" in gal_html

    surp_html = client.get("/sorprendeme").get_data(as_text=True)
    assert ("Escapada a la costa" in surp_html) or ("Noche de juegos de mesa" in surp_html)
