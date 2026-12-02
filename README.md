# 📡 Radar IA360 de oportunidades · Reto 10

Un consultor interno con IA que escucha a los equipos de **Integra Tecnología**, puntúa cada
problema con una **fórmula transparente** y recomienda qué hacer:
**automatizar ya · hacer una PoC · mejorar antes el proceso · descartar**, con su retorno,
su riesgo regulatorio (AI Act) y una hoja de ruta a 12 meses.

> ¿Qué trabajo hacemos hoy que no deberíamos seguir haciendo igual dentro de doce meses?

---

## Arranque rápido

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pytest                # 34 tests, no usan la red
.venv\Scripts\python scripts\grabar_demo.py   # prueba real + graba la demo para usarla sin conexión
.venv\Scripts\streamlit run app.py
```

**Modelo de IA.** El Radar se conecta solo, por este orden (ver `.env.example` y `radar/proveedores.py`):

1. **Claude** si hay `ANTHROPIC_API_KEY` en `.env`.
2. **LiteLLM corporativo** (`vibeops-services.efor.ai`): lee la URL y la clave del proveedor `litellm`
   de vuestra **configuración de OpenCode**, sin copiarlas al proyecto. Por defecto usa
   **GPT-5.6 Luna**, con GPT-6.2 Sol, GPT-5.6 Sol y Kimi como respaldo automático si falla.
   Se puede cambiar en directo desde el selector «Modelo» de la barra lateral.
3. **Nada:** modo demo con el guion y las respuestas grabadas en `demo_cache/`.

Para la demo final conviene cambiar a **GPT-6.2 Sol** (igual de rápido y de más calidad) y volver a ejecutar `grabar_demo.py`.

---

## Qué hay en la app

| Página | Qué hace |
|---|---|
| 🎙️ **Entrevista** | Chat con streaming y barra de progreso; la IA repregunta como un consultor y cierra sola tras 3 respuestas. Admite adjuntos (PDF, Excel, CSV, imágenes). Detecta si otra área ya planteó el mismo problema y ofrece **sumarse como apoyo**. |
| 🗺️ **Mapa** | Filtro por área, **«Empezaríamos por aquí»** (3 quick wins), matriz valor × viabilidad **clicable** (pulsa una burbuja → ficha), «lo que no deberíamos seguir haciendo igual», horas por área, participación, **lo que podemos vender**, **patrones transversales** y descarga en **Excel** o HTML. |
| 🗓️ **Hoja de ruta** | Gantt a 12 meses con equipos en paralelo y presupuesto; priorizar por oportunidad o por retorno; curva de ahorro acumulado y **mes en que el plan se paga solo**. Es el **optimizador de cartera**. |
| 📋 **Casos** | Tabla filtrable (pulsa una fila para abrirla), ficha con la **cascada de la puntuación**, **«qué haría falta para subir de nivel / qué lo pondría en riesgo»**, **ajuste de cifras en directo**, informe y ficha ejecutiva descargable. |
| 🚦 **Seguimiento** | Tablero propuesto → análisis → PoC → producción. Con el ahorro real medido calcula la **precisión del Radar** (ahorro real frente al estimado). |
| 📥 **Carga masiva** | Sube las respuestas de una encuesta de Forms/Excel y cada una se convierte en una ficha (4 en paralelo). Hay un ejemplo en `ejemplos/encuesta_forms.csv`. |
| 💬 **Pregunta al Radar** | Preguntas en lenguaje natural sobre el mapa («¿qué 3 iniciativas aprobarías mañana?»). |
| 🚀 **Visión** | Escenario de escala a toda Integra, Teams/Entra/SharePoint, AI Act, modelo que aprende y el Radar como servicio para clientes. |

La barra lateral tiene, plegados, la **conexión** (modo sin conexión y selector de modelo) y la **calibración** (coste/hora, pesos y umbrales en directo). Cada página explica en su cabecera para qué sirve y el siguiente paso, y hay un **glosario** de cifras en un clic.

**Estética:** inspirada en integratecnologia.es (tipografía Exo 2 incluida en el proyecto, cian #2ec6ec, petróleo #106a8e, marino #174962, cabeceras «espaciales»), con contrastes WCAG AA. Detalle de la lluvia de ideas en [docs/MEJORAS.md](docs/MEJORAS.md).

---

## Cómo decide (todo en `radar/scoring.py`, parámetros en `radar/config.py`)

La IA *entiende y redacta*: extrae la ficha y puntúa 8 factores de 1 a 5, cada uno con su
justificación. La *decisión* sale de una fórmula y unas reglas fijas, visibles y calibrables.

| Bloque | Cálculo |
|---|---|
| **Ahorro** | h/año = frecuencia/mes × 12 × h/vez × personas × % automatizable → escala log (2.000 h = 100) |
| **Valor** | 50 % ahorro + 20 % calidad + 15 % cliente + 15 % negocio + **demanda** (+3 por apoyo, máximo +10) |
| **Viabilidad** | 30 % datos + 25 % estandarización + 20 % integración + 15 % riesgo bajo + 10 % tolerancia al error |
| **Oportunidad** | 60 % valor + 40 % viabilidad |
| **Economía** | inversión = coste base por tipo de solución (15-45 k€) × dificultad de integración; operación = 15 %/año; payback y ROI a 3 años |
| **Confianza** | según el origen de las cifras (usuario / mixto / estimado): rango de ahorro ±15 / 30 / 50 % |

**Reglas (en orden):**
1. Práctica prohibida por el AI Act → 🔴 Descartar
2. Valor < 35, o la inversión no se recupera en 36 meses → 🔴 Descartar
3. Proceso sin estandarizar o sin datos → 🟡 Mejorar el proceso antes
4. Alto riesgo según el AI Act, o riesgo de negocio ≥ 4 → 🔵 PoC
5. Viable (≥ 65), pero con payback > 24 meses → 🔵 PoC
6. Viable (≥ 65) → 🟢 Automatizar ya
7. Resto → 🔵 PoC

---

## Modo sin conexión (por si falla la wifi)

- **Cada respuesta real** de Claude se graba en `demo_cache/respuestas.json`. **Subid esa carpeta al repo.**
- Con el interruptor **Modo sin conexión**, sin API key o si cae la red, la app reproduce lo grabado.
  Si algo no está grabado, usa respaldos deterministas: guion de la entrevista, informe por plantilla,
  patrones y duplicados por palabras clave.
- `scripts\grabar_demo.py` ejecuta contra la API real todo lo que se enseña en la demo: entrevista del
  guion, caso duplicado, patrones, las 4 preguntas sugeridas y la encuesta de ejemplo. **Ejecutadlo
  la víspera con la wifi de casa** y otra vez si cambiáis los prompts.
- Para que se reproduzca lo grabado hay que escribir **exactamente** los mensajes del guion. Están en
  la barra lateral de la Entrevista, con botón de copiar. Dejad el área en «(que la IA lo deduzca)».

---

## Pruebas

| Qué | Cómo | Red |
|---|---|---|
| 34 tests unitarios (scoring, reglas, contrafactuales, hoja de ruta, normalización, modo sin conexión, exportación, adjuntos, proveedor) | `.venv\Scripts\python -m pytest` | No |
| **Batería de extremo a extremo**: 18 escenarios con un empleado simulado por IA (CV → alto riesgo, emociones → prohibido, minucia → descartar, caos → mejorar proceso, duplicados, inyección de instrucciones, inglés, persona vaga, varios problemas…) + 10 preguntas al Radar (incluidas trampas) | `.venv\Scripts\python scripts\bateria.py` → `docs/BATERIA_RESULTADOS.md` | Sí |
| Grabar la demo para usarla sin conexión | `.venv\Scripts\python scripts\grabar_demo.py` | Sí |

`RADAR_SIN_IA=1` fuerza el modo sin conexión (útil en tests o como botón del pánico: `set RADAR_SIN_IA=1` antes de arrancar).

---

## Guion de demo (3 minutos)

1. **Gancho (15 s).** «Integra tiene más de 1.000 profesionales y cada equipo sabe dónde pierde tiempo, pero nadie tiene la foto completa. Hoy la tenemos.»
2. **Entrevista en vivo (60 s).** Pulsad *Probar con el ejemplo de la demo* y pegad los mensajes 2 y 3. Se ve cómo repregunta. *Generar evaluación* → 🟢 **Automatizar ya**, payback en meses, cascada de la puntuación, AI Act y **oportunidad comercial**. «La IA no decide: la fórmula es esta.»
3. **Duplicado (20 s).** *Probar un caso que ya existe* → «Este problema ya está en el mapa» → *Sumarme*. «Software Solutions y Finanzas tenían el mismo problema sin saberlo.»
4. **Mapa (30 s).** La burbuja nueva, horas y € liberables, inversión, **lo que podemos vender** y los **patrones transversales**.
5. **Hoja de ruta (25 s).** Moved el presupuesto y los equipos en directo: Gantt y curva de ahorro. «Esto es lo que no haremos igual dentro de 12 meses.»
6. **Cierre (10 s).** *Visión*: Teams, modelo que aprende con el ahorro real, y el Radar como servicio para los clientes de Integra.

**Plan B:** si algo falla, activad *Modo sin conexión* y repetid. Todo lo anterior funciona sin red.

---

## Preguntas que hará el jurado

- *¿Las cifras no son inventadas?* → Cada cifra indica si viene del usuario o es una estimación, con su confianza y un rango de ahorro. Los supuestos se listan para validarlos, y si el % es optimista para ese tipo de solución salta una alerta.
- *¿Por qué esos pesos?* → Se pueden ajustar en directo en la barra lateral. Se calibran con dirección y con el **ahorro real** de *Seguimiento*.
- *¿Y la privacidad y la regulación?* → Clasificación AI Act en cada caso; el alto riesgo obliga a PoC con supervisión humana y lo prohibido se descarta. Los adjuntos no se guardan, solo su nombre.
- *¿Cómo escala?* → Encuesta de Forms con carga masiva, y después un bot de Teams con Entra ID y SharePoint/Dataverse. Es el stack en el que Integra es Top Partner de Microsoft.
- *¿Qué gana Integra además de ahorrar?* → Los casos internos se convierten en referencias vendibles, y el propio Radar puede venderse como servicio a sus más de 3.000 clientes.

---

## Estructura

```
app.py                       navegación agrupada (Recoger → Decidir → Ejecutar)
paginas/0_Inicio.py … 8_Vision.py   (carpeta «paginas»: la navegación la define app.py)
radar/
  models.py      ★ contrato de datos (CasoFicha, Resultado, Caso, Informe, Tema, Similitud…)
  config.py      modelo, pesos, umbrales, costes, catálogo Integra, colores
  prompts.py     contexto de Integra y prompts (entrevistador, extractor, informe, patrones, duplicados, analista)
  llm.py         única llamada a Claude: structured outputs, streaming, caché y modo sin conexión
  ia.py          tareas de IA (entrevista, ficha, informe, patrones, duplicados, preguntas)
  scoring.py     fórmula, economía, reglas y alertas (sin IA)
  roadmap.py     hoja de ruta y optimizador de cartera
  demo.py        guion de la demo y respaldos deterministas
  exportar.py    fichas e informes HTML imprimibles
  adjuntos.py    PDF/imagen/Excel/CSV → bloques para Claude
  semilla.py     20 casos de ejemplo de Integra
  storage.py     persistencia JSON (data/)
  ui.py          componentes compartidos de Streamlit
