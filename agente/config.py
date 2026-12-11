"""Configuración desde variables de entorno (archivo .env en la raíz del proyecto)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def _required(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Falta la variable {name}. Revisa tu archivo .env.")
    return value


@dataclass(frozen=True)
class Settings:
    imap_host: str
    imap_user: str
    imap_password: str
    imap_folder: str
    imap_search: str
    max_emails: int
    llm_api_key: str
    llm_model: str
    llm_base_url: str | None
    llm_structured_method: str
    min_score: int

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            imap_host=os.getenv("IMAP_HOST", "imap.gmail.com"),
            imap_user=_required("IMAP_USER"),
            imap_password=_required("IMAP_PASSWORD"),
            imap_folder=os.getenv("IMAP_FOLDER", "INBOX"),
            imap_search=os.getenv("IMAP_SEARCH", "FROM workana"),
            max_emails=int(os.getenv("MAX_EMAILS", "50")),
            llm_api_key=_required("LLM_API_KEY"),
            llm_model=_required("LLM_MODEL"),
            llm_base_url=os.getenv("LLM_BASE_URL", "").strip() or None,
            llm_structured_method=os.getenv("LLM_STRUCTURED_METHOD", "function_calling"),
            min_score=int(os.getenv("MIN_SCORE", "7")),
        )
