import streamlit as st

from radar import estilo
from radar.config import RECOMENDACIONES
from radar.ui import (
    casos_puntuados,
    configurar_pagina,
    enlace,
    euros_corto,
    horas,
    tabla,
)

configurar_pagina("Inicio")

estilo.cabecera(
    "Radar IA360 de oportunidades",
    "Un consultor interno con IA que escucha a los equipos de Integra, puntúa cada problema con una fórmula "
    "transparente y propone qué hacer: automatizar ya, PoC, mejorar el proceso o descartar.",
    kicker="Integra Tecnología · Mapa de Oportunidades IA",
    destacado="IA360",
    siguiente="¿Qué trabajo hacemos hoy que no deberíamos seguir haciendo igual dentro de doce meses?",
)

cta1, cta2, _ = st.columns([1.3, 1.1, 2.2])
if cta1.button("🎙️ Cuéntanos tu problema (2 min)", type="primary", width="stretch"):
    st.switch_page("paginas/1_Entrevista.py")
if cta2.button("🗺️ Ver el mapa", width="stretch"):
    st.switch_page("paginas/2_Mapa.py")

df = tabla(casos_puntuados())
if not df.empty:
    acc = df[df["rec"].isin(["automatizar_ya", "poc"])]
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Casos en el mapa", len(df), border=True)
    k2.metric("Horas/año liberables", horas(acc["Horas/año"].sum()), border=True)
    k3.metric("Ahorro potencial/año", euros_corto(acc["€/año"].sum()), border=True)
    k4.metric("Inversión necesaria", euros_corto(acc["Inversión"].sum()), border=True)

st.markdown("## Cómo funciona")
a, b, c = st.columns(3)
with a:
    estilo.paso("01", "Recoger", "La IA entrevista como un consultor (también con Excel, PDF o capturas) o procesa en bloque una encuesta de Forms. Si otra área ya planteó el problema, se suma como apoyo.")
    enlace("paginas/1_Entrevista.py", label="Entrevista", icon="🎙️")
    enlace("paginas/6_Carga_masiva.py", label="Carga masiva", icon="📥")
with b:
    estilo.paso("02", "Decidir", "Fórmula visible: valor × viabilidad, retorno de la inversión y riesgo AI Act. Las reglas deciden; la IA solo entiende y redacta.")
    enlace("paginas/2_Mapa.py", label="Mapa de Oportunidades", icon="🗺️")
    enlace("paginas/3_Hoja_de_ruta.py", label="Hoja de ruta 12 meses", icon="🗓️")
    enlace("paginas/7_Pregunta_al_Radar.py", label="Pregunta al Radar", icon="💬")
with c:
    estilo.paso("03", "Ejecutar", "Cada iniciativa avanza de propuesta a producción y se mide su ahorro real para calibrar el Radar.")
    enlace("paginas/5_Seguimiento.py", label="Seguimiento y precisión", icon="🚦")
    enlace("paginas/4_Casos.py", label="Detalle de casos", icon="📋")
    enlace("paginas/8_Vision.py", label="Visión", icon="🚀")

st.markdown("## Cómo decide")
izq, der = st.columns([3, 2])
with izq:
    st.markdown(
        "- **Valor** = 50 % ahorro de horas (escala logarítmica) + 20 % calidad + 15 % cliente + 15 % negocio + demanda de otras áreas\n"
        "- **Viabilidad** = 30 % datos + 25 % estandarización + 20 % integración + 15 % riesgo bajo + 10 % tolerancia al error\n"
        "- **Oportunidad** = 60 % valor + 40 % viabilidad\n"
        "- **Economía**: inversión por tipo de solución, coste de operación anual, plazo de recuperación y ROI a 3 años"
    )
    estilo.glosario()
with der:
    st.markdown(
        f"{RECOMENDACIONES['automatizar_ya']['icono']} **Automatizar ya**: viable, riesgo controlado y se recupera en ≤ 24 meses  \n"
        f"{RECOMENDACIONES['poc']['icono']} **PoC**: hay valor pero falta validar (viabilidad, riesgo o AI Act alto riesgo)  \n"
        f"{RECOMENDACIONES['mejorar_proceso']['icono']} **Mejorar el proceso antes**: sin estandarizar o sin datos  \n"
        f"{RECOMENDACIONES['descartar']['icono']} **Descartar**: poco valor, no se recupera en 36 meses o práctica prohibida"
    )
