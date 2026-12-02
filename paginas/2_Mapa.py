import plotly.graph_objects as go
import streamlit as st

from radar import estilo, ia
from radar.config import RECOMENDACIONES
from radar.exportar import excel_mapa, html_mapa
from radar.llm import ErrorLLM
from radar.storage import cargar_temas, guardar_temas
from radar.ui import (
    AZUL,
    COLUMNAS_TABLA,
    barra_pesos,
    casos_puntuados,
    configurar_pagina,
    enlace,
    euros,
    euros_corto,
    horas,
    meses,
    tabla,
    umbrales,
)

configurar_pagina("Mapa")
barra_pesos()

estilo.cabecera(
    "Mapa de Oportunidades IA",
    "Todos los problemas recogidos, puntuados y priorizados. Arriba a la derecha está lo que más valor aporta y "
    "más fácil es de hacer.",
    kicker="Paso 2 · Decidir",
    destacado="Oportunidades",
    siguiente="Pulsa una burbuja para ver su ficha · la hoja de ruta convierte esto en un plan",
)

todos = casos_puntuados()
if not todos:
    st.info("Aún no hay casos. Empieza por la Entrevista o la Carga masiva.")
    st.stop()

f1, f2, f3 = st.columns([3, 1.2, 1.2])
areas_sel = f1.multiselect("Filtrar por área", sorted({c.ficha.area for c, _ in todos}), placeholder="Todas las áreas")
with f2:
    with st.popover("🧭 Cómo leer este mapa", width="stretch"):
        st.markdown(
            "- **Eje horizontal (viabilidad)**: lo fácil que es hacerlo hoy.\n"
            "- **Eje vertical (valor)**: lo que aporta resolverlo.\n"
            "- **Tamaño**: ahorro en €/año. **Forma y color**: recomendación.\n"
            "- **Opacidad**: confianza en las cifras (transparente = estimado por la IA).\n"
            "- **Líneas punteadas**: umbrales de las reglas (ajustables en *Calibración*)."
        )
with f3:
    estilo.glosario()

puntuados = [(c, r) for c, r in todos if not areas_sel or c.ficha.area in areas_sel]
df = tabla(puntuados)
if df.empty:
    st.info("Ningún caso en las áreas elegidas.")
    st.stop()
df["Payback"] = df["Payback (meses)"].map(lambda v: meses(None if v != v else v))
accionables = df[df["rec"].isin(["automatizar_ya", "poc"])]
por_id = {c.id: (c, r) for c, r in puntuados}

# --- KPIs ------------------------------------------------------------------
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Casos analizados", len(df), border=True, help=f"{int(df['Apoyos'].sum())} apoyos de otras personas")
k2.metric("Automatizar ya", int((df["rec"] == "automatizar_ya").sum()), border=True)
k3.metric("Horas/año liberables", horas(accionables["Horas/año"].sum()), border=True,
          help="Suma de los casos con recomendación «Automatizar ya» o «PoC».")
k4.metric("Ahorro potencial/año", euros_corto(accionables["€/año"].sum()), border=True,
          help="Horas liberables × coste hora (ajustable en Calibración).")
inv = accionables["Inversión"].sum()
k5.metric("Inversión necesaria", euros_corto(inv), border=True,
          help=f"En conjunto se recupera en {meses(inv / max(accionables['€/año'].sum(), 1) * 12)}.")

# --- Lo más importante en 5 segundos ----------------------------------------
quick = df[df["rec"] == "automatizar_ya"].head(3)
if not quick.empty:
    st.markdown("#### ⚡ Empezaríamos por aquí")
    cols = st.columns(len(quick))
    for col, (_, fila) in zip(cols, quick.iterrows(), strict=True):
        with col.container(border=True):
            st.markdown(f"**{fila['Caso']}**")
            st.caption(f"{fila['Área']} · {fila['Solución IA']}")
            st.markdown(f"**{euros(fila['€/año'])}/año** · se recupera en **{fila['Payback']}**")

