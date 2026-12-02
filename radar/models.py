"""Contrato de datos del Radar. Es lo primero que el equipo debe dar por cerrado:
la entrevista produce una CasoFicha, el scoring produce un Resultado y la UI pinta Casos."""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field

Nivel = Literal[1, 2, 3, 4, 5]

TipoSolucion = Literal[
    "extraccion_documental",  # leer PDFs, facturas, contratos, emails -> datos
    "clasificacion_enrutado",  # tickets, correos, incidencias
    "generacion_contenido",  # informes, propuestas, respuestas, documentación
    "asistente_conocimiento",  # RAG sobre normativa, procedimientos, histórico
    "agente_automatizacion",  # flujo multi-paso entre sistemas
    "prediccion_analitica",  # forecasting, scoring, detección de anomalías
    "otro",
]

CategoriaAIAct = Literal["minimo", "transparencia", "alto_riesgo", "prohibido"]
Recomendacion = Literal["automatizar_ya", "poc", "mejorar_proceso", "descartar"]
Estado = Literal["propuesto", "en_analisis", "poc", "en_produccion", "descartado"]
OrigenCifras = Literal["usuario", "estimado", "mixto"]


class Factor(BaseModel):
    puntuacion: Nivel
    justificacion: str = Field(description="Una frase con el motivo de la puntuación.")


class CasoFicha(BaseModel):
    """Ficha estructurada que la IA extrae de la entrevista."""

    titulo: str = Field(description="Título corto y descriptivo del caso (máx. 8 palabras).")
    area: str = Field(description="Área de Integra que plantea el problema.")
    descripcion_problema: str = Field(description="Qué pasa hoy y por qué duele, en 2-3 frases.")
    proceso_actual: str = Field(description="Cómo se hace hoy, paso a paso y de forma resumida.")
    sistemas_implicados: list[str] = Field(description="Herramientas y fuentes de datos: Excel, ERP, email, PDFs…")

    # Cuantificación del esfuerzo actual
    frecuencia_veces_mes: float = Field(description="Cuántas veces al mes se ejecuta el proceso.")
    horas_por_vez: float = Field(description="Horas de una persona cada vez que se ejecuta.")
    personas_implicadas: int = Field(description="Cuántas personas lo hacen.")
    porcentaje_automatizable: int = Field(description="Parte del esfuerzo que la IA podría quitar, de 0 a 100.")
    origen_cifras: OrigenCifras = Field(
        description="'usuario' si las cifras las dio la persona; 'estimado' si las inferiste; 'mixto' si hay de ambas."
    )

    # Valor
    impacto_calidad: Factor
    impacto_cliente: Factor
    potencial_negocio: Factor

    # Viabilidad
    disponibilidad_datos: Factor
    estandarizacion_proceso: Factor
    facilidad_integracion: Factor
    riesgo: Factor
    tolerancia_error: Factor

    # Regulación
    categoria_ai_act: CategoriaAIAct = Field(description="Nivel de riesgo según el Reglamento Europeo de IA.")
    motivo_ai_act: str = Field(description="Una frase que justifique la categoría AI Act.")

    # Propuesta
    tipo_solucion: TipoSolucion
    solucion_propuesta: str = Field(description="Qué haría la IA concretamente, en 2-3 frases.")
    tecnologias_integra: list[str] = Field(description="Tecnologías del catálogo de Integra con las que se resolvería.")
    oportunidad_comercial: str = Field(
        description="Cómo podría Integra vender esta solución a sus clientes. Cadena vacía si no aplica."
    )
    supuestos: list[str] = Field(description="Cifras o hechos que has estimado y conviene validar.")


class Resultado(BaseModel):
    """Salida determinista del scoring (no la genera el LLM)."""

    horas_ahorradas_anio: float
    ahorro_eur_anio: float
    ahorro_eur_min: float
    ahorro_eur_max: float
    confianza: Literal["alta", "media", "baja"]
    valor: float
    viabilidad: float
    oportunidad: float
    bonus_demanda: float
    proceso_maduro: bool
    # Economía
    coste_implantacion: float
    coste_poc: float
    coste_operacion_anual: float
    beneficio_neto_anual: float
    payback_meses: float | None
    roi_3_anios: float | None  # beneficio acumulado a 3 años / inversión
    # Decisión
    recomendacion: Recomendacion
    motivo: str
    alertas: list[str]
    desglose: dict[str, float]  # puntuación 0-100 de cada factor
    contribuciones: dict[str, float]  # puntos que aporta cada factor a la oportunidad


class Informe(BaseModel):
    """Texto ejecutivo que redacta la IA una vez calculada la recomendación."""

    resumen_ejecutivo: str = Field(description="2-3 frases para dirección.")
    justificacion: str = Field(description="Por qué esta recomendación, citando las cifras.")
    siguientes_pasos: list[str] = Field(description="3-5 acciones concretas y ordenadas.")
    kpis_exito: list[str] = Field(description="2-4 métricas para saber si ha funcionado.")
    riesgos: list[str] = Field(description="2-3 riesgos o condiciones a vigilar.")


class Adjunto(BaseModel):
    nombre: str
    tipo: Literal["pdf", "imagen", "texto"]
    media_type: str = ""
    datos: str = ""  # base64 (pdf/imagen) o texto plano; se vacía al guardar el caso
    texto: str = ""  # texto extraído del PDF, para modelos que no leen PDF nativo


class Mensaje(BaseModel):
    role: Literal["user", "assistant"]
    content: str
    adjuntos: list[Adjunto] = Field(default_factory=list)


class Apoyo(BaseModel):
    autor: str = ""
    area: str = ""
    comentario: str = ""
    fecha: datetime = Field(default_factory=datetime.now)


class Caso(BaseModel):
    id: str = Field(default_factory=lambda: uuid4().hex[:8])
    creado: datetime = Field(default_factory=datetime.now)
    autor: str = ""
    origen: Literal["entrevista", "encuesta", "ejemplo"] = "entrevista"
    conversacion: list[Mensaje] = Field(default_factory=list)
    ficha: CasoFicha
    informe: Informe | None = None
    apoyos: list[Apoyo] = Field(default_factory=list)
    estado: Estado = "propuesto"
    ahorro_real_horas_anio: float | None = None

    @property
    def semilla(self) -> bool:
        return self.origen == "ejemplo"


class Tema(BaseModel):
    nombre: str = Field(description="Nombre corto del patrón común.")
    descripcion: str = Field(description="Qué tienen en común los casos, en una frase.")
    ids_casos: list[str] = Field(description="IDs de los casos que pertenecen al patrón.")
    oportunidad_transversal: str = Field(description="Qué solución única podría resolver todos a la vez.")


class Temas(BaseModel):
    temas: list[Tema]


class Similitud(BaseModel):
    hay_duplicado: bool = Field(description="True si el caso nuevo describe esencialmente el mismo problema que uno existente.")
    id_caso: str = Field(description="ID del caso existente más parecido. Cadena vacía si no hay duplicado.")
    explicacion: str = Field(description="Una frase explicando el parecido.")
