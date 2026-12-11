"""Lectura de correos de notificación de Workana por IMAP y conversión a Project."""
from __future__ import annotations

import email
import imaplib
import re
from dataclasses import dataclass
from email.header import decode_header, make_header
from email.message import Message
from html import unescape

from .config import Settings

URL_RE = re.compile(r"https?://(?:www\.)?workana\.com/[^\s\"'<>)\]]+", re.IGNORECASE)
BUDGET_RE = re.compile(r"(?:presupuesto|budget)[^\n:]*:\s*([^\n]+)", re.IGNORECASE)
PREFIX_RE = re.compile(r"^\s*(?:re|fwd?|nuevo proyecto)\s*[:\-]\s*", re.IGNORECASE)


@dataclass
class Project:
    id: str
    title: str
    url: str | None
    budget: str | None
    description: str
    received: str = ""

    def brief(self) -> str:
        return (
            f"Título: {self.title}\n"
            f"Presupuesto: {self.budget or 'no indicado'}\n"
            f"Enlace: {self.url or 'no indicado'}\n\n"
            f"Descripción:\n{self.description}"
        )


def _decode(value: str | None) -> str:
    if not value:
        return ""
    return str(make_header(decode_header(value)))


def _html_to_text(html: str) -> str:
    text = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", html)
    text = re.sub(r"(?i)<br\s*/?>|</(p|div|tr|li)>", "\n", text)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"[ \t]+", " ", unescape(text)).strip()


def body_text(msg: Message) -> str:
    plain: list[str] = []
    html: list[str] = []
    for part in msg.walk():
        if part.is_multipart() or part.get_content_disposition() == "attachment":
            continue
        payload = part.get_payload(decode=True)
        if payload is None:
            continue
        decoded = payload.decode(part.get_content_charset() or "utf-8", errors="replace")
        if part.get_content_type() == "text/plain":
            plain.append(decoded)
        elif part.get_content_type() == "text/html":
            html.append(_html_to_text(decoded))
    return "\n".join(plain or html).strip()


def _clean_title(subject: str) -> str:
    title = subject.strip()
    while True:
        stripped = PREFIX_RE.sub("", title, count=1)
        if stripped == title:
            return title.strip()
        title = stripped


def parse_message(msg: Message) -> Project | None:
    # TODO: ajustar a la plantilla real de los correos de Workana (asunto, enlace y presupuesto).
    body = body_text(msg)
    url_match = URL_RE.search(body)
    url = url_match.group(0).rstrip(".,;") if url_match else None
    budget_match = BUDGET_RE.search(body)
    budget = budget_match.group(1).strip() if budget_match else None
    project_id = url or (msg.get("Message-ID") or "").strip()
    if not project_id:
        return None
    return Project(
        id=project_id,
        title=_clean_title(_decode(msg.get("Subject"))) or "Proyecto sin título",
        url=url,
        budget=budget,
        description=body[:4000],
        received=msg.get("Date", ""),
    )


def fetch_projects(settings: Settings) -> list[Project]:
    conn = imaplib.IMAP4_SSL(settings.imap_host)
    try:
        conn.login(settings.imap_user, settings.imap_password)
        conn.select(settings.imap_folder, readonly=True)
        status, data = conn.search(None, *settings.imap_search.split())
        if status != "OK":
            raise RuntimeError(f"Búsqueda IMAP fallida: {data}")
        numbers = data[0].split()[-settings.max_emails :]
        projects: list[Project] = []
        for num in numbers:
            # BODY.PEEK evita marcar el correo como leído.
            status, fetched = conn.fetch(num, "(BODY.PEEK[])")
            if status != "OK" or not fetched or not isinstance(fetched[0], tuple):
                continue
            project = parse_message(email.message_from_bytes(fetched[0][1]))
            if project:
                projects.append(project)
        return projects
    finally:
        try:
            conn.logout()
        except imaplib.IMAP4.error:
            pass
