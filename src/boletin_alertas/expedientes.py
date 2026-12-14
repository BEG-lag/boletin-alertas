"""Números de expediente: lectura, normalización y la lista local del usuario.

La lista vive en un archivo TOML del usuario (o en la variable de entorno
``BOLETIN_EXPEDIENTES``) y nunca se publica. Formato::

    [[expediente]]
    numero = "1234/2026"            # obligatorio
    organo = "Quinta Sala Familiar"  # opcional: filtra por encabezado del boletín
    alias = "Arrendamiento Roma"     # opcional: etiqueta propia, sólo en consola y correo
"""

from __future__ import annotations

import os
import re
import tomllib
import unicodedata
from dataclasses import dataclass
from pathlib import Path

ENV_EXPEDIENTES = "BOLETIN_EXPEDIENTES"

# Número, separador, año de cuatro cifras y, opcional, un sufijo (cuaderno, toca, tomo).
# Acepta "/" o "-" con espacios: 2194/2026, 2194/2026/001, 2213-2022-00, 421- 2026- 02.
# El año de cuatro cifras evita confundir fechas como 11-12-2026 con expedientes.
PATRON_EN_TEXTO = re.compile(
    r"(?<![\d/-])(\d{1,6})\s*[/-]\s*(\d{4})(?:\s*[/-]\s*(\d{1,4}))?(?!\d)",
)

# En la lista del usuario también se acepta el año de dos cifras (123/26).
_PATRON_LISTA = re.compile(r"^\s*(\d{1,6})\s*[/-]\s*(\d{2}|\d{4})(?:\s*[/-]\s*(\d{1,4}))?\s*$")

ANIO_MIN, ANIO_MAX = 1950, 2100


class ListaInvalida(ValueError):
    """La lista de expedientes del usuario no se pudo leer."""


@dataclass(frozen=True, slots=True)
class Numero:
    """Número de expediente normalizado: sin ceros a la izquierda."""

    numero: int
    anio: int
    sufijo: int | None = None

    @property
    def clave(self) -> tuple[int, int]:
        return (self.numero, self.anio)

    def __str__(self) -> str:
        base = f"{self.numero}/{self.anio}"
        return base if self.sufijo is None else f"{base}/{self.sufijo:03d}"

    def coincide_con(self, otro: Numero) -> bool:
        """``self`` es lo que vigila el usuario; ``otro`` es lo que aparece en el boletín.

        Sin sufijo en la lista, cualquier cuaderno o toca del mismo expediente cuenta.
        Con sufijo, debe ser el mismo.
        """
        if self.clave != otro.clave:
            return False
        return self.sufijo is None or self.sufijo == otro.sufijo


def leer_numero(texto: str) -> Numero:
    """Lee un número escrito por el usuario. Años de dos cifras se leen como 20xx."""
    m = _PATRON_LISTA.match(texto)
    if not m:
        raise ListaInvalida(
            f"número de expediente no reconocido: {texto!r} (formato esperado: 1234/2026)"
        )
    numero, anio, sufijo = m.groups()
    anio_int = int(anio)
    if len(anio) == 2:
        # [SUPUESTO] un año de dos cifras en la lista del usuario es del siglo XXI.
        anio_int += 2000
    if not ANIO_MIN <= anio_int <= ANIO_MAX:
        raise ListaInvalida(f"año fuera de rango en {texto!r}")
    return Numero(int(numero), anio_int, int(sufijo) if sufijo is not None else None)


def numeros_en_texto(texto: str):
    """Recorre los números de expediente que aparecen en un texto.

    Devuelve tuplas ``(Numero, inicio, fin)`` con la posición en el texto.
    """
    for m in PATRON_EN_TEXTO.finditer(texto):
        numero, anio, sufijo = m.groups()
        anio_int = int(anio)
        if not ANIO_MIN <= anio_int <= ANIO_MAX:
            continue
        yield (
            Numero(int(numero), anio_int, int(sufijo) if sufijo is not None else None),
            m.start(),
            m.end(),
        )


def normalizar_nombre(texto: str) -> str:
    """Minúsculas, sin acentos ni puntuación, espacios simples. Para comparar órganos."""
    sin_acentos = "".join(
        c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn"
    )
    limpio = re.sub(r"[^\w\s]", " ", sin_acentos.lower())
    return " ".join(limpio.split())


@dataclass(frozen=True, slots=True)
class Expediente:
    """Un expediente que vigila el usuario."""

    numero: Numero
    organo: str | None = None
    alias: str | None = None

    def organo_coincide(self, encabezado: str | None) -> bool:
        """Sin órgano en la lista, cualquier encabezado sirve.

        Con órgano, todas sus palabras deben estar en el encabezado del boletín.
        """
        if not self.organo:
            return True
        if not encabezado:
            return False
        buscado = set(normalizar_nombre(self.organo).split())
        return buscado <= set(normalizar_nombre(encabezado).split())

    def etiqueta(self) -> str:
        partes = [str(self.numero)]
        if self.organo:
            partes.append(f"({self.organo})")
        return " ".join(partes)


def leer_lista_toml(contenido: str, origen: str = "lista") -> list[Expediente]:
    try:
        datos = tomllib.loads(contenido)
    except tomllib.TOMLDecodeError as e:
        raise ListaInvalida(f"{origen}: TOML inválido: {e}") from e
    filas = datos.get("expediente")
    if not isinstance(filas, list) or not filas:
        raise ListaInvalida(f"{origen}: no hay ninguna tabla [[expediente]]")
    lista: list[Expediente] = []
    for i, fila in enumerate(filas, start=1):
        if not isinstance(fila, dict) or "numero" not in fila:
            raise ListaInvalida(f"{origen}: el expediente {i} no tiene 'numero'")
        organo = fila.get("organo")
        alias = fila.get("alias")
        for campo, valor in (("organo", organo), ("alias", alias)):
            if valor is not None and not isinstance(valor, str):
                raise ListaInvalida(f"{origen}: '{campo}' del expediente {i} debe ser texto")
        lista.append(
            Expediente(leer_numero(str(fila["numero"])), organo or None, alias or None),
        )
    return lista


def cargar_lista(ruta: str | Path | None) -> list[Expediente]:
    """Lee la lista de un archivo o, si no se da ruta, de ``BOLETIN_EXPEDIENTES``."""
    if ruta is not None:
        p = Path(ruta)
        try:
            contenido = p.read_text(encoding="utf-8")
        except OSError as e:
            raise ListaInvalida(f"no se pudo leer {p}: {e.strerror}") from e
        return leer_lista_toml(contenido, origen=str(p))
    contenido = os.environ.get(ENV_EXPEDIENTES)
    if not contenido:
        raise ListaInvalida(
            f"falta la lista: usa --expedientes ARCHIVO o la variable {ENV_EXPEDIENTES}"
        )
    return leer_lista_toml(contenido, origen=ENV_EXPEDIENTES)
