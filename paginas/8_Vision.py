import streamlit as st

from radar import estilo
from radar.ui import casos_puntuados, configurar_pagina, euros_corto, horas, tabla

configurar_pagina("Visión")

estilo.cabecera(
    "De prototipo a sistema vivo",
    "Hoy es el embrión del Mapa de Oportunidades IA de Integra. Así crece en los próximos 12 meses.",
    kicker="Paso 3 · Ejecutar",
    destacado="sistema vivo",
)

df = tabla(casos_puntuados())
acc = df[df["rec"].isin(["automatizar_ya", "poc"])] if not df.empty else df

# --- Escenario de escala ---------------------------------------------------
st.subheader("📈 ¿Y si lo abrimos a toda Integra?")
st.caption("Escenario ilustrativo: extrapola lo recogido hasta ahora. No es una previsión.")
c1, c2 = st.columns([2, 3])
cobertura = c1.slider(
    "Los casos recogidos representan este % de los procesos de Integra",
    min_value=5, max_value=100, value=15, step=5, format="%d %%",
)
h = acc["Horas/año"].sum() if not acc.empty else 0
e = acc["€/año"].sum() if not acc.empty else 0
with c2:
    a, b, c = st.columns(3)
    a.metric("Horas/año liberables", horas(h / (cobertura / 100)), border=True)
    b.metric("Ahorro potencial/año", euros_corto(e / (cobertura / 100)), border=True)
    c.metric("Equivalente en personas", f"{h / (cobertura / 100) / 1650:.0f} FTE", border=True,
             help="1 FTE = 1.650 h/año. Tiempo que pasa a trabajo de más valor, no reducción de plantilla.")

st.divider()
izq, der = st.columns(2)
with izq:
    st.subheader("🔌 Puerta de entrada en el día a día")
    st.markdown(
        "- **Bot en Microsoft Teams**: cualquiera cuenta su problema donde ya trabaja.\n"
        "- **Encuesta trimestral en Forms** que alimenta la carga masiva.\n"
        "- **Inicio de sesión con Entra ID** y datos en **SharePoint / Dataverse**.\n"
        "- Todo sobre el stack en el que Integra es **Top Partner de Microsoft**."
    )
    st.subheader("🎯 Un modelo que aprende")
    st.markdown(
        "- Cada caso en producción registra su **ahorro real** (ya en *Seguimiento*).\n"
        "- La desviación real/estimado **recalibra** el % automatizable y los pesos.\n"
        "- Catálogo de referencias por tipo de solución con **ahorros típicos** contrastados."
    )
with der:
    st.subheader("⚖️ Gobierno de la IA desde el diseño")
    st.markdown(
        "- Clasificación **AI Act** automática en cada caso (alto riesgo → PoC con supervisión humana).\n"
        "- Supuestos y nivel de confianza visibles: nada se decide con cifras sin validar.\n"
        "- Fórmula y reglas **auditables** y calibrables por el comité de dirección."
    )
    st.subheader("💼 Del ahorro interno al negocio")
    st.markdown(
        "- Cada caso resuelto dentro es una **referencia vendible** a más de 3.000 clientes.\n"
        "- El propio Radar es un **servicio de consultoría**: «Mapa de Oportunidades IA» para clientes.\n"
        "- Ranking de participación por áreas, en la línea de **Los Juegos del Talento**."
    )

st.divider()
st.subheader("🗺️ Hoja de ruta del Radar")
r1, r2, r3, r4 = st.columns(4)
for col, (t, txt) in zip(
    [r1, r2, r3, r4],
    [
        ("T1 · Piloto", "3 áreas, bot de Teams y primeras 3 implantaciones «automatizar ya»."),
        ("T2 · Escala", "Encuesta a toda la plantilla, comité mensual de priorización."),
        ("T3 · Aprende", "Ahorro real medido, recalibración del modelo y catálogo de referencias."),
        ("T4 · Vende", "Radar como servicio para clientes y casos internos como referencias comerciales."),
    ],
    strict=True,
):
    with col.container(border=True, height=150):
        st.markdown(f"**{t}**")
        st.write(txt)
