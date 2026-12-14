"""Boletín Judicial del Poder Judicial de la Ciudad de México: sólo el aviso de publicación.

El PDF del boletín prohíbe extraer texto y cada página dice "SOLO CONSULTA"
(``docs/terminos.md``), así que boletin-alertas **no lo baja ni lo lee**. Lo único que
hace es leer la página HTML que lista las fechas publicadas (su robots.txt permite todo)
para avisarte que ya salió el boletín del día, con la liga oficial y tu lista de
expedientes para revisarlos a mano.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

from .base import Descargador, FuenteNoDisponible, fecha_corta, sin_comentarios

LISTADO = "https://consultabpj.poderjudicialcdmx.gob.mx:2096/consultaboletinpjcdmx"
DESCRIPCION = "Boletín Judicial de la Ciudad de México"

_FILA = re.compile(r"<tr[^>]*>(.*?)</tr>", re.S)
_FECHA = re.compile(r"\d{1,2}-[A-Za-z]{3}\.?-\d{4}")
_LIGA = re.compile(r'href="(https://consultabpj\.poderjudicialcdmx\.gob\.mx:2096/externo/\d+)"')


@dataclass(frozen=True, slots=True)
class Publicacion:
    fecha: date
    url: str  # visor oficial del boletín de esa fecha


def leer_listado(html: str) -> list[Publicacion]:
    publicaciones: list[Publicacion] = []
    for fila in _FILA.findall(sin_comentarios(html)):
        fecha = _FECHA.search(fila)
        liga = _LIGA.search(fila)
        if fecha and liga:
            publicaciones.append(Publicacion(fecha_corta(fecha.group(0)), liga.group(1)))
    return publicaciones


def publicacion_del_dia(descargar: Descargador, dia: date) -> Publicacion | None:
    datos, _ = descargar(LISTADO)
    publicaciones = leer_listado(datos.decode("utf-8", errors="replace"))
    if not publicaciones:
        raise FuenteNoDisponible(f"no se encontraron boletines en {LISTADO}")
    for p in publicaciones:
        if p.fecha == dia:
            return p
    return None
