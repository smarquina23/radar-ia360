"""Convierte ficheros subidos en adjuntos que Claude puede leer."""

from __future__ import annotations

import base64
import io

import pandas as pd
from pypdf import PdfReader

from .models import Adjunto

TIPOS_ADMITIDOS = ["pdf", "png", "jpg", "jpeg", "csv", "xlsx", "txt", "md"]
MAX_FILAS = 200
MAX_BYTES = 15 * 1024 * 1024


def desde_bytes(nombre: str, datos: bytes) -> Adjunto:
    ext = nombre.rsplit(".", 1)[-1].lower() if "." in nombre else ""
    if len(datos) > MAX_BYTES:
        raise ValueError(f"{nombre} supera los 15 MB.")
    if ext == "pdf":
        return Adjunto(
            nombre=nombre, tipo="pdf", media_type="application/pdf",
            datos=base64.standard_b64encode(datos).decode(), texto=_texto_pdf(datos),
        )
    if ext in ("png", "jpg", "jpeg"):
        media = "image/png" if ext == "png" else "image/jpeg"
        return Adjunto(nombre=nombre, tipo="imagen", media_type=media, datos=base64.standard_b64encode(datos).decode())
    if ext == "csv":
        df = pd.read_csv(io.BytesIO(datos), sep=None, engine="python")
        return Adjunto(nombre=nombre, tipo="texto", datos=_resumen_tabla(df))
    if ext == "xlsx":
        hojas = pd.read_excel(io.BytesIO(datos), sheet_name=None)
        texto = "\n\n".join(f"Hoja «{h}»:\n{_resumen_tabla(df)}" for h, df in hojas.items())
        return Adjunto(nombre=nombre, tipo="texto", datos=texto)
    if ext in ("txt", "md"):
        return Adjunto(nombre=nombre, tipo="texto", datos=datos.decode("utf-8", errors="replace")[:50000])
    raise ValueError(f"Formato no admitido: {nombre}")


def _texto_pdf(datos: bytes, max_paginas: int = 30) -> str:
    try:
        lector = PdfReader(io.BytesIO(datos))
        paginas = [p.extract_text() or "" for p in lector.pages[:max_paginas]]
        return "\n\n".join(paginas).strip()[:60000]
    except Exception:  # PDF escaneado o dañado: Claude aún puede leerlo como documento
        return ""


def _resumen_tabla(df: pd.DataFrame) -> str:
    cabecera = f"{len(df)} filas × {len(df.columns)} columnas"
    if len(df) > MAX_FILAS:
        cabecera += f" (se muestran las primeras {MAX_FILAS})"
    return cabecera + "\n" + df.head(MAX_FILAS).to_csv(index=False)