# --- Matriz valor × viabilidad ---------------------------------------------
u = umbrales()
OPACIDAD = {"alta": 0.95, "media": 0.7, "baja": 0.45}
max_eur = max(df["€/año"].max(), 1)
SIZEREF = 2.0 * max_eur / (50**2)
fig = go.Figure()
ids_por_traza: list[list[str]] = []
for rec, cfg in RECOMENDACIONES.items():
    d = df[df["rec"] == rec]
    if d.empty:
        continue
    ids_por_traza.append(d["id"].tolist())
    fig.add_trace(
        go.Scatter(
            x=d["Viabilidad"],
            y=d["Valor"],
            mode="markers",
            name=cfg["etiqueta"],
            marker=dict(
                color=cfg["color"], symbol=cfg["simbolo"], size=d["€/año"], sizemode="area", sizeref=SIZEREF,
                sizemin=9, opacity=[OPACIDAD[c] for c in d["Confianza"]], line=dict(width=2, color="white"),
            ),
            customdata=d[["Caso", "Área", "Horas/año", "€/año", "Oportunidad", "Payback", "Confianza", "Apoyos"]],
            hovertemplate=(
                "<b>%{customdata[0]}</b><br>%{customdata[1]}<br>"
                "Valor %{y:.0f} · Viabilidad %{x:.0f} · Oportunidad %{customdata[4]:.0f}<br>"
                "%{customdata[2]:,.0f} h/año · %{customdata[3]:,.0f} €/año · payback %{customdata[5]}<br>"
                "Confianza %{customdata[6]} · %{customdata[7]} apoyos<extra>Pulsa para ver la ficha</extra>"
            ),
        )
    )
grid = "rgba(23,73,98,0.35)"
fig.add_hline(y=u.valor_minimo, line=dict(color=grid, dash="dot", width=1))
fig.add_vline(x=u.viabilidad_automatizar, line=dict(color=grid, dash="dot", width=1))
for x, y, texto, anchor in [(2, 98, "Mucho valor · difícil", "left"), (98, 98, "Mucho valor · viable", "right"),
                            (98, 2, "Poco valor · fácil", "right")]:
    fig.add_annotation(x=x, y=y, text=texto, showarrow=False, xanchor=anchor, font=dict(size=11, color="#5b7a8c"))


def corto(texto: str, n: int = 30) -> str:
    return texto if len(texto) <= n else texto[:n].rsplit(" ", 1)[0] + "…"


for _, fila in df.head(5).iterrows():
    radio = max(9, (max(fila["€/año"], 0) / SIZEREF) ** 0.5) / 2
    fig.add_annotation(x=fila["Viabilidad"], y=fila["Valor"], text=corto(fila["Caso"]), showarrow=False,
                       yshift=radio + 9, font=dict(size=11, color="#174962"), bgcolor="rgba(255,255,255,0.8)")
fig.update_layout(
    height=580, margin=dict(l=10, r=10, t=10, b=10), font=dict(family="ExoIntegra, Exo 2, sans-serif"),
    xaxis=dict(title="Viabilidad", range=[0, 100], showgrid=False, zeroline=False),
    yaxis=dict(title="Valor", range=[0, 102], showgrid=False, zeroline=False),
    legend=dict(orientation="h", yanchor="bottom", y=1.01, x=0, title=None),
    hoverlabel=dict(align="left"), clickmode="event+select",
)
evento = st.plotly_chart(fig, width="stretch", on_select="rerun", selection_mode="points", key="mapa_burbujas")

seleccion = None
try:
    puntos = evento.selection.points if evento else []
    if puntos:
        p = puntos[0]
        seleccion = ids_por_traza[p["curve_number"]][p["point_index"]]
except (AttributeError, IndexError, KeyError, TypeError):
    seleccion = None
if seleccion and seleccion in por_id:
    c, r = por_id[seleccion]
    rec = RECOMENDACIONES[r.recomendacion]
    with st.container(border=True):
        a, b = st.columns([3, 1])
        a.markdown(f"### {rec['icono']} {c.ficha.titulo}")
        a.caption(f"{c.ficha.area} · {rec['etiqueta']} · {r.motivo}")
        a.write(c.ficha.solucion_propuesta)
        b.metric("Ahorro/año", euros(r.ahorro_eur_anio))
        b.metric("Se recupera en", meses(r.payback_meses))
        st.session_state["caso_sel"] = c.id
        enlace("paginas/4_Casos.py", label="Abrir la ficha completa", icon="📋")
else:
    st.caption("Tamaño: €/año · Forma y color: recomendación · Opacidad: confianza en las cifras. Pulsa una burbuja para ver el caso.")

# --- La respuesta al reto --------------------------------------------------
st.markdown("## Lo que no deberíamos seguir haciendo igual dentro de 12 meses")
st.dataframe(
    accionables[["Caso", "Área", "Recomendación", "Oportunidad", "Horas/año", "€/año", "Inversión", "Payback (meses)", "Apoyos"]],
    hide_index=True, width="stretch", column_config=COLUMNAS_TABLA,
)
enlace("paginas/3_Hoja_de_ruta.py", label="Convertirlo en una hoja de ruta a 12 meses", icon="🗓️")

