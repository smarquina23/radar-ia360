"""Identidad visual inspirada en integratecnologia.es: Exo 2, fondos «espaciales» marino, cian solo
sobre oscuro, petróleo para acciones y marino para titulares. Contrastes comprobados (WCAG AA)."""

from __future__ import annotations

from html import escape

import streamlit as st

from .config import RAIZ

CIAN, PETROLEO, PETROLEO_OSC, MARINO, NOCHE = "#2ec6ec", "#0f87a5", "#106a8e", "#174962", "#0b1d2e"
LOGO = RAIZ / "static" / "radar_logo.svg"
ICONO = RAIZ / "static" / "radar_icono.svg"

# Estrellas: varias capas de puntos con radial-gradient (sin imágenes externas).
_ESTRELLAS = ", ".join(
    f"radial-gradient(1.{s}px 1.{s}px at {x}% {y}%, rgba(255,255,255,{a}) 50%, transparent 51%)"
    for x, y, s, a in [
        (8, 22, 2, .9), (17, 70, 0, .6), (26, 35, 5, .8), (34, 82, 0, .5), (43, 15, 2, .7), (51, 58, 8, .9),
        (59, 28, 0, .6), (66, 75, 4, .8), (73, 12, 0, .5), (79, 48, 6, .9), (86, 80, 0, .6), (92, 30, 3, .8),
        (12, 88, 0, .5), (38, 52, 0, .4), (70, 92, 2, .6), (96, 62, 0, .5), (4, 50, 0, .5), (55, 88, 0, .4),
    ]
)

CSS = f"""
<style>
  /* Titulares al estilo Integra */
  h1, h2, h3 {{ color: {MARINO}; letter-spacing: .2px; }}
  h2 {{ font-weight: 800 !important; }}

  /* Cabecera espacial */
  .ri-hero {{
    position: relative; overflow: hidden; border-radius: 22px; padding: 30px 34px 26px;
    margin: -8px 0 22px; color: #dcf1f8;
    background: {_ESTRELLAS}, radial-gradient(120% 140% at 100% 0%, #1b5a7c 0%, transparent 55%),
                linear-gradient(135deg, {NOCHE} 0%, #0e2a42 60%, #123d5a 100%);
  }}
  .ri-hero::after {{
    content: ""; position: absolute; right: -60px; top: -60px; width: 260px; height: 260px; border-radius: 50%;
    border: 2px solid rgba(46,198,236,.25); box-shadow: 0 0 0 38px rgba(46,198,236,.06), 0 0 0 76px rgba(46,198,236,.04);
  }}
  .ri-hero .ri-kicker {{ font-size: .8rem; font-weight: 700; letter-spacing: 2px; text-transform: uppercase; color: {CIAN}; margin-bottom: 6px; }}
  .ri-hero h1 {{
    margin: 0; padding: 0; font-family: 'ExoIntegra', 'Exo 2', sans-serif; font-weight: 900; text-transform: uppercase;
    font-size: 2.35rem; line-height: 1.08; color: #ffffff; letter-spacing: .5px;
  }}
  .ri-hero h1 span {{ color: {CIAN}; }}
  .ri-hero p {{ margin: 10px 0 0; max-width: 820px; font-size: 1.05rem; font-weight: 300; color: #dcf1f8; }}
  .ri-hero .ri-next {{ display: inline-block; margin-top: 12px; font-size: .9rem; font-weight: 600; color: {CIAN}; }}

  /* Tarjetas KPI con acento cian */
  [data-testid="stMetric"] {{ border-top: 4px solid {CIAN} !important; }}
  [data-testid="stMetricValue"] {{ color: {MARINO}; font-weight: 800; }}

  /* Tarjetas de paso (Inicio) */
  .ri-paso {{ border: 1px solid #d5e9f0; border-top: 5px solid {CIAN}; border-radius: 16px; padding: 18px 18px 8px; background: #fff; height: 100%; }}
  .ri-paso .ri-num {{ font-weight: 900; font-size: 2rem; color: {PETROLEO}; line-height: 1; }}
  .ri-paso h4 {{ margin: 6px 0 4px; color: {MARINO}; text-transform: uppercase; font-weight: 800; letter-spacing: .5px; }}
  .ri-paso p {{ color: #4a5a66; font-size: .95rem; margin: 0 0 8px; }}

  /* Insignias de recomendación */
  .ri-badge {{ display: inline-block; padding: 3px 12px; border-radius: 999px; font-weight: 700; font-size: .85rem; color: #0b1d2e; }}

  /* Barra lateral: titulares de sección en cian */
  [data-testid="stSidebar"] h3, [data-testid="stSidebar"] h2 {{ color: {CIAN}; }}
  [data-testid="stSidebarNavSeparator"] {{ border-color: #1f4562; }}
</style>
"""


def aplicar() -> None:
    st.html(CSS)
    try:
        st.logo(str(LOGO), icon_image=str(ICONO), size="large")
    except Exception:  # versiones sin st.logo o ruta inválida: la app sigue funcionando
        pass


def cabecera(titulo: str, subtitulo: str = "", kicker: str = "", siguiente: str = "", destacado: str = "") -> None:
    """Cabecera de página. `destacado` es la parte del título que se pinta en cian."""
    t = escape(titulo)
    if destacado and destacado in titulo:
        t = t.replace(escape(destacado), f"<span>{escape(destacado)}</span>", 1)
    html = '<div class="ri-hero">'
    if kicker:
        html += f'<div class="ri-kicker">{escape(kicker)}</div>'
    html += f"<h1>{t}</h1>"
    if subtitulo:
        html += f"<p>{escape(subtitulo)}</p>"
    if siguiente:
        html += f'<div class="ri-next">→ {escape(siguiente)}</div>'
    st.html(html + "</div>")


def paso(numero: str, titulo: str, texto: str) -> None:
    st.html(
        f'<div class="ri-paso"><div class="ri-num">{escape(numero)}</div>'
        f"<h4>{escape(titulo)}</h4><p>{escape(texto)}</p></div>"
    )


GLOSARIO = {
    "Valor (0-100)": "Cuánto aporta resolverlo: horas ahorradas (50 %), calidad, impacto en cliente, potencial de negocio y demanda de otras áreas.",
    "Viabilidad (0-100)": "Lo fácil que es hacerlo hoy: datos disponibles, proceso estandarizado, integración, riesgo y tolerancia al error.",
    "Oportunidad (0-100)": "60 % valor + 40 % viabilidad. Ordena el mapa.",
    "Payback": "Meses que tarda el ahorro neto (ahorro − coste de operación) en devolver la inversión.",
    "ROI a 3 años": "Beneficio neto de 3 años menos la inversión, dividido entre la inversión.",
    "Confianza": "Alta si las cifras las dio la persona; baja si las estimó la IA. Define el rango de ahorro (±15 % a ±50 %).",
    "AI Act": "Reglamento Europeo de IA. Alto riesgo (p. ej. selección de personal) obliga a PoC con supervisión humana; lo prohibido se descarta.",
    "Apoyos": "Otras personas o áreas que tienen el mismo problema. Cada apoyo suma +3 puntos de valor (máx. +10).",
}


def glosario(contenedor=None) -> None:
    destino = contenedor or st
    with destino.popover("📖 ¿Qué significa cada cifra?", width="content"):
        for termino, texto in GLOSARIO.items():
            st.markdown(f"**{termino}.** {texto}")
