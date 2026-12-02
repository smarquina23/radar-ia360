import plotly.graph_objects as go
import streamlit as st

from radar import estilo
from radar.config import ESTADOS, RECOMENDACIONES
from radar.storage import guardar_caso
from radar.ui import AZUL, GRIS, casos_puntuados, configurar_pagina, horas

configurar_pagina("Seguimiento")

estilo.cabecera(
    "Seguimiento de iniciativas",
    "El Radar no termina en la recomendación: cada caso avanza por su ciclo de vida y, cuando llega a "
    "producción, se mide el ahorro real para calibrar las estimaciones.",
    kicker="Paso 3 · Ejecutar",
    destacado="Seguimiento",
    siguiente="Mueve un caso de estado y registra su ahorro real",
)

puntuados = casos_puntuados()
if not puntuados:
    st.info("Aún no hay casos.")
    st.stop()

# --- Tablero ---------------------------------------------------------------
columnas = st.columns(len(ESTADOS))
for col, (estado, etiqueta) in zip(columnas, ESTADOS.items(), strict=True):
    casos_estado = sorted([(c, r) for c, r in puntuados if c.estado == estado], key=lambda x: -x[1].oportunidad)
    col.markdown(f"**{etiqueta}** · {len(casos_estado)}")
    with col.container(height=420):
        for c, r in casos_estado:
            with st.container(border=True):
                st.markdown(f"{RECOMENDACIONES[r.recomendacion]['icono']} **{c.ficha.titulo}**")
                st.caption(f"{c.ficha.area} · {horas(r.horas_ahorradas_anio)}/año")

# --- Mover un caso ---------------------------------------------------------
st.divider()
st.subheader("Actualizar un caso")
por_id = {c.id: (c, r) for c, r in puntuados}
ids = sorted(por_id, key=lambda i: -por_id[i][1].oportunidad)
a, b, c = st.columns([3, 2, 2])
caso_id = a.selectbox("Caso", ids, format_func=lambda i: f"{por_id[i][0].ficha.titulo} · {ESTADOS[por_id[i][0].estado]}")
caso, res = por_id[caso_id]
nuevo_estado = b.selectbox("Nuevo estado", list(ESTADOS), index=list(ESTADOS).index(caso.estado), format_func=ESTADOS.get)
real = c.number_input(
    "Ahorro real medido (h/año)",
    min_value=0.0,
    value=float(caso.ahorro_real_horas_anio or 0.0),
    step=10.0,
    disabled=nuevo_estado != "en_produccion",
    help=f"Estimación del Radar: {res.horas_ahorradas_anio:,.0f} h/año",
)
if st.button("Guardar cambios", type="primary"):
    caso.estado = nuevo_estado
    caso.ahorro_real_horas_anio = real if nuevo_estado == "en_produccion" and real > 0 else None
    guardar_caso(caso)
    st.toast(f"«{caso.ficha.titulo}» → {ESTADOS[nuevo_estado]}")
    st.rerun()

# --- Calibración -----------------------------------------------------------
st.divider()
st.subheader("🎯 Precisión del Radar")
medidos = [(c, r) for c, r in puntuados if c.estado == "en_produccion" and c.ahorro_real_horas_anio]
if not medidos:
    st.info("Cuando haya casos en producción con ahorro real medido, aquí verás cuánto acierta el Radar.")
    st.stop()

ratios = [c.ahorro_real_horas_anio / r.horas_ahorradas_anio for c, r in medidos if r.horas_ahorradas_anio]
ratio = sum(ratios) / len(ratios)
k1, k2, k3 = st.columns(3)
k1.metric("Casos medidos", len(medidos), border=True)
k2.metric("Ahorro real / estimado", f"{ratio:.0%}", border=True)
k3.metric("Horas reales liberadas/año", horas(sum(c.ahorro_real_horas_anio for c, _ in medidos)), border=True)
if ratio < 0.9:
    st.warning(f"El Radar sobreestima un {1 - ratio:.0%}: conviene ser más conservador con el % automatizable.")
elif ratio > 1.1:
    st.info(f"El Radar subestima un {ratio - 1:.0%}: las estimaciones son prudentes.")
else:
    st.success("Las estimaciones del Radar están dentro de ±10 % del ahorro real.")

titulos = [c.ficha.titulo[:30] for c, _ in medidos]
fig = go.Figure(
    [
        go.Bar(name="Estimado", x=titulos, y=[r.horas_ahorradas_anio for _, r in medidos],
               marker=dict(color=GRIS, cornerradius=4), hovertemplate="%{x}<br>Estimado: %{y:,.0f} h/año<extra></extra>"),
        go.Bar(name="Real", x=titulos, y=[c.ahorro_real_horas_anio for c, _ in medidos],
               marker=dict(color=AZUL, cornerradius=4), hovertemplate="%{x}<br>Real: %{y:,.0f} h/año<extra></extra>"),
    ]
)
fig.update_layout(barmode="group", bargap=0.35, bargroupgap=0.08, height=320, margin=dict(l=10, r=10, t=10, b=10),
                  yaxis=dict(title="h/año", showgrid=False), legend=dict(orientation="h", y=1.08, x=0))
st.plotly_chart(fig, width="stretch")
