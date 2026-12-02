"""Hoja de ruta a 12 meses y optimizador de cartera.

Cada caso accionable se convierte en fases (mejora de proceso → PoC → implantación) que se
asignan a los equipos disponibles en orden de prioridad, respetando presupuesto y horizonte.
El ahorro empieza a contar cuando termina la implantación."""

from __future__ import annotations

from dataclasses import dataclass, field

from .config import COSTE_MEJORA_PROCESO, COSTE_MES_EQUIPO
from .models import Caso, Resultado

DURACION_POC = 1.5  # meses
DURACION_MEJORA = 2.0  # meses


@dataclass
class Fase:
    caso_id: str
    titulo: str
    area: str
    fase: str  # "Mejora del proceso" | "PoC" | "Implantación"
    inicio: float  # mes (0 = inicio del plan)
    fin: float
    equipo: int
    coste: float


@dataclass
class Plan:
    fases: list[Fase] = field(default_factory=list)
    incluidos: list[str] = field(default_factory=list)
    fuera: list[tuple[str, str]] = field(default_factory=list)  # (titulo, motivo)
    inversion: float = 0.0
    ahorro_mensual: list[float] = field(default_factory=list)  # ahorro neto de cada mes (1..horizonte)
    ahorro_anual_regimen: float = 0.0  # ahorro neto anual una vez implantado todo lo planificado

    @property
    def mes_equilibrio(self) -> int | None:
        """Primer mes en que el ahorro acumulado del plan iguala la inversión (None si no ocurre en el horizonte)."""
        for mes, total in enumerate(self.ahorro_acumulado, 1):
            if self.inversion and total >= self.inversion:
                return mes
        return None

    @property
    def ahorro_acumulado(self) -> list[float]:
        total, out = 0.0, []
        for m in self.ahorro_mensual:
            total += m
            out.append(total)
        return out


def duracion_implantacion(r: Resultado) -> float:
    return min(6.0, max(1.0, round(r.coste_implantacion / COSTE_MES_EQUIPO * 2) / 2))


def fases_de(c: Caso, r: Resultado) -> list[tuple[str, float, float]]:
    """(nombre, duración en meses, coste) de cada fase según la recomendación y el estado."""
    impl = ("Implantación", duracion_implantacion(r), r.coste_implantacion)
    poc = ("PoC", DURACION_POC, r.coste_poc)
    if c.estado == "poc":  # la PoC ya está en marcha: solo queda implantar
        return [impl]
    return {
        "automatizar_ya": [impl],
        "poc": [poc, impl],
        "mejorar_proceso": [("Mejora del proceso", DURACION_MEJORA, COSTE_MEJORA_PROCESO), poc],
    }.get(r.recomendacion, [])


def planificar(
    casos: list[tuple[Caso, Resultado]],
    equipos: int = 2,
    presupuesto: float = 150000,
    horizonte: int = 12,
    criterio: str = "oportunidad",
) -> Plan:
    plan = Plan(ahorro_mensual=[0.0] * horizonte)
    candidatos = [
        (c, r) for c, r in casos
        if r.recomendacion != "descartar" and c.estado not in ("en_produccion", "descartado")
    ]
    if criterio == "retorno":  # € ahorrados por € invertido
        candidatos.sort(key=lambda x: x[1].beneficio_neto_anual / max(x[1].coste_implantacion, 1), reverse=True)
    else:
        candidatos.sort(key=lambda x: x[1].oportunidad, reverse=True)

    libre = [0.0] * max(1, equipos)
    for c, r in candidatos:
        fases = fases_de(c, r)
        if not fases:
            continue
        coste = sum(f[2] for f in fases)
        if plan.inversion + coste > presupuesto:
            plan.fuera.append((c.ficha.titulo, "sin presupuesto"))
            continue
        equipo = min(range(len(libre)), key=lambda i: libre[i])
        t = libre[equipo]
        if t >= horizonte:
            plan.fuera.append((c.ficha.titulo, "sin capacidad en 12 meses"))
            continue
        for nombre, dur, coste_fase in fases:
            plan.fases.append(Fase(c.id, c.ficha.titulo, c.ficha.area, nombre, t, t + dur, equipo + 1, coste_fase))
            t += dur
        libre[equipo] = t
        plan.inversion += coste
        plan.incluidos.append(c.id)

        if fases[-1][0] == "Implantación":
            mensual = r.beneficio_neto_anual / 12
            plan.ahorro_anual_regimen += r.beneficio_neto_anual
            for mes in range(horizonte):
                # El ahorro cuenta a partir del mes siguiente a terminar la implantación.
                if mes + 1 > t:
                    plan.ahorro_mensual[mes] += mensual
    return plan
