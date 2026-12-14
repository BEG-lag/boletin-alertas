"""Conectores a las publicaciones oficiales.

Cada fuente pasó por la revisión de términos del 14-12-2026 (``docs/terminos.md``).
Un conector nunca salta captchas, contraseñas ni permisos de documentos.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class FuenteRevisada:
    clave: str
    nombre: str
    semaforo: str
    uso: str  # qué hace boletin-alertas con ella
    motivo: str


REVISADAS: tuple[FuenteRevisada, ...] = (
    FuenteRevisada(
        clave="scjn",
        nombre="Listas oficiales del Pleno de la Suprema Corte de Justicia de la Nación",
        semaforo="VERDE",
        uso="busca tus expedientes (revisar --fuente scjn)",
        motivo="PDF sin restricciones; los términos permiten copiar con fines informativos",
    ),
    FuenteRevisada(
        clave="cdmx",
        nombre="Boletín Judicial del Poder Judicial de la Ciudad de México",
        semaforo="AMARILLO",
        uso="sólo avisa que salió el boletín (publicado --fuente cdmx); no lee el PDF",
        motivo="el PDF prohíbe extraer texto y dice 'SOLO CONSULTA'; búsqueda con captcha",
    ),
    FuenteRevisada(
        clave="pjf",
        nombre="Listas de acuerdos del Poder Judicial de la Federación",
        semaforo="ROJO",
        uso="ninguno",
        motivo="consulta con reCAPTCHA; aviso del OAJ contra servicios externos de monitoreo",
    ),
    FuenteRevisada(
        clave="tfja",
        nombre="Boletín Jurisdiccional del Tribunal Federal de Justicia Administrativa",
        semaforo="ROJO",
        uso="ninguno",
        motivo="las tres consultas del boletín (jurisdiccional, electrónico, juicio en línea) "
        "piden reCAPTCHA",
    ),
)
