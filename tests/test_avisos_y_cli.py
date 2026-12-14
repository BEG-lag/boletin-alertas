from __future__ import annotations

import json
from datetime import date

import httpx
import pytest
from pypdf.constants import UserAccessPermissions as P

from boletin_alertas import avisos, cli, estado, lector
from boletin_alertas.buscar import buscar
from boletin_alertas.expedientes import cargar_lista
from boletin_alertas.fuentes import cdmx
from conftest import FIXTURES, descargador, hacer_pdf

BOLETIN = str(FIXTURES / "boletin_ejemplo.txt")
LISTA = str(FIXTURES / "expedientes_ejemplo.toml")
FECHA = "2026-12-07"
ENCABEZADO = f"Boletín {FECHA}"


@pytest.fixture
def coincidencias(boletin_texto, lista_ejemplo_ruta):
    return buscar(boletin_texto, cargar_lista(lista_ejemplo_ruta))


@pytest.fixture
def hoy_fijo(monkeypatch: pytest.MonkeyPatch) -> date:
    hoy = date(2026, 12, 14)
    monkeypatch.setattr(cli, "_hoy", lambda: hoy)
    return hoy


def test_cuerpo_sin_nombres_de_partes(coincidencias) -> None:
    for con_alias in (True, False):
        texto = avisos.cuerpo(ENCABEZADO, coincidencias, con_alias=con_alias)
        assert "Persona" not in texto
        assert "2194/2026/001" in texto
        assert "constituye opinión legal" in texto
        assert "la notificación válida es la que hace el tribunal" in texto
    assert "Asunto de ejemplo 1" in avisos.cuerpo(ENCABEZADO, coincidencias, con_alias=True)
    assert "Asunto de ejemplo 1" not in avisos.cuerpo(ENCABEZADO, coincidencias, con_alias=False)


def test_cuerpo_cita_la_fuente(coincidencias) -> None:
    texto = avisos.cuerpo(
        ENCABEZADO,
        coincidencias,
        con_alias=False,
        url="https://x.invalid/l.pdf",
        consultado="2026-12-14",
    )
    assert "Documento oficial: https://x.invalid/l.pdf" in texto
    assert "Consultado el 2026-12-14." in texto


def test_titulo(coincidencias) -> None:
    assert avisos.titulo(ENCABEZADO, coincidencias) == "Boletín 2026-12-07: 4 coincidencias"
    assert avisos.titulo(ENCABEZADO, coincidencias[:1]) == "Boletín 2026-12-07: 1 coincidencia"


def test_cuerpo_publicacion(lista_ejemplo_ruta) -> None:
    lista = cargar_lista(lista_ejemplo_ruta)
    texto = avisos.cuerpo_publicacion(
        "Boletín X", "2026-12-14", "https://v.invalid/1", lista, con_alias=False
    )
    assert texto.startswith("Salió el Boletín X del 2026-12-14")
    assert "Revisa a mano tus 3 expedientes" in texto
    assert "1234/2026 (Juzgado 3o Civil)" in texto
    assert "Asunto de ejemplo" not in texto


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
    avisos.enviar_correo(
        avisos.titulo(ENCABEZADO, coincidencias),
        avisos.cuerpo(ENCABEZADO, coincidencias, con_alias=True),
        smtp_factory=SmtpFalso,
    )
    (msg,) = SmtpFalso.enviados
    assert msg["Subject"] == "Boletín 2026-12-07: 4 coincidencias"
    assert "Persona" not in msg.get_content()


def test_correo_sin_configurar() -> None:
    with pytest.raises(avisos.AvisoFallido, match="BOLETIN_SMTP_HOST"):
        avisos.enviar_correo("a", "b")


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
    url = avisos.abrir_issue(
        avisos.titulo(ENCABEZADO, coincidencias),
        avisos.cuerpo(ENCABEZADO, coincidencias, con_alias=False),
        transport=transporte,
    )
    assert url == "https://github.com/x/1"
    (issue,) = publicados
    assert "Persona" not in issue["body"]
    assert "Asunto de ejemplo" not in issue["body"]


def test_issue_se_niega_en_repo_publico(monkeypatch) -> None:
    transporte, publicados = _github(monkeypatch, privado=False)
    with pytest.raises(avisos.AvisoFallido, match="público"):
        avisos.abrir_issue("t", "b", transport=transporte)
    assert publicados == []


def test_estado_no_repite(tmp_path) -> None:
    ruta = tmp_path / "estado.json"
    huellas = [estado.huella("archivo", FECHA, "2194/2026/001"), estado.huella("x")]
    assert estado.son_nuevas(ruta, huellas) == [True, True]
    assert estado.son_nuevas(ruta, huellas) == [False, False]
    assert estado.son_nuevas(ruta, [*huellas, estado.huella("y")]) == [False, False, True]
    assert estado.son_nuevas(None, huellas) == [True, True]
    guardado = ruta.read_text(encoding="utf-8")
    assert "2194" not in guardado


