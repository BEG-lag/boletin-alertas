"""Lectura del boletín que aporta el usuario: texto plano o PDF.

Regla de diseño: **se respetan los permisos del PDF**. Si el documento prohíbe extraer
texto, la herramienta no lo lee y pide revisión a mano. Nunca se prueban contraseñas.
El texto se queda en memoria; no se escribe a disco.
"""

from __future__ import annotations

import io
import sys
from pathlib import Path

import httpx
from pypdf import PasswordType, PdfReader
from pypdf.constants import UserAccessPermissions
from pypdf.errors import FileNotDecryptedError, PdfReadError

from . import __version__

USER_AGENT = f"boletin-alertas/{__version__}"
LIMITE_BYTES = 200 * 1024 * 1024


class BoletinNoLegible(Exception):
    """El boletín no se pudo leer (archivo dañado, red, formato)."""


class PdfRestringido(BoletinNoLegible):
    """El PDF prohíbe extraer texto o pide contraseña. Hay que revisarlo a mano."""


def texto_de_pdf(datos: bytes) -> str:
    try:
        lector = PdfReader(io.BytesIO(datos))
    except PdfReadError as e:
        raise BoletinNoLegible(f"PDF ilegible: {e}") from e
    if lector.is_encrypted:
        # PdfReader ya intentó la contraseña vacía; si no bastó, el PDF pide una.
        if lector.decrypt("") == PasswordType.NOT_DECRYPTED:
            raise PdfRestringido(
                "el PDF está cifrado y pide contraseña para abrirse; revísalo a mano"
            )
        try:
            permisos = lector.user_access_permissions
        except FileNotDecryptedError:
            permisos = None
        if permisos is None:
            raise PdfRestringido(
                "el PDF está cifrado y pide contraseña para abrirse; revísalo a mano"
            )
        if not permisos & UserAccessPermissions.EXTRACT:
            raise PdfRestringido(
                "el PDF prohíbe copiar o extraer texto (permiso EXTRACT apagado); "
                "boletin-alertas respeta esa restricción: revisa el boletín a mano"
            )
    partes = [pagina.extract_text() or "" for pagina in lector.pages]
    return "\n".join(partes)


def descargar(url: str) -> tuple[bytes, str]:
    try:
        with (
            httpx.Client(
                headers={"User-Agent": USER_AGENT}, follow_redirects=True, timeout=60.0
            ) as cliente,
            cliente.stream("GET", url) as r,
        ):
            r.raise_for_status()
            trozos: list[bytes] = []
            total = 0
            for trozo in r.iter_bytes():
                total += len(trozo)
                if total > LIMITE_BYTES:
                    raise BoletinNoLegible("el archivo rebasa 200 MB")
                trozos.append(trozo)
            return b"".join(trozos), r.headers.get("content-type", "")
    except httpx.HTTPStatusError as e:
        if e.response.status_code in (401, 403):
            raise BoletinNoLegible(
                f"{url} rechazó la petición ({e.response.status_code}); boletin-alertas no "
                "reintenta ni rodea bloqueos: prueba desde tu propia conexión"
            ) from e
        raise BoletinNoLegible(f"no se pudo bajar {url}: {e}") from e
    except httpx.HTTPError as e:
        raise BoletinNoLegible(f"no se pudo bajar {url}: {e}") from e


def leer_boletin(origen: str) -> str:
    """Lee el boletín de una ruta local, de ``-`` (entrada estándar) o de una URL https."""
    if origen == "-":
        return sys.stdin.read()
    if origen.startswith("https://"):
        datos, tipo = descargar(origen)
        if datos[:5] == b"%PDF-" or "pdf" in tipo:
            return texto_de_pdf(datos)
        return datos.decode("utf-8", errors="replace")
    if origen.startswith("http://"):
        raise BoletinNoLegible("sólo se aceptan direcciones https://")
    ruta = Path(origen)
    try:
        datos = ruta.read_bytes()
    except OSError as e:
        raise BoletinNoLegible(f"no se pudo leer {ruta}: {e.strerror}") from e
    if datos[:5] == b"%PDF-":
        return texto_de_pdf(datos)
    return datos.decode("utf-8", errors="replace")
