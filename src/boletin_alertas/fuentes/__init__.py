"""Conectores a las publicaciones oficiales.

Por ahora no hay ninguno activo. La revisión del 14-12-2026 (``docs/terminos.md``) dejó
fuera las dos fuentes previstas:

- Boletín Judicial del Poder Judicial de la CDMX: el PDF prohíbe extraer texto y cada
  página dice "SOLO CONSULTA"; la búsqueda por expediente pide captcha.
- Listas de acuerdos del Poder Judicial de la Federación: consulta con reCAPTCHA y aviso
  del Órgano de Administración Judicial contra servicios externos de monitoreo.

Un conector nuevo sólo entra con la revisión de términos aprobada y nunca salta captchas,
contraseñas ni permisos de documentos.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class FuenteRevisada:
    clave: str
    nombre: str
    semaforo: str
    activa: bool
    motivo: str


REVISADAS: tuple[FuenteRevisada, ...] = (
    FuenteRevisada(
        clave="cdmx",
        nombre="Boletín Judicial del Poder Judicial de la Ciudad de México",
        semaforo="AMARILLO",
        activa=False,
        motivo="PDF con permiso de copia apagado y marca 'SOLO CONSULTA'; búsqueda con captcha",
    ),
    FuenteRevisada(
        clave="pjf",
        nombre="Listas de acuerdos del Poder Judicial de la Federación",
        semaforo="ROJO",
        activa=False,
        motivo="consulta con reCAPTCHA; aviso del OAJ contra servicios externos de monitoreo",
    ),
)
