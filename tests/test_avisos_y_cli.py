from __future__ import annotations

import json

import httpx
import pytest
from pypdf.constants import UserAccessPermissions as P

from boletin_alertas import avisos, cli, estado
from boletin_alertas.buscar import buscar
from boletin_alertas.expedientes import cargar_lista
from conftest import FIXTURES, hacer_pdf

BOLETIN = str(FIXTURES / "boletin_ejemplo.txt")
LISTA = str(FIXTURES / "expedientes_ejemplo.toml")
FECHA = "2026-12-07"


@pytest.fixture
def coincidencias(boletin_texto, lista_ejemplo_ruta):
    return buscar(boletin_texto, cargar_lista(lista_ejemplo_ruta))


def test_cuerpo_sin_nombres_de_partes(coincidencias) -> None:
    for con_alias in (True, False):
        texto = avisos.cuerpo(FECHA, coincidencias, con_alias=con_alias)
        assert "Persona" not in texto
        assert "2194/2026/001" in texto
        assert "constituye opinión legal" in texto
        assert "la notificación válida es la que hace el tribunal" in texto
    assert "Asunto de ejemplo 1" in avisos.cuerpo(FECHA, coincidencias, con_alias=True)
    assert "Asunto de ejemplo 1" not in avisos.cuerpo(FECHA, coincidencias, con_alias=False)


def test_titulo(coincidencias) -> None:
    assert avisos.titulo(FECHA, coincidencias) == "Boletín 2026-12-07: 4 coincidencias"
    assert avisos.titulo(FECHA, coincidencias[:1]) == "Boletín 2026-12-07: 1 coincidencia"


class SmtpFalso:
    enviados: list = []  # noqa: RUF012

    def __init__(self, host: str, puerto: int) -> None:
        self.host, self.puerto = host, puerto

    def __enter__(self):
        return self

    def __exit__(self, *exc) -> None:
        return None

    def login(self, usuario: str, clave: str) -> None:
        self.usuario = usuario

    def send_message(self, msg) -> None:
        SmtpFalso.enviados.append(msg)


def test_correo(monkeypatch: pytest.MonkeyPatch, coincidencias) -> None:
    for k, v in {
        "BOLETIN_SMTP_HOST": "smtp.ejemplo.invalid",
        "BOLETIN_SMTP_USUARIO": "yo@ejemplo.invalid",
        "BOLETIN_SMTP_CLAVE": "x",
        "BOLETIN_CORREO_PARA": "yo@ejemplo.invalid",
    }.items():
        monkeypatch.setenv(k, v)
    SmtpFalso.enviados = []
    avisos.por_correo(FECHA, coincidencias, smtp_factory=SmtpFalso)
    (msg,) = SmtpFalso.enviados
    assert msg["Subject"] == "Boletín 2026-12-07: 4 coincidencias"
    assert "Persona" not in msg.get_content()


def test_correo_sin_configurar(coincidencias) -> None:
    with pytest.raises(avisos.AvisoFallido, match="BOLETIN_SMTP_HOST"):
        avisos.por_correo(FECHA, coincidencias)


