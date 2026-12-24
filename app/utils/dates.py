"""Utilidades de formato de fechas en español para Nuestra Historia."""
from datetime import date, datetime, timezone

SPANISH_MONTHS = {
    1: "enero",
    2: "febrero",
    3: "marzo",
    4: "abril",
    5: "mayo",
    6: "junio",
    7: "julio",
    8: "agosto",
    9: "septiembre",
    10: "octubre",
    11: "noviembre",
    12: "diciembre",
}

SPANISH_MONTHS_SHORT = {
    1: "ene",
    2: "feb",
    3: "mar",
    4: "abr",
    5: "may",
    6: "jun",
    7: "jul",
    8: "ago",
    9: "sep",
    10: "oct",
    11: "nov",
    12: "dic",
}


def format_date_es(value: date | datetime | None, short: bool = False) -> str:
    if value is None:
        return ""
    if isinstance(value, datetime):
        d = value.date()
    else:
        d = value
    months = SPANISH_MONTHS_SHORT if short else SPANISH_MONTHS
    return f"{d.day} de {months[d.month]} de {d.year}"


def format_datetime_es(value: datetime | None) -> str:
    if value is None:
        return ""
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return f"{value.day} {SPANISH_MONTHS_SHORT[value.month]} {value.year}, {value.strftime('%H:%M')}"


def parse_iso_date(raw: str | None) -> date | None:
    if not raw or not raw.strip():
        return None
    try:
        return date.fromisoformat(raw.strip()[:10])
    except ValueError:
        return None
