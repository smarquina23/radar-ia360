"""Único punto de contacto con el modelo de lenguaje (ver radar/proveedores.py).

- Cada respuesta real se graba en demo_cache/respuestas.json.
- En modo sin conexión (sin proveedor, interruptor en la barra lateral o caída de red) se
  reproducen las respuestas grabadas y, si no las hay, un respaldo determinista.
Así la demo funciona aunque falle la wifi del hackathon."""

from __future__ import annotations

import hashlib
import json
import re
import threading
import time
from collections.abc import Callable, Iterator
from functools import lru_cache
from typing import TypeVar

import anthropic
import openai
from pydantic import BaseModel, ValidationError

from .config import CACHE_PATH, MODEL
from .proveedores import Proveedor, detectar

T = TypeVar("T", bound=BaseModel)

BETAS = ["server-side-fallback-2026-07-01"]
MODO_OFFLINE_FORZADO = False  # lo activa el interruptor de la barra lateral
MODELO_ELEGIDO: str | None = None  # selector de la barra lateral (solo LiteLLM)
_lock = threading.Lock()


class ErrorLLM(RuntimeError):
    """Error con mensaje apto para mostrar en la UI."""


class _SinRed(Exception):
    """Fallo de conexión: se intenta tirar de lo grabado."""


# --- Estado de conexión ----------------------------------------------------
def proveedor() -> Proveedor:
    return detectar()


def hay_clave() -> bool:
    return proveedor().tipo != "ninguno"


def modelos() -> list[str]:
    """Modelos de LiteLLM en orden de preferencia: el elegido primero y el resto como respaldo."""
    lista = list(proveedor().modelos)
    if MODELO_ELEGIDO in lista:
        lista.remove(MODELO_ELEGIDO)
        lista.insert(0, MODELO_ELEGIDO)
    return lista


def offline() -> bool:
    return MODO_OFFLINE_FORZADO or not hay_clave()


@lru_cache(maxsize=1)
def cliente() -> anthropic.Anthropic:
    return anthropic.Anthropic()


@lru_cache(maxsize=1)
def cliente_litellm() -> openai.OpenAI:
    p = proveedor()
    return openai.OpenAI(base_url=p.base_url, api_key=p.api_key, timeout=180, max_retries=1)


