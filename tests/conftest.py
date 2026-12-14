from __future__ import annotations

import io
from pathlib import Path

import pytest
from pypdf import PdfWriter
from pypdf.constants import UserAccessPermissions
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

FIXTURES = Path(__file__).parent / "fixtures"


def hacer_pdf(
    lineas: list[str],
    *,
    permisos: UserAccessPermissions | None = None,
    clave_usuario: str = "",
) -> bytes:
    """PDF mínimo con texto. Con ``permisos``, se cifra con esos permisos."""
    w = PdfWriter()
    pagina = w.add_blank_page(612, 792)
    fuente = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    pagina[NameObject("/Resources")] = DictionaryObject(
        {NameObject("/Font"): DictionaryObject({NameObject("/F1"): w._add_object(fuente)})}
    )
    ops = ["BT", "/F1 11 Tf", "72 720 Td", "14 TL"]
    for ln in lineas:
        escapada = ln.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        ops.append(f"({escapada}) Tj T*")
    ops.append("ET")
    contenido = DecodedStreamObject()
    contenido.set_data("\n".join(ops).encode("latin-1"))
    pagina[NameObject("/Contents")] = w._add_object(contenido)
    if permisos is not None or clave_usuario:
        w.encrypt(
            user_password=clave_usuario,
            owner_password="clave-del-dueno",
            permissions_flag=permisos if permisos is not None else UserAccessPermissions.all(),
            algorithm="AES-256",
        )
    salida = io.BytesIO()
    w.write(salida)
    return salida.getvalue()


@pytest.fixture
def boletin_texto() -> str:
    return (FIXTURES / "boletin_ejemplo.txt").read_text(encoding="utf-8")


@pytest.fixture
def lista_ejemplo_ruta() -> Path:
    return FIXTURES / "expedientes_ejemplo.toml"


@pytest.fixture(autouse=True)
def _sin_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    for nombre in (
        "BOLETIN_EXPEDIENTES",
        "GITHUB_TOKEN",
        "GITHUB_REPOSITORY",
        "GITHUB_API_URL",
        "BOLETIN_SMTP_HOST",
        "BOLETIN_SMTP_PORT",
        "BOLETIN_SMTP_USUARIO",
        "BOLETIN_SMTP_CLAVE",
        "BOLETIN_CORREO_PARA",
        "BOLETIN_CORREO_DE",
    ):
        monkeypatch.delenv(nombre, raising=False)


# Lista oficial de ejemplo: estructura de la SCJN, asuntos inventados.
LINEAS_SESION = [
    "TRIBUNAL PLENO",
    "ASUNTOS DE LOS QUE SE DARA CUENTA EN LA SESION PUBLICA ORDINARIA",
    "1. (Listado por primera vez el 2 de diciembre de 2026)",
    "1446/2026 SOLICITUD DE EJERCICIO DE LA FACULTAD DE ATRACCION",
    "formulada por un Tribunal Colegiado de ejemplo, para conocer del",
    "amparo en revision 51/2025, de su indice.",
    "2. (Listado por primera vez el 2 de diciembre de 2026)",
    "880/2026 AMPARO DIRECTO EN REVISION promovido por Persona Q1.",
]
LINEAS_RESOLUTIVOS = [
    "TRIBUNAL PLENO",
    "LISTA OFICIAL CON RESOLUTIVOS",
    "1. 770/2026 AMPARO EN REVISION. Se confirma la sentencia recurrida.",
]


def descargador(paginas: dict[str, bytes]):
    pedidas: list[str] = []

    def descargar(url: str) -> tuple[bytes, str]:
        pedidas.append(url)
        if url not in paginas:
            raise AssertionError(f"descarga inesperada: {url}")
        datos = paginas[url]
        return datos, "application/pdf" if datos.startswith(b"%PDF") else "text/html"

    descargar.pedidas = pedidas  # type: ignore[attr-defined]
    return descargar


@pytest.fixture
def paginas_scjn() -> dict[str, bytes]:
    base = "https://www.scjn.gob.mx"
    docs = f"{base}/sites/default/files/listas/documento"
    return {
        f"{base}/pleno/secretaria-general-de-acuerdos/listas-para-sesion": (
            FIXTURES / "scjn_listas_para_sesion.html"
        ).read_bytes(),
        f"{base}/pleno/secretaria-general-de-acuerdos/listas-de-sesion-con-fallos": (
            FIXTURES / "scjn_listas_resolutivos.html"
        ).read_bytes(),
        f"{docs}/2026-12-11/5%20de%20enero%20de%202027.pdf": hacer_pdf(LINEAS_SESION),
        f"{docs}/2026-12-07/8%20de%20diciembre%20de%202026%202.pdf": hacer_pdf(LINEAS_SESION),
        f"{docs}/2026-12-02/7%20de%20diciembre%20de%202026%202.pdf": hacer_pdf(LINEAS_SESION),
        f"{docs}/2026-12-09/158.%2026%20de%20noviembre%20de%202026%20-%20fallados.pdf": (
            hacer_pdf(LINEAS_RESOLUTIVOS)
        ),
        f"{docs}/2026-11-30/157.%2025%20de%20noviembre%20de%202026%20resolutivos%20Fallados.pdf": (
            hacer_pdf(LINEAS_RESOLUTIVOS)
        ),
    }
