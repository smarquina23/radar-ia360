from radar.config import Umbrales
from radar.models import Factor
from radar.scoring import horas_ahorradas, puntuar
from radar.semilla import NIVELES, casos_semilla


def ficha(**cambios):
    """Ficha de facturas de proveedor (automatizar ya) con los cambios indicados.
    Los factores (calidad, riesgo…) se pasan como entero 1-5."""
    base = casos_semilla()[0].ficha
    update = {
        k: Factor(puntuacion=v, justificacion="test") if k in NIVELES else v
        for k, v in cambios.items()
    }
    return base.model_copy(update=update)


def test_horas_ahorradas():
    f = ficha(frecuencia_veces_mes=10, horas_por_vez=2, personas_implicadas=3, porcentaje_automatizable=50)
    assert horas_ahorradas(f) == 10 * 12 * 2 * 3 * 0.5


def test_caso_base_automatizar():
    assert puntuar(ficha()).recomendacion == "automatizar_ya"


def test_poco_valor_se_descarta():
    f = ficha(frecuencia_veces_mes=1, horas_por_vez=0.5, personas_implicadas=1,
              impacto_calidad=1, impacto_cliente=1, potencial_negocio=1)
    assert puntuar(f).recomendacion == "descartar"


def test_proceso_caotico_mejorar_antes():
    assert puntuar(ficha(estandarizacion_proceso=1)).recomendacion == "mejorar_proceso"
    assert puntuar(ficha(disponibilidad_datos=1)).recomendacion == "mejorar_proceso"


def test_riesgo_alto_obliga_a_poc():
    r = puntuar(ficha(riesgo=5))
    assert r.recomendacion == "poc"
    assert "riesgo" in r.motivo


def test_umbrales_configurables():
    assert puntuar(ficha(), umbrales=Umbrales(viabilidad_automatizar=95)).recomendacion == "poc"


def test_puntuaciones_en_rango():
    for caso in casos_semilla():
        r = puntuar(caso.ficha)
        for v in (r.valor, r.viabilidad, r.oportunidad):
            assert 0 <= v <= 100


def test_semilla_cubre_las_cuatro_recomendaciones():
    recs = {puntuar(c.ficha).recomendacion for c in casos_semilla()}
    assert recs == {"automatizar_ya", "poc", "mejorar_proceso", "descartar"}
