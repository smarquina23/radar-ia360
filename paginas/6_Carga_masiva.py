import io
from concurrent.futures import ThreadPoolExecutor, as_completed

import pandas as pd
import streamlit as st

from radar import estilo, ia
from radar.config import AREAS, RAIZ
from radar.llm import ErrorLLM
from radar.models import Caso, Mensaje
from radar.storage import cargar_casos, guardar_casos
from radar.ui import configurar_pagina, enlace, etiqueta, puntuar_caso

configurar_pagina("Carga masiva")

estilo.cabecera(
    "Carga masiva desde Forms o Excel",
    "Así se escala a toda Integra: lanzad una encuesta de una pregunta («¿qué tarea te quita más tiempo?») "
    "y subid aquí las respuestas. Cada respuesta se convierte en una ficha puntuada del mapa.",
    kicker="Paso 1 · Recoger",
    destacado="Forms o Excel",
    siguiente="Descarga la plantilla, rellénala o sube la exportación de Forms",
)
PLANTILLA = (
    "Nombre;Área;¿Qué tarea te quita más tiempo y crees que podría hacerse mejor?\n"
    "Ana;Finanzas y Administración;Cada mes revisamos a mano 300 facturas de proveedores y las metemos en el ERP.\n"
)
st.download_button("⬇️ Plantilla CSV", data=PLANTILLA.encode("utf-8-sig"), file_name="plantilla_radar_ia360.csv", mime="text/csv")

EJEMPLO = RAIZ / "ejemplos" / "encuesta_forms.csv"
fichero = st.file_uploader("Respuestas de la encuesta (CSV o Excel)", type=["csv", "xlsx"])
usar_ejemplo = st.checkbox("Usar la encuesta de ejemplo (8 respuestas)", value=fichero is None)

try:
    if fichero is not None and not usar_ejemplo:
        datos = fichero.getvalue()
        if fichero.name.lower().endswith(".xlsx"):
            df = pd.read_excel(io.BytesIO(datos))
        else:
            df = pd.read_csv(io.BytesIO(datos), sep=None, engine="python")
    elif usar_ejemplo:
        df = pd.read_csv(EJEMPLO, sep=";")
    else:
        st.stop()
except Exception as e:
    st.error(f"No he podido leer el fichero: {e}")
    st.stop()

df = df.dropna(how="all")
st.dataframe(df, hide_index=True, width="stretch", height=240)

columnas = list(df.columns)
texto_por_defecto = max(columnas, key=lambda c: df[c].astype(str).str.len().mean())
def indice(*claves: str) -> int:
    """Posición (en la lista con «(ninguna)» delante) de la primera columna que contiene alguna clave."""
    for i, col in enumerate(columnas):
        if any(k in col.lower() for k in claves):
            return i + 1
    return 0


a, b, c = st.columns(3)
col_texto = a.selectbox("Columna con el problema", columnas, index=columnas.index(texto_por_defecto))
col_area = b.selectbox("Columna con el área (opcional)", ["(ninguna)"] + columnas, index=indice("área", "area", "departamento"))
col_autor = c.selectbox("Columna con el nombre (opcional)", ["(ninguna)"] + columnas, index=indice("nombre", "name", "autor"))

filas = [
    (
        str(fila[col_texto]).strip(),
        str(fila[col_area]).strip() if col_area != "(ninguna)" and pd.notna(fila[col_area]) else None,
        str(fila[col_autor]).strip() if col_autor != "(ninguna)" and pd.notna(fila[col_autor]) else "",
    )
    for _, fila in df.iterrows()
    if pd.notna(fila[col_texto]) and len(str(fila[col_texto]).strip()) > 20
]


def procesar(texto: str, area: str | None, autor: str) -> Caso:
    conv = [Mensaje(role="user", content=texto)]
    ficha = ia.extraer_ficha(conv, area if area in AREAS else None, origen="encuesta")
    return Caso(autor=autor, origen="encuesta", conversacion=conv, ficha=ficha)


if st.button(f"🚀 Procesar {len(filas)} respuestas", type="primary", disabled=not filas):
    progreso = st.progress(0.0, text="Analizando respuestas…")
    nuevos, errores = [], []
    with ThreadPoolExecutor(max_workers=4) as pool:
        futuros = {pool.submit(procesar, *f): f for f in filas}
        for i, fut in enumerate(as_completed(futuros), 1):
            try:
                nuevos.append(fut.result())
            except ErrorLLM as e:
                errores.append(f"«{futuros[fut][0][:60]}…»: {e}")
            progreso.progress(i / len(filas), text=f"Analizadas {i} de {len(filas)}")
    if nuevos:
        guardar_casos(cargar_casos() + nuevos)
    progreso.empty()
    st.session_state["carga_resultado"] = ([c.id for c in nuevos], errores)
    st.rerun()

if res := st.session_state.get("carga_resultado"):
    ids, errores = res
    por_id = {c.id: c for c in cargar_casos()}
    nuevos = [por_id[i] for i in ids if i in por_id]
    if nuevos:
        st.success(f"{len(nuevos)} casos añadidos al mapa.")
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Caso": c.ficha.titulo,
                        "Área": c.ficha.area,
                        "Recomendación": etiqueta((r := puntuar_caso(c)).recomendacion),
                        "Oportunidad": r.oportunidad,
                        "Horas/año": r.horas_ahorradas_anio,
                    }
                    for c in nuevos
                ]
            ).sort_values("Oportunidad", ascending=False),
            hide_index=True,
            width="stretch",
            column_config={"Oportunidad": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.0f"),
                           "Horas/año": st.column_config.NumberColumn(format="localized")},
        )
        enlace("paginas/2_Mapa.py", label="Ver el mapa actualizado", icon="🗺️")
    for e in errores:
        st.error(e)
