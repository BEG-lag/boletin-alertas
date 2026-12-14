"""Registro de avisos ya enviados, para no repetirlos.

Sólo guarda huellas SHA-256, nunca texto del boletín, nombres ni números de expediente.
Sirve para correr la herramienta varias veces al día o todos los días.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

VERSION = 1
MAXIMO = 5000


def huella(*partes: str) -> str:
    return hashlib.sha256("|".join(partes).encode("utf-8")).hexdigest()


def cargar(ruta: Path) -> list[str]:
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    vistos = datos.get("vistos") if isinstance(datos, dict) else None
    return [h for h in vistos if isinstance(h, str)] if isinstance(vistos, list) else []


def son_nuevas(ruta: Path | None, huellas: list[str]) -> list[bool]:
    """Dice cuáles huellas no se habían visto y las registra. Sin ruta, todas son nuevas."""
    if ruta is None:
        return [True] * len(huellas)
    vistos = cargar(ruta)
    conocidos = set(vistos)
    resultado: list[bool] = []
    for h in huellas:
        nueva = h not in conocidos
        resultado.append(nueva)
        if nueva:
            conocidos.add(h)
            vistos.append(h)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(
        json.dumps({"version": VERSION, "vistos": vistos[-MAXIMO:]}, indent=0) + "\n",
        encoding="utf-8",
    )
    return resultado
