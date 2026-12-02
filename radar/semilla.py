"""Casos de ejemplo para que el mapa no arranque vacío en la demo.
TODO(equipo): sustituirlos por casos reales recogidos en Integra antes de presentar."""

from __future__ import annotations

from .models import Apoyo, Caso, CasoFicha, Factor

NIVELES = ("impacto_calidad", "impacto_cliente", "potencial_negocio", "disponibilidad_datos",
           "estandarizacion_proceso", "facilidad_integracion", "riesgo", "tolerancia_error")

ETIQUETAS = {
    "impacto_calidad": ["sin efecto en errores", "pocos errores evitables", "reduce retrabajo",
                        "elimina errores frecuentes", "elimina errores críticos"],
    "impacto_cliente": ["no lo nota", "impacto marginal", "algo más rápido", "mejora clara", "diferencial"],
    "potencial_negocio": ["ninguno", "indirecto", "posible", "vendible", "nueva línea"],
    "disponibilidad_datos": ["no existen", "en papel o dispersos", "digitales pero desordenados",
                             "digitales y accesibles", "listos y estructurados"],
    "estandarizacion_proceso": ["cada uno a su manera", "poco definido", "definido con excepciones",
                                "procedimiento claro", "totalmente estandarizado"],
    "facilidad_integracion": ["muy compleja", "compleja", "media", "sencilla", "trivial"],
    "riesgo": ["bajo", "moderado", "medio", "alto", "muy alto"],
    "tolerancia_error": ["inaceptable", "baja", "media", "alta con revisión", "asumible"],
}

