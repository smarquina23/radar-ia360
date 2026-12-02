r"""Ejecuta contra la API real todo lo que se enseña en la demo y lo graba en demo_cache/.
Después, el modo sin conexión reproduce estas respuestas reales aunque falle la wifi.

Sirve también como prueba de humo de todas las llamadas a Claude (coste: céntimos).
Uso:  .venv\Scripts\python scripts\grabar_demo.py
"""

import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import pandas as pd  # noqa: E402

from radar import demo, ia, llm  # noqa: E402
from radar.models import Mensaje  # noqa: E402
from radar.scoring import puntuar  # noqa: E402
from radar.semilla import casos_semilla  # noqa: E402

PREGUNTAS = [
    "¿Qué 3 iniciativas aprobarías mañana y por qué?",
    "¿Qué podemos automatizar en Personas (RRHH) y con qué riesgos?",
    "¿Qué casos internos podríamos convertir en un servicio para clientes?",
    "¿Dónde se pierden más horas y qué haría falta para atacarlo?",
]
DUPLICADO = demo.GUION_DUPLICADO


def paso(nombre: str):
    print(f"\n▶ {nombre}", flush=True)
    return time.perf_counter()


def entrevista(mensajes: list[str]) -> list[Mensaje]:
    conv: list[Mensaje] = []
    for texto in mensajes:
        conv.append(Mensaje(role="user", content=texto))
        t = ia.TurnoEntrevista(conv)
        print("   RADAR:", "".join(t).strip().replace("\n", " ")[:160], "| completa:", t.completa)
        conv.append(Mensaje(role="assistant", content=t.texto))
        if t.completa:
            break
    return conv


def main():
    if not llm.hay_clave():
        sys.exit("Falta ANTHROPIC_API_KEY en .env")
    casos = casos_semilla()
    t0 = paso("1. Entrevista del guion")
    conv = entrevista(demo.GUION_USUARIO)
    ficha = ia.extraer_ficha(conv)
    r = puntuar(ficha)
    print(f"   Ficha: {ficha.titulo} | {ficha.area} | AI Act {ficha.categoria_ai_act} | {r.recomendacion} — {r.motivo}")
    print("   ¿Duplicado?:", ia.buscar_similar(ficha, casos))
    print("   Informe:", ia.redactar_informe(ficha, r).resumen_ejecutivo[:160])
    print(f"   ({time.perf_counter() - t0:.0f} s)")

    t0 = paso("2. Caso duplicado (facturas de subcontratistas)")
    conv = entrevista(DUPLICADO)
    ficha = ia.extraer_ficha(conv)
    sim = ia.buscar_similar(ficha, casos)
    print(f"   Ficha: {ficha.titulo} → duplicado de: {sim.ficha.titulo if sim else 'NINGUNO (revisar prompt)'}")
    print(f"   ({time.perf_counter() - t0:.0f} s)")

    t0 = paso("3. Patrones transversales")
    for tema in ia.detectar_patrones(casos).temas:
        print(f"   - {tema.nombre}: {len(tema.ids_casos)} casos")
    print(f"   ({time.perf_counter() - t0:.0f} s)")

    t0 = paso("4. Preguntas al Radar")
    filas = ia.filas_mapa([(c, puntuar(c.ficha, n_apoyos=len(c.apoyos))) for c in casos])
    for q in PREGUNTAS:
        print("   ?", q, "\n    ", "".join(ia.preguntar_mapa(q, filas)).strip().replace("\n", " ")[:160])
    print(f"   ({time.perf_counter() - t0:.0f} s)")

    t0 = paso("5. Encuesta de ejemplo (carga masiva)")
    df = pd.read_csv(RAIZ / "ejemplos" / "encuesta_forms.csv", sep=";")
    col = df.columns[-1]
    for _, fila in df.iterrows():
        f = ia.extraer_ficha([Mensaje(role="user", content=str(fila[col]))], fila["Área"], origen="encuesta")
        print(f"   - {f.titulo} → {puntuar(f).recomendacion}")
    print(f"   ({time.perf_counter() - t0:.0f} s)")

    print(f"\n✅ Todo grabado en {llm.CACHE_PATH.relative_to(RAIZ)}. El modo sin conexión ya reproduce respuestas reales.")


if __name__ == "__main__":
    main()
