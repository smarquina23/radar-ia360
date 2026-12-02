"""Componentes de interfaz compartidos por las páginas de Streamlit."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from streamlit.errors import StreamlitAPIException

from . import estilo, llm
from .config import (
    AI_ACT,
    ESTADOS,
    PESOS_DEFECTO,
    RECOMENDACIONES,
    UMBRALES_DEFECTO,
    Pesos,
    Umbrales,
)
from .exportar import html_caso
from .formato import euros, euros_corto, horas, meses  # noqa: F401  (las páginas las importan desde aquí)
from .models import Caso, Resultado
from .scoring import ETIQUETAS_FACTOR, puntuar, que_cambiaria
from .storage import cargar_casos, guardar_caso

TIPOS_SOLUCION = {
    "extraccion_documental": "Extracción de documentos",
    "clasificacion_enrutado": "Clasificación y enrutado",
    "generacion_contenido": "Generación de contenido",
    "asistente_conocimiento": "Asistente de conocimiento",
    "agente_automatizacion": "Agente de automatización",
    "prediccion_analitica": "Predicción y analítica",
    "otro": "Otro",
}
AZUL, GRIS = estilo.PETROLEO, "#8a8a8a"  # una sola serie: petróleo de marca


def configurar_pagina(titulo: str) -> None:
    st.set_page_config(page_title=f"{titulo} · Radar IA360", page_icon=str(estilo.ICONO), layout="wide")
    estilo.aplicar()
    with st.sidebar:
        prov = llm.proveedor()
        forzado = st.session_state.get("offline", False)
        if not llm.hay_clave():
            estado = "🟠 Modo demo"
        elif forzado:
            estado = "🟠 Sin conexión"
        else:
            estado = "🟢 IA conectada"
        with st.expander(f"🔌 {estado}", expanded=False):
            forzado = st.toggle(
                "Modo sin conexión",
                value=forzado,
                help="Reproduce respuestas grabadas y el guion de la demo. Úsalo si falla la wifi.",
            )
            st.session_state["offline"] = forzado
            llm.MODO_OFFLINE_FORZADO = forzado
            if not llm.hay_clave():
                st.caption("No hay ningún modelo configurado: se usan las respuestas grabadas.")
            elif prov.tipo == "litellm":
                elegido = st.selectbox(
                    "Modelo",
                    list(prov.modelos),
                    index=list(prov.modelos).index(st.session_state.get("modelo", prov.modelos[0])),
                    format_func=lambda m: m.replace("Data&AI - ", ""),
                    help="Si el elegido falla, se prueban los demás automáticamente.",
                    disabled=forzado,
                )
                st.session_state["modelo"] = elegido
                llm.MODELO_ELEGIDO = elegido
                st.caption("LiteLLM corporativo (configuración de OpenCode).")
            else:
                st.caption(prov.etiqueta)


def enlace(pagina: str, label: str, icon: str | None = None, contenedor=None) -> None:
    """st.page_link que no rompe la página si se ejecuta aislada (p. ej. en los tests)."""
    destino = contenedor or st
    try:
        destino.page_link(pagina, label=label, icon=icon)
    except StreamlitAPIException:
        destino.markdown(f"{icon or ''} {label}")


def pesos() -> Pesos:
    return st.session_state.get("pesos", PESOS_DEFECTO)


def umbrales() -> Umbrales:
    return st.session_state.get("umbrales", UMBRALES_DEFECTO)


def etiqueta(rec: str) -> str:
    r = RECOMENDACIONES[rec]
    return f"{r['icono']} {r['etiqueta']}"


def puntuar_caso(c: Caso) -> Resultado:
    return puntuar(c.ficha, pesos(), umbrales(), n_apoyos=len(c.apoyos))


def casos_puntuados() -> list[tuple[Caso, Resultado]]:
    return [(c, puntuar_caso(c)) for c in cargar_casos()]


def tabla(casos: list[tuple[Caso, Resultado]]) -> pd.DataFrame:
    filas = []
    for c, r in casos:
        filas.append(
            {
                "id": c.id,
                "Caso": c.ficha.titulo,
                "Área": c.ficha.area,
                "Solución IA": TIPOS_SOLUCION.get(c.ficha.tipo_solucion, c.ficha.tipo_solucion),
                "Recomendación": RECOMENDACIONES[r.recomendacion]["etiqueta"],
                "rec": r.recomendacion,
                "Estado": ESTADOS[c.estado],
                "Oportunidad": r.oportunidad,
                "Valor": r.valor,
                "Viabilidad": r.viabilidad,
                "Horas/año": round(r.horas_ahorradas_anio),
                "€/año": r.ahorro_eur_anio,
                "Inversión": r.coste_implantacion,
                "Payback (meses)": r.payback_meses,
                "Apoyos": len(c.apoyos),
                "Confianza": r.confianza,
                "AI Act": AI_ACT[c.ficha.categoria_ai_act],
                "Vendible": bool(c.ficha.oportunidad_comercial),
            }
        )
    df = pd.DataFrame(filas)
    return df.sort_values("Oportunidad", ascending=False) if not df.empty else df


COLUMNAS_TABLA = {
    "Oportunidad": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.0f"),
    "Valor": st.column_config.NumberColumn(format="%.0f"),
    "Viabilidad": st.column_config.NumberColumn(format="%.0f"),
    "Horas/año": st.column_config.NumberColumn("Horas/año", format="localized"),
    "€/año": st.column_config.NumberColumn("Ahorro €/año", format="localized"),
    "Inversión": st.column_config.NumberColumn("Inversión €", format="localized"),
    "Payback (meses)": st.column_config.NumberColumn("Payback (meses)", format="%.0f"),
    "Vendible": st.column_config.CheckboxColumn(),
}


def barra_pesos() -> None:
    """Controles en la barra lateral para recalibrar el modelo en directo."""
    with st.sidebar.expander("⚙️ Calibración del modelo", expanded=False):
        st.caption("Cambia los pesos y umbrales en directo: todo el Radar se recalcula.")
        p = pesos()
        coste = st.slider("Coste hora (€)", 15, 100, int(p.coste_hora_eur), 5)
        peso_valor = st.slider(
            "Peso del valor frente a la viabilidad", 0.0, 1.0, p.peso_valor, 0.05,
            help="Oportunidad = peso × valor + (1 − peso) × viabilidad",
        )
        horas_ref = st.slider("Horas/año que puntúan 100 en ahorro", 500, 5000, int(p.horas_referencia), 250)
        st.session_state["pesos"] = p.model_copy(
            update={"coste_hora_eur": float(coste), "peso_valor": peso_valor, "horas_referencia": float(horas_ref)}
        )
        u = umbrales()
        val_min = st.slider("Valor mínimo para no descartar", 0, 80, int(u.valor_minimo), 5)
        viab_auto = st.slider("Viabilidad para automatizar ya", 30, 95, int(u.viabilidad_automatizar), 5)
        pb_max = st.slider("Payback máximo aceptable (meses)", 6, 60, int(u.payback_maximo), 6)
        st.session_state["umbrales"] = u.model_copy(
            update={"valor_minimo": float(val_min), "viabilidad_automatizar": float(viab_auto), "payback_maximo": float(pb_max)}
        )
        if st.button("Restaurar valores por defecto"):
            st.session_state["pesos"] = PESOS_DEFECTO
            st.session_state["umbrales"] = UMBRALES_DEFECTO
            st.rerun()


def grafico_contribuciones(r: Resultado) -> go.Figure:
    """Cascada: cuántos puntos aporta cada factor a la oportunidad final."""
    orden = ["ahorro", "calidad", "cliente", "negocio", "demanda", "datos", "estandarizacion", "integracion", "riesgo_bajo", "tolerancia"]
    items = [(k, r.contribuciones.get(k, 0.0)) for k in orden if r.contribuciones.get(k, 0.0) > 0.05]
    fig = go.Figure(
        go.Waterfall(
            orientation="v",
            x=[ETIQUETAS_FACTOR[k] for k, _ in items] + ["Oportunidad"],
            y=[v for _, v in items] + [0],
            measure=["relative"] * len(items) + ["total"],
            text=[f"+{v:.1f}" for _, v in items] + [f"{r.oportunidad:.0f}"],
            textposition="outside",
            connector=dict(line=dict(color="rgba(128,128,128,0.4)", width=1)),
            increasing=dict(marker=dict(color=AZUL)),
            totals=dict(marker=dict(color="#191919")),
            hovertemplate="%{x}: %{y:.1f} puntos<extra></extra>",
        )
    )
    fig.update_layout(
        height=300, margin=dict(l=10, r=10, t=20, b=10), showlegend=False,
        yaxis=dict(range=[0, 105], showgrid=False, title="Puntos"), xaxis=dict(tickangle=-30),
    )
    return fig


def mostrar_resultado(caso: Caso, r: Resultado, clave: str = "") -> None:
    f = caso.ficha
    rec = RECOMENDACIONES[r.recomendacion]

    st.markdown(f"### {f.titulo}")
    st.caption(
        f"{f.area} · {TIPOS_SOLUCION.get(f.tipo_solucion, f.tipo_solucion)} · {ESTADOS[caso.estado]} · "
        f"AI Act: {AI_ACT[f.categoria_ai_act]} · {len(caso.apoyos)} apoyos"
    )

    with st.container(border=True):
        st.markdown(f"## {rec['icono']} {rec['etiqueta']}")
        st.write(r.motivo)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Oportunidad", f"{r.oportunidad:.0f}/100", border=True,
              help=f"Valor {r.valor:.0f} · Viabilidad {r.viabilidad:.0f}")
    c2.metric(f"Ahorro/año · {horas(r.horas_ahorradas_anio)}", euros(r.ahorro_eur_anio), border=True,
              help=f"Confianza {r.confianza}: entre {euros(r.ahorro_eur_min)} y {euros(r.ahorro_eur_max)}")
    c3.metric("Inversión estimada", euros(r.coste_implantacion), border=True,
              help=f"PoC: {euros(r.coste_poc)} · Operación: {euros(r.coste_operacion_anual)}/año")
    c4.metric("Se recupera en", meses(r.payback_meses), border=True,
              help=f"ROI a 3 años: {r.roi_3_anios:.0%}" if r.roi_3_anios is not None else None)
    st.caption(
        f"Confianza en las cifras: **{r.confianza}** · rango de ahorro {euros(r.ahorro_eur_min)} – {euros(r.ahorro_eur_max)}"
        + (f" · ROI a 3 años: **{r.roi_3_anios:.0%}**" if r.roi_3_anios is not None else "")
    )

    for a in r.alertas:
        st.warning(a, icon="⚠️")

    cf_col, aj_col = st.columns(2)
    with cf_col.container(border=True):
        titulo_cf, frases = que_cambiaria(f, pesos(), umbrales(), len(caso.apoyos))
        st.markdown(f"**🔀 {titulo_cf}**")
        for x in frases or ["Ningún cambio razonable de un solo factor altera la recomendación: es una decisión sólida."]:
            st.markdown(f"- {x}")
    with aj_col.container(border=True):
        st.markdown("**✏️ ¿Las cifras no cuadran? Ajústalas**")
        with st.form(key=f"ajuste_{clave}{caso.id}", border=False):
            a1, a2 = st.columns(2)
            frec = a1.number_input("Veces al mes", 0.0, 100000.0, float(f.frecuencia_veces_mes), step=1.0)
            hv = a2.number_input("Horas cada vez", 0.0, 1000.0, float(f.horas_por_vez), step=0.25)
            per = a1.number_input("Personas", 1, 5000, int(max(1, f.personas_implicadas)))
            pct = a2.number_input("% automatizable", 0, 100, int(f.porcentaje_automatizable), step=5)
            if st.form_submit_button("Recalcular y guardar", type="primary"):
                cambios = {"frecuencia_veces_mes": frec, "horas_por_vez": hv, "personas_implicadas": per, "porcentaje_automatizable": pct}
                if any(getattr(f, k) != v for k, v in cambios.items()):
                    nota = "Cifras ajustadas a mano por el equipo."
                    ficha = f.model_copy(update={
                        **cambios,
                        "origen_cifras": "usuario" if f.origen_cifras == "usuario" else "mixto",
                        "supuestos": [s for s in f.supuestos if s != nota] + [nota],
                    })
                    nuevo = caso.model_copy(update={"ficha": ficha, "informe": None})
                    guardar_caso(nuevo)
                    if st.session_state.get("caso_id") == caso.id:
                        st.session_state["caso_actual"] = nuevo
                    st.toast("Cifras actualizadas: puntuación recalculada.", icon="✅")
                    st.rerun()

    izq, der = st.columns(2)
    with izq:
        st.markdown("**Problema**")
        st.write(f.descripcion_problema)
        st.markdown("**Cómo se hace hoy**")
        st.write(f.proceso_actual)
        st.markdown("**Qué haría la IA**")
        st.write(f.solucion_propuesta)
        if f.tecnologias_integra:
            st.markdown("**Tecnología Integra:** " + " · ".join(f"`{t}`" for t in f.tecnologias_integra))
        if f.oportunidad_comercial:
            st.success(f"**Oportunidad comercial:** {f.oportunidad_comercial}", icon="💼")
        st.markdown("**Esfuerzo actual**")
        st.write(
            f"{f.frecuencia_veces_mes:g} veces/mes × {f.horas_por_vez:g} h × {f.personas_implicadas} personas"
            f" · {f.porcentaje_automatizable} % automatizable"
        )
        if f.sistemas_implicados:
            st.markdown("**Sistemas:** " + ", ".join(f.sistemas_implicados))
    with der:
        st.markdown("**De dónde sale la puntuación**")
        st.plotly_chart(grafico_contribuciones(r), width="stretch", key=f"cascada_{clave}{caso.id}")
        with st.expander("Notas de cada factor"):
            factores = [
                ("Valor", "Calidad", f.impacto_calidad),
                ("Valor", "Cliente", f.impacto_cliente),
                ("Valor", "Negocio", f.potencial_negocio),
                ("Viabilidad", "Datos", f.disponibilidad_datos),
                ("Viabilidad", "Estandarización", f.estandarizacion_proceso),
                ("Viabilidad", "Integración", f.facilidad_integracion),
                ("Viabilidad", "Riesgo (1 = bajo)", f.riesgo),
                ("Viabilidad", "Tolerancia al error", f.tolerancia_error),
            ]
            st.dataframe(
                pd.DataFrame([{"Eje": e, "Factor": n, "Nota": x.puntuacion, "Motivo": x.justificacion} for e, n, x in factores]),
                hide_index=True,
                width="stretch",
                column_config={"Nota": st.column_config.ProgressColumn(min_value=0, max_value=5, format="%d/5")},
            )
        if f.supuestos:
            st.markdown("**Supuestos a validar**")
            for s in f.supuestos:
                st.markdown(f"- {s}")
        if caso.apoyos:
            st.markdown("**Apoyos de otras personas**")
            for a in caso.apoyos:
                st.markdown(f"- 👥 {a.autor or 'Anónimo'} ({a.area or 'sin área'}){': ' + a.comentario if a.comentario else ''}")

    if caso.informe:
        inf = caso.informe
        st.divider()
        st.markdown("#### 📝 Informe")
        st.info(inf.resumen_ejecutivo)
        st.write(inf.justificacion)
        a, b, c = st.columns(3)
        with a:
            st.markdown("**Siguientes pasos**")
            for i, s in enumerate(inf.siguientes_pasos, 1):
                st.markdown(f"{i}. {s}")
        with b:
            st.markdown("**KPIs de éxito**")
            for s in inf.kpis_exito:
                st.markdown(f"- {s}")
        with c:
            st.markdown("**Riesgos**")
            for s in inf.riesgos:
                st.markdown(f"- {s}")

    b1, b2, _ = st.columns([1.3, 1.3, 2])
    if b1.button(
        "📝 " + ("Regenerar informe" if caso.informe else "Redactar informe con IA"),
        key=f"informe_{clave}{caso.id}",
        type="secondary" if caso.informe else "primary",
    ):
        from . import ia  # import diferido: ia no depende de la UI
        from .llm import ErrorLLM

        try:
            with st.spinner("Redactando el informe…"):
                nuevo = caso.model_copy(update={"informe": ia.redactar_informe(f, r)})
            guardar_caso(nuevo)
            if st.session_state.get("caso_id") == caso.id:
                st.session_state["caso_actual"] = nuevo
            st.rerun()
        except ErrorLLM as e:
            st.error(str(e))
    b2.download_button(
        "⬇️ Descargar ficha ejecutiva",
        data=html_caso(caso, r),
        file_name=f"radar_{caso.id}.html",
        mime="text/html",
        key=f"descarga_{clave}{caso.id}",
        help="HTML listo para abrir en el navegador o imprimir a PDF.",
    )


def escribir_en_directo(trozos, texto_espera: str = "El Radar está pensando…") -> str:
    """Muestra una ruleta hasta que llega el primer trozo de texto y después lo escribe en directo."""
    import itertools

    it = iter(trozos)
    with st.spinner(texto_espera):
        primero = next(it, "")
    return st.write_stream(itertools.chain([primero], it))
