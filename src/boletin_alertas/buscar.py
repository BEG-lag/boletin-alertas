"""Búsqueda de los expedientes del usuario en el texto de un boletín o lista de acuerdos."""

from __future__ import annotations

import bisect
import re
from dataclasses import dataclass

from .expedientes import Expediente, Numero, normalizar_nombre, numeros_en_texto

# Palabras que marcan el encabezado de un órgano jurisdiccional.
_PALABRAS_ORGANO = (
    "sala",
    "juzgado",
    "tribunal",
    "pleno",
    "centro",
    "unidad de gestion",
    "colegiado",
    "distrito",
)


@dataclass(frozen=True, slots=True)
class Coincidencia:
    """Un expediente del usuario que aparece en el texto.

    No guarda nombres ni el texto del boletín: sólo dónde apareció. El extracto se calcula
    aparte y sólo si el usuario lo pide para su consola.
    """

    expediente: Expediente
    encontrado: Numero
    organo: str | None
    linea: int  # 1 = primera línea del texto


def es_encabezado(linea: str) -> bool:
    """Heurística: línea corta, casi toda en mayúsculas, con una palabra de órgano."""
    s = linea.strip()
    if not 6 <= len(s) <= 140:
        return False
    # Notas entre paréntesis ("(PONENCIA DE ...)") y líneas con números de expediente
    # son parte de un asunto, no encabezados de órgano.
    if s.startswith("(") or re.search(r"\d+\s*/\s*\d{2,4}", s):
        return False
    letras = [c for c in s if c.isalpha()]
    if len(letras) < 5:
        return False
    mayusculas = sum(1 for c in letras if c.isupper())
    if mayusculas / len(letras) < 0.85:
        return False
    norm = normalizar_nombre(s)
    return any(re.search(rf"\b{p}\b", norm) for p in _PALABRAS_ORGANO)


def _inicios_de_linea(texto: str) -> list[int]:
    inicios = [0]
    inicios.extend(m.end() for m in re.finditer(r"\n", texto))
    return inicios


def buscar(
    texto: str, lista: list[Expediente], *, organo_fijo: str | None = None
) -> list[Coincidencia]:
    """Devuelve las apariciones de los expedientes de ``lista`` en ``texto``, en orden.

    Con ``organo_fijo`` (publicaciones de un solo órgano, como las listas del Pleno de la
    SCJN) no se adivina el encabezado: todas las coincidencias van a ese órgano.
    """
    if not lista or not texto:
        return []
    inicios = _inicios_de_linea(texto)
    lineas = texto.split("\n")
    encabezados: list[tuple[int, str]] = [
        (i, ln.strip()) for i, ln in enumerate(lineas) if es_encabezado(ln)
    ]
    indices_encabezado = [i for i, _ in encabezados]
    por_clave: dict[tuple[int, int], list[Expediente]] = {}
    for exp in lista:
        por_clave.setdefault(exp.numero.clave, []).append(exp)

    resultado: list[Coincidencia] = []
    for numero, inicio, _fin in numeros_en_texto(texto):
        candidatos = por_clave.get(numero.clave)
        if not candidatos:
            continue
        idx_linea = bisect.bisect_right(inicios, inicio) - 1
        pos = bisect.bisect_right(indices_encabezado, idx_linea) - 1
        if organo_fijo is not None:
            organo = organo_fijo
        else:
            organo = encabezados[pos][1] if pos >= 0 else None
        for exp in candidatos:
            if exp.numero.coincide_con(numero) and exp.organo_coincide(organo):
                resultado.append(Coincidencia(exp, numero, organo, idx_linea + 1))
    return resultado


def extracto(texto: str, linea: int, contexto: int = 1) -> str:
    """Líneas alrededor de una coincidencia. Sólo para la consola del propio usuario."""
    lineas = texto.split("\n")
    a = max(0, linea - 1 - contexto)
    b = min(len(lineas), linea + contexto)
    return "\n".join(lineas[a:b])
