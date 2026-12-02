"""Scoring, economía y recomendación. 100 % determinista y explicable: el LLM aporta los
factores; la fórmula y las reglas son nuestras y se pueden enseñar al jurado."""

from __future__ import annotations

import math

from .config import (
    CONFIANZA,
    COSTE_BASE_IMPLANTACION,
    INCERTIDUMBRE,
    MULTIPLICADOR_INTEGRACION,
    PESOS_DEFECTO,
    REFERENCIA_AUTOMATIZABLE,
    UMBRALES_DEFECTO,
    Pesos,
    Umbrales,
)
from .formato import meses
from .models import CasoFicha, Factor, Resultado

ETIQUETAS_FACTOR = {
    "ahorro": "Ahorro de horas",
    "calidad": "Calidad",
    "cliente": "Cliente",
    "negocio": "Negocio",
    "demanda": "Demanda (apoyos)",
    "datos": "Datos",
    "estandarizacion": "Estandarización",
    "integracion": "Integración",
    "riesgo_bajo": "Riesgo bajo",
    "tolerancia": "Tolerancia al error",
}


def _a100(factor: Factor) -> float:
    """1..5 -> 0..100"""
    return (factor.puntuacion - 1) / 4 * 100


def horas_ahorradas(f: CasoFicha) -> float:
    horas_actuales = f.frecuencia_veces_mes * 12 * f.horas_por_vez * f.personas_implicadas
    return max(0.0, horas_actuales * f.porcentaje_automatizable / 100)


def puntuacion_ahorro(horas: float, horas_referencia: float) -> float:
    """Escala logarítmica: evita que un único caso enorme aplaste al resto."""
    if horas <= 0:
        return 0.0
    return min(100.0, 100 * math.log10(1 + horas) / math.log10(1 + horas_referencia))


def coste_implantacion(f: CasoFicha) -> float:
    base = COSTE_BASE_IMPLANTACION.get(f.tipo_solucion, COSTE_BASE_IMPLANTACION["otro"])
    return base * MULTIPLICADOR_INTEGRACION[f.facilidad_integracion.puntuacion]


def puntuar(
    f: CasoFicha,
    pesos: Pesos = PESOS_DEFECTO,
    umbrales: Umbrales = UMBRALES_DEFECTO,
    n_apoyos: int = 0,
) -> Resultado:
    p = pesos
    horas = horas_ahorradas(f)
    ahorro_eur = horas * p.coste_hora_eur
    bonus = min(p.bonus_maximo, p.bonus_por_apoyo * n_apoyos)

    desglose = {
        "ahorro": puntuacion_ahorro(horas, p.horas_referencia),
        "calidad": _a100(f.impacto_calidad),
        "cliente": _a100(f.impacto_cliente),
        "negocio": _a100(f.potencial_negocio),
        "datos": _a100(f.disponibilidad_datos),
        "estandarizacion": _a100(f.estandarizacion_proceso),
        "integracion": _a100(f.facilidad_integracion),
        "riesgo_bajo": 100 - _a100(f.riesgo),
        "tolerancia": _a100(f.tolerancia_error),
    }
    pesos_valor = {"ahorro": p.valor_ahorro, "calidad": p.valor_calidad, "cliente": p.valor_cliente, "negocio": p.valor_negocio}
    pesos_viab = {
        "datos": p.viab_datos,
        "estandarizacion": p.viab_estandarizacion,
        "integracion": p.viab_integracion,
        "riesgo_bajo": p.viab_riesgo,
        "tolerancia": p.viab_tolerancia,
    }

    valor = min(100.0, sum(w * desglose[k] for k, w in pesos_valor.items()) + bonus)
    viabilidad = sum(w * desglose[k] for k, w in pesos_viab.items())
    oportunidad = p.peso_valor * valor + (1 - p.peso_valor) * viabilidad

    # Cuánto aporta cada factor a la oportunidad final (suman la oportunidad).
    contribuciones = {k: p.peso_valor * w * desglose[k] for k, w in pesos_valor.items()}
    contribuciones["demanda"] = p.peso_valor * (valor - sum(w * desglose[k] for k, w in pesos_valor.items()))
    contribuciones.update({k: (1 - p.peso_valor) * w * desglose[k] for k, w in pesos_viab.items()})

    # Economía
    inversion = coste_implantacion(f)
    coste_op = inversion * p.coste_operacion_pct
    beneficio = ahorro_eur - coste_op
    payback = inversion / (beneficio / 12) if beneficio > 0 else None
    roi3 = (3 * beneficio - inversion) / inversion if inversion else None
    inc = INCERTIDUMBRE[f.origen_cifras]

    maduro = (
        f.estandarizacion_proceso.puntuacion >= umbrales.estandarizacion_minima
        and f.disponibilidad_datos.puntuacion >= umbrales.datos_minimos
    )
    recomendacion, motivo = recomendar(valor, viabilidad, maduro, f, umbrales, payback)

    return Resultado(
        horas_ahorradas_anio=round(horas, 1),
        ahorro_eur_anio=round(ahorro_eur, 0),
        ahorro_eur_min=round(ahorro_eur * (1 - inc), 0),
        ahorro_eur_max=round(ahorro_eur * (1 + inc), 0),
        confianza=CONFIANZA[f.origen_cifras],
        valor=round(valor, 1),
        viabilidad=round(viabilidad, 1),
        oportunidad=round(oportunidad, 1),
        bonus_demanda=round(bonus, 1),
        proceso_maduro=maduro,
        coste_implantacion=round(inversion, 0),
        coste_poc=round(inversion * p.coste_poc_pct, 0),
        coste_operacion_anual=round(coste_op, 0),
        beneficio_neto_anual=round(beneficio, 0),
        payback_meses=round(payback, 1) if payback is not None else None,
        roi_3_anios=round(roi3, 2) if roi3 is not None else None,
        recomendacion=recomendacion,
        motivo=motivo,
        alertas=alertas(f, payback),
        desglose={k: round(v, 1) for k, v in desglose.items()},
        contribuciones={k: round(v, 2) for k, v in contribuciones.items()},
    )


