"""Informes descargables en HTML autocontenido (se abren en el navegador y se imprimen a PDF)."""

from __future__ import annotations

from datetime import date
from html import escape

from .config import AI_ACT, ESTADOS, RECOMENDACIONES
from .formato import meses
from .models import Caso, Resultado

CSS = """
<style>
  :root { --tinta:#191919; --suave:#666; --linea:#e4e4e4; --fondo:#f7f7f8; }
  * { box-sizing: border-box; }
  body { font-family: "Segoe UI", system-ui, sans-serif; color: var(--tinta); max-width: 900px;
         margin: 32px auto; padding: 0 24px; line-height: 1.45; }
  h1 { font-size: 26px; margin: 0 0 4px; } h2 { font-size: 18px; margin: 28px 0 8px; }
  .sub { color: var(--suave); margin: 0 0 20px; }
  .rec { border-radius: 10px; padding: 14px 18px; margin: 16px 0; border-left: 6px solid; background: var(--fondo); }
  .kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin: 12px 0; }
  .kpi { border: 1px solid var(--linea); border-radius: 10px; padding: 10px 12px; }
  .kpi b { display: block; font-size: 20px; } .kpi span { color: var(--suave); font-size: 12px; }
  table { width: 100%; border-collapse: collapse; font-size: 13px; }
  th, td { text-align: left; padding: 6px 8px; border-bottom: 1px solid var(--linea); vertical-align: top; }
  th { color: var(--suave); font-weight: 600; }
  .barra { background: var(--linea); border-radius: 4px; height: 8px; width: 80px; display: inline-block; }
  .barra i { display: block; height: 8px; border-radius: 4px; background: #257de0; }
  .pie { color: var(--suave); font-size: 12px; margin-top: 32px; border-top: 1px solid var(--linea); padding-top: 8px; }
  @media print { body { margin: 0; } .rec, .kpi { break-inside: avoid; } }
</style>
"""


def _eur(x: float) -> str:
    return f"{x:,.0f} €".replace(",", ".")


def _h(x: float) -> str:
    return f"{x:,.0f} h".replace(",", ".")


def _pb(r: Resultado) -> str:
    return meses(r.payback_meses)


def _doc(titulo: str, cuerpo: str) -> str:
    return (
        f'<!doctype html><html lang="es"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{escape(titulo)}</title>{CSS}</head><body>{cuerpo}"
        f'<p class="pie">Radar IA360 · Integra Tecnología · {date.today():%d/%m/%Y}. '
        "Puntuación calculada con fórmula y reglas fijas; cifras pendientes de validar donde se indica.</p>"
        "</body></html>"
    )


def _lista(items: list[str], ordenada: bool = False) -> str:
    tag = "ol" if ordenada else "ul"
    return f"<{tag}>" + "".join(f"<li>{escape(i)}</li>" for i in items) + f"</{tag}>"


def html_caso(c: Caso, r: Resultado) -> str:
    f, rec = c.ficha, RECOMENDACIONES[r.recomendacion]
    factores = [
        ("Calidad", f.impacto_calidad), ("Cliente", f.impacto_cliente), ("Negocio", f.potencial_negocio),
        ("Datos", f.disponibilidad_datos), ("Estandarización", f.estandarizacion_proceso),
        ("Integración", f.facilidad_integracion), ("Riesgo (1 = bajo)", f.riesgo), ("Tolerancia al error", f.tolerancia_error),
    ]
    filas = "".join(
        f"<tr><td>{n}</td><td>{x.puntuacion}/5</td><td>{escape(x.justificacion)}</td></tr>" for n, x in factores
    )
    cuerpo = f"""
    <h1>{escape(f.titulo)}</h1>
    <p class="sub">{escape(f.area)} · {escape(ESTADOS[c.estado])} · AI Act: {escape(AI_ACT[f.categoria_ai_act])}</p>
    <div class="rec" style="border-color:{rec['color']}"><b>{rec['icono']} {escape(rec['etiqueta'])}</b><br>{escape(r.motivo)}</div>
    <div class="kpis">
      <div class="kpi"><span>Oportunidad</span><b>{r.oportunidad:.0f}/100</b></div>
      <div class="kpi"><span>Ahorro/año ({_h(r.horas_ahorradas_anio)})</span><b>{_eur(r.ahorro_eur_anio)}</b></div>
      <div class="kpi"><span>Inversión estimada</span><b>{_eur(r.coste_implantacion)}</b></div>
      <div class="kpi"><span>Se recupera en</span><b>{_pb(r)}</b></div>
    </div>
    <p><b>Problema.</b> {escape(f.descripcion_problema)}</p>
    <p><b>Cómo se hace hoy.</b> {escape(f.proceso_actual)}</p>
    <p><b>Qué haría la IA.</b> {escape(f.solucion_propuesta)}
       <br><b>Tecnología Integra:</b> {escape(", ".join(f.tecnologias_integra))}</p>
    {"<p><b>Oportunidad comercial.</b> " + escape(f.oportunidad_comercial) + "</p>" if f.oportunidad_comercial else ""}
    <h2>Puntuación</h2>
    <p>Valor {r.valor:.0f}/100 · Viabilidad {r.viabilidad:.0f}/100 · Confianza en las cifras: {r.confianza}
       (rango de ahorro {_eur(r.ahorro_eur_min)} – {_eur(r.ahorro_eur_max)})</p>
    <table><tr><th>Factor</th><th>Nota</th><th>Motivo</th></tr>{filas}</table>
    """
    if r.alertas:
        cuerpo += "<h2>A vigilar</h2>" + _lista(r.alertas)
    if c.informe:
        i = c.informe
        cuerpo += (
            f"<h2>Informe</h2><p><b>{escape(i.resumen_ejecutivo)}</b></p><p>{escape(i.justificacion)}</p>"
            f"<h2>Siguientes pasos</h2>{_lista(i.siguientes_pasos, True)}"
            f"<h2>KPIs de éxito</h2>{_lista(i.kpis_exito)}<h2>Riesgos</h2>{_lista(i.riesgos)}"
        )
    return _doc(f"Radar IA360 · {f.titulo}", cuerpo)


