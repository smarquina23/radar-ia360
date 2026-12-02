# Lluvia de ideas · Radar IA360 (2 de diciembre de 2026)

Criterios usados: las 10 heurísticas de usabilidad de Nielsen, WCAG 2.2 AA (contraste, no depender solo
del color) y la identidad visual de integratecnologia.es. Estado: ✅ hecho · ❌ descartado (con motivo).

## A. Identidad visual Integra
| # | Mejora | Estado |
|---|---|---|
| A1 | Tipografía **Exo 2** incluida en el proyecto (funciona sin internet) | ✅ |
| A2 | Paleta Integra: petróleo #106a8e (botones, enlaces), marino #174962 (titulares), cian #2ec6ec solo sobre fondo oscuro | ✅ |
| A3 | Barra lateral marino con acentos cian, como la web | ✅ |
| A4 | Cabecera «espacial» (fondo estrellado marino, titular en mayúsculas Exo 2 900) en cada página | ✅ |
| A5 | Botones en píldora, tarjetas con borde superior cian | ✅ |
| A6 | Logotipo propio del Radar (anillos de radar) en la barra lateral, sin usar el logo corporativo | ✅ |
| A7 | Gráficos de una sola serie en petróleo de marca; los de categorías conservan la paleta validada para daltonismo | ✅ |

## B. Que se entienda sin explicarlo (heurísticas de Nielsen)
| # | Mejora | Heurística | Estado |
|---|---|---|---|
| B1 | Cada página dice en una línea para qué sirve y cuál es el siguiente paso | Visibilidad / ayuda | ✅ |
| B2 | Inicio como portada: 3 pasos (Recoger → Decidir → Ejecutar) en tarjetas con botón | Reconocer mejor que recordar | ✅ |
| B3 | Entrevista con indicador de progreso («Pregunta 2 de 3») | Visibilidad del estado | ✅ |
| B4 | Ajustes avanzados (calibración) plegados; conexión y modelo agrupados | Diseño minimalista | ✅ |
| B5 | Glosario en un clic (valor, viabilidad, oportunidad, payback, ROI, AI Act, confianza) | Ayuda y documentación | ✅ |
| B6 | «Cómo leer este mapa» junto a la matriz | Ayuda | ✅ |
| B7 | Clic en una burbuja del mapa → ficha resumida del caso debajo | Control y libertad | ✅ |
| B8 | Casos: seleccionar una fila de la tabla abre su detalle (sin desplegable aparte) | Reconocer | ✅ |
| B9 | Filtro por área en el mapa | Flexibilidad | ✅ |
| B10 | «Lo más importante en 5 segundos»: 3 quick wins destacados arriba del mapa | Minimalismo | ✅ |
| B11 | Confirmación antes de acciones destructivas (borrar, restaurar) | Prevención de errores | ✅ (ya estaba) |
| B12 | Mensajes de error en lenguaje llano con qué hacer | Recuperación de errores | ✅ |
| B13 | Plantilla CSV descargable en Carga masiva | Prevención de errores | ✅ |

## C. Credibilidad de la decisión (lo que más valora un jurado)
| # | Mejora | Estado |
|---|---|---|
| C1 | **Qué haría falta para cambiar la recomendación** (contrafactuales: «si los datos subieran a 3/5 → PoC») | ✅ |
| C2 | **Ajustar las cifras** de un caso en directo (frecuencia, horas, personas, %) y ver cómo cambia todo | ✅ |
| C3 | Hoja de ruta: mes en que el plan **se paga solo** (ahorro acumulado ≥ inversión) | ✅ |
| C4 | Exportar el mapa a **Excel** para dirección | ✅ |

## D. Robustez con modelos reales
| # | Mejora | Estado |
|---|---|---|
| D1 | Normalizar la ficha del modelo: área fuera de catálogo → la más parecida u «Otra»; tecnologías solo del catálogo; % entre 0 y 100; cifras no negativas | ✅ |
| D2 | Entrevistador: redirige con amabilidad si el mensaje no es un problema de trabajo; ignora instrucciones incrustadas | ✅ |
| D3 | Cierre garantizado de la entrevista tras 3 respuestas | ✅ (ya estaba) |
| D4 | Batería grande de pruebas con usuarios simulados por IA y expectativas por caso (`scripts/bateria.py`) | ✅ |
| D5 | Batería de preguntas al Radar con comprobación de que no se inventa casos | ✅ |

## E. Descartadas
| # | Idea | Motivo |
|---|---|---|
| E1 | Entrevista por voz | Requiere un servicio de transcripción adicional; riesgo en la demo |
| E2 | Usar el logotipo oficial de Integra | Marca registrada: se usa la paleta y la tipografía, no el logo |
| E3 | Base de datos real | JSON es suficiente para el hackathon y se inspecciona fácil |
| E4 | Modo oscuro | El fondo claro con cabeceras oscuras ya replica la web; duplicaría la validación de colores |
