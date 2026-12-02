"""Parámetros del Radar IA360. Todo lo ajustable vive aquí (y en la barra lateral del Mapa)."""

from pathlib import Path

from pydantic import BaseModel

# --- LLM -------------------------------------------------------------------
MODEL = "claude-opus-5-5"
# Opus 5.5 tiene el pensamiento siempre activo: la profundidad se controla con effort.
EFFORT_ENTREVISTA = "low"  # respuestas rápidas en el chat
EFFORT_ANALISIS = "medium"  # extracción, informe y patrones

# --- Rutas -----------------------------------------------------------------
RAIZ = Path(__file__).resolve().parent.parent
DATA_DIR = RAIZ / "data"
CASOS_PATH = DATA_DIR / "casos.json"
TEMAS_PATH = DATA_DIR / "temas.json"
# Respuestas reales de Claude grabadas: permiten repetir la demo sin conexión.
CACHE_PATH = RAIZ / "demo_cache" / "respuestas.json"

# --- Catálogos -------------------------------------------------------------
# Áreas internas transversales + las 7 áreas de especialización de Integra.
AREAS = [
    "Dirección",
    "Comercial / Preventa",
    "Marketing interno",
    "Finanzas y Administración",
    "Personas (RRHH)",
    "Calidad / Legal / Compliance",
    "Sistemas internos",
    "Consultoría",
    "Talento y Formación",
    "Servicios y Sistemas IT (CAU)",
    "Soluciones de negocio (ERP/CRM)",
    "Data Services e IA",
    "Marketing y Comunicación",
    "Software Solutions",
    "Otra",
]


# --- Scoring ---------------------------------------------------------------
class Pesos(BaseModel):
    """Pesos del modelo de puntuación. Cada bloque suma 1."""

    coste_hora_eur: float = 35.0
    # Horas/año a partir de las cuales el ahorro puntúa 100 (escala logarítmica).
    horas_referencia: float = 2000.0

    # Valor
    valor_ahorro: float = 0.50
    valor_calidad: float = 0.20
    valor_cliente: float = 0.15
    valor_negocio: float = 0.15

    # Viabilidad
    viab_datos: float = 0.30
    viab_estandarizacion: float = 0.25
    viab_integracion: float = 0.20
    viab_riesgo: float = 0.15  # se invierte: menos riesgo = más viable
    viab_tolerancia: float = 0.10

    # Oportunidad = peso_valor * valor + (1 - peso_valor) * viabilidad
    peso_valor: float = 0.60

    # Demanda transversal: puntos de valor extra por cada apoyo de otra persona/área
    bonus_por_apoyo: float = 3.0
    bonus_maximo: float = 10.0

    # Economía
    coste_operacion_pct: float = 0.15  # licencias + consumo de IA + mantenimiento, % anual de la implantación
    coste_poc_pct: float = 0.25  # una PoC cuesta ~25 % de la implantación completa


class Umbrales(BaseModel):
    valor_minimo: float = 35.0  # por debajo -> descartar
    viabilidad_automatizar: float = 65.0  # a partir de aquí -> automatizar ya
    riesgo_maximo_automatizar: int = 3  # riesgo 4-5 obliga a pasar por PoC
    estandarizacion_minima: int = 3  # compuerta de madurez del proceso
    datos_minimos: int = 2  # compuerta de madurez del proceso
    payback_maximo: float = 36.0  # meses; si tarda más en recuperarse -> descartar
    payback_automatizar: float = 24.0  # meses; para «automatizar ya» debe recuperarse antes


# --- Hipótesis económicas y de referencia ----------------------------------
# TODO(equipo B): calibrar con tarifas internas reales. Son órdenes de magnitud prudentes.
COSTE_BASE_IMPLANTACION = {  # € para una solución de complejidad media (Copilot/Power Platform abaratan las de contenido y conocimiento)
    "extraccion_documental": 25000,
    "clasificacion_enrutado": 20000,
    "generacion_contenido": 15000,
    "asistente_conocimiento": 18000,
    "agente_automatizacion": 35000,
    "prediccion_analitica": 45000,
    "otro": 30000,
}
# Multiplicador según facilidad_integracion (1 = muy compleja … 5 = trivial)
MULTIPLICADOR_INTEGRACION = {1: 2.0, 2: 1.5, 3: 1.0, 4: 0.8, 5: 0.6}
COSTE_MES_EQUIPO = 20000  # € de un equipo de proyecto durante un mes (para la hoja de ruta)
COSTE_MEJORA_PROCESO = 6000  # € de la fase de estandarización / digitalización previa

# Rango habitual de % automatizable por tipo de solución (orientativo, para detectar estimaciones optimistas)
REFERENCIA_AUTOMATIZABLE = {
    "extraccion_documental": (50, 80),
    "clasificacion_enrutado": (50, 85),
    "generacion_contenido": (30, 60),
    "asistente_conocimiento": (30, 65),
    "agente_automatizacion": (40, 75),
    "prediccion_analitica": (20, 50),
    "otro": (20, 60),
}
# Incertidumbre del ahorro (± %) según de dónde salen las cifras
INCERTIDUMBRE = {"usuario": 0.15, "mixto": 0.30, "estimado": 0.50}
CONFIANZA = {"usuario": "alta", "mixto": "media", "estimado": "baja"}

# Catálogo de Integra (de su web): la IA elige de aquí las tecnologías de cada solución
TECNOLOGIAS_INTEGRA = [
    "Microsoft 365 Copilot",
    "Copilot Studio",
    "Power Automate",
    "Power Apps",
    "Azure AI / Microsoft Foundry",
    "SharePoint",
    "Dynamics 365 Business Central",
    "Dynamics 365 Sales",
    "Salesforce",
    "IBM watsonx",
    "Power BI / Microsoft Fabric",
    "Software a medida",
]

ESTADOS = {
    "propuesto": "📥 Propuesto",
    "en_analisis": "🔍 En análisis",
    "poc": "🧪 En PoC",
    "en_produccion": "🚀 En producción",
    "descartado": "🗄️ Descartado",
}

AI_ACT = {
    "minimo": "Riesgo mínimo",
    "transparencia": "Obligaciones de transparencia",
    "alto_riesgo": "Alto riesgo",
    "prohibido": "Práctica prohibida",
}

PESOS_DEFECTO = Pesos()
UMBRALES_DEFECTO = Umbrales()

# --- Presentación ----------------------------------------------------------
# Paleta validada (CVD y visión normal, todas las parejas) sobre fondo claro.
# El color va siempre acompañado de símbolo + etiqueta: nunca es el único canal.
RECOMENDACIONES = {
    "automatizar_ya": {"etiqueta": "Automatizar ya", "color": "#00b894", "simbolo": "circle", "icono": "🟢"},
    "poc": {"etiqueta": "Hacer una PoC", "color": "#257de0", "simbolo": "diamond", "icono": "🔵"},
    "mejorar_proceso": {"etiqueta": "Mejorar el proceso antes", "color": "#f2a600", "simbolo": "square", "icono": "🟡"},
    "descartar": {"etiqueta": "Descartar", "color": "#ec4647", "simbolo": "x", "icono": "🔴"},
}
