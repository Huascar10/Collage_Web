"""Pruebas de autenticación, bloqueo por intentos fallidos, roles y panel de administración."""
from sqlalchemy import select

from app.extensions import db
from app.models import ActivityLog, User
from app.services import AuthError, create_user
from tests.conftest import extract_csrf, login_as, logout


def test_login_logout_and_audit_log(app, client, users):
    resp = login_as(client, "admin_test", "AdminPassword123!")
    assert resp.status_code == 200
    assert "Admin Test" in resp.get_data(as_text=True)

    with app.app_context():
        login_log = db.session.scalar(select(ActivityLog).where(ActivityLog.action == "auth.login"))
        assert login_log is not None

    out = logout(client)
    assert out.status_code == 200
    assert "Has cerrado sesión" in out.get_data(as_text=True)


def test_login_rate_limit_lockout(app, client, users):
    page = client.get("/iniciar-sesion")
    token = extract_csrf(page.data)

    for _ in range(5):
        r = client.post(
            "/iniciar-sesion",
            data={"csrf_token": token, "identifier": "amigo1", "password": "WrongPassword!"},
        )
        assert r.status_code == 401

    locked = client.post(
        "/iniciar-sesion",
        data={"csrf_token": token, "identifier": "amigo1", "password": "MemberOnePass123!"},
    )
    assert locked.status_code == 429
    assert "bloqueada" in locked.get_data(as_text=True).lower()


def test_private_three_account_limit_and_no_public_signup(app, client, users):
    # No existe ruta pública de registro
    assert client.get("/registro").status_code == 404
    assert client.get("/register").status_code == 404

    with app.app_context():
        try:
            create_user(
                username="cuarto_usuario",
                display_name="Cuarto",
                password="StrongPassword123!",
                role="member",
            )
            assert False, "Debió impedir crear una cuarta cuenta privada"
        except AuthError as exc:
            assert "máximo de 3" in exc.message.lower()


def test_admin_permissions_and_member_blocked(app, client, users):
    # Visitante redirigido al login en /admin/
    anon = client.get("/admin/")
    assert anon.status_code == 302
    assert "/iniciar-sesion" in anon.headers["Location"]

    # Miembro recibe 403 en /admin/
    login_as(client, "amigo1", "MemberOnePass123!")
    assert client.get("/admin/").status_code == 403
    assert client.get("/admin/usuarios").status_code == 403
    logout(client)

    # Administrador accede y gestiona cuentas (desactivar, reactivar, renombrar, reset password)
    login_as(client, "admin_test", "AdminPassword123!")
    users_page = client.get("/admin/usuarios")
    assert users_page.status_code == 200
    token = extract_csrf(users_page.data)

    # Desactivar amigo2
    r_deact = client.post(
        "/admin/usuarios",
        data={"csrf_token": token, "action": "toggle_active", "user_id": users["member2"], "active": "0"},
        follow_redirects=True,
    )
    assert r_deact.status_code == 200
    logout(client)

    # amigo2 desactivado no puede iniciar sesión
    r_fail = login_as(client, "amigo2", "MemberTwoPass123!")
    assert r_fail.status_code == 403

    # Admin reactiva y cambia contraseña + username
    login_as(client, "admin_test", "AdminPassword123!")
    token = extract_csrf(client.get("/admin/usuarios").data)
    client.post(
        "/admin/usuarios",
        data={"csrf_token": token, "action": "toggle_active", "user_id": users["member2"], "active": "1"},
    )
    client.post(
        "/admin/usuarios",
        data={
            "csrf_token": token,
            "action": "edit",
            "user_id": users["member2"],
            "username": "amigo2_nuevo",
            "display_name": "Amigo Dos Editado",
            "email": "dos@example.test",
            "avatar_color": "#B7C9A8",
            "bio": "Bio actualizada",
        },
    )
    client.post(
        "/admin/usuarios",
        data={
            "csrf_token": token,
            "action": "reset_password",
            "user_id": users["member2"],
            "new_password": "ResetPassword999!",
        },
    )
    logout(client)

    ok_login = login_as(client, "amigo2_nuevo", "ResetPassword999!")
    assert ok_login.status_code == 200
    assert "Amigo Dos Editado" in ok_login.get_data(as_text=True)
