"""Conexión con el modelo de lenguaje. Se elige solo, por este orden:

1. Claude (API de Anthropic) si hay ANTHROPIC_API_KEY.
2. LiteLLM corporativo (compatible con OpenAI): variables LITELLM_BASE_URL y LITELLM_API_KEY o,
   si no están, el proveedor «litellm» de la configuración de OpenCode
   (~/.config/opencode/opencode.jsonc). La clave nunca se copia a ningún fichero del proyecto.
3. Ninguno: la app funciona en modo sin conexión.

RADAR_MODELO permite fijar el modelo de LiteLLM (por defecto, el primero que funcione de MODELOS_LITELLM).
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# Probados el 2/12/2026 extrayendo la ficha del guion: gpt-5.6-luna (9 s), gpt-6.2-sol (10 s),
# gpt-5.6-sol (16 s), gpt-6-luna (29 s), Kimi (43 s). claude-opus-4-8 del proxy falla en el servidor.
# El primero es el modelo por defecto; los demás son respaldo automático si falla.
MODELOS_LITELLM = ["Data&AI - gpt-5.6-luna", "Data&AI - gpt-6.2-sol", "Data&AI - gpt-5.6-sol", "Data&AI - Kimi-K2.6"]
OPENCODE_CONFIG = Path(os.path.expanduser("~/.config/opencode/opencode.jsonc"))


@dataclass(frozen=True)
class Proveedor:
    tipo: str  # "anthropic" | "litellm" | "ninguno"
    etiqueta: str
    base_url: str = ""
    api_key: str = ""
    modelos: tuple[str, ...] = ()


def _leer_opencode() -> dict | None:
    if not OPENCODE_CONFIG.exists():
        return None
    texto = OPENCODE_CONFIG.read_text(encoding="utf-8")
    texto = re.sub(r"^\s*//.*$", "", texto, flags=re.M)  # comentarios JSONC
    texto = re.sub(r",(\s*[}\]])", r"\1", texto)  # comas finales
    try:
        return json.loads(texto).get("provider", {}).get("litellm")
    except json.JSONDecodeError:
        return None


@lru_cache(maxsize=1)
def detectar() -> Proveedor:
    if os.environ.get("RADAR_SIN_IA"):  # fuerza el modo sin conexión (tests o emergencia en la demo)
        return Proveedor("ninguno", "sin conexión (RADAR_SIN_IA)")
    if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"):
        return Proveedor("anthropic", "Claude (API de Anthropic)")

    base, clave = os.environ.get("LITELLM_BASE_URL", ""), os.environ.get("LITELLM_API_KEY", "")
    origen = "variables de entorno"
    if not (base and clave):
        cfg = _leer_opencode() or {}
        opciones = cfg.get("options", {})
        base, clave = opciones.get("baseURL", ""), opciones.get("apiKey", "")
        origen = "configuración de OpenCode"
    if base and clave:
        preferido = os.environ.get("RADAR_MODELO")
        modelos = ([preferido] if preferido else []) + [m for m in MODELOS_LITELLM if m != preferido]
        nombre = modelos[0].replace("Data&AI - ", "")
        return Proveedor("litellm", f"LiteLLM · {nombre} ({origen})", base, clave, tuple(modelos))

    return Proveedor("ninguno", "sin conexión")
