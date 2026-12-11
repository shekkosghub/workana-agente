# Agente de propuestas para Workana (borrador 0.1)

Revisa los correos de notificación de Workana por IMAP, filtra los proyectos según tus intereses con un LLM y genera borradores de propuesta en `propuestas/`.

## Estructura

```
agente/        código: lectura de correos, filtro, redacción y punto de entrada
contexto/      intereses, estilo y datos del freelancer
skills/        procedimientos que el agente sigue al redactar
memoria/       proyectos ya vistos y bitácora (se genera sola)
propuestas/    borradores generados
tests/         pruebas unitarias
AGENTS.md      instrucciones generales del agente
```

## Puesta en marcha

1. Requiere Python 3.10 o superior.
2. Instala dependencias:
   ```bash
   python -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. Copia `.env.example` a `.env` y completa:
   - `IMAP_USER` e `IMAP_PASSWORD`. En Gmail usa una contraseña de aplicación, no tu contraseña normal.
   - `LLM_API_KEY`, `LLM_MODEL` y `LLM_BASE_URL` del proveedor compatible con OpenAI que elijas.
4. Revisa `contexto/intereses.md` y define tus intereses reales.
5. Prueba sin escribir nada:
   ```bash
   python -m agente.main --dry-run
   ```
6. Genera propuestas:
   ```bash
   python -m agente.main
   ```
7. Pruebas:
   ```bash
   python -m unittest discover -t . -s tests
   ```

## Pendientes en este borrador

- **Plantilla de correo.** `agente/mail.py` busca el enlace, el presupuesto y el asunto con expresiones generales. Hay que ajustarlo a los correos reales de Workana. Un correo de ejemplo permite afinar el parser en minutos.
- **Intereses.** `contexto/intereses.md` tiene valores de ejemplo.
- **Proveedor de LLM.** Todavía no está elegido. El código funciona con cualquier API compatible con OpenAI.
- **Contexto propio.** Reemplaza `contexto/`, `skills/` y `AGENTS.md` por tus versiones si ya las tienes.
- **Automatización.** El borrador se ejecuta a mano. Para correrlo cada cierto tiempo, se puede programar con cron o con una tarea programada.
- **Registro en Google Sheets.** Todavía no está conectado. Hoy la bitácora queda en `memoria/log.md`.