scripts/grabar_demo.py       prueba real y grabación de la demo
ejemplos/encuesta_forms.csv  encuesta de ejemplo para la carga masiva
tests/                       30 tests (scoring, reglas, hoja de ruta, modo sin conexión, exportación, adjuntos, proveedor)
```

Modelos: con LiteLLM, GPT-5.6 Luna (o el elegido) con JSON validado por Pydantic, reintento si el JSON
no cumple el esquema y cambio automático de modelo si uno falla. Con API de Anthropic, `claude-opus-5-5`
con salida estructurada nativa y respaldo ante rechazos (`fallbacks="default"`). Streaming en el chat con ambos.

---

## Reparto para 3 personas

| Persona | Responsable de |
|---|---|
| **A · IA** | Ejecutar `grabar_demo.py`, revisar las fichas reales y afinar `prompts.py`; probar casos raros |
| **B · Modelo y datos** | Calibrar costes y umbrales en `config.py` con cifras reales; cambiar los ejemplos de `semilla.py` por casos reales |
| **C · Producto y pitch** | Ensayar el guion de demo 3 veces y preparar los 3 minutos de pitch con la página *Visión* |

## Pendiente antes de presentar

- [ ] Ejecutar `scripts\grabar_demo.py` con el modelo final (GPT-6.2 Sol). Revisad que el duplicado se detecta y que las fichas tienen sentido.
- [ ] Subir `demo_cache/` al repo para que los tres portátiles tengan la demo grabada.
- [ ] Completar `CONTEXTO_EMPRESA` en `radar/prompts.py` con lo que sepáis desde dentro.
- [ ] Ajustar el coste/hora y `COSTE_BASE_IMPLANTACION` en `config.py`.
- [ ] Meter 3-5 problemas reales de compañeros antes de la demo.
- [ ] Ensayar con el modo sin conexión activado al menos una vez.
