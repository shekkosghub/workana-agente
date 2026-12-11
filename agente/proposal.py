"""Redacción de propuestas a partir del contexto del freelancer."""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage

from .config import ROOT
from .mail import Project

PROPOSAL_SYSTEM = (
    "Redacta una propuesta en español para el proyecto de Workana que se te da, siguiendo el contexto. "
    "Estructura: entendimiento del problema, propuesta por fases, valor antes del precio, "
    "precio y plazo, y dos o tres preguntas aclaratorias integradas en el texto. "
    "Tono profesional y cercano, como asesor técnico y no como vendedor. "
    "No inventes datos del cliente ni cifras. Si falta el presupuesto, deja el precio por confirmar."
)


def _read_dir(path: Path, exclude: set[str]) -> str:
    if not path.exists():
        return ""
    parts = []
    for file in sorted(path.glob("*.md")):
        if file.name.lower() in exclude:
            continue
        parts.append(f"### {file.name}\n{file.read_text(encoding='utf-8').strip()}")
    return "\n\n".join(parts)


def load_context() -> str:
    agents_file = ROOT / "AGENTS.md"
    sections = [
        agents_file.read_text(encoding="utf-8") if agents_file.exists() else "",
        "## Contexto\n" + _read_dir(ROOT / "contexto", {"readme.md"}),
        "## Skills\n" + _read_dir(ROOT / "skills", {"readme.md"}),
        "## Memoria\n" + _read_dir(ROOT / "memoria", {"readme.md", "log.md"}),
    ]
    return "\n\n".join(s for s in sections if s.strip())


def missing_fields(project: Project) -> list[str]:
    missing = []
    if not project.budget:
        missing.append("presupuesto")
    if not project.url:
        missing.append("enlace")
    if len(project.description) < 80:
        missing.append("descripción")
    return missing


def draft_proposal(project: Project, llm, context: str) -> str:
    missing = missing_fields(project)
    note = f"\n\nDatos que faltan en el correo: {', '.join(missing)}." if missing else ""
    messages = [
        SystemMessage(content=f"{PROPOSAL_SYSTEM}\n\n{context}"),
        HumanMessage(content=project.brief() + note),
    ]
    return str(llm.invoke(messages).content)


def slugify(text: str, max_len: int = 60) -> str:
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
    return slug[:max_len].rstrip("-") or "proyecto"
