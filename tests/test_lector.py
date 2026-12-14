from __future__ import annotations

import io

import httpx
import pytest
from pypdf.constants import UserAccessPermissions as P

from boletin_alertas import lector
from boletin_alertas.lector import BoletinNoLegible, PdfRestringido, leer_boletin, texto_de_pdf
from conftest import FIXTURES, hacer_pdf

LINEAS = ["JUZGADO 3o. CIVIL DE PROCESO ESCRITO", "Persona C1 vs. Persona D1. Exp. 1234/2026."]


def test_pdf_sin_cifrar() -> None:
    texto = texto_de_pdf(hacer_pdf(LINEAS))
    assert "1234/2026" in texto
    assert "JUZGADO 3o. CIVIL" in texto


def test_pdf_cifrado_que_permite_extraer() -> None:
    texto = texto_de_pdf(hacer_pdf(LINEAS, permisos=P.PRINT | P.EXTRACT))
    assert "1234/2026" in texto


def test_pdf_que_prohibe_extraer_no_se_lee() -> None:
    # Como el Boletín Judicial de la CDMX revisado el 14-12-2026: copy:no, print:no.
    with pytest.raises(PdfRestringido, match="EXTRACT"):
        texto_de_pdf(hacer_pdf(LINEAS, permisos=P.R1 | P.R2))


def test_pdf_con_contrasena_no_se_lee() -> None:
    with pytest.raises(PdfRestringido, match="contraseña"):
        texto_de_pdf(hacer_pdf(LINEAS, clave_usuario="secreta"))


def test_pdf_danado() -> None:
    with pytest.raises(BoletinNoLegible):
        texto_de_pdf(b"%PDF-1.7\nbasura")


def test_leer_texto_local() -> None:
    texto = leer_boletin(str(FIXTURES / "boletin_ejemplo.txt"))
    assert "QUINTA SALA FAMILIAR" in texto


def test_leer_pdf_local(tmp_path) -> None:
    ruta = tmp_path / "b.pdf"
    ruta.write_bytes(hacer_pdf(LINEAS))
    assert "1234/2026" in leer_boletin(str(ruta))


def test_leer_stdin(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO("Exp. 5/2026"))
    assert leer_boletin("-") == "Exp. 5/2026"


def test_archivo_inexistente(tmp_path) -> None:
    with pytest.raises(BoletinNoLegible):
        leer_boletin(str(tmp_path / "no-existe.txt"))


def test_http_sin_cifrar_rechazado() -> None:
    with pytest.raises(BoletinNoLegible, match="https"):
        leer_boletin("http://ejemplo.invalid/b.pdf")


def test_url_https_con_transporte_simulado(monkeypatch: pytest.MonkeyPatch) -> None:
    pdf = hacer_pdf(LINEAS)
    agentes: list[str] = []

    def responder(request: httpx.Request) -> httpx.Response:
        agentes.append(request.headers["User-Agent"])
        return httpx.Response(200, content=pdf, headers={"content-type": "application/pdf"})

    cliente_real = httpx.Client

    def cliente_simulado(**kwargs):
        return cliente_real(transport=httpx.MockTransport(responder), **kwargs)

    monkeypatch.setattr(lector.httpx, "Client", cliente_simulado)
    assert "1234/2026" in leer_boletin("https://ejemplo.invalid/b.pdf")
    assert agentes == [lector.USER_AGENT]


def test_403_no_se_rodea(monkeypatch: pytest.MonkeyPatch) -> None:
    intentos: list[str] = []

    def responder(request: httpx.Request) -> httpx.Response:
        intentos.append(str(request.url))
        return httpx.Response(403)

    cliente_real = httpx.Client

    def cliente_simulado(**kwargs):
        return cliente_real(transport=httpx.MockTransport(responder), **kwargs)

    monkeypatch.setattr(lector.httpx, "Client", cliente_simulado)
    with pytest.raises(BoletinNoLegible, match="no reintenta ni rodea bloqueos"):
        lector.descargar("https://ejemplo.invalid/listado")
    assert len(intentos) == 1