def test_estado_danado_se_ignora(tmp_path) -> None:
    ruta = tmp_path / "estado.json"
    ruta.write_text("{no es json", encoding="utf-8")
    assert estado.son_nuevas(ruta, [estado.huella("a")]) == [True]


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


def test_cli_lista_invalida(tmp_path) -> None:
    lista = tmp_path / "l.toml"
    lista.write_text("nada = 1", encoding="utf-8")
    assert cli.main(["revisar", "--boletin", BOLETIN, "--expedientes", str(lista)]) == 2


def test_cli_aviso_fallido(capsys) -> None:
    codigo = cli.main(
        ["revisar", "--boletin", BOLETIN, "--expedientes", LISTA, "--aviso", "correo"]
    )
    assert codigo == cli.SALIDA_AVISO_FALLIDO
    assert "BOLETIN_SMTP_HOST" in capsys.readouterr().err


def test_cli_scjn(monkeypatch, tmp_path, capsys, hoy_fijo, paginas_scjn) -> None:
    monkeypatch.setattr(lector, "descargar", descargador(paginas_scjn))
    lista = tmp_path / "l.toml"
    lista.write_text(
        '[[expediente]]\nnumero = "1446/2026"\nalias = "Atracción"\n', encoding="utf-8"
    )
    codigo = cli.main(["revisar", "--fuente", "scjn", "--expedientes", str(lista)])
    salida = capsys.readouterr().out
    assert codigo == 0
    assert "SCJN, lista oficial para sesión del Pleno 2027-01-05: 1 coincidencia" in salida
    assert "Documento oficial: https://www.scjn.gob.mx/sites/default/files/listas/" in salida
    assert "Consultado el 2026-12-14." in salida
    assert "SCJN, lista oficial con resolutivos 2026-11-26: ninguno" in salida
    assert "1446/2026 [Atracción] en Pleno de la SCJN" in salida


def test_cli_scjn_sin_listas_recientes(monkeypatch, capsys, paginas_scjn) -> None:
    monkeypatch.setattr(cli, "_hoy", lambda: date(2027, 3, 1))
    monkeypatch.setattr(lector, "descargar", descargador(paginas_scjn))
    assert cli.main(["revisar", "--fuente", "scjn", "--expedientes", LISTA]) == 0
    assert "no hay listas oficiales de los últimos 7 días" in capsys.readouterr().out


def test_cli_scjn_sin_red(monkeypatch, capsys, hoy_fijo) -> None:
    def falla(url: str):
        raise lector.BoletinNoLegible(f"no se pudo bajar {url}")

    monkeypatch.setattr(lector, "descargar", falla)
    assert cli.main(["revisar", "--fuente", "scjn", "--expedientes", LISTA]) == 2


@pytest.fixture
def listado_cdmx(monkeypatch):
    descargar = descargador({cdmx.LISTADO: (FIXTURES / "cdmx_listado.html").read_bytes()})
    monkeypatch.setattr(lector, "descargar", descargar)
    return descargar


def test_cli_publicado(capsys, listado_cdmx, tmp_path) -> None:
    args = ["publicado", "--fuente", "cdmx", "--fecha", "2026-12-14", "--expedientes", LISTA]
    args += ["--estado", str(tmp_path / "e.json")]
    assert cli.main(args) == 0
    salida = capsys.readouterr().out
    assert "Salió el Boletín Judicial de la Ciudad de México del 2026-12-14" in salida
    assert "/externo/4231" in salida
    assert "Revisa a mano tus 3 expedientes" in salida
    assert cli.main(args) == 0
    assert "Ya se avisó" in capsys.readouterr().out
    assert set(listado_cdmx.pedidas) == {cdmx.LISTADO}


def test_cli_publicado_sin_lista(capsys, listado_cdmx) -> None:
    assert cli.main(["publicado", "--fuente", "cdmx", "--fecha", "2026-12-11"]) == 0
    salida = capsys.readouterr().out
    assert "del 2026-12-11" in salida
    assert "Revisa a mano" not in salida


def test_cli_publicado_aun_no(capsys, listado_cdmx) -> None:
    assert cli.main(["publicado", "--fuente", "cdmx", "--fecha", "2026-12-15"]) == 0
    assert "Aún no aparece" in capsys.readouterr().out


def test_cli_validar(capsys) -> None:
    assert cli.main(["validar", "--expedientes", LISTA]) == 0
    assert "3 expedientes leídos" in capsys.readouterr().out


def test_cli_fuentes(capsys) -> None:
    assert cli.main(["fuentes"]) == 0
    salida = capsys.readouterr().out
    for clave in ("scjn [VERDE]", "cdmx [AMARILLO]", "pjf [ROJO]", "tfja [ROJO]"):
        assert clave in salida


def test_cli_fecha_invalida() -> None:
    with pytest.raises(SystemExit):
        cli.main(["revisar", "--boletin", BOLETIN, "--fecha", "07/12/2026"])


def test_cli_origen_obligatorio() -> None:
    with pytest.raises(SystemExit):
        cli.main(["revisar", "--expedientes", LISTA])
