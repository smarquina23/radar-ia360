"""Punto de entrada: navegación agrupada según la historia del pitch (Recoger → Decidir → Ejecutar)."""

import streamlit as st

paginas = {
    "": [st.Page("paginas/0_Inicio.py", title="Inicio", icon="📡", default=True)],
    "Recoger": [
        st.Page("paginas/1_Entrevista.py", title="Entrevista", icon="🎙️"),
        st.Page("paginas/6_Carga_masiva.py", title="Carga masiva", icon="📥"),
    ],
    "Decidir": [
        st.Page("paginas/2_Mapa.py", title="Mapa de Oportunidades", icon="🗺️"),
        st.Page("paginas/3_Hoja_de_ruta.py", title="Hoja de ruta", icon="🗓️"),
        st.Page("paginas/4_Casos.py", title="Casos", icon="📋"),
        st.Page("paginas/7_Pregunta_al_Radar.py", title="Pregunta al Radar", icon="💬"),
    ],
    "Ejecutar": [
        st.Page("paginas/5_Seguimiento.py", title="Seguimiento", icon="🚦"),
        st.Page("paginas/8_Vision.py", title="Visión", icon="🚀"),
    ],
}

st.navigation(paginas).run()
