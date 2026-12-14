"""Avisos: consola, correo (SMTP del usuario) e issue en un repositorio privado del usuario.

Ningún aviso lleva nombres de las partes ni texto del boletín: sólo número de expediente,
órgano, fecha y línea. El alias del usuario va en consola y correo, nunca en el issue.
"""

from __future__ import annotations

import os
import smtplib
import ssl
from collections.abc import Callable
from email.message import EmailMessage

import httpx

from .buscar import Coincidencia
from .lector import USER_AGENT

ADVERTENCIA = (
    "Aviso informativo. No sustituye la revisión del boletín oficial ni constituye "
    "opinión legal; la notificación válida es la que hace el tribunal."
)


class AvisoFallido(Exception):
    """No se pudo enviar un aviso."""


def _linea(c: Coincidencia, con_alias: bool) -> str:
    texto = f"- {c.encontrado}"
    if con_alias and c.expediente.alias:
        texto += f" [{c.expediente.alias}]"
    texto += f" en {c.organo or 'órgano no identificado'}, línea {c.linea}"
    return texto


def titulo(fecha: str, coincidencias: list[Coincidencia]) -> str:
    n = len(coincidencias)
    return f"Boletín {fecha}: {n} coincidencia{'s' if n != 1 else ''}"


def cuerpo(fecha: str, coincidencias: list[Coincidencia], *, con_alias: bool) -> str:
    lineas = [titulo(fecha, coincidencias), ""]
    lineas += [_linea(c, con_alias) for c in coincidencias]
    lineas += ["", ADVERTENCIA]
    return "\n".join(lineas)


def _requerida(nombre: str) -> str:
    valor = os.environ.get(nombre)
    if not valor:
        raise AvisoFallido(f"falta la variable de entorno {nombre}")
    return valor


def por_correo(
    fecha: str,
    coincidencias: list[Coincidencia],
    *,
    smtp_factory: Callable[..., smtplib.SMTP] | None = None,
) -> None:
    """Manda el aviso por SMTP. Variables: BOLETIN_SMTP_HOST, BOLETIN_SMTP_PORT (465 = SSL,
    otro = STARTTLS), BOLETIN_SMTP_USUARIO, BOLETIN_SMTP_CLAVE, BOLETIN_CORREO_PARA y,
    opcional, BOLETIN_CORREO_DE."""
    host = _requerida("BOLETIN_SMTP_HOST")
    puerto = int(os.environ.get("BOLETIN_SMTP_PORT", "465"))
    usuario = _requerida("BOLETIN_SMTP_USUARIO")
    clave = _requerida("BOLETIN_SMTP_CLAVE")
    para = _requerida("BOLETIN_CORREO_PARA")
    de = os.environ.get("BOLETIN_CORREO_DE") or usuario

    msg = EmailMessage()
    msg["Subject"] = titulo(fecha, coincidencias)
    msg["From"] = de
    msg["To"] = para
    msg.set_content(cuerpo(fecha, coincidencias, con_alias=True))

    contexto = ssl.create_default_context()
    try:
        if smtp_factory is not None:
            servidor = smtp_factory(host, puerto)
        elif puerto == 465:
            servidor = smtplib.SMTP_SSL(host, puerto, context=contexto, timeout=30)
        else:
            servidor = smtplib.SMTP(host, puerto, timeout=30)
        with servidor:
            if puerto != 465 and smtp_factory is None:
                servidor.starttls(context=contexto)
            servidor.login(usuario, clave)
            servidor.send_message(msg)
    except (smtplib.SMTPException, OSError) as e:
        raise AvisoFallido(f"no se pudo mandar el correo: {e}") from e


def por_issue(
    fecha: str,
    coincidencias: list[Coincidencia],
    *,
    transport: httpx.BaseTransport | None = None,
) -> str:
    """Abre un issue en ``GITHUB_REPOSITORY`` con ``GITHUB_TOKEN``.

    Se niega si el repositorio es público: los avisos sólo van a repos privados.
    Devuelve la dirección del issue.
    """
    token = _requerida("GITHUB_TOKEN")
    repo = _requerida("GITHUB_REPOSITORY")
    api = os.environ.get("GITHUB_API_URL", "https://api.github.com")
    encabezados = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": USER_AGENT,
    }
    try:
        with httpx.Client(
            base_url=api, headers=encabezados, timeout=30.0, transport=transport
        ) as cliente:
            info = cliente.get(f"/repos/{repo}")
            info.raise_for_status()
            if not info.json().get("private", False):
                raise AvisoFallido(
                    f"{repo} es público: boletin-alertas sólo abre issues en repos privados"
                )
            r = cliente.post(
                f"/repos/{repo}/issues",
                json={
                    "title": titulo(fecha, coincidencias),
                    "body": cuerpo(fecha, coincidencias, con_alias=False),
                },
            )
            r.raise_for_status()
            return str(r.json().get("html_url", ""))
    except httpx.HTTPError as e:
        raise AvisoFallido(f"no se pudo abrir el issue: {e}") from e