def _github(monkeypatch, privado: bool):
    monkeypatch.setenv("GITHUB_TOKEN", "token-de-prueba")
    monkeypatch.setenv("GITHUB_REPOSITORY", "alguien/mis-alertas")
    publicados: list[dict] = []

    def responder(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == "Bearer token-de-prueba"
        if request.method == "GET":
            return httpx.Response(200, json={"private": privado})
        publicados.append(json.loads(request.content))
        return httpx.Response(201, json={"html_url": "https://github.com/x/1"})

    return httpx.MockTransport(responder), publicados


def test_issue_en_repo_privado(monkeypatch, coincidencias) -> None:
    transporte, publicados = _github(monkeypatch, privado=True)
    url = avisos.por_issue(FECHA, coincidencias, transport=transporte)
    assert url == "https://github.com/x/1"
    (issue,) = publicados
    assert "Persona" not in issue["body"]
    assert "Asunto de ejemplo" not in issue["body"]


def test_issue_se_niega_en_repo_publico(monkeypatch, coincidencias) -> None:
    transporte, publicados = _github(monkeypatch, privado=False)
    with pytest.raises(avisos.AvisoFallido, match="público"):
        avisos.por_issue(FECHA, coincidencias, transport=transporte)
    assert publicados == []


def test_estado_no_repite(tmp_path, coincidencias) -> None:
    ruta = tmp_path / "estado.json"
    assert len(estado.filtrar_nuevas(ruta, FECHA, coincidencias)) == 4
    assert estado.filtrar_nuevas(ruta, FECHA, coincidencias) == []
    assert len(estado.filtrar_nuevas(ruta, "2026-12-08", coincidencias)) == 4
    guardado = ruta.read_text(encoding="utf-8")
    assert "2194" not in guardado
    assert "Persona" not in guardado


def test_estado_danado_se_ignora(tmp_path, coincidencias) -> None:
    ruta = tmp_path / "estado.json"
    ruta.write_text("{no es json", encoding="utf-8")
    assert len(estado.filtrar_nuevas(ruta, FECHA, coincidencias)) == 4


def test_cli_revisar(capsys) -> None:
    codigo = cli.main(["revisar", "--boletin", BOLETIN, "--expedientes", LISTA, "--fecha", FECHA])
    salida = capsys.readouterr().out
    assert codigo == cli.SALIDA_OK
    assert "Boletín 2026-12-07: 4 coincidencias" in salida
    assert "Persona" not in salida


def test_cli_extracto_solo_en_consola(capsys) -> None:
    cli.main(["revisar", "--boletin", BOLETIN, "--expedientes", LISTA, "--extracto"])
    assert "Persona C1 vs. Persona D1" in capsys.readouterr().out


def test_cli_sin_coincidencias(tmp_path, capsys) -> None:
    lista = tmp_path / "l.toml"
    lista.write_text('[[expediente]]\nnumero = "1/1999"\n', encoding="utf-8")
    assert cli.main(["revisar", "--boletin", BOLETIN, "--expedientes", str(lista)]) == 0
    assert "ninguno de tus 1 expedientes aparece" in capsys.readouterr().out


def test_cli_estado(tmp_path, capsys) -> None:
    args = ["revisar", "--boletin", BOLETIN, "--expedientes", LISTA, "--fecha", FECHA]
    args += ["--estado", str(tmp_path / "e.json")]
    cli.main(args)
    capsys.readouterr()
    cli.main(args)
    assert "ya avisadas antes" in capsys.readouterr().out


def test_cli_pdf_restringido(tmp_path, capsys) -> None:
    pdf = tmp_path / "boletin.pdf"
    pdf.write_bytes(hacer_pdf(["QUINTA SALA FAMILIAR", "Exp. 2194/2026"], permisos=P.R1))
    codigo = cli.main(["revisar", "--boletin", str(pdf), "--expedientes", LISTA])
    assert codigo == cli.SALIDA_PDF_RESTRINGIDO
    assert "revisa el boletín a mano" in capsys.readouterr().err


def test_cli_lista_invalida(tmp_path, capsys) -> None:
    lista = tmp_path / "l.toml"
    lista.write_text("nada = 1", encoding="utf-8")
    assert cli.main(["revisar", "--boletin", BOLETIN, "--expedientes", str(lista)]) == 2


def test_cli_aviso_fallido(capsys) -> None:
    codigo = cli.main(
        ["revisar", "--boletin", BOLETIN, "--expedientes", LISTA, "--aviso", "correo"]
    )
    assert codigo == cli.SALIDA_AVISO_FALLIDO
    assert "BOLETIN_SMTP_HOST" in capsys.readouterr().err


def test_cli_validar(capsys) -> None:
    assert cli.main(["validar", "--expedientes", LISTA]) == 0
    assert "3 expedientes leídos" in capsys.readouterr().out


def test_cli_fuentes(capsys) -> None:
    assert cli.main(["fuentes"]) == 0
    salida = capsys.readouterr().out
    assert "cdmx" in salida
    assert "pjf" in salida
    assert "activa]" not in salida


def test_cli_fecha_invalida() -> None:
    with pytest.raises(SystemExit):
        cli.main(["revisar", "--boletin", BOLETIN, "--fecha", "07/12/2026"])
