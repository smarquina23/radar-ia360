"""Las tareas de IA del Radar: entrevistar, extraer la ficha, redactar el informe, detectar
patrones y duplicados, y responder preguntas sobre el mapa."""

from __future__ import annotations

import difflib
import json
import re
from collections.abc import Iterator

from . import demo, prompts
from .config import AREAS, EFFORT_ANALISIS, EFFORT_ENTREVISTA, TECNOLOGIAS_INTEGRA
from .llm import clave_cache, estructurado, proveedor, stream_texto
from .models import Caso, CasoFicha, Informe, Mensaje, Resultado, Similitud, Temas


# --- Mensajes con adjuntos -------------------------------------------------
def _bloques_adjuntos(m: Mensaje) -> list[dict]:
    bloques = []
    for a in m.adjuntos:
        if not a.datos:
            continue
        if a.tipo == "pdf" and proveedor().tipo != "anthropic":
            texto = a.texto or "(no se pudo extraer texto del PDF)"
            bloques.append({"type": "text", "text": f'<adjunto nombre="{a.nombre}">\n{texto}\n</adjunto>'})
        elif a.tipo == "pdf":
            bloques.append(
                {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": a.datos}, "title": a.nombre}
            )
        elif a.tipo == "imagen":
            bloques.append({"type": "image", "source": {"type": "base64", "media_type": a.media_type, "data": a.datos}})
        else:
            bloques.append({"type": "text", "text": f'<adjunto nombre="{a.nombre}">\n{a.datos}\n</adjunto>'})
    return bloques


def _a_api(conversacion: list[Mensaje]) -> list[dict]:
    salida = []
    for m in conversacion:
        adj = _bloques_adjuntos(m)
        contenido = adj + [{"type": "text", "text": m.content}] if adj else m.content
        salida.append({"role": m.role, "content": contenido})
    return salida


# --- Entrevista (streaming) ------------------------------------------------
class TurnoEntrevista:
    """Itera el texto del entrevistador a trozos y oculta el marcador de fin de entrevista.
    Tras consumirlo, `completa` indica si ya se puede evaluar y `texto` tiene el mensaje limpio."""

    MAX_RESPUESTAS = 3  # a partir de aquí el entrevistador cierra siempre: la demo no se alarga

    def __init__(self, conversacion: list[Mensaje]):
        textos = [m.content for m in conversacion if m.role == "user"]
        system = prompts.ENTREVISTADOR
        if len(textos) >= self.MAX_RESPUESTAS:
            system += (
                f"\n\nIMPORTANTE: la persona ya ha respondido {len(textos)} veces. No hagas más preguntas: "
                "cierra AHORA la entrevista con el resumen en viñetas, estimando con prudencia lo que falte, "
                f"y termina con la línea {prompts.MARCADOR_FIN}"
            )
        self._gen = stream_texto(
            system=system,
            messages=_a_api(conversacion),
            effort=EFFORT_ENTREVISTA,
            respaldo=lambda: demo.respuesta_entrevista(textos),
        )
        self.completa = False
        self.texto = ""
        self._cierre_obligado = len(textos) >= self.MAX_RESPUESTAS

    def __iter__(self) -> Iterator[str]:
        marcador = prompts.MARCADOR_FIN
        pendiente = ""
        for trozo in self._gen:
            pendiente += trozo
            if marcador in pendiente:
                self.completa = True
                pendiente = pendiente.replace(marcador, "")
            # Retén lo justo por si el marcador llega partido entre trozos.
            seguro = len(pendiente) - len(marcador)
            if seguro > 0:
                self.texto += pendiente[:seguro]
                yield pendiente[:seguro]
                pendiente = pendiente[seguro:]
        if marcador in pendiente:
            self.completa = True
            pendiente = pendiente.replace(marcador, "")
        self.texto += pendiente
        self.texto = self.texto.rstrip()
        self.completa = self.completa or self._cierre_obligado  # por si el modelo olvida el marcador
        yield pendiente


# --- Ficha -----------------------------------------------------------------
def _transcripcion(conversacion: list[Mensaje]) -> str:
    quien = {"user": "PERSONA", "assistant": "RADAR"}
    return "\n\n".join(f"{quien[m.role]}: {m.content}" for m in conversacion)


def _respaldo_ficha(conversacion: list[Mensaje]):
    ficha = demo.ficha_offline([m.content for m in conversacion if m.role == "user"])
    return (lambda: ficha) if ficha else None


def extraer_ficha(conversacion: list[Mensaje], area: str | None = None, origen: str = "entrevista") -> CasoFicha:
    pista_area = f"\nÁrea indicada por la persona: {area}." if area else ""
    tipo = (
        "<encuesta>\n{}\n</encuesta>\nNo hubo entrevista: es la respuesta escrita a una encuesta. Estima con prudencia."
        if origen == "encuesta"
        else "<entrevista>\n{}\n</entrevista>"
    )
    texto = tipo.format(_transcripcion(conversacion)) + pista_area + "\n\nGenera la ficha del caso."
    adjuntos = [b for m in conversacion for b in _bloques_adjuntos(m)]
    contenido = adjuntos + [{"type": "text", "text": texto}] if adjuntos else texto
    ficha = estructurado(
        system=prompts.EXTRACTOR,
        messages=[{"role": "user", "content": contenido}],
        schema=CasoFicha,
        effort=EFFORT_ANALISIS,
        respaldo=_respaldo_ficha(conversacion),
    )
    return normalizar_ficha(ficha, area)


def _mas_parecido(valor: str, opciones: list[str], defecto: str | None) -> str | None:
    if valor in opciones:
        return valor
    minus = {o.lower(): o for o in opciones}
    if valor.lower() in minus:
        return minus[valor.lower()]
    palabras = set(re.findall(r"\w+", valor.lower()))
    for o in opciones:  # «RRHH» → «Personas (RRHH)», «Soporte CAU» → «Servicios y Sistemas IT (CAU)»
        siglas = set(re.findall(r"\w+", o[o.find("(") + 1:o.find(")")].lower())) if "(" in o else set()
        if valor.lower() in o.lower() or o.lower().split(" (")[0] in valor.lower() or (siglas & palabras):
            return o
    cerca = difflib.get_close_matches(valor, opciones, n=1, cutoff=0.6)
    return cerca[0] if cerca else defecto


def normalizar_ficha(f: CasoFicha, area_indicada: str | None = None) -> CasoFicha:
    """Corrige lo que un modelo real puede devolver fuera de catálogo o de rango."""
    area = area_indicada if area_indicada in AREAS else _mas_parecido(f.area, AREAS, "Otra")
    tecnologias = list(dict.fromkeys(t for t in (_mas_parecido(t, TECNOLOGIAS_INTEGRA, None) for t in f.tecnologias_integra) if t))
    return f.model_copy(
        update={
            "area": area,
            "tecnologias_integra": tecnologias or ["Software a medida"],
            "titulo": f.titulo.strip().rstrip(".")[:90],
            "frecuencia_veces_mes": max(0.0, f.frecuencia_veces_mes),
            "horas_por_vez": max(0.0, f.horas_por_vez),
            "personas_implicadas": max(1, f.personas_implicadas),
            "porcentaje_automatizable": min(100, max(0, f.porcentaje_automatizable)),
        }
    )


# --- Informe ---------------------------------------------------------------
def redactar_informe(ficha: CasoFicha, resultado: Resultado) -> Informe:
    contenido = (
        f"<ficha>\n{ficha.model_dump_json(indent=2)}\n</ficha>\n\n"
        f"<resultado>\n{resultado.model_dump_json(indent=2)}\n</resultado>\n\n"
        "Redacta el informe."
    )
    return estructurado(
        system=prompts.REDACTOR_INFORME,
        messages=[{"role": "user", "content": contenido}],
        schema=Informe,
        effort=EFFORT_ANALISIS,
        respaldo=lambda: demo.informe_determinista(ficha, resultado),
    )


# --- Patrones transversales ------------------------------------------------
def detectar_patrones(casos: list[Caso]) -> Temas:
    resumen = [
        {
            "id": c.id,
            "area": c.ficha.area,
            "titulo": c.ficha.titulo,
            "problema": c.ficha.descripcion_problema,
            "tipo_solucion": c.ficha.tipo_solucion,
        }
        for c in casos
    ]
    contenido = f"<casos>\n{json.dumps(resumen, ensure_ascii=False, indent=2)}\n</casos>\n\nDetecta los patrones."
    temas = estructurado(
        system=prompts.DETECTOR_PATRONES,
        messages=[{"role": "user", "content": contenido}],
        schema=Temas,
        effort=EFFORT_ANALISIS,
        respaldo=lambda: demo.temas_demo(casos),
    )
    # Descarta IDs inventados y temas que se queden con menos de 2 casos.
    validos = {c.id for c in casos}
    for t in temas.temas:
        t.ids_casos = list(dict.fromkeys(i for i in t.ids_casos if i in validos))
    temas.temas = [t for t in temas.temas if len(t.ids_casos) >= 2]
    return temas


# --- Duplicados ------------------------------------------------------------
def _palabras(texto: str) -> set[str]:
    return {w for w in re.findall(r"\w+", texto.lower()) if len(w) > 3}


def _similar_por_palabras(ficha: CasoFicha, casos: list[Caso]) -> Similitud:
    """Respaldo sin conexión: solapamiento de palabras del título."""
    nuevo = _palabras(ficha.titulo)
    mejor, puntuacion = None, 0.0
    for c in casos:
        otro = _palabras(c.ficha.titulo)
        if nuevo and otro:
            j = len(nuevo & otro) / min(len(nuevo), len(otro))
            if j > puntuacion:
                mejor, puntuacion = c, j
    if mejor and puntuacion >= 0.6:
        return Similitud(hay_duplicado=True, id_caso=mejor.id, explicacion=f"Muy parecido a «{mejor.ficha.titulo}».")
    return Similitud(hay_duplicado=False, id_caso="", explicacion="No se parece a ningún caso existente.")


def buscar_similar(ficha: CasoFicha, casos: list[Caso]) -> Caso | None:
    """Devuelve el caso existente que describe el mismo problema, o None."""
    if not casos:
        return None
    existentes = [{"id": c.id, "area": c.ficha.area, "titulo": c.ficha.titulo, "problema": c.ficha.descripcion_problema} for c in casos]
    nuevo = {"area": ficha.area, "titulo": ficha.titulo, "problema": ficha.descripcion_problema}
    contenido = (
        f"<caso_nuevo>\n{json.dumps(nuevo, ensure_ascii=False)}\n</caso_nuevo>\n\n"
        f"<casos_existentes>\n{json.dumps(existentes, ensure_ascii=False, indent=1)}\n</casos_existentes>"
    )
    sim = estructurado(
        system=prompts.DETECTOR_DUPLICADOS,
        messages=[{"role": "user", "content": contenido}],
        schema=Similitud,
        effort="low",
        max_tokens=4000,
        respaldo=lambda: _similar_por_palabras(ficha, casos),
    )
    if not sim.hay_duplicado:
        return None
    return next((c for c in casos if c.id == sim.id_caso), None)


# --- Preguntas sobre el mapa -----------------------------------------------
def filas_mapa(puntuados: list[tuple[Caso, Resultado]]) -> list[dict]:
    """Resumen de cada caso que recibe el analista del mapa."""
    from .config import AI_ACT, ESTADOS, RECOMENDACIONES

    return [
        {
            "titulo": c.ficha.titulo,
            "area": c.ficha.area,
            "problema": c.ficha.descripcion_problema,
            "solucion": c.ficha.solucion_propuesta,
            "tecnologias": c.ficha.tecnologias_integra,
            "oportunidad_comercial": c.ficha.oportunidad_comercial,
            "recomendacion": RECOMENDACIONES[r.recomendacion]["etiqueta"],
            "motivo": r.motivo,
            "oportunidad": r.oportunidad,
            "valor": r.valor,
            "viabilidad": r.viabilidad,
            "horas_anio": r.horas_ahorradas_anio,
            "ahorro_eur_anio": r.ahorro_eur_anio,
            "inversion_eur": r.coste_implantacion,
            "payback_meses": r.payback_meses,
            "confianza_cifras": r.confianza,
            "ai_act": AI_ACT[c.ficha.categoria_ai_act],
            "estado": ESTADOS[c.estado],
            "apoyos": len(c.apoyos),
        }
        for c, r in puntuados
    ]


def preguntar_mapa(pregunta: str, filas: list[dict]) -> Iterator[str]:
    contenido = (
        f"<mapa>\n{json.dumps(filas, ensure_ascii=False, indent=1)}\n</mapa>\n\n"
        f"<pregunta>{pregunta}</pregunta>"
    )
    return stream_texto(
        system=prompts.ANALISTA_MAPA,
        messages=[{"role": "user", "content": contenido}],
        effort="medium",
        clave=clave_cache("pregunta", pregunta.strip().lower()),
        respaldo=lambda: demo.respuesta_mapa_offline(pregunta, filas),
    )
