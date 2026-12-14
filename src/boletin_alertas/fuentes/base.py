"""Piezas comunes de los conectores."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date

# Una función que baja una URL y devuelve (bytes, content-type). En producción es
# ``lector.descargar``; en las pruebas se sustituye por una que lee fixtures.
Descargador = Callable[[str], tuple[bytes, str]]

MESES = {
    "enero": 1,
    "febrero": 2,
    "marzo": 3,
    "abril": 4,
    "mayo": 5,
    "junio": 6,
    "julio": 7,
    "agosto": 8,
    "septiembre": 9,
    "setiembre": 9,
    "octubre": 10,
    "noviembre": 11,
    "diciembre": 12,
}
MESES_CORTOS = {nombre[:3]: numero for nombre, numero in MESES.items()}


class FuenteNoDisponible(Exception):
    """La fuente no respondió o cambió de formato."""


@dataclass(frozen=True, slots=True)
class Documento:
    """Un documento oficial ya leído, listo para buscar expedientes."""

    fuente: str  # clave corta: "scjn"
    descripcion: str  # "SCJN, lista oficial para sesión del Pleno"
    fecha: str  # AAAA-MM-DD, la fecha que da la fuente
    url: str
    texto: str
    organo: str | None = None  # si la publicación es de un solo órgano

    @property
    def encabezado(self) -> str:
        return f"{self.descripcion} {self.fecha}"


def sin_acentos(texto: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn"
    )


def fecha_larga(texto: str) -> date:
    """'05 de Enero de 2027' -> date(2027, 1, 5)."""
    m = re.search(r"(\d{1,2})\s+de\s+([A-Za-z]+)\s+(?:de(?:l)?\s+)?(\d{4})", sin_acentos(texto))
    if not m or m.group(2).lower() not in MESES:
        raise FuenteNoDisponible(f"fecha no reconocida: {texto.strip()!r}")
    return date(int(m.group(3)), MESES[m.group(2).lower()], int(m.group(1)))


def fecha_corta(texto: str) -> date:
    """'14-dic.-2026' -> date(2026, 12, 14)."""
    m = re.search(r"(\d{1,2})-([A-Za-z]{3})\.?-(\d{4})", sin_acentos(texto))
    if not m or m.group(2).lower() not in MESES_CORTOS:
        raise FuenteNoDisponible(f"fecha no reconocida: {texto.strip()!r}")
    return date(int(m.group(3)), MESES_CORTOS[m.group(2).lower()], int(m.group(1)))


def sin_comentarios(html: str) -> str:
    return re.sub(r"<!--.*?-->", "", html, flags=re.S)
