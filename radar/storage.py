"""Persistencia en ficheros JSON: suficiente para el hackathon y fácil de inspeccionar."""

from __future__ import annotations

import json

from .config import CASOS_PATH, DATA_DIR, TEMAS_PATH
from .models import Caso, Temas


def cargar_casos() -> list[Caso]:
    if not CASOS_PATH.exists():
        from .semilla import casos_semilla

        guardar_casos(casos_semilla())
    datos = json.loads(CASOS_PATH.read_text(encoding="utf-8"))
    return [Caso.model_validate(d) for d in datos]


def guardar_casos(casos: list[Caso]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    datos = [c.model_dump(mode="json") for c in casos]
    # Los adjuntos solo se guardan por nombre: el contenido ya se usó para analizar el caso.
    for d in datos:
        for m in d.get("conversacion", []):
            for a in m.get("adjuntos", []):
                a["datos"] = ""
                a["texto"] = ""
    CASOS_PATH.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")


def guardar_caso(caso: Caso) -> None:
    casos = [c for c in cargar_casos() if c.id != caso.id]
    casos.append(caso)
    guardar_casos(casos)


def borrar_caso(caso_id: str) -> None:
    guardar_casos([c for c in cargar_casos() if c.id != caso_id])


def reiniciar_con_semilla() -> None:
    from .semilla import casos_semilla

    guardar_casos(casos_semilla())
    TEMAS_PATH.unlink(missing_ok=True)


def cargar_temas() -> Temas | None:
    if not TEMAS_PATH.exists():
        return None
    return Temas.model_validate_json(TEMAS_PATH.read_text(encoding="utf-8"))


def guardar_temas(temas: Temas) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    TEMAS_PATH.write_text(temas.model_dump_json(indent=2), encoding="utf-8")
