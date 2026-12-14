from __future__ import annotations

from datetime import date

import pytest
from pypdf.constants import UserAccessPermissions as P

from boletin_alertas.buscar import buscar
from boletin_alertas.expedientes import Expediente, leer_numero
from boletin_alertas.fuentes import REVISADAS, cdmx, scjn
from boletin_alertas.fuentes.base import FuenteNoDisponible, fecha_corta, fecha_larga
from boletin_alertas.lector import PdfRestringido
from conftest import FIXTURES, LINEAS_SESION, descargador, hacer_pdf

HOY = date(2026, 12, 14)


def test_fechas() -> None:
    assert fecha_larga("05 de Enero de 2027\n ") == date(2027, 1, 5)
    assert fecha_larga("1 de septiembre del 2026") == date(2026, 9, 1)
    assert fecha_corta("14-dic.-2026") == date(2026, 12, 14)
    assert fecha_corta("02-ene-2027") == date(2027, 1, 2)
    with pytest.raises(FuenteNoDisponible):
        fecha_larga("mañana")
    with pytest.raises(FuenteNoDisponible):
        fecha_corta("14-xyz-2026")


def test_scjn_leer_listado() -> None:
    html = (FIXTURES / "scjn_listas_para_sesion.html").read_text(encoding="utf-8")
    entradas = scjn.leer_listado(html)
    assert [e.fecha_sesion for e in entradas] == [
        date(2027, 1, 5),
        date(2026, 12, 8),
        date(2026, 12, 7),
    ]
    assert [e.publicada for e in entradas] == [
        date(2026, 12, 11),
        date(2026, 12, 7),
        date(2026, 12, 2),
    ]
    assert entradas[0].url.startswith("https://www.scjn.gob.mx/sites/default/files/listas/")


def test_scjn_seleccionar() -> None:
    html = (FIXTURES / "scjn_listas_para_sesion.html").read_text(encoding="utf-8")
    entradas = scjn.leer_listado(html)
    recientes = scjn.seleccionar(entradas, fecha_sesion=None, hoy=HOY, dias=3)
    assert [e.fecha_sesion for e in recientes] == [date(2027, 1, 5)]
    semana = scjn.seleccionar(entradas, fecha_sesion=None, hoy=HOY, dias=7)
    assert len(semana) == 2
    por_fecha = scjn.seleccionar(entradas, fecha_sesion=date(2026, 12, 7), hoy=HOY, dias=3)
    assert [e.publicada for e in por_fecha] == [date(2026, 12, 2)]
    assert scjn.seleccionar(entradas, fecha_sesion=None, hoy=date(2027, 3, 1), dias=3) == []


def test_scjn_documentos(paginas_scjn) -> None:
    descargar = descargador(paginas_scjn)
    docs = scjn.documentos(descargar, hoy=HOY, dias=5)
    assert [(d.descripcion, d.fecha) for d in docs] == [
        ("SCJN, lista oficial para sesión del Pleno", "2027-01-05"),
        ("SCJN, lista oficial con resolutivos", "2026-11-26"),
    ]
    # Dos listados y dos PDF: nada más.
    assert len(descargar.pedidas) == 4
    exp = [Expediente(leer_numero("1446/2026")), Expediente(leer_numero("51/2025"))]
    resultado = buscar(docs[0].texto, exp)
    assert [(str(c.encontrado), c.organo) for c in resultado] == [
        ("1446/2026", "TRIBUNAL PLENO"),
        ("51/2025", "TRIBUNAL PLENO"),
    ]


def test_scjn_por_fecha_de_sesion(paginas_scjn) -> None:
    docs = scjn.documentos(
        descargador(paginas_scjn), fecha_sesion=date(2026, 11, 25), hoy=HOY, dias=3
    )
    assert [(d.descripcion, d.fecha) for d in docs] == [
        ("SCJN, lista oficial con resolutivos", "2026-11-25")
    ]


def test_scjn_respeta_permisos(paginas_scjn) -> None:
    url = "https://www.scjn.gob.mx/sites/default/files/listas/documento/2026-12-11/5%20de%20enero%20de%202027.pdf"
    paginas_scjn[url] = hacer_pdf(LINEAS_SESION, permisos=P.R1)
    with pytest.raises(PdfRestringido):
        scjn.documentos(descargador(paginas_scjn), hoy=HOY, dias=3)


def test_scjn_formato_cambiado() -> None:
    paginas = {
        "https://www.scjn.gob.mx/pleno/secretaria-general-de-acuerdos/listas-para-sesion": (
            b"<html>sin tabla</html>"
        )
    }
    with pytest.raises(FuenteNoDisponible):
        scjn.documentos(descargador(paginas), hoy=HOY)


def test_cdmx_leer_listado_ignora_comentarios() -> None:
    html = (FIXTURES / "cdmx_listado.html").read_text(encoding="utf-8")
    assert cdmx.leer_listado(html) == [
        cdmx.Publicacion(
            date(2026, 12, 14), "https://consultabpj.poderjudicialcdmx.gob.mx:2096/externo/4231"
        ),
        cdmx.Publicacion(
            date(2026, 12, 11), "https://consultabpj.poderjudicialcdmx.gob.mx:2096/externo/4229"
        ),
    ]


def test_cdmx_solo_lee_el_listado() -> None:
    descargar = descargador({cdmx.LISTADO: (FIXTURES / "cdmx_listado.html").read_bytes()})
    pub = cdmx.publicacion_del_dia(descargar, date(2026, 12, 14))
    assert pub is not None
    assert pub.url.endswith("/externo/4231")
    assert cdmx.publicacion_del_dia(descargar, date(2026, 12, 13)) is None
    # Nunca pide el PDF: sólo la página con las fechas.
    assert set(descargar.pedidas) == {cdmx.LISTADO}


def test_cdmx_formato_cambiado() -> None:
    with pytest.raises(FuenteNoDisponible):
        cdmx.publicacion_del_dia(descargador({cdmx.LISTADO: b"<html></html>"}), HOY)


def test_fuentes_revisadas() -> None:
    semaforos = {f.clave: f.semaforo for f in REVISADAS}
    assert semaforos == {"scjn": "VERDE", "cdmx": "AMARILLO", "pjf": "ROJO", "tfja": "ROJO"}