# --- Caché de respuestas ---------------------------------------------------
def _leer_cache() -> dict:
    if not CACHE_PATH.exists():
        return {}
    try:
        return json.loads(CACHE_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def _guardar_en_cache(clave: str, valor) -> None:
    with _lock:
        cache = _leer_cache()
        cache[clave] = valor
        CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")


def clave_cache(*partes) -> str:
    texto = json.dumps(partes, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:24]


def _traducir(e: Exception) -> ErrorLLM:
    if isinstance(e, (anthropic.AuthenticationError, openai.AuthenticationError)):
        return ErrorLLM("Credenciales no válidas para el modelo. Revisa la API key (.env u OpenCode).")
    if isinstance(e, (anthropic.RateLimitError, openai.RateLimitError)):
        return ErrorLLM("Límite de peticiones alcanzado. Espera unos segundos y reintenta.")
    if isinstance(e, (anthropic.APIStatusError, openai.APIStatusError)):
        return ErrorLLM(f"Error del servicio de IA ({e.status_code}): {str(e)[:200]}")
    return ErrorLLM(str(e)[:300])


# --- Adaptación de mensajes (formato Anthropic -> formato OpenAI) ----------
def _a_openai(system: str, messages: list[dict]) -> list[dict]:
    salida = [{"role": "system", "content": system}]
    for m in messages:
        contenido = m["content"]
        if isinstance(contenido, str):
            salida.append({"role": m["role"], "content": contenido})
            continue
        partes = []
        for b in contenido:
            if b["type"] == "text":
                partes.append({"type": "text", "text": b["text"]})
            elif b["type"] == "image":
                src = b["source"]
                partes.append({"type": "image_url", "image_url": {"url": f"data:{src['media_type']};base64,{src['data']}"}})
            elif b["type"] == "document":  # los PDF llegan como texto extraído (ver adjuntos.py)
                partes.append({"type": "text", "text": f"[Documento adjunto: {b.get('title', 'PDF')}]"})
        salida.append({"role": m["role"], "content": partes})
    return salida


def _extraer_json(texto: str) -> str:
    texto = texto.strip()
    if texto.startswith("```"):
        texto = re.sub(r"^```(?:json)?\s*|\s*```$", "", texto, flags=re.S)
    m = re.search(r"\{.*\}", texto, re.S)
    return m.group(0) if m else texto


# --- Backends: salida estructurada ----------------------------------------
def _estructurado_anthropic(system, messages, schema, effort, max_tokens):
    try:
        response = cliente().beta.messages.parse(
            model=MODEL,
            max_tokens=max_tokens,
            system=system,
            messages=messages,
            output_config={"effort": effort},
            output_format=schema,
            # Si el modelo rechaza la petición, la API la reintenta en un modelo de respaldo.
            betas=BETAS,
            fallbacks="default",
        )
    except anthropic.APIConnectionError as e:
        raise _SinRed from e
    except anthropic.APIError as e:
        raise _traducir(e) from e
    if response.stop_reason == "refusal":
        raise ErrorLLM("El modelo ha rechazado la petición. Reformula el caso.")
    if response.stop_reason == "max_tokens" or response.parsed_output is None:
        raise ErrorLLM("La respuesta llegó incompleta. Reintenta.")
    return response.parsed_output


def _estructurado_litellm(system, messages, schema: type[T]) -> T:
    esquema = schema.model_json_schema()
    sistema = (
        f"{system}\n\nResponde ÚNICAMENTE con un objeto JSON válido que cumpla este JSON Schema "
        f"(sin texto adicional):\n{json.dumps(esquema, ensure_ascii=False)}"
    )
    base = _a_openai(sistema, messages)
    ultimo_error: Exception | None = None
    for modelo in modelos():
        mensajes = list(base)
        for _intento in range(2):  # un reintento corrigiendo el JSON inválido
            try:
                r = cliente_litellm().chat.completions.create(
                    model=modelo,
                    messages=mensajes,
                    response_format={"type": "json_schema", "json_schema": {"name": schema.__name__, "schema": esquema}},
                )
            except openai.APIConnectionError as e:
                raise _SinRed from e
            except (openai.AuthenticationError, openai.RateLimitError) as e:
                raise _traducir(e) from e
            except openai.APIError as e:  # el modelo falla en el proxy: probamos el siguiente
                ultimo_error = e
                break
            texto = r.choices[0].message.content or ""
            try:
                return schema.model_validate_json(_extraer_json(texto))
            except ValidationError as e:
                ultimo_error = e
                mensajes = base + [
                    {"role": "assistant", "content": texto},
                    {"role": "user", "content": f"El JSON no cumple el esquema: {str(e)[:800]}. Devuelve el JSON corregido completo."},
                ]
    raise _traducir(ultimo_error) if ultimo_error else ErrorLLM("Ningún modelo respondió.")


def estructurado(
    system: str,
    messages: list[dict],
    schema: type[T],
    effort: str = "medium",
    max_tokens: int = 16000,
    clave: str | None = None,
    respaldo: Callable[[], T] | None = None,
) -> T:
    """Llama al modelo y devuelve la respuesta validada contra `schema`."""
    clave = clave or clave_cache(schema.__name__, system, messages)

    def sin_conexion() -> T:
        guardado = _leer_cache().get(clave)
        if guardado is not None:
            return schema.model_validate(guardado)
        if respaldo is not None:
            return respaldo()
        raise ErrorLLM("Modo sin conexión: esta respuesta no está grabada. Conéctate o usa el guion de la demo.")

    if offline():
        return sin_conexion()
    try:
        if proveedor().tipo == "anthropic":
            resultado = _estructurado_anthropic(system, messages, schema, effort, max_tokens)
        else:
            resultado = _estructurado_litellm(system, messages, schema)
    except _SinRed:
        return sin_conexion()  # caída de red en plena demo: tiramos de lo grabado
    _guardar_en_cache(clave, resultado.model_dump(mode="json"))
    return resultado


# --- Backends: streaming de texto -----------------------------------------
def _simular_stream(texto: str) -> Iterator[str]:
    for trozo in texto.split(" "):
        yield trozo + " "
        time.sleep(0.02)


def _stream_anthropic(system, messages, effort, max_tokens) -> Iterator[str]:
    try:
        with cliente().beta.messages.stream(
            model=MODEL,
            max_tokens=max_tokens,
            system=system,
            messages=messages,
            output_config={"effort": effort},
            betas=BETAS,
            fallbacks="default",
        ) as stream:
            yield from stream.text_stream
            final = stream.get_final_message()
    except anthropic.APIConnectionError as e:
        raise _SinRed from e
    except anthropic.APIError as e:
        raise _traducir(e) from e
    if final.stop_reason == "refusal":
        raise ErrorLLM("El modelo ha rechazado la petición. Reformula el mensaje.")


def _stream_litellm(system, messages) -> Iterator[str]:
    ultimo_error: Exception | None = None
    for modelo in modelos():
        try:
            stream = cliente_litellm().chat.completions.create(
                model=modelo, messages=_a_openai(system, messages), stream=True
            )
        except openai.APIConnectionError as e:
            raise _SinRed from e
        except (openai.AuthenticationError, openai.RateLimitError) as e:
            raise _traducir(e) from e
        except openai.APIError as e:
            ultimo_error = e
            continue
        try:
            for evento in stream:
                if evento.choices and evento.choices[0].delta.content:
                    yield evento.choices[0].delta.content
        except openai.APIConnectionError as e:
            raise _SinRed from e
        return
    raise _traducir(ultimo_error) if ultimo_error else ErrorLLM("Ningún modelo respondió.")


def stream_texto(
    system: str,
    messages: list[dict],
    effort: str = "low",
    max_tokens: int = 8000,
    clave: str | None = None,
    respaldo: Callable[[], str] | None = None,
) -> Iterator[str]:
    """Genera el texto de la respuesta a trozos, para mostrarlo mientras se escribe."""
    clave = clave or clave_cache("texto", system, messages)

    def sin_conexion() -> Iterator[str]:
        guardado = _leer_cache().get(clave)
        if guardado is None and respaldo is not None:
            guardado = respaldo()
        if guardado is None:
            raise ErrorLLM("Modo sin conexión: esta respuesta no está grabada. Conéctate o usa el guion de la demo.")
        yield from _simular_stream(guardado)

    if offline():
        yield from sin_conexion()
        return

    gen = (
        _stream_anthropic(system, messages, effort, max_tokens)
        if proveedor().tipo == "anthropic"
        else _stream_litellm(system, messages)
    )
    texto = ""
    try:
        for trozo in gen:
            texto += trozo
            yield trozo
    except _SinRed:
        if texto:
            raise ErrorLLM("Se cortó la conexión a mitad de respuesta.") from None
        yield from sin_conexion()
        return
    _guardar_en_cache(clave, texto)