izq, der = st.columns(2)
with izq:
    st.markdown("### Horas liberables por área")
    por_area = accionables.groupby("Área", as_index=False)["Horas/año"].sum().sort_values("Horas/año")
    barras = go.Figure(go.Bar(
        x=por_area["Horas/año"], y=por_area["Área"], orientation="h",
        marker=dict(color=AZUL, cornerradius=4), text=[horas(v) for v in por_area["Horas/año"]],
        textposition="outside", cliponaxis=False, hovertemplate="%{y}: %{x:,.0f} h/año<extra></extra>",
    ))
    barras.update_layout(height=380, margin=dict(l=170, r=70, t=10, b=10), font=dict(family="ExoIntegra, Exo 2, sans-serif"),
                         xaxis=dict(showgrid=False, visible=False), yaxis=dict(title=None, automargin=True), bargap=0.35)
    st.plotly_chart(barras, width="stretch")
with der:
    st.markdown("### Recomendaciones")
    for rec, cfg in RECOMENDACIONES.items():
        d = df[df["rec"] == rec]
        st.markdown(f"{cfg['icono']} **{cfg['etiqueta']}**: {len(d)} casos · {horas(d['Horas/año'].sum())}/año")
    st.markdown("### Participación por área")
    part = (df.groupby("Área").agg(Casos=("Caso", "count"), Apoyos=("Apoyos", "sum")).reset_index()
            .assign(Total=lambda x: x["Casos"] + x["Apoyos"]).sort_values("Total", ascending=False))
    st.dataframe(part[["Área", "Casos", "Apoyos"]], hide_index=True, width="stretch", height=250)

# --- Lo que podemos vender -------------------------------------------------
st.markdown("## 💼 Lo que podemos vender a nuestros clientes")
st.caption("Casos internos que, una vez resueltos, son una referencia vendible a los más de 3.000 clientes de Integra.")
vendibles = [por_id[i] for i in df[df["Vendible"]]["id"]]
if vendibles:
    cols = st.columns(3)
    for i, (c, r) in enumerate(vendibles[:6]):
        with cols[i % 3].container(border=True):
            st.markdown(f"**{c.ficha.titulo}**")
            st.caption(f"{RECOMENDACIONES[r.recomendacion]['icono']} {c.ficha.area} · {' · '.join(c.ficha.tecnologias_integra[:2])}")
            st.write(c.ficha.oportunidad_comercial)
else:
    st.info("Ningún caso tiene todavía oportunidad comercial.")

# --- Patrones transversales ------------------------------------------------
st.markdown("## 🔗 Patrones transversales")
st.caption("Problemas que se repiten entre áreas con distintas palabras: una sola solución puede resolverlos todos.")
if st.button("Detectar patrones con IA", type="primary"):
    try:
        with st.spinner("Analizando todos los casos…"):
            guardar_temas(ia.detectar_patrones([c for c, _ in todos]))
    except ErrorLLM as e:
        st.error(str(e))
temas = cargar_temas()
if temas:
    cols = st.columns(2)
    for i, t in enumerate(temas.temas):
        miembros = [por_id[x] for x in t.ids_casos if x in por_id]
        if len(miembros) < 2:
            continue
        total_h = sum(r.horas_ahorradas_anio for _, r in miembros)
        total_eur = sum(r.ahorro_eur_anio for _, r in miembros)
        areas = sorted({c.ficha.area for c, _ in miembros})
        with cols[i % 2].container(border=True):
            st.markdown(f"**{t.nombre}**")
            st.caption(f"{len(miembros)} casos · {len(areas)} áreas · {horas(total_h)}/año · {euros(total_eur)}/año")
            st.write(t.descripcion)
            st.markdown(f"💡 {t.oportunidad_transversal}")
            for c, r in miembros:
                st.markdown(f"- {RECOMENDACIONES[r.recomendacion]['icono']} {c.ficha.titulo} · _{c.ficha.area}_")
else:
    st.info("Pulsa el botón para agrupar los casos por patrones comunes.")

st.divider()
d1, d2, _ = st.columns([1.4, 1.4, 2])
d1.download_button("⬇️ Excel para dirección", data=excel_mapa(puntuados), file_name="mapa_oportunidades_ia_integra.xlsx",
                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
d2.download_button("⬇️ Informe imprimible (HTML)", data=html_mapa(puntuados), file_name="mapa_oportunidades_ia_integra.html",
                   mime="text/html")