def html_mapa(casos: list[tuple[Caso, Resultado]], plan=None) -> str:
    acc = [(c, r) for c, r in casos if r.recomendacion in ("automatizar_ya", "poc")]
    horas = sum(r.horas_ahorradas_anio for _, r in acc)
    ahorro = sum(r.ahorro_eur_anio for _, r in acc)
    inversion = sum(r.coste_implantacion for _, r in acc)
    filas = "".join(
        f"<tr><td>{escape(c.ficha.titulo)}</td><td>{escape(c.ficha.area)}</td>"
        f"<td>{RECOMENDACIONES[r.recomendacion]['icono']} {escape(RECOMENDACIONES[r.recomendacion]['etiqueta'])}</td>"
        f'<td><span class="barra"><i style="width:{r.oportunidad:.0f}%"></i></span> {r.oportunidad:.0f}</td>'
        f"<td>{_h(r.horas_ahorradas_anio)}</td><td>{_eur(r.ahorro_eur_anio)}</td><td>{_pb(r)}</td></tr>"
        for c, r in sorted(casos, key=lambda x: x[1].oportunidad, reverse=True)
    )
    cuerpo = f"""
    <h1>Mapa de Oportunidades IA</h1>
    <p class="sub">¿Qué trabajo hacemos hoy que no deberíamos seguir haciendo igual dentro de doce meses?</p>
    <div class="kpis">
      <div class="kpi"><span>Casos analizados</span><b>{len(casos)}</b></div>
      <div class="kpi"><span>Horas/año liberables</span><b>{_h(horas)}</b></div>
      <div class="kpi"><span>Ahorro potencial/año</span><b>{_eur(ahorro)}</b></div>
      <div class="kpi"><span>Inversión necesaria</span><b>{_eur(inversion)}</b></div>
    </div>
    """
    if plan is not None:
        cuerpo += (
            f"<h2>Hoja de ruta a 12 meses</h2><p>{len(plan.incluidos)} iniciativas, inversión {_eur(plan.inversion)}, "
            f"ahorro neto acumulado en el año {_eur(plan.ahorro_acumulado[-1] if plan.ahorro_acumulado else 0)} "
            f"y {_eur(plan.ahorro_anual_regimen)}/año en régimen.</p>"
        )
    cuerpo += (
        "<h2>Todos los casos</h2><table><tr><th>Caso</th><th>Área</th><th>Recomendación</th>"
        f"<th>Oportunidad</th><th>Horas/año</th><th>€/año</th><th>Payback</th></tr>{filas}</table>"
    )
    return _doc("Radar IA360 · Mapa de Oportunidades IA", cuerpo)


def excel_mapa(casos: list[tuple[Caso, Resultado]], plan=None) -> bytes:
    """Excel para dirección: una hoja con los casos y, si hay plan, otra con la hoja de ruta."""
    import io

    import pandas as pd

    filas = []
    for c, r in sorted(casos, key=lambda x: x[1].oportunidad, reverse=True):
        f = c.ficha
        filas.append({
            "Caso": f.titulo, "Área": f.area, "Recomendación": RECOMENDACIONES[r.recomendacion]["etiqueta"],
            "Motivo": r.motivo, "Estado": ESTADOS[c.estado], "Oportunidad": r.oportunidad, "Valor": r.valor,
            "Viabilidad": r.viabilidad, "Horas/año": r.horas_ahorradas_anio, "Ahorro €/año": r.ahorro_eur_anio,
            "Inversión €": r.coste_implantacion, "Payback (meses)": r.payback_meses, "ROI 3 años": r.roi_3_anios,
            "Confianza cifras": r.confianza, "AI Act": AI_ACT[f.categoria_ai_act], "Apoyos": len(c.apoyos),
            "Solución propuesta": f.solucion_propuesta, "Tecnología Integra": ", ".join(f.tecnologias_integra),
            "Oportunidad comercial": f.oportunidad_comercial, "Supuestos a validar": " | ".join(f.supuestos),
        })
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xl:
        pd.DataFrame(filas).to_excel(xl, sheet_name="Casos", index=False)
        if plan is not None and plan.fases:
            pd.DataFrame([
                {"Caso": f.titulo, "Área": f.area, "Fase": f.fase, "Equipo": f.equipo,
                 "Mes inicio": round(f.inicio + 1, 1), "Mes fin": round(f.fin, 1), "Coste €": f.coste}
                for f in plan.fases
            ]).to_excel(xl, sheet_name="Hoja de ruta", index=False)
        for hoja in xl.book.worksheets:  # anchos legibles
            for col in hoja.columns:
                ancho = max(len(str(c.value or "")) for c in col[:50])
                hoja.column_dimensions[col[0].column_letter].width = min(60, max(10, ancho + 2))
    return buf.getvalue()
