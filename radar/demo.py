"""Guion de la demo y respaldos deterministas para el modo sin conexión.

El caso del guion (contratos de nuevas incorporaciones) NO está en los casos de ejemplo, así
que en la demo aparece como burbuja nueva en el mapa. Quien presente debe escribir los
mensajes de GUION_USUARIO (están también en el README)."""

from __future__ import annotations

from .formato import meses
from .models import Caso, CasoFicha, Factor, Informe, Resultado, Tema, Temas

GUION_USUARIO = [
    "Soy de Personas. Cada mes preparamos a mano los contratos y la documentación de bienvenida "
    "de las nuevas incorporaciones: unos 25 al mes. Copiamos los datos del Excel de selección a "
    "plantillas de Word y se nos cuelan errores.",
    "Tardamos alrededor de hora y media por incorporación entre contrato, anexos y alta en el "
    "portal. Lo hacemos dos personas y las plantillas son siempre las mismas, salvo algún convenio distinto.",
    "Los datos están todos en el Excel y en el ATS. Son datos personales, claro. Un error obliga a "
    "repetir firmas y retrasa el alta, y el nuevo empleado se lleva mala impresión.",
]

GUION_DUPLICADO = [
    "Soy de Software Solutions. Las facturas de nuestros subcontratistas llegan en PDF por email y "
    "hay que teclearlas a mano en el ERP para poder pagarlas. Nos come mucho tiempo y hay errores de importe.",
    "Unas 40 al mes, 20 minutos cada una, una persona.",
]

GUION_RADAR = [
    "¡Gracias! Suena a un proceso muy repetitivo. Para dimensionarlo: **¿cuánto tiempo os lleva cada "
    "incorporación** y cuántas personas os dedicáis a ello? ¿Las plantillas son siempre las mismas?",
    "Perfecto. Dos preguntas más: **¿dónde están los datos** que copiáis (solo el Excel o también otras "
    "herramientas)? Y cuando hay un error, **¿qué consecuencias tiene?**",
    "Esto es lo que he entendido:\n\n"
    "- **25 incorporaciones al mes**, ~1,5 h cada una, entre **2 personas**.\n"
    "- Plantillas estandarizadas con pocas excepciones (convenios).\n"
    "- Datos digitales en el Excel de selección y el ATS, con **datos personales**.\n"
    "- Los errores obligan a repetir firmas y empeoran la experiencia del nuevo empleado.\n\n"
    "Con esto tengo lo necesario. Voy a generar la evaluación.\n[[EVALUAR]]",
]


GUION_RADAR_FACTURAS = [
    "Entendido. **¿Cuántas facturas de subcontratistas recibís al mes** y cuánto tardáis con cada una? "
    "¿Las procesa una sola persona?",
    "Gracias. Resumo:\n\n"
    "- Facturas de subcontratistas en **PDF por email** que se teclean a mano en el ERP.\n"
    "- Volumen relevante cada mes y **errores de importe**.\n\n"
    "Voy a generar la evaluación.\n[[EVALUAR]]",
]


def _es_facturas(textos_usuario: list[str]) -> bool:
    return any("factura" in t.lower() for t in textos_usuario)


def respuesta_entrevista(textos_usuario: list[str]) -> str:
    guion = GUION_RADAR_FACTURAS if _es_facturas(textos_usuario) else GUION_RADAR
    i = min(max(len(textos_usuario), 1), len(guion)) - 1
    return guion[i]


def _f(n: int, txt: str) -> Factor:
    return Factor(puntuacion=n, justificacion=txt)


