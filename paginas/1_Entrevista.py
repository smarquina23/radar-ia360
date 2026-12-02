import streamlit as st

from radar import demo, estilo, ia
from radar.adjuntos import TIPOS_ADMITIDOS, desde_bytes
from radar.config import AREAS
from radar.llm import ErrorLLM
from radar.models import Apoyo, Caso, Mensaje
from radar.storage import cargar_casos, guardar_caso
from radar.ui import (
    configurar_pagina,
    enlace,
    escribir_en_directo,
    mostrar_resultado,
    puntuar_caso,
)

configurar_pagina("Entrevista")

SALUDO = (
    "¡Hola! Soy el **Radar IA360**. Cuéntame una tarea o un problema de tu día a día que "
    "te quite tiempo, genere errores o creas que podría hacerse mejor. Puedes adjuntar el Excel, "
    "la plantilla o una captura del proceso. Te haré unas pocas preguntas y te diré si la IA "
    "puede ayudar y qué haría yo."
)
EJEMPLO_DUPLICADO = demo.GUION_DUPLICADO[0]


def reiniciar():
    for k in ("conv", "completa", "caso_id", "caso_actual", "duplicado", "nota"):
        st.session_state.pop(k, None)


st.session_state.setdefault("conv", [])
st.session_state.setdefault("completa", False)
conv: list[Mensaje] = st.session_state.conv

with st.sidebar:
    st.divider()
    autor = st.text_input("Tu nombre (opcional)", key="autor")
    area = st.selectbox("Tu área", ["(que la IA lo deduzca)"] + AREAS, key="area")
    st.button("🔄 Nueva entrevista", on_click=reiniciar, width="stretch")
    with st.expander("🎬 Guion de la demo"):
        st.caption("Pulsa «Probar con el ejemplo de la demo» y escribe (o pega) estos mensajes. Funcionan también sin conexión.")
        for i, m in enumerate(demo.GUION_USUARIO[1:], 2):
            st.markdown(f"**Mensaje {i}**")
            st.code(m, language=None, wrap_lines=True)
        st.caption("Caso duplicado: pulsa «Probar un caso que ya existe» y escribe:")
        st.code(demo.GUION_DUPLICADO[1], language=None, wrap_lines=True)

estilo.cabecera(
    "Cuéntanos tu problema",
    "Describe una tarea que te quite tiempo o genere errores. Te haré unas pocas preguntas (unos 2 minutos) "
    "y te diré si la IA puede ayudar, cuánto ahorraría y qué haría yo.",
    kicker="Paso 1 · Recoger",
    destacado="problema",
)


def area_elegida() -> str | None:
    return None if area.startswith("(") else area


def guardar_nuevo(ficha) -> None:
    caso = Caso(autor=autor, conversacion=list(conv), ficha=ficha)
    resultado = puntuar_caso(caso)
    caso.informe = ia.redactar_informe(ficha, resultado)
    guardar_caso(caso)
    st.session_state.caso_id = caso.id
    st.session_state.caso_actual = caso


def evaluar() -> None:
    try:
        with st.status("Evaluando el caso…", expanded=True) as status:
            st.write("📋 Estructurando la ficha del caso…")
            ficha = ia.extraer_ficha(conv, area_elegida())
            st.write("🔎 Buscando si otra área ya ha planteado este problema…")
            similar = ia.buscar_similar(ficha, cargar_casos())
            if similar:
                st.session_state.duplicado = (ficha, similar.id)
                status.update(label="¡Este problema ya está en el mapa!", state="complete")
                return
            st.write("🧮 Calculando puntuación, retorno y recomendación…")
            st.write("📝 Redactando el informe…")
            guardar_nuevo(ficha)
            status.update(label="Caso añadido al Mapa de Oportunidades", state="complete", expanded=False)
    except ErrorLLM as e:
        st.session_state.nota = ("error", str(e))


def sumar_apoyo(ficha, caso_id: str) -> None:
    caso = next(c for c in cargar_casos() if c.id == caso_id)
    caso.apoyos.append(Apoyo(autor=autor, area=ficha.area, comentario=ficha.descripcion_problema))
    guardar_caso(caso)
    st.session_state.pop("duplicado", None)
    st.session_state.caso_id = caso.id
    st.session_state.caso_actual = caso
    st.session_state.nota = ("ok", f"Tu caso se ha sumado como apoyo a «{caso.ficha.titulo}». Ya tiene {len(caso.apoyos)} apoyos y sube en el ranking.")


def guardar_como_nuevo(ficha) -> None:
    st.session_state.pop("duplicado", None)
    try:
        with st.spinner("Calculando y redactando el informe…"):
            guardar_nuevo(ficha)
    except ErrorLLM as e:
        st.session_state.nota = ("error", str(e))