def recomendar(
    valor: float, viabilidad: float, maduro: bool, f: CasoFicha, u: Umbrales, payback: float | None
):
    """Reglas en orden de prioridad. Cada salida lleva su motivo legible."""
    if f.categoria_ai_act == "prohibido":
        return "descartar", "Es una práctica prohibida por el Reglamento Europeo de IA."
    if valor < u.valor_minimo:
        return "descartar", f"El valor ({valor:.0f}) no alcanza el mínimo ({u.valor_minimo:.0f})."
    if payback is None:
        return "descartar", "No compensa: el coste anual de operar la solución supera el ahorro."
    if payback > u.payback_maximo:
        return "descartar", f"No compensa: la inversión tardaría {meses(payback)} en recuperarse."
    if not maduro:
        return "mejorar_proceso", (
            "Hay valor, pero el proceso no está listo: "
            f"estandarización {f.estandarizacion_proceso.puntuacion}/5, "
            f"datos {f.disponibilidad_datos.puntuacion}/5."
        )
    if f.categoria_ai_act == "alto_riesgo":
        return "poc", (
            f"Hay valor ({valor:.0f}), pero es un sistema de alto riesgo según el AI Act: "
            "exige supervisión humana y evaluación de conformidad antes de producción."
        )
    if f.riesgo.puntuacion > u.riesgo_maximo_automatizar:
        return "poc", f"Hay valor ({valor:.0f}), pero el riesgo ({f.riesgo.puntuacion}/5) obliga a validar antes."
    if viabilidad >= u.viabilidad_automatizar and payback > u.payback_automatizar:
        return "poc", (
            f"Es viable ({viabilidad:.0f}), pero tarda {meses(payback)} en recuperarse: "
            "una PoC debe confirmar el ahorro antes de invertir."
        )
    if viabilidad >= u.viabilidad_automatizar:
        return "automatizar_ya", (
            f"Valor {valor:.0f} y viabilidad {viabilidad:.0f} con riesgo controlado; "
            f"se recupera en {meses(payback)}."
        )
    return "poc", f"Hay valor ({valor:.0f}), pero la viabilidad ({viabilidad:.0f}) está por validar."


def alertas(f: CasoFicha, payback: float | None) -> list[str]:
    out = []
    lo, hi = REFERENCIA_AUTOMATIZABLE.get(f.tipo_solucion, REFERENCIA_AUTOMATIZABLE["otro"])
    if f.porcentaje_automatizable > hi:
        out.append(
            f"El {f.porcentaje_automatizable} % automatizable supera el rango habitual para este tipo "
            f"de solución ({lo}-{hi} %): conviene validarlo."
        )
    if f.origen_cifras == "estimado":
        out.append("Las cifras son estimaciones de la IA: valídalas con el equipo antes de decidir.")
    if f.categoria_ai_act in ("alto_riesgo", "transparencia"):
        out.append(f"AI Act: {f.motivo_ai_act}")
    if payback is not None and payback > 24:
        out.append(f"La inversión tarda {meses(payback)} en recuperarse.")
    return out


