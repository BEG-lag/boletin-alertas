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
