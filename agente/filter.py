"""Filtro de relevancia: un LLM puntúa cada proyecto contra los intereses del freelancer."""
from __future__ import annotations

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from .mail import Project

FILTER_SYSTEM = (
    "Eres un filtro de proyectos para un freelancer de desarrollo e IA. "
    "Evalúa si el proyecto encaja con sus intereses y con lo que sabe hacer. "
    "Baja la puntuación si el trabajo queda fuera de sus intereses, si pide tecnologías que no domina "
    "o si el presupuesto parece bajo para el alcance. "
    "Usa solo la información del proyecto; si falta un dato, dilo en la razón."
)


class Verdict(BaseModel):
    score: int = Field(ge=0, le=10, description="Encaje con los intereses, de 0 a 10")
    relevant: bool = Field(description="True si vale la pena proponer")
    reason: str = Field(description="Una frase con el motivo de la decisión")


def classify(project: Project, llm, interests: str, method: str = "function_calling") -> Verdict:
    structured = llm.with_structured_output(Verdict, method=method)
    messages = [
        SystemMessage(content=f"{FILTER_SYSTEM}\n\nIntereses:\n{interests}"),
        HumanMessage(content=project.brief()),
    ]
    return structured.invoke(messages)
