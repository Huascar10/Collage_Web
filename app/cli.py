"""Comandos CLI seguros para inicialización de administrador, categorías y datos de demostración."""
import os
from datetime import date, timedelta

import click
from flask import Flask
from sqlalchemy import select

from app.extensions import db
from app.models import Category, Comment, Memory, TimelineEvent, User
from app.services import (
    AuthError,
    add_comment,
    create_memory,
    create_timeline_event,
    create_user,
    ensure_default_categories,
    log_activity,
)


def register_cli(app: Flask) -> None:
    @app.cli.command("seed-categories")
    def seed_categories_cmd():
        """Crea las categorías iniciales del álbum si aún no existen."""
        count = ensure_default_categories()
        click.echo(f"Categorías iniciales creadas: {count}.")

    @app.cli.command("init-admin")
    @click.option("--username", default=None, help="Nombre de usuario del administrador.")
    @click.option("--display-name", default=None, help="Nombre visible del administrador.")
    @click.option("--email", default=None, help="Correo opcional del administrador.")
    @click.option("--password", default=None, help="Contraseña (preferir ADMIN_PASSWORD o entrada interactiva).")
    def init_admin_cmd(username, display_name, email, password):
        """Crea la cuenta del administrador principal sin contraseñas predeterminadas en el código."""
        ensure_default_categories()
        existing_admin = db.session.scalar(select(User).where(User.role == "admin"))
        if existing_admin:
            click.echo(f"Ya existe un administrador principal: '{existing_admin.username}'.")
            return

        non_interactive = bool(
            (username or os.getenv("ADMIN_USERNAME")) and (password or os.getenv("ADMIN_PASSWORD"))
        )
        username = username or os.getenv("ADMIN_USERNAME") or click.prompt("Usuario del administrador", default="admin")
        display_name = (
            display_name
            or os.getenv("ADMIN_DISPLAY_NAME")
            or ("Administrador" if non_interactive else click.prompt("Nombre visible", default="Administrador"))
        )
        if email is None:
            email = os.getenv("ADMIN_EMAIL")
            if email is None and not non_interactive:
                email = click.prompt("Correo electrónico (opcional)", default="", show_default=False)
        password = password or os.getenv("ADMIN_PASSWORD")
        if not password:
            password = click.prompt(
                "Contraseña (mínimo 8 caracteres)",
                hide_input=True,
                confirmation_prompt="Confirma la contraseña",
            )

        try:
            user = create_user(
                username=username,
                display_name=display_name,
                email=(email or "").strip() or None,
                password=password,
                role="admin",
                avatar_color="#EFD580",
                bio="Administrador principal de Nuestra Historia.",
                enforce_private_limit=True,
            )
            click.echo(f"Administrador principal '{user.username}' ({user.display_name}) creado correctamente.")
        except AuthError as exc:
            raise click.ClickException(exc.message) from exc

    @app.cli.command("seed-demo")
    def seed_demo_cmd():
        """Inserta ejemplos claramente marcados como [DEMO] (sin fotos ni historias reales) para probar la interfaz."""
        ensure_default_categories()
        author = db.session.scalar(select(User).order_by(User.id.asc()))
        if author is None:
            raise click.ClickException(
                "Primero crea la cuenta de administrador con `flask --app run init-admin`."
            )

        existing_demo = db.session.query(Memory.id).filter(Memory.is_demo.is_(True)).count()
        if existing_demo > 0:
            click.echo(f"Ya existen {existing_demo} recuerdos de demostración. Usa `clear-demo` para eliminarlos.")
            return

        cats = {c.slug: c.id for c in db.session.scalars(select(Category)).all()}
        today = date.today()
        demo_specs = [
            (
                "[DEMO] Espacio de ejemplo: Primer capítulo del álbum",
                today - timedelta(days=120),
                "Este es un recuerdo de demostración para probar la visualización tipo scrapbook, los filtros y la lectura en móvil. Puedes eliminarlo en cualquier momento con `flask --app run clear-demo` o desde Administración > Ajustes.",
                "Ejemplo de nota personal sobre por qué merece la pena guardar este instante.",
                "aniversarios-e-hitos",
                "demo, ejemplo, bienvenida",
            ),
            (
                "[DEMO] Espacio de ejemplo: Tarde tranquila de prueba",
                today - timedelta(days=45),
                "Tarjeta de demostración pensada para comprobar búsqueda, etiquetas, favoritos y comentarios. No contiene datos ni fotografías reales de los tres amigos.",
                "Demuestra cómo se destaca el motivo personal en la ficha de cada recuerdo.",
                "momentos-cotidianos",
                "demo, cafe, prueba",
            ),
            (
                "[DEMO] Espacio de ejemplo: Escapada de prueba",
                today - timedelta(days=10),
                "Tercer elemento de ejemplo claramente identificado como demostración. Permite verificar paginación, línea del tiempo y el botón 'Sorpréndeme con un recuerdo'.",
                "Se puede borrar con un solo comando antes de cargar los recuerdos reales.",
                "viajes-y-escapadas",
                "demo, viaje, prueba",
            ),
        ]

        created_memories = []
        for title, ev_date, desc_text, why_text, cat_slug, tags_text in demo_specs:
            mem, _ = create_memory(
                author=author,
                title=title,
                event_date_raw=ev_date,
                description=desc_text,
                why_keep=why_text,
                category_id=cats.get(cat_slug),
                tags_input=tags_text,
                status="published",
                is_demo=True,
            )
            created_memories.append(mem)

        create_timeline_event(
            actor=author,
            event_date_raw=created_memories[0].event_date,
            title="[DEMO] Hito de ejemplo en la línea del tiempo",
            summary="Elemento de demostración para visualizar la cronología scrapbook antes de añadir los hitos reales.",
            chapter_label="Ejemplo",
            memory_id=created_memories[0].id,
            is_demo=True,
        )
        add_comment(
            created_memories[0],
            author,
            "[DEMO] Comentario de prueba para verificar el hilo de conversación.",
            is_demo=True,
        )
        click.echo("Datos de demostración creados (marcados con is_demo=True). Bórralos con `flask --app run clear-demo`.")

    @app.cli.command("clear-demo")
    def clear_demo_cmd():
        """Elimina todos los registros de demostración sin tocar recuerdos reales."""
        comments = db.session.scalars(select(Comment).where(Comment.is_demo.is_(True))).all()
        events = db.session.scalars(select(TimelineEvent).where(TimelineEvent.is_demo.is_(True))).all()
        memories = db.session.scalars(select(Memory).where(Memory.is_demo.is_(True))).all()
        for c in comments:
            db.session.delete(c)
        for e in events:
            db.session.delete(e)
        for m in memories:
            db.session.delete(m)
        log_activity(
            action="cli.demo_cleared",
            entity_type="system",
            details=f"Limpieza CLI de datos demo: {len(memories)} recuerdos, {len(events)} hitos, {len(comments)} comentarios.",
        )
        db.session.commit()
        click.echo(f"Eliminados: {len(memories)} recuerdos demo, {len(events)} hitos demo y {len(comments)} comentarios demo.")