# (área, título, problema, proceso, sistemas, frec/mes, h/vez, personas, %auto, tipo, solución,
#  [calidad, cliente, negocio, datos, estandarización, integración, riesgo, tolerancia])
CASOS = [
    ("Finanzas y Administración", "Registro manual de facturas de proveedor",
     "Las facturas llegan en PDF por email y se teclean a mano en el ERP. Hay errores de importe y retrasos en el cierre.",
     "Descargar el PDF, revisar datos, teclear en el ERP, asociar al pedido y archivar.",
     ["Email", "PDF", "ERP"], 20, 2, 3, 70, "extraccion_documental",
     "Extraer automáticamente los datos de cada factura, validarlos contra el pedido y dejarlos listos en el ERP para aprobar.",
     [4, 1, 1, 4, 4, 4, 2, 3]),
    ("Finanzas y Administración", "Conciliación bancaria mensual",
     "Cada cierre se cruzan a mano los extractos bancarios de las distintas sociedades del grupo con la contabilidad.",
     "Exportar extractos, cruzar en Excel con los apuntes y revisar descuadres uno a uno.",
     ["Banca online", "Excel", "ERP"], 4, 12, 2, 60, "agente_automatizacion",
     "Emparejar movimientos y apuntes de forma automática y dejar solo los descuadres para revisión humana.",
     [4, 1, 1, 4, 4, 3, 2, 3]),
    ("Personas (RRHH)", "Cribado inicial de currículums",
     "Con más de 1.000 profesionales y contratación constante, cada vacante recibe decenas de CVs y el primer filtro consume mucho tiempo de selección.",
     "Leer cada CV, compararlo con la oferta y anotar en una hoja si pasa a entrevista.",
     ["Portal de empleo", "PDF", "Excel"], 15, 3, 2, 50, "clasificacion_enrutado",
     "Resumir cada CV frente a los requisitos de la oferta y proponer un orden de revisión, con decisión siempre humana.",
     [3, 2, 1, 4, 3, 4, 5, 2]),
    ("Personas (RRHH)", "Dudas recurrentes de empleados",
     "RRHH responde una y otra vez las mismas preguntas sobre vacaciones, nóminas y políticas internas.",
     "Recibir el correo o mensaje, buscar la política y redactar la respuesta.",
     ["Email", "Teams", "Intranet"], 80, 0.25, 2, 60, "asistente_conocimiento",
     "Asistente sobre las políticas internas que responde con la fuente citada y deriva a RRHH lo que no sabe.",
     [3, 3, 1, 3, 4, 4, 2, 4]),
    ("Comercial / Preventa", "Redacción de propuestas técnicas",
     "Cada oferta se escribe casi desde cero aunque reutiliza mucho de propuestas anteriores.",
     "Buscar propuestas parecidas, copiar bloques, adaptar alcance, plazos y precios y revisar formato.",
     ["Word", "SharePoint", "CRM"], 10, 8, 3, 40, "generacion_contenido",
     "Generar un primer borrador de propuesta a partir del pliego y del histórico de ofertas ganadas.",
     [4, 4, 4, 3, 3, 4, 2, 3]),
    ("Comercial / Preventa", "Actualizar el CRM tras cada reunión",
     "El CRM está incompleto porque nadie tiene tiempo de registrar las reuniones.",
     "Cada comercial anota en su libreta o no anota; el registro en CRM es irregular.",
     ["Dynamics 365 Sales", "Outlook", "Notas personales"], 120, 0.25, 8, 60, "generacion_contenido",
     "Resumir la reunión a partir de notas o transcripción y proponer la actualización del CRM.",
     [3, 2, 2, 2, 2, 3, 2, 4]),
    ("Servicios y Sistemas IT (CAU)", "Clasificación y enrutado de tickets del CAU",
     "Los tickets de los clientes del CAU entran por un buzón común y se reparten a mano, con errores de asignación.",
     "Leer el ticket, decidir categoría y prioridad y asignarlo al equipo.",
     ["Herramienta de ticketing", "Email"], 600, 0.08, 3, 70, "clasificacion_enrutado",
     "Clasificar categoría y prioridad de cada ticket y asignarlo automáticamente, con revisión de los dudosos.",
     [4, 4, 1, 5, 4, 4, 2, 4]),
    ("Servicios y Sistemas IT (CAU)", "Borradores de respuesta en el CAU",
     "Las respuestas a consultas frecuentes se redactan a mano y la calidad varía según quién conteste.",
     "Leer la consulta, buscar en la base de conocimiento y redactar la respuesta.",
     ["Herramienta de ticketing", "Base de conocimiento"], 400, 0.2, 3, 50, "generacion_contenido",
     "Proponer un borrador de respuesta con fuentes que el agente revisa y envía.",
     [3, 4, 1, 4, 3, 3, 3, 3]),
    ("Soluciones de negocio (ERP/CRM)", "Informes de estado de proyectos de implantación",
     "Los jefes de proyecto de implantaciones de Business Central y Salesforce dedican horas a montar informes de estado con información dispersa.",
     "Recopilar horas, hitos y riesgos de varias herramientas y montarlo en PowerPoint.",
     ["Jira", "Asana", "Excel", "PowerPoint"], 4, 2, 12, 60, "generacion_contenido",
     "Generar el informe de estado a partir de las herramientas de proyecto, listo para revisar.",
     [3, 4, 1, 2, 2, 3, 2, 4]),
    ("Software Solutions", "Estimación de esfuerzo de nuevos proyectos",
     "Las estimaciones dependen de la experiencia de cada persona y a menudo se desvían.",
     "El responsable estima a partir de su experiencia y de algún proyecto similar que recuerda.",
     ["Excel", "Memoria del equipo"], 6, 6, 6, 30, "prediccion_analitica",
     "Estimar esfuerzo a partir del histórico de proyectos parecidos, con rango de confianza.",
     [4, 3, 4, 1, 2, 2, 3, 2]),
    ("Calidad / Legal / Compliance", "Revisión de cláusulas en contratos",
     "Revisar contratos de clientes y proveedores para detectar cláusulas de riesgo lleva mucho tiempo.",
     "Leer el contrato completo y comparar con el checklist de cláusulas de la casa.",
     ["Word", "PDF", "Checklist legal"], 15, 3, 1, 40, "extraccion_documental",
     "Señalar las cláusulas que se apartan del estándar y proponer redacción alternativa para revisión del abogado.",
     [4, 2, 2, 4, 3, 4, 4, 1]),
    ("Calidad / Legal / Compliance", "Cuestionarios de seguridad de clientes",
     "Los grandes clientes piden cuestionarios de homologación (seguridad, RGPD, ESG) que se responden casi siempre igual.",
     "Leer el cuestionario, buscar las respuestas en documentación previa y completarlo.",
     ["Excel", "SharePoint", "PDF"], 10, 4, 2, 50, "extraccion_documental",
     "Rellenar el cuestionario con respuestas de cuestionarios anteriores y documentación, marcando lo dudoso.",
     [3, 2, 1, 3, 4, 4, 3, 3]),
    ("Sistemas internos", "Altas, bajas y permisos de usuarios",
     "Las peticiones de acceso llegan por correo en formatos distintos y se tramitan a mano.",
     "Interpretar la petición, validar con el responsable y dar de alta en cada sistema.",
     ["Email", "Directorio activo", "ITSM"], 60, 0.5, 2, 60, "agente_automatizacion",
     "Interpretar la petición, pedir la aprobación y preparar los cambios para que IT solo confirme.",
     [3, 1, 1, 4, 5, 4, 3, 2]),
    ("Marketing interno", "Contenido para LinkedIn y blog",
     "Preparar publicaciones a partir de proyectos y noticias consume horas del único perfil de marketing.",
     "Pedir información a los equipos, redactar, revisar y programar las publicaciones.",
     ["LinkedIn", "WordPress", "Canva"], 8, 3, 1, 50, "generacion_contenido",
     "Generar borradores de publicaciones a partir de casos de éxito y noticias, con el tono de la marca.",
     [2, 2, 2, 4, 3, 5, 2, 4]),
    ("Servicios y Sistemas IT (CAU)", "Planificación de turnos del CAU",
     "Cuadrar turnos y guardias del CAU según la demanda prevista es un rompecabezas manual.",
     "Revisar disponibilidad, vacaciones y demanda y ajustar la planificación en Excel.",
     ["Excel", "Calendario", "Herramienta de RRHH"], 4, 6, 2, 40, "prediccion_analitica",
     "Proponer una planificación optimizada a partir de la demanda prevista y las restricciones.",
     [3, 3, 1, 3, 3, 2, 3, 2]),
    ("Calidad / Legal / Compliance", "Evidencias para la auditoría ISO",
     "Antes de cada auditoría se buscan evidencias por carpetas y correos.",
     "Recorrer el checklist de la norma y localizar documentos y registros que lo prueben.",
     ["SharePoint", "Email"], 0.1, 40, 2, 30, "asistente_conocimiento",
     "Localizar y ordenar evidencias por requisito de la norma.",
     [2, 2, 1, 3, 3, 4, 2, 3]),
    ("Personas (RRHH)", "Análisis de comentarios de la encuesta de clima",
     "Los comentarios abiertos de la encuesta trimestral se leen y resumen a mano.",
     "Exportar respuestas, leerlas, agruparlas por temas y redactar conclusiones.",
     ["Forms", "Excel"], 0.25, 16, 1, 70, "generacion_contenido",
     "Agrupar comentarios por temas y sentimiento y redactar un resumen con citas representativas.",
     [3, 1, 1, 4, 4, 5, 3, 4]),
    ("Dirección", "Traducción de documentos internos",
     "De vez en cuando hay que traducir documentos internos al inglés.",
     "Traducir a mano o con un traductor web y revisar.",
     ["Word"], 2, 1, 1, 80, "generacion_contenido",
     "Usar un traductor con IA corporativo con glosario de términos de la empresa.",
     [2, 1, 1, 5, 4, 5, 1, 4]),
    ("Talento y Formación", "Justificación de la formación subvencionada",
     "Cada curso subvencionado exige recopilar y revisar firmas, asistencias, evaluaciones y facturas para justificarlo ante el organismo.",
     "Reunir documentos de cada acción formativa, comprobar que están completos y montar el expediente.",
     ["PDF", "Excel", "Plataforma de formación", "Portal del organismo"], 30, 3, 3, 50, "extraccion_documental",
     "Revisar automáticamente cada expediente, detectar documentos que faltan o no cuadran y preparar el paquete de justificación.",
     [4, 2, 2, 3, 4, 3, 3, 2]),
    ("Comercial / Preventa", "Respuesta a licitaciones públicas",
     "Responder a pliegos públicos exige leer cientos de páginas y redactar memorias técnicas con plazos muy ajustados.",
     "Leer el pliego, extraer requisitos y criterios, buscar memorias anteriores y redactar la oferta en equipo.",
     ["PDF", "Plataforma de contratación", "Word", "SharePoint"], 6, 25, 3, 30, "generacion_contenido",
     "Extraer requisitos y criterios de valoración del pliego y generar un primer borrador de memoria técnica con el histórico de ofertas.",
     [4, 3, 5, 3, 3, 4, 3, 3]),
]


