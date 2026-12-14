from __future__ import annotations

from boletin_alertas.buscar import buscar, es_encabezado, extracto
from boletin_alertas.expedientes import Expediente, cargar_lista, leer_numero
from conftest import FIXTURES


def _exp(numero: str, organo: str | None = None) -> Expediente:
    return Expediente(leer_numero(numero), organo)


def test_encabezados() -> None:
    assert es_encabezado("QUINTA SALA FAMILIAR")
    assert es_encabezado("JUZGADO 3o. CIVIL DE PROCESO ESCRITO")
    assert es_encabezado("SEGUNDO TRIBUNAL COLEGIADO DE EJEMPLO EN MATERIA CIVIL")
    assert not es_encabezado("ACUERDOS DEL 4 DE DICIEMBRE DEL 2026")
    assert not es_encabezado("SENTENCIAS")
    assert not es_encabezado("Persona A1 vs. Persona B1. Contrav. Fam. T. Ap 2194/2026/001")


def test_lista_de_ejemplo_contra_boletin_de_ejemplo(boletin_texto, lista_ejemplo_ruta) -> None:
    lista = cargar_lista(lista_ejemplo_ruta)
    resultado = buscar(boletin_texto, lista)
    vistos = [(str(c.encontrado), c.organo) for c in resultado]
    assert vistos == [
        ("2194/2026/001", "QUINTA SALA FAMILIAR"),
        ("2194/2026/002", "QUINTA SALA FAMILIAR"),
        ("1234/2026", "JUZGADO 3o. CIVIL DE PROCESO ESCRITO"),
        # 1234/2026 también está en el Juzgado 12o. Familiar, pero la lista pide el 3o. Civil.
        ("987/2026", "JUZGADO 12o. FAMILIAR"),  # número partido en dos líneas
    ]


def test_sin_organo_encuentra_en_todos(boletin_texto) -> None:
    resultado = buscar(boletin_texto, [_exp("1234/2026")])
    assert [c.organo for c in resultado] == [
        "JUZGADO 3o. CIVIL DE PROCESO ESCRITO",
        "JUZGADO 12o. FAMILIAR",
    ]


def test_ceros_y_sufijo(boletin_texto) -> None:
    assert [str(c.encontrado) for c in buscar(boletin_texto, [_exp("450/2025")])] == [
        "450/2025/002"
    ]
    assert [str(c.encontrado) for c in buscar(boletin_texto, [_exp("2194/2026/002")])] == [
        "2194/2026/002"
    ]
    assert [str(c.encontrado) for c in buscar(boletin_texto, [_exp("421/2026")])] == [
        "421/2026/002"
    ]


def test_no_hay_falsos_positivos(boletin_texto) -> None:
    assert buscar(boletin_texto, [_exp("11/2026"), _exp("12/2026"), _exp("2194/2025")]) == []


def test_lineas(boletin_texto) -> None:
    (c,) = buscar(boletin_texto, [_exp("77/2025")])
    assert boletin_texto.split("\n")[c.linea - 1].startswith("Persona C2 vs. Persona D2")
    assert "77/2025" in extracto(boletin_texto, c.linea, contexto=0)


def test_lista_de_acuerdos_federal() -> None:
    texto = (FIXTURES / "lista_acuerdos_ejemplo.txt").read_text(encoding="utf-8")
    resultado = buscar(texto, [_exp("345/2026", "Juzgado Primero de Distrito")])
    assert len(resultado) == 2
    assert all("JUZGADO PRIMERO DE DISTRITO" in (c.organo or "") for c in resultado)
    assert buscar(texto, [_exp("1020/2025", "Juzgado Primero de Distrito")]) == []


def test_vacios() -> None:
    assert buscar("", [_exp("1/2026")]) == []
    assert buscar("Exp. 1/2026", []) == []


def test_sin_encabezado() -> None:
    (c,) = buscar("Exp. 1/2026", [_exp("1/2026")])
    assert c.organo is None
    assert buscar("Exp. 1/2026", [_exp("1/2026", "Sala Civil")]) == []


def test_notas_de_ponencia_no_son_encabezados() -> None:
    # Regresión: en las listas reales de la SCJN la ponencia va después de cada asunto.
    assert not es_encabezado("(PONENCIA DE LA SEÑORA MINISTRA PERSONA M1).")
    assert not es_encabezado("261/2023. (PONENCIA DEL SEÑOR MINISTRO PERSONA M2")
    texto = "\n".join(
        [
            "TRIBUNAL PLENO",
            "1. 100/2026 AMPARO EN REVISION promovido por Persona Q1.",
            "(PONENCIA DE LA SEÑORA MINISTRA PERSONA M1).",
            "2. 200/2026 AMPARO DIRECTO EN REVISION promovido por Persona Q2.",
        ]
    )
    (c,) = buscar(texto, [_exp("200/2026")])
    assert c.organo == "TRIBUNAL PLENO"


def test_organo_fijo() -> None:
    texto = "JUZGADO 1o. CIVIL\nExp. 5/2026\n"
    (c,) = buscar(texto, [_exp("5/2026")], organo_fijo="Pleno de la SCJN")
    assert c.organo == "Pleno de la SCJN"
    assert buscar(texto, [_exp("5/2026", "Juzgado 1o Civil")], organo_fijo="Pleno de la SCJN") == []