if nota := st.session_state.pop("nota", None):
    if nota[0] == "error":
        st.error(nota[1])
    else:
        st.success(nota[1])

# --- ¿Duplicado? -----------------------------------------------------------
if dup := st.session_state.get("duplicado"):
    ficha, caso_id = dup
    existente = next((c for c in cargar_casos() if c.id == caso_id), None)
    if existente:
        with st.container(border=True):
            st.markdown("### 👥 Este problema ya está en el mapa")
            st.write(
                f"Lo que cuentas se parece mucho a **«{existente.ficha.titulo}»**, planteado por "
                f"**{existente.ficha.area}**. Si lo sumas como apoyo, el caso gana prioridad por demanda transversal."
            )
            a, b = st.columns(2)
            a.button("Sumarme a ese caso", type="primary", on_click=sumar_apoyo, args=(ficha, caso_id), width="stretch")
            b.button("Es distinto: guardarlo como nuevo", on_click=guardar_como_nuevo, args=(ficha,), width="stretch")
        st.stop()
    st.session_state.pop("duplicado", None)

# --- Resultado ya generado -------------------------------------------------
if st.session_state.get("caso_id"):
    caso = st.session_state.caso_actual
    if st.session_state.pop("celebrar", False):
        st.balloons()
    mostrar_resultado(caso, puntuar_caso(caso))
    c1, c2 = st.columns(2)
    enlace("paginas/2_Mapa.py", contenedor=c1, label="Ver en el Mapa de Oportunidades", icon="🗺️")
    c2.button("Analizar otro caso", on_click=reiniciar)
    st.stop()

# --- Conversación ----------------------------------------------------------
with st.chat_message("assistant", avatar=str(estilo.ICONO)):
    st.markdown(SALUDO)
for m in conv:
    with st.chat_message(m.role, avatar=str(estilo.ICONO) if m.role == "assistant" else None):
        st.markdown(m.content)
        if m.adjuntos:
            st.caption("📎 " + ", ".join(a.nombre for a in m.adjuntos))


def turno(texto: str, adjuntos=None) -> None:
    conv.append(Mensaje(role="user", content=texto, adjuntos=adjuntos or []))
    with st.chat_message("user"):
        st.markdown(texto)
        if adjuntos:
            st.caption("📎 " + ", ".join(a.nombre for a in adjuntos))
    t = ia.TurnoEntrevista(conv)
    try:
        with st.chat_message("assistant", avatar=str(estilo.ICONO)):
            escribir_en_directo(t)
    except ErrorLLM as e:
        conv.pop()
        st.session_state.nota = ("error", str(e))
        return
    conv.append(Mensaje(role="assistant", content=t.texto))
    st.session_state.completa = t.completa


if not conv:
    a, b = st.columns(2)
    if a.button("▶️ Probar con el ejemplo de la demo", width="stretch"):
        turno(demo.GUION_USUARIO[0])
        st.rerun()
    if b.button("👥 Probar un caso que ya existe", width="stretch"):
        turno(EJEMPLO_DUPLICADO)
        st.rerun()

# Progreso visible de la entrevista (heurística: visibilidad del estado del sistema)
respuestas = sum(1 for m in conv if m.role == "user")
if conv and not st.session_state.completa:
    st.progress(min(respuestas, 3) / 3, text=f"Entrevista: {min(respuestas, 3)} de ~3 respuestas · después, evaluación automática")

if st.session_state.completa:
    st.success("Tengo lo necesario para evaluar el caso.")
    if st.button("Generar evaluación", type="primary"):
        evaluar()
        st.session_state.celebrar = bool(st.session_state.get("caso_id"))
        st.rerun()
elif len(conv) >= 4:
    if st.button("Evaluar ya con lo que hay"):
        evaluar()
        st.rerun()

entrada = st.chat_input("Escribe aquí… (puedes adjuntar PDF, Excel, CSV o imágenes)", accept_file="multiple", file_type=TIPOS_ADMITIDOS)
if entrada:
    adjuntos, errores = [], []
    for f in entrada.files or []:
        try:
            adjuntos.append(desde_bytes(f.name, f.getvalue()))
        except Exception as e:  # formato raro o fichero corrupto: se avisa y se sigue
            errores.append(f"{f.name}: {e}")
    if errores:
        st.session_state.nota = ("error", "No he podido leer: " + "; ".join(errores))
    texto = entrada.text or ("Te adjunto documentación del proceso." if adjuntos else "")
    if texto:
        turno(texto, adjuntos)
    st.rerun()
