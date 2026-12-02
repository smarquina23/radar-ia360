import streamlit as st

from radar import estilo
from radar.config import RECOMENDACIONES
from radar.storage import borrar_caso, reiniciar_con_semilla
from radar.ui import (
    COLUMNAS_TABLA,
    barra_pesos,
    casos_puntuados,
    configurar_pagina,
    mostrar_resultado,
    tabla,
)

configurar_pagina("Casos")
barra_pesos()

estilo.cabecera(
    "Detalle de casos",
    "Busca, filtra y abre cualquier caso: verás de dónde sale su puntuación, qué haría falta para cambiarla y "
    "podrás corregir sus cifras en directo.",
    kicker="Paso 2 · Decidir",
    destacado="casos",
    siguiente="Selecciona una fila de la tabla para abrir su ficha",
)

puntuados = casos_puntuados()
if not puntuados:
    st.info("Aún no hay casos.")
    st.stop()

df = tabla(puntuados)
por_id = {c.id: (c, r) for c, r in puntuados}

f1, f2, f3 = st.columns(3)
areas = f1.multiselect("Área", sorted(df["Área"].unique()), placeholder="Todas")
recs = f2.multiselect("Recomendación", list(RECOMENDACIONES), format_func=lambda r: RECOMENDACIONES[r]["etiqueta"], placeholder="Todas")
buscar = f3.text_input("Buscar", placeholder="factura, CAU, contrato…")
if areas:
    df = df[df["Área"].isin(areas)]
if recs:
    df = df[df["rec"].isin(recs)]
if buscar:
    df = df[df["Caso"].str.contains(buscar, case=False, regex=False) | df["Área"].str.contains(buscar, case=False, regex=False)]

if df.empty:
    st.info("Ningún caso coincide con los filtros.")
    st.stop()

df = df.reset_index(drop=True)
evento = st.dataframe(
    df.drop(columns=["id", "rec"]),
    hide_index=True,
    width="stretch",
    column_config=COLUMNAS_TABLA,
    on_select="rerun",
    selection_mode="single-row",
    key="tabla_casos",
)

# Caso elegido: fila seleccionada > caso pulsado en el mapa > el de mayor oportunidad
filas = getattr(getattr(evento, "selection", None), "rows", []) or []
if filas:
    caso_id = df.loc[filas[0], "id"]
elif st.session_state.get("caso_sel") in set(df["id"]):
    caso_id = st.session_state["caso_sel"]
else:
    caso_id = df.loc[0, "id"]
st.session_state["caso_sel"] = caso_id

st.divider()
caso, resultado = por_id[caso_id]
mostrar_resultado(caso, resultado)

with st.popover("🗑️ Borrar este caso"):
    st.write(f"¿Borrar «{caso.ficha.titulo}»? No se puede deshacer.")
    if st.button("Sí, borrar", type="primary"):
        borrar_caso(caso.id)
        st.session_state.pop("caso_sel", None)
        st.rerun()

if caso.conversacion:
    with st.expander("Ver entrevista original"):
        for m in caso.conversacion:
            with st.chat_message(m.role, avatar=str(estilo.ICONO) if m.role == "assistant" else None):
                st.markdown(m.content)
                if m.adjuntos:
                    st.caption("📎 " + ", ".join(x.nombre for x in m.adjuntos))

with st.sidebar:
    with st.popover("Restaurar casos de ejemplo", width="stretch"):
        st.warning("Borra TODOS los casos (también los de las entrevistas) y recarga los de ejemplo.")
        if st.button("Sí, borrar y restaurar", type="primary"):
            reiniciar_con_semilla()
            st.session_state.pop("caso_sel", None)
            st.rerun()
