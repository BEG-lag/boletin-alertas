from __future__ import annotations

import pytest

from boletin_alertas.expedientes import (
    ENV_EXPEDIENTES,
    ListaInvalida,
    Numero,
    cargar_lista,
    leer_lista_toml,
    leer_numero,
    normalizar_nombre,
    numeros_en_texto,
)


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("1234/2026", Numero(1234, 2026)),
        ("0123/2026", Numero(123, 2026)),
        ("123/26", Numero(123, 2026)),
        ("2194/2026/001", Numero(2194, 2026, 1)),
        ("2213-2022-00", Numero(2213, 2022, 0)),
        (" 45 / 2025 ", Numero(45, 2025)),
    ],
)
def test_leer_numero(texto: str, esperado: Numero) -> None:
    assert leer_numero(texto) == esperado


@pytest.mark.parametrize("texto", ["", "abc", "1234", "1234/1800", "12/2026/x"])
def test_leer_numero_invalido(texto: str) -> None:
    with pytest.raises(ListaInvalida):
        leer_numero(texto)


def test_str_canonico() -> None:
    assert str(Numero(123, 2026)) == "123/2026"
    assert str(Numero(2194, 2026, 1)) == "2194/2026/001"


def test_coincide_con_sufijo() -> None:
    sin_sufijo = Numero(2194, 2026)
    con_sufijo = Numero(2194, 2026, 2)
    assert sin_sufijo.coincide_con(Numero(2194, 2026, 1))
    assert sin_sufijo.coincide_con(Numero(2194, 2026))
    assert con_sufijo.coincide_con(Numero(2194, 2026, 2))
    assert not con_sufijo.coincide_con(Numero(2194, 2026, 1))
    assert not sin_sufijo.coincide_con(Numero(2194, 2025))


def test_numeros_en_texto_formatos() -> None:
    texto = "T. Ap 2194/2026/001, Exp. 0450/2025, Cuad. 421- 2026- 02 y 2213-2022-00."
    encontrados = [n for n, _, _ in numeros_en_texto(texto)]
    assert encontrados == [
        Numero(2194, 2026, 1),
        Numero(450, 2025),
        Numero(421, 2026, 2),
        Numero(2213, 2022, 0),
    ]


@pytest.mark.parametrize(
    "texto",
    [
        "Audiencia el 11-12-2026 a las diez.",
        "Publicado el 07/12/2026.",
        "Teléfono 55-9156-4997.",
        "Folio 123456789/2026",
    ],
)
def test_fechas_y_telefonos_no_son_expedientes(texto: str) -> None:
    assert list(numeros_en_texto(texto)) == []


def test_normalizar_nombre() -> None:
    assert normalizar_nombre("JUZGADO 3o. CIVIL  de Proceso") == "juzgado 3o civil de proceso"
    assert normalizar_nombre("Quinta Sala Familiar") == normalizar_nombre("QUINTA SALA FAMILIAR")
    assert normalizar_nombre("Órgano Jurisdiccional") == "organo jurisdiccional"


def test_leer_lista_toml(lista_ejemplo_ruta) -> None:
    lista = cargar_lista(lista_ejemplo_ruta)
    assert [str(e.numero) for e in lista] == ["1234/2026", "2194/2026", "987/2026"]
    assert lista[0].organo == "Juzgado 3o Civil"
    assert lista[2].alias is None


def test_lista_desde_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(ENV_EXPEDIENTES, '[[expediente]]\nnumero = "5/2026"\n')
    assert [str(e.numero) for e in cargar_lista(None)] == ["5/2026"]


def test_lista_faltante() -> None:
    with pytest.raises(ListaInvalida, match="BOLETIN_EXPEDIENTES"):
        cargar_lista(None)


@pytest.mark.parametrize(
    "contenido",
    [
        "esto no es toml = = =",
        "titulo = 'sin expedientes'",
        "[[expediente]]\norgano = 'Sala'",
        "[[expediente]]\nnumero = '1/2026'\norgano = 3",
    ],
)
def test_lista_invalida(contenido: str) -> None:
    with pytest.raises(ListaInvalida):
        leer_lista_toml(contenido)
