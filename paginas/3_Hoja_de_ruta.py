import plotly.graph_objects as go
import streamlit as st

from radar import estilo
from radar.exportar import excel_mapa, html_mapa
from radar.roadmap import planificar
from radar.ui import (
    AZUL,
    barra_pesos,
    casos_puntuados,
    configurar_pagina,
    euros,
    euros_corto,
)

configurar_pagina("Hoja de ruta")
barra_pesos()

estilo.cabecera(
    "Hoja de ruta a 12 meses",
    "Qué hacemos, en qué orden y con qué equipo. Cada caso pasa por sus fases (mejora del proceso → PoC → "
    "implantación) y empieza a ahorrar cuando termina la implantación.",
    kicker="Paso 2 · Decidir",
    destacado="12 meses",
    siguiente="Mueve equipos y presupuesto: el plan se recalcula al instante",
)

puntuados = casos_puntuados()
if not puntuados:
    st.info("Aún no hay casos.")
    st.stop()

c1, c2, c3 = st.columns(3)
equipos = c1.slider("Equipos de proyecto en paralelo", 1, 5, 2)
presupuesto = c2.slider("Presupuesto anual (€)", 20000, 400000, 150000, 10000, format="%d €")
criterio = c3.radio(
    "Priorizar por",
    ["oportunidad", "retorno"],
    format_func=lambda x: {"oportunidad": "Puntuación de oportunidad", "retorno": "€ ahorrados por € invertido"}[x],
    horizontal=True,
)

plan = planificar(puntuados, equipos=equipos, presupuesto=presupuesto, criterio=criterio)
acumulado = plan.ahorro_acumulado

k0, k1, k2, k3, k4 = st.columns(5)
k0.metric("Se paga solo en", f"mes {plan.mes_equilibrio}" if plan.mes_equilibrio else "> 12 meses", border=True,
          help="Mes en que el ahorro neto acumulado iguala la inversión del plan.")
k1.metric("Iniciativas en el plan", len(plan.incluidos), border=True)
k2.metric("Inversión del año", euros_corto(plan.inversion), border=True)
k3.metric("Ahorro neto en 12 meses", euros_corto(acumulado[-1] if acumulado else 0), border=True,
          help="Solo cuenta desde que cada implantación termina.")
k4.metric("Ahorro anual en régimen", euros_corto(plan.ahorro_anual_regimen), border=True,
          help="Lo que ahorrará cada año todo lo implantado en el plan.")

# --- Gantt -----------------------------------------------------------------
COLORES = {"Mejora del proceso": "#f2a600", "PoC": "#257de0", "Implantación": "#00b894"}
if plan.fases:
    orden = list(dict.fromkeys(f.titulo for f in plan.fases))
    gantt = go.Figure()
    for nombre, color in COLORES.items():
        fs = [f for f in plan.fases if f.fase == nombre]
        if not fs:
            continue
        gantt.add_trace(
            go.Bar(
                y=[f.titulo for f in fs],
                x=[f.fin - f.inicio for f in fs],
                base=[f.inicio for f in fs],
                orientation="h",
                name=nombre,
                marker=dict(color=color, cornerradius=4, line=dict(color="white", width=2)),
                customdata=[[f.area, f.equipo, f.coste, f.inicio + 1, f.fin] for f in fs],
                hovertemplate=(
                    "<b>%{y}</b><br>" + nombre + " · equipo %{customdata[1]}<br>"
                    "Mes %{customdata[3]:.1f} → %{customdata[4]:.1f} · %{customdata[2]:,.0f} €<extra></extra>"
                ),
            )
        )
    gantt.add_vline(x=12, line=dict(color="rgba(128,128,128,0.6)", dash="dot", width=1))
    gantt.update_layout(
        barmode="overlay",
        height=max(320, 34 * len(orden) + 80),
        margin=dict(l=10, r=10, t=10, b=10),
        xaxis=dict(
            title=None, range=[0, max(12.5, max(f.fin for f in plan.fases) + 0.5)],
            tickvals=[0, 3, 6, 9, 12], ticktext=["Inicio", "T1", "T2", "T3", "T4"], showgrid=True,
            gridcolor="rgba(128,128,128,0.15)",
        ),
        yaxis=dict(categoryorder="array", categoryarray=orden[::-1], title=None),
        legend=dict(orientation="h", yanchor="bottom", y=1.01, x=0, title=None),
    )
    st.plotly_chart(gantt, width="stretch")
else:
    st.info("Con este presupuesto y capacidad no entra ninguna iniciativa.")

# --- Ahorro acumulado ------------------------------------------------------
izq, der = st.columns([3, 2])
with izq:
    st.subheader("Ahorro neto acumulado")
    linea = go.Figure(
        go.Scatter(
            x=list(range(1, len(acumulado) + 1)),
            y=acumulado,
            mode="lines+markers",
            line=dict(color=AZUL, width=2),
            marker=dict(size=8),
            fill="tozeroy",
            fillcolor="rgba(37,125,224,0.12)",
            hovertemplate="Mes %{x}: %{y:,.0f} €<extra></extra>",
        )
    )
    linea.add_hline(y=plan.inversion, line=dict(color="rgba(128,128,128,0.6)", dash="dot", width=1),
                    annotation_text=f"Inversión {euros(plan.inversion)}", annotation_position="top left")
    linea.update_layout(height=320, margin=dict(l=10, r=10, t=10, b=10), showlegend=False,
                        xaxis=dict(title="Mes", dtick=1, showgrid=False), yaxis=dict(title="€", showgrid=False))
    st.plotly_chart(linea, width="stretch")
with der:
    st.subheader("Fuera del plan")
    if plan.fuera:
        for titulo, motivo in plan.fuera:
            st.markdown(f"- {titulo} · _{motivo}_")
    else:
        st.success("Todo lo accionable cabe en el plan.")
    st.caption("Sube el presupuesto o los equipos para ver cómo cambia el plan.")

d1, d2, _ = st.columns([1.4, 1.4, 2])
d1.download_button("⬇️ Excel (casos + hoja de ruta)", data=excel_mapa(puntuados, plan),
                   file_name="hoja_de_ruta_ia_integra.xlsx",
                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
d2.download_button("⬇️ Informe imprimible (HTML)", data=html_mapa(puntuados, plan),
                   file_name="hoja_de_ruta_ia_integra.html", mime="text/html")