FICHA_DEMO = CasoFicha(
    titulo="Contratos y documentación de nuevas incorporaciones",
    area="Personas (RRHH)",
    descripcion_problema=(
        "Cada mes se preparan a mano unos 25 contratos y documentación de bienvenida copiando datos del "
        "Excel de selección a plantillas de Word. Los errores obligan a repetir firmas y retrasan el alta."
    ),
    proceso_actual=(
        "Exportar datos del ATS/Excel, rellenar la plantilla de contrato y anexos en Word, revisar, enviar "
        "a firma y dar de alta en el portal del empleado."
    ),
    sistemas_implicados=["Excel de selección", "ATS", "Word", "Portal del empleado", "Firma electrónica"],
    frecuencia_veces_mes=25,
    horas_por_vez=1.5,
    personas_implicadas=2,
    porcentaje_automatizable=70,
    origen_cifras="usuario",
    impacto_calidad=_f(4, "Elimina los errores de copia que obligan a repetir firmas."),
    impacto_cliente=_f(3, "Mejora la experiencia de incorporación del nuevo empleado."),
    potencial_negocio=_f(3, "El onboarding documental es común en los clientes de Integra."),
    disponibilidad_datos=_f(4, "Los datos están digitalizados en el Excel de selección y el ATS."),
    estandarizacion_proceso=_f(4, "Plantillas fijas con pocas excepciones por convenio."),
    facilidad_integracion=_f(4, "Word, SharePoint y firma electrónica se integran bien con Power Automate."),
    riesgo=_f(3, "Maneja datos personales, aunque con revisión humana antes de firmar."),
    tolerancia_error=_f(3, "Un error es corregible antes de la firma si hay revisión."),
    categoria_ai_act="minimo",
    motivo_ai_act="Genera documentos a partir de decisiones ya tomadas; no decide sobre la contratación.",
    tipo_solucion="generacion_contenido",
    solucion_propuesta=(
        "Generar automáticamente contrato, anexos y documentación de bienvenida a partir de los datos del ATS, "
        "con validación de campos y revisión humana antes de enviar a firma."
    ),
    tecnologias_integra=["Power Automate", "SharePoint", "Microsoft 365 Copilot"],
    oportunidad_comercial=(
        "Paquete de onboarding automatizado para clientes con alta rotación, integrado con su HRIS y Microsoft 365."
    ),
    supuestos=["El 70 % automatizable asume que la revisión humana final sigue siendo necesaria."],
)


FICHA_FACTURAS = FICHA_DEMO.model_copy(
    update=dict(
        titulo="Registro manual de facturas de subcontratistas",
        area="Software Solutions",
        descripcion_problema="Las facturas de subcontratistas llegan en PDF por email y se teclean a mano en el ERP, con errores de importe.",
        proceso_actual="Descargar el PDF, teclear los datos en el ERP y asociarlo al proyecto.",
        sistemas_implicados=["Email", "PDF", "ERP"],
        frecuencia_veces_mes=40,
        horas_por_vez=0.3,
        personas_implicadas=1,
        porcentaje_automatizable=70,
        origen_cifras="mixto",
        tipo_solucion="extraccion_documental",
        solucion_propuesta="Extraer los datos de cada factura y dejarlos listos en el ERP para aprobar.",
        tecnologias_integra=["Azure AI / Microsoft Foundry", "Power Automate"],
        oportunidad_comercial="",
        categoria_ai_act="minimo",
        motivo_ai_act="Automatización administrativa sin decisiones sobre personas.",
    )
)


def ficha_offline(textos_usuario: list[str]) -> CasoFicha | None:
    """Ficha de respaldo sin conexión, solo para los dos ejemplos de la demo."""
    if _es_facturas(textos_usuario):
        return FICHA_FACTURAS
    if any(k in t.lower() for t in textos_usuario for k in ("incorporac", "contrato")):
        return FICHA_DEMO
    return None