TECNOLOGIAS_POR_TIPO = {
    "extraccion_documental": ["Azure AI / Microsoft Foundry", "Power Automate"],
    "clasificacion_enrutado": ["Azure AI / Microsoft Foundry", "Power Automate"],
    "generacion_contenido": ["Microsoft 365 Copilot", "SharePoint"],
    "asistente_conocimiento": ["Copilot Studio", "SharePoint"],
    "agente_automatizacion": ["Copilot Studio", "Power Automate"],
    "prediccion_analitica": ["Power BI / Microsoft Fabric", "Azure AI / Microsoft Foundry"],
    "otro": ["Software a medida"],
}

# Ajustes por caso (índice en CASOS): AI Act, origen de cifras, estado y ahorro real medido.
AI_ACT = {
    2: ("alto_riesgo", "Interviene en la selección de personas (anexo III del AI Act)."),
    3: ("transparencia", "Chatbot que conversa con empleados: debe identificarse como IA."),
    7: ("transparencia", "Genera respuestas que se envían a clientes."),
    13: ("transparencia", "Contenido generado que se publica."),
}
ORIGEN = {0: "usuario", 1: "usuario", 4: "mixto", 6: "usuario", 7: "mixto", 9: "mixto", 12: "usuario", 18: "mixto", 19: "mixto"}
ESTADO = {6: ("en_produccion", 1050.0), 13: ("en_produccion", 130.0), 0: ("poc", None), 3: ("en_analisis", None),
          17: ("descartado", None), 16: ("descartado", None)}
