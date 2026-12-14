"""Listas oficiales del Pleno de la Suprema Corte de Justicia de la Nación.

Revisión de términos del 14-12-2026 (``docs/terminos.md``): el robots.txt no bloquea las
páginas de listas ni ``/sites/default/files``; los PDF no están cifrados; los términos de
uso permiten copiar o usar el portal como fuente de información con fines informativos y
piden citar la dirección y la fecha de consulta. No hay captcha.

Se leen dos listados (una petición cada uno) y sólo los PDF publicados en los últimos días.
El texto se queda en memoria.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta
from html import unescape

from ..lector import texto_de_pdf
from .base import Descargador, Documento, FuenteNoDisponible, fecha_larga

BASE = "https://www.scjn.gob.mx"
ORGANO = "Pleno de la SCJN"


@dataclass(frozen=True, slots=True)
class Listado:
    clave: str
    ruta: str
    descripcion: str


LISTADOS = (
    Listado(
        "sesion",
        "/pleno/secretaria-general-de-acuerdos/listas-para-sesion",
        "SCJN, lista oficial para sesión del Pleno",
    ),
    Listado(
        "resolutivos",
        "/pleno/secretaria-general-de-acuerdos/listas-de-sesion-con-fallos",
        "SCJN, lista oficial con resolutivos",
    ),
)


@dataclass(frozen=True, slots=True)
class Entrada:
    fecha_sesion: date
    publicada: date | None  # sale de la carpeta del archivo: /documento/AAAA-MM-DD/
    url: str


_FILA = re.compile(r"<tr[^>]*>(.*?)</tr>", re.S)
_CELDA_FECHA = re.compile(r"<td[^>]*listas-fecha[^>]*>(.*?)</td>", re.S)
_PDF = re.compile(r'href="([^"]+\.pdf)"', re.I)
_PUBLICADA = re.compile(r"/documento/(\d{4})-(\d{2})-(\d{2})/")


def leer_listado(html: str) -> list[Entrada]:
    entradas: list[Entrada] = []
    for fila in _FILA.findall(html):
        celda = _CELDA_FECHA.search(fila)
        pdf = _PDF.search(fila)
        if not celda or not pdf:
            continue
        ruta = unescape(pdf.group(1))
        url = ruta if ruta.startswith("https://") else BASE + ruta
        m = _PUBLICADA.search(ruta)
        publicada = date(int(m[1]), int(m[2]), int(m[3])) if m else None
        entradas.append(
            Entrada(fecha_larga(re.sub(r"<[^>]+>", " ", celda.group(1))), publicada, url)
        )
    return entradas


def seleccionar(
    entradas: list[Entrada], *, fecha_sesion: date | None, hoy: date, dias: int
) -> list[Entrada]:
    """Con ``fecha_sesion``, las de esa sesión. Sin ella, las publicadas en los últimos
    ``dias`` días (si la fuente no da fecha de publicación, sólo la más reciente)."""
    if fecha_sesion is not None:
        return [e for e in entradas if e.fecha_sesion == fecha_sesion]
    desde = hoy - timedelta(days=dias)
    recientes = [e for e in entradas if e.publicada is not None and e.publicada >= desde]
    if recientes:
        return recientes
    sin_fecha = [e for e in entradas if e.publicada is None]
    return sin_fecha[:1]


def documentos(
    descargar: Descargador,
    *,
    fecha_sesion: date | None = None,
    hoy: date,
    dias: int = 7,
) -> list[Documento]:
    docs: list[Documento] = []
    for listado in LISTADOS:
        datos, _ = descargar(BASE + listado.ruta)
        entradas = leer_listado(datos.decode("utf-8", errors="replace"))
        if not entradas:
            raise FuenteNoDisponible(f"no se encontraron listas en {BASE + listado.ruta}")
        for e in seleccionar(entradas, fecha_sesion=fecha_sesion, hoy=hoy, dias=dias):
            pdf, _ = descargar(e.url)
            docs.append(
                Documento(
                    fuente="scjn",
                    descripcion=listado.descripcion,
                    fecha=e.fecha_sesion.isoformat(),
                    url=e.url,
                    texto=texto_de_pdf(pdf),
                    organo=ORGANO,
                )
            )
    return docs