# --- Respaldos deterministas -----------------------------------------------
def informe_determinista(f: CasoFicha, r: Resultado) -> Informe:
    """Informe a partir de plantillas: se usa sin conexión. Cita las mismas cifras que el modelo."""
    eur = f"{r.ahorro_eur_anio:,.0f} €".replace(",", ".")
    inv = f"{r.coste_implantacion:,.0f} €".replace(",", ".")
    pb = meses(r.payback_meses)
    base = (
        f"«{f.titulo}» libera unas {r.horas_ahorradas_anio:,.0f} h/año (≈ {eur}) con una inversión estimada de {inv}; "
        f"se recupera en {pb}."
    ).replace(",", ".")
    planes = {
        "automatizar_ya": (
            f"{base} Recomendamos implantarlo ya.",
            [
                f"Nombrar un responsable en {f.area} y un equipo de implantación.",
                f"Construir la solución con {', '.join(f.tecnologias_integra) or 'la tecnología propuesta'}.",
                "Piloto en producción con un subconjunto de casos durante 4 semanas.",
                "Medir horas reales ahorradas y errores, y extender al 100 %.",
            ],
        ),
        "poc": (
            f"{base} Recomendamos una PoC acotada antes de invertir en la implantación completa.",
            [
                "Definir alcance de la PoC (3-6 semanas) y un conjunto de casos reales de prueba.",
                "Preparar y anonimizar los datos necesarios.",
                f"Construir el prototipo con {', '.join(f.tecnologias_integra) or 'la tecnología propuesta'}.",
                "Evaluar precisión, ahorro real y riesgo con el equipo; decidir si escalar.",
            ],
        ),
        "mejorar_proceso": (
            f"{base} Antes de aplicar IA hay que estandarizar el proceso y ordenar los datos.",
            [
                "Documentar el proceso actual y acordar un procedimiento único.",
                "Centralizar y digitalizar los datos que hoy están dispersos.",
                "Medir durante un mes el tiempo real dedicado.",
                "Reevaluar el caso en el Radar con el proceso ya estandarizado.",
            ],
        ),
        "descartar": (
            f"{base} Hoy no compensa invertir en IA para este caso.",
            [
                "Buscar una mejora sencilla sin IA (plantillas, automatización básica).",
                "Reevaluar si cambia el volumen o aparece en otras áreas.",
            ],
        ),
    }
    resumen, pasos = planes[r.recomendacion]
    return Informe(
        resumen_ejecutivo=resumen,
        justificacion=f"{r.motivo} Valor {r.valor:.0f}/100, viabilidad {r.viabilidad:.0f}/100.",
        siguientes_pasos=pasos,
        kpis_exito=[
            "Horas/mes dedicadas al proceso (antes y después).",
            "Tasa de errores o retrabajos.",
            "Tiempo de ciclo de principio a fin.",
        ],
        riesgos=[s for s in r.alertas[:2]] or ["Adopción por parte del equipo.", "Calidad de los datos de entrada."],
    )


GRUPOS_DEMO = [
    (
        "Leer y extraer datos de documentos",
        "Personas de distintas áreas leen PDFs y documentos para teclear o revisar datos a mano.",
        ["seed00", "seed10", "seed11", "seed18", "seed02"],
        "Una plataforma común de extracción documental (Azure AI + Power Automate) reutilizable por todas las áreas.",
    ),
    (
        "Redactar documentos a partir de plantillas e histórico",
        "Propuestas, licitaciones, informes y contenidos se escriben casi desde cero aunque se parecen mucho.",
        ["seed04", "seed19", "seed08", "seed13", "seed07"],
        "Un generador de documentos con Copilot sobre el repositorio de SharePoint con lo ya escrito.",
    ),
    (
        "Responder con el conocimiento interno",
        "Se responden una y otra vez preguntas cuya respuesta ya está en políticas, cuestionarios o evidencias.",
        ["seed03", "seed11", "seed15"],
        "Un asistente de conocimiento corporativo con fuentes citadas (Copilot Studio).",
    ),
    (
        "Registrar y resumir información dispersa",
        "Reuniones, comentarios y estados de proyecto se quedan sin registrar o se resumen a mano.",
        ["seed05", "seed16", "seed08"],
        "Resúmenes automáticos con Copilot conectados al CRM y a las herramientas de proyecto.",
    ),
]


def temas_demo(casos: list[Caso]) -> Temas:
    ids = {c.id for c in casos}
    temas = []
    for nombre, desc, miembros, oport in GRUPOS_DEMO:
        miembros = [m for m in miembros if m in ids]
        if nombre.startswith("Redactar"):
            miembros += [c.id for c in casos if c.ficha.titulo == FICHA_DEMO.titulo]
        if len(miembros) >= 2:
            temas.append(Tema(nombre=nombre, descripcion=desc, ids_casos=miembros, oportunidad_transversal=oport))
    return Temas(temas=temas)


def respuesta_mapa_offline(pregunta: str, filas: list[dict]) -> str:
    top = sorted(filas, key=lambda x: x.get("oportunidad") or 0, reverse=True)[:5]
    lineas = "\n".join(
        f"- **{x.get('titulo')}** ({x.get('area')}): {x.get('recomendacion')}, {x.get('horas_anio') or 0:.0f} h/año"
        + (f", se recupera en {meses(x['payback_meses'])}" if x.get("payback_meses") else "")
        for x in top
    )
    return (
        "_Modo sin conexión: respuesta automática con los casos de mayor oportunidad._\n\n"
        f"{lineas}"
    )