# --- Contrafactuales: qué haría falta para cambiar la recomendación --------
ORDEN = {"descartar": 0, "mejorar_proceso": 1, "poc": 2, "automatizar_ya": 3}
NOMBRES_FACTOR = {
    "disponibilidad_datos": "Datos",
    "estandarizacion_proceso": "Estandarización",
    "facilidad_integracion": "Integración",
    "tolerancia_error": "Tolerancia al error",
    "riesgo": "Riesgo",
    "impacto_calidad": "Calidad",
    "potencial_negocio": "Negocio",
}
NOMBRES_REC = {"descartar": "descartar", "mejorar_proceso": "mejorar el proceso", "poc": "PoC", "automatizar_ya": "automatizar ya"}


def que_cambiaria(
    f: CasoFicha, pesos: Pesos = PESOS_DEFECTO, umbrales: Umbrales = UMBRALES_DEFECTO, n_apoyos: int = 0
) -> tuple[str, list[str]]:
    """Cambios mínimos (de uno en uno) que alteran la recomendación.

    Si el caso no está en «automatizar ya», busca qué lo mejoraría; si ya lo está, qué lo pondría en riesgo.
    Devuelve (título, frases)."""
    base = puntuar(f, pesos, umbrales, n_apoyos).recomendacion
    mejorar = base != "automatizar_ya"
    candidatos: list[tuple[int, str, CasoFicha]] = []

    for campo, nombre in NOMBRES_FACTOR.items():
        actual = getattr(f, campo).puntuacion
        pasos = (-1, -2) if (campo == "riesgo") == mejorar else (1, 2)
        for delta in pasos:
            nuevo = actual + delta
            if 1 <= nuevo <= 5:
                factor = getattr(f, campo).model_copy(update={"puntuacion": nuevo})
                verbo = "subiera" if delta > 0 else "bajara"
                candidatos.append((abs(delta), f"{nombre}|si la nota de {nombre} {verbo} de {actual} a {nuevo}", f.model_copy(update={campo: factor})))
    signo = 1 if mejorar else -1
    for delta in (10, 20):
        pct = f.porcentaje_automatizable + signo * delta
        if 0 < pct <= 100:
            candidatos.append((delta // 10, f"pct|si el % automatizable fuera {pct} % en vez de {f.porcentaje_automatizable} %",
                               f.model_copy(update={"porcentaje_automatizable": pct})))
    for i, factor_vol in enumerate((1.5, 2.0, 3.0) if mejorar else (0.66, 0.5)):
        frec = round(f.frecuencia_veces_mes * factor_vol, 1)
        candidatos.append((i + 1, f"vol|si el volumen fuera {frec:g} veces/mes en vez de {f.frecuencia_veces_mes:g}",
                           f.model_copy(update={"frecuencia_veces_mes": frec})))

    frases, vistos = [], set()
    for _coste, etiqueta, ficha in sorted(candidatos, key=lambda c: c[0]):
        grupo, texto = etiqueta.split("|", 1)
        rec = puntuar(ficha, pesos, umbrales, n_apoyos).recomendacion
        cambia = ORDEN[rec] > ORDEN[base] if mejorar else ORDEN[rec] < ORDEN[base]
        if cambia and grupo not in vistos:
            vistos.add(grupo)
            frases.append(f"{texto[0].upper()}{texto[1:]} → **{NOMBRES_REC[rec]}**")
        if len(frases) == 4:
            break
    if mejorar and not frases and base == "descartar":
        frases.append(
            f"Ningún cambio razonable de un solo factor lo hace rentable: libera {horas_ahorradas(f):,.0f} h/año "
            "y no compensa la inversión. Mejor una solución sencilla sin IA.".replace(",", ".")
        )
    if f.categoria_ai_act in ("alto_riesgo", "prohibido") and mejorar:
        frases.append("La categoría AI Act no se puede «mejorar»: exige supervisión humana o un rediseño del caso.")
    titulo = "Qué haría falta para subir de nivel" if mejorar else "Qué lo pondría en riesgo"
    return titulo, frases
