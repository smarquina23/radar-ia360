import math

import pytest

from radar import demo, ia, llm
from radar.adjuntos import desde_bytes
from radar.config import Umbrales
from radar.exportar import html_caso, html_mapa
from radar.models import Factor, Mensaje
from radar.roadmap import planificar
from radar.scoring import puntuar
from radar.semilla import NIVELES, casos_semilla


def ficha(**cambios):
    base = casos_semilla()[0].ficha
    return base.model_copy(update={k: Factor(puntuacion=v, justificacion="t") if k in NIVELES else v for k, v in cambios.items()})


@pytest.fixture(autouse=True)
def sin_conexion(monkeypatch, tmp_path):
    monkeypatch.setattr(llm, "MODO_OFFLINE_FORZADO", True)
    monkeypatch.setattr(llm, "CACHE_PATH", tmp_path / "cache.json")


# --- Reglas nuevas ---------------------------------------------------------
def test_ai_act_alto_riesgo_obliga_a_poc():
    r = puntuar(ficha(categoria_ai_act="alto_riesgo"))
    assert r.recomendacion == "poc" and "AI Act" in r.motivo


def test_ai_act_prohibido_descarta():
    assert puntuar(ficha(categoria_ai_act="prohibido")).recomendacion == "descartar"


def test_payback_largo_descarta():
    r = puntuar(ficha(), umbrales=Umbrales(payback_maximo=1))
    assert r.recomendacion == "descartar" and "meses" in r.motivo


def test_payback_medio_pasa_a_poc():
    r = puntuar(ficha(), umbrales=Umbrales(payback_automatizar=1))
    assert r.recomendacion == "poc"


def test_contribuciones_suman_la_oportunidad():
    for c in casos_semilla():
        r = puntuar(c.ficha, n_apoyos=len(c.apoyos))
        assert math.isclose(sum(r.contribuciones.values()), r.oportunidad, abs_tol=0.2)


def test_apoyos_suben_el_valor_con_tope():
    f = ficha()
    v0 = puntuar(f).valor
    assert puntuar(f, n_apoyos=2).valor == pytest.approx(min(100, v0 + 6), abs=0.15)
    assert puntuar(f, n_apoyos=50).bonus_demanda == 10


def test_alerta_porcentaje_optimista():
    r = puntuar(ficha(porcentaje_automatizable=95))
    assert any("rango habitual" in a for a in r.alertas)


def test_rango_de_ahorro_segun_confianza():
    r = puntuar(ficha(origen_cifras="estimado"))
    assert r.confianza == "baja" and r.ahorro_eur_min < r.ahorro_eur_anio < r.ahorro_eur_max


# --- Hoja de ruta ----------------------------------------------------------
def _puntuados():
    return [(c, puntuar(c.ficha, n_apoyos=len(c.apoyos))) for c in casos_semilla()]


def test_plan_respeta_presupuesto():
    plan = planificar(_puntuados(), equipos=2, presupuesto=30000)
    assert plan.inversion <= 30000 and plan.fuera


def test_plan_no_incluye_descartados_ni_en_produccion():
    p = _puntuados()
    plan = planificar(p, equipos=5, presupuesto=10**7)
    excluidos = {c.id for c, r in p if r.recomendacion == "descartar" or c.estado == "en_produccion"}
    assert not excluidos & set(plan.incluidos)


def test_mas_equipos_mas_ahorro():
    p = _puntuados()
    a = planificar(p, equipos=1, presupuesto=10**7).ahorro_acumulado[-1]
    b = planificar(p, equipos=4, presupuesto=10**7).ahorro_acumulado[-1]
    assert b > a > 0


# --- Modo sin conexión -----------------------------------------------------
def test_entrevista_offline_sigue_el_guion_y_oculta_el_marcador():
    conv = []
    for i, texto in enumerate(demo.GUION_USUARIO):
        conv.append(Mensaje(role="user", content=texto))
        t = ia.TurnoEntrevista(conv)
        salida = "".join(t)
        assert "[[EVALUAR]]" not in salida
        assert t.completa == (i == len(demo.GUION_USUARIO) - 1)
        conv.append(Mensaje(role="assistant", content=t.texto))


def test_ficha_informe_y_duplicado_offline():
    conv = [Mensaje(role="user", content=demo.GUION_USUARIO[0])]
    f = ia.extraer_ficha(conv)
    assert f.titulo == demo.FICHA_DEMO.titulo
    r = puntuar(f)
    assert ia.redactar_informe(f, r).siguientes_pasos
    assert ia.buscar_similar(f, casos_semilla()) is None
    dup = ia.extraer_ficha([Mensaje(role="user", content="Tecleamos facturas a mano")])
    assert ia.buscar_similar(dup, casos_semilla()).id == "seed00"


def test_offline_sin_guion_da_error_claro():
    with pytest.raises(llm.ErrorLLM):
        ia.extraer_ficha([Mensaje(role="user", content="Algo que no está en el guion")])


