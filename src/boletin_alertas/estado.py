"""Registro de avisos ya enviados, para no repetirlos.

Sólo guarda huellas SHA-256 (fecha, expediente, órgano y línea), nunca texto del boletín
ni nombres. Sirve para correr la herramienta varias veces el mismo día.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .buscar import Coincidencia

VERSION = 1
MAXIMO = 5000


def huella(fecha: str, c: Coincidencia) -> str:
    base = f"{fecha}|{c.encontrado}|{c.organo or ''}|{c.linea}"
    return hashlib.sha256(base.encode("utf-8")).hexdigest()


def cargar(ruta: Path) -> list[str]:
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    except (OSError, json.JSONDecodeError):
        return []
    vistos = datos.get("vistos") if isinstance(datos, dict) else None
    return [h for h in vistos if isinstance(h, str)] if isinstance(vistos, list) else []


def filtrar_nuevas(
    ruta: Path | None, fecha: str, coincidencias: list[Coincidencia]
) -> list[Coincidencia]:
    """Quita las coincidencias ya avisadas y registra las nuevas."""
    if ruta is None:
        return coincidencias
    vistos = cargar(ruta)
    conocidos = set(vistos)
    nuevas: list[Coincidencia] = []
    for c in coincidencias:
        h = huella(fecha, c)
        if h not in conocidos:
            conocidos.add(h)
            vistos.append(h)
            nuevas.append(c)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(
        json.dumps({"version": VERSION, "vistos": vistos[-MAXIMO:]}, indent=0) + "\n",
        encoding="utf-8",
    )
    return nuevas
