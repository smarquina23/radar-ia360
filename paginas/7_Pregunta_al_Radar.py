import streamlit as st

from radar import estilo, ia
from radar.llm import ErrorLLM
from radar.ui import casos_puntuados, configurar_pagina, escribir_en_directo

configurar_pagina("Pregunta al Radar")

estilo.cabecera(
    "Pregunta al Radar",
    "Pregunta en lenguaje natural sobre el Mapa de Oportunidades. Responde solo con los datos del mapa y cita los casos.",
    kicker="Paso 2 · Decidir",
    destacado="Radar",
    siguiente="Elige una pregunta sugerida o escribe la tuya",
)

PREGUNTAS = [
    "¿Qué 3 iniciativas aprobarías mañana y por qué?",
    "¿Qué podemos automatizar en Personas (RRHH) y con qué riesgos?",
    "¿Qué casos internos podríamos convertir en un servicio para clientes?",
    "¿Dónde se pierden más horas y qué haría falta para atacarlo?",
]

puntuados = casos_puntuados()
filas = ia.filas_mapa(puntuados)

st.session_state.setdefault("chat_mapa", [])
historial = st.session_state.chat_mapa

for q, a in historial:
    with st.chat_message("user"):
        st.markdown(q)
    with st.chat_message("assistant", avatar=str(estilo.ICONO)):
        st.markdown(a)

pregunta = None
if not historial:
    cols = st.columns(2)
    for i, q in enumerate(PREGUNTAS):
        if cols[i % 2].button(q, width="stretch"):
            pregunta = q

pregunta = st.chat_input("Pregunta lo que quieras sobre el mapa…") or pregunta
if pregunta:
    with st.chat_message("user"):
        st.markdown(pregunta)
    try:
        with st.chat_message("assistant", avatar=str(estilo.ICONO)):
            respuesta = escribir_en_directo(ia.preguntar_mapa(pregunta, filas), "Consultando el mapa…")
        historial.append((pregunta, respuesta))
    except ErrorLLM as e:
        st.error(str(e))

if historial and st.button("Nueva conversación"):
    st.session_state.chat_mapa = []
    st.rerun()
