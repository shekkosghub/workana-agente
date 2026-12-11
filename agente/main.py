"""Punto de entrada: revisa correos nuevos de Workana, filtra y redacta propuestas.

Uso:
    python -m agente.main              # genera propuestas para los proyectos relevantes
    python -m agente.main --dry-run    # solo clasifica y muestra el resultado
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

from langchain_openai import ChatOpenAI

from .config import ROOT, Settings
from .filter import classify
from .mail import Project, fetch_projects
from .proposal import draft_proposal, load_context, missing_fields, slugify

CONTEXTO = ROOT / "contexto"
MEMORIA = ROOT / "memoria"
PROPUESTAS = ROOT / "propuestas"
SEEN_FILE = MEMORIA / "vistos.json"
LOG_FILE = MEMORIA / "log.md"


def load_seen() -> set[str]:
    if SEEN_FILE.exists():
        return set(json.loads(SEEN_FILE.read_text(encoding="utf-8")))
    return set()


def save_seen(seen: set[str]) -> None:
    SEEN_FILE.write_text(json.dumps(sorted(seen), ensure_ascii=False, indent=2), encoding="utf-8")


def log(line: str) -> None:
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(f"- {dt.datetime.now():%Y-%m-%d %H:%M} {line}\n")


def build_llm(settings: Settings) -> ChatOpenAI:
    kwargs = {"model": settings.llm_model, "api_key": settings.llm_api_key, "temperature": 0.3}
    if settings.llm_base_url:
        kwargs["base_url"] = settings.llm_base_url
    return ChatOpenAI(**kwargs)


def proposal_path(project: Project, incomplete: bool, today: dt.date) -> Path:
    prefix = "incompleta-" if incomplete else ""
    base = f"{prefix}{today:%Y-%m-%d}-{slugify(project.title)}"
    path = PROPUESTAS / f"{base}.md"
    counter = 2
    while path.exists():
        path = PROPUESTAS / f"{base}-{counter}.md"
        counter += 1
    return path


def run(dry_run: bool = False) -> int:
    settings = Settings.from_env()
    MEMORIA.mkdir(exist_ok=True)
    PROPUESTAS.mkdir(exist_ok=True)

    interests = (CONTEXTO / "intereses.md").read_text(encoding="utf-8")
    context = load_context()
    llm = build_llm(settings)
    seen = load_seen()

    projects = fetch_projects(settings)
    print(f"Correos de Workana leídos: {len(projects)}")

    drafted = 0
    for project in projects:
        if project.id in seen:
            continue
        verdict = classify(project, llm, interests, settings.llm_structured_method)
        seen.add(project.id)
        print(f"[{verdict.score}/10] {project.title}: {verdict.reason}")

        if not (verdict.relevant and verdict.score >= settings.min_score):
            if not dry_run:
                log(f"Descartado {verdict.score}/10: {project.title}. {verdict.reason}")
            continue
        if dry_run:
            continue

        missing = missing_fields(project)
        body = draft_proposal(project, llm, context)
        header = (
            f"# {project.title}\n\n"
            f"- Enlace: {project.url or 'no indicado'}\n"
            f"- Presupuesto: {project.budget or 'no indicado'}\n"
            f"- Puntuación: {verdict.score}/10. {verdict.reason}\n"
            f"- Datos faltantes: {', '.join(missing) or 'ninguno'}\n\n---\n\n"
        )
        path = proposal_path(project, bool(missing), dt.date.today())
        path.write_text(header + body + "\n", encoding="utf-8")
        log(f"Propuesta generada: {path.name}")
        drafted += 1

    if not dry_run:
        save_seen(seen)
    return drafted


def main() -> None:
    parser = argparse.ArgumentParser(description="Filtra correos de Workana y redacta propuestas.")
    parser.add_argument("--dry-run", action="store_true", help="Clasifica sin escribir propuestas ni historial.")
    args = parser.parse_args()
    drafted = run(dry_run=args.dry_run)
    print(f"Propuestas generadas: {drafted}")


if __name__ == "__main__":
    main()