def test_cache_reproduce_respuesta_grabada():
    clave = llm.clave_cache("x")
    llm._guardar_en_cache(clave, "respuesta grabada")
    assert "".join(llm.stream_texto("s", [], clave=clave)).strip() == "respuesta grabada"


def test_patrones_offline():
    temas = ia.detectar_patrones(casos_semilla())
    assert temas.temas and all(len(t.ids_casos) >= 2 for t in temas.temas)


# --- Exportación y adjuntos -----------------------------------------------
def test_exportar_html():
    p = _puntuados()
    c, r = p[0]
    assert c.ficha.titulo in html_caso(c, r)
    assert "Mapa de Oportunidades" in html_mapa(p, planificar(p))


def test_adjuntos():
    a = desde_bytes("datos.csv", "a;b\n1;2\n".encode())
    assert a.tipo == "texto" and "a,b" in a.datos
    assert desde_bytes("doc.pdf", b"%PDF-1.4").tipo == "pdf"
    with pytest.raises(ValueError):
        desde_bytes("virus.exe", b"x")


# --- Proveedor LiteLLM -----------------------------------------------------
def test_conversion_a_formato_openai():
    msgs = [{"role": "user", "content": [
        {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": "AAA"}},
        {"type": "text", "text": "hola"},
    ]}]
    out = llm._a_openai("sys", msgs)
    assert out[0] == {"role": "system", "content": "sys"}
    assert out[1]["content"][0]["image_url"]["url"].startswith("data:image/png;base64,")
    assert out[1]["content"][1] == {"type": "text", "text": "hola"}


def test_extraer_json_de_respuesta_con_adornos():
    assert llm._extraer_json('```json\n{"a": 1}\n```') == '{"a": 1}'
    assert llm._extraer_json('Aquí tienes: {"a": {"b": 2}} ¡listo!') == '{"a": {"b": 2}}'


def test_modelo_elegido_va_primero(monkeypatch):
    from radar.proveedores import Proveedor
    monkeypatch.setattr(llm, "proveedor", lambda: Proveedor("litellm", "x", "u", "k", ("a", "b", "c")))
    monkeypatch.setattr(llm, "MODELO_ELEGIDO", "c")
    assert llm.modelos() == ["c", "a", "b"]


def test_pdf_extrae_texto():
    import io

    from pypdf import PdfWriter
    buf = io.BytesIO(); w = PdfWriter(); w.add_blank_page(100, 100); w.write(buf)
    a = desde_bytes("vacio.pdf", buf.getvalue())
    assert a.tipo == "pdf" and a.datos and a.texto == ""


# --- Mejoras de la ronda 3 ---------------------------------------------------
def test_normalizar_ficha_corrige_area_tecnologias_y_rangos():
    f = demo.FICHA_DEMO.model_copy(update={
        "area": "Soporte CAU", "tecnologias_integra": ["power automate", "Zapier"],
        "porcentaje_automatizable": 140, "horas_por_vez": -2, "personas_implicadas": 0,
    })
    n = ia.normalizar_ficha(f)
    assert n.area == "Servicios y Sistemas IT (CAU)"
    assert n.tecnologias_integra == ["Power Automate"]
    assert (n.porcentaje_automatizable, n.horas_por_vez, n.personas_implicadas) == (100, 0, 1)
    assert ia.normalizar_ficha(f.model_copy(update={"area": "Logística"})).area == "Otra"
    assert ia.normalizar_ficha(f, "Consultoría").area == "Consultoría"  # el área indicada por la persona manda


def test_que_cambiaria_sugiere_mejoras_y_riesgos():
    from radar.scoring import que_cambiaria
    c = casos_semilla()
    titulo, frases = que_cambiaria(c[4].ficha, n_apoyos=len(c[4].apoyos))  # propuestas: PoC
    assert titulo.startswith("Qué haría falta") and any("automatizar ya" in x for x in frases)
    titulo, frases = que_cambiaria(c[0].ficha)  # facturas: automatizar ya
    assert titulo.startswith("Qué lo pondría") and frases
    _, frases = que_cambiaria(c[15].ficha)  # auditoría ISO: descartar sin salida razonable
    assert "no compensa" in frases[0]


def test_mes_equilibrio_y_excel():
    from radar.exportar import excel_mapa
    p = _puntuados()
    plan = planificar(p, equipos=2, presupuesto=150000)
    assert plan.mes_equilibrio is None or 1 <= plan.mes_equilibrio <= 12
    assert excel_mapa(p, plan)[:2] == b"PK"  # xlsx = zip


def test_radar_sin_ia_fuerza_modo_demo(monkeypatch):
    from radar import proveedores
    proveedores.detectar.cache_clear()
    monkeypatch.setenv("RADAR_SIN_IA", "1")
    try:
        assert proveedores.detectar().tipo == "ninguno"
    finally:
        proveedores.detectar.cache_clear()