APOYOS = {
    0: [("Ana", "Software Solutions"), ("Luis", "Consultoría")],  # facturas de subcontratas en otras áreas
    4: [("Marta", "Data Services e IA"), ("Jorge", "Software Solutions"), ("Elena", "Consultoría")],
    11: [("Pablo", "Servicios y Sistemas IT (CAU)")],
}
OPORTUNIDAD_COMERCIAL = {
    0: "Automatización de cuentas a pagar con Business Central para clientes con alto volumen de facturas.",
    4: "Generador de propuestas con Copilot como servicio para equipos comerciales de clientes.",
    6: "Clasificación inteligente de tickets como valor añadido del servicio de CAU para clientes.",
    7: "Copiloto de atención al cliente para los clientes del CAU.",
    11: "Respuesta asistida a cuestionarios de seguridad y ESG para clientes industriales y de defensa.",
    18: "Gestión documental de formación bonificada para los clientes de formación subvencionada.",
    19: "Asistente de licitaciones para clientes del sector público y del tercer sector.",
}


def casos_semilla() -> list[Caso]:
    casos = []
    for i, (area, titulo, problema, proceso, sistemas, frec, horas, personas, pct, tipo, solucion, niveles) in enumerate(CASOS):
        factores = {
            nombre: Factor(puntuacion=n, justificacion=f"Valoración inicial: {ETIQUETAS[nombre][n - 1]}.")
            for nombre, n in zip(NIVELES, niveles, strict=True)
        }
        ai_act, motivo = AI_ACT.get(i, ("minimo", "Automatización interna sin decisiones sobre personas."))
        ficha = CasoFicha(
            titulo=titulo,
            area=area,
            descripcion_problema=problema,
            proceso_actual=proceso,
            sistemas_implicados=sistemas,
            frecuencia_veces_mes=frec,
            horas_por_vez=horas,
            personas_implicadas=personas,
            porcentaje_automatizable=pct,
            origen_cifras=ORIGEN.get(i, "estimado"),
            categoria_ai_act=ai_act,
            motivo_ai_act=motivo,
            tipo_solucion=tipo,
            solucion_propuesta=solucion,
            tecnologias_integra=TECNOLOGIAS_POR_TIPO[tipo],
            oportunidad_comercial=OPORTUNIDAD_COMERCIAL.get(i, ""),
            supuestos=["Caso de ejemplo: cifras orientativas pendientes de validar con el equipo."],
            **factores,
        )
        estado, real = ESTADO.get(i, ("propuesto", None))
        casos.append(
            Caso(
                id=f"seed{i:02d}",
                autor="Ejemplo",
                origen="ejemplo",
                ficha=ficha,
                estado=estado,
                ahorro_real_horas_anio=real,
                apoyos=[Apoyo(autor=a, area=ar, comentario="A nosotros también nos pasa.") for a, ar in APOYOS.get(i, [])],
            )
        )
    return casos
