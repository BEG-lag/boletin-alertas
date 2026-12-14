"""Línea de comandos: ``boletin-alertas``."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from . import __version__, avisos, estado
from .buscar import buscar, extracto
from .expedientes import ListaInvalida, cargar_lista
from .fuentes import REVISADAS
from .lector import BoletinNoLegible, PdfRestringido, leer_boletin

ZONA = ZoneInfo("America/Mexico_City")

SALIDA_OK = 0
SALIDA_ERROR = 2
SALIDA_PDF_RESTRINGIDO = 3
SALIDA_AVISO_FALLIDO = 4


def _hoy() -> str:
    return datetime.now(ZONA).date().isoformat()


def _fecha(valor: str) -> str:
    try:
        return datetime.strptime(valor, "%Y-%m-%d").date().isoformat()
    except ValueError as e:
        raise argparse.ArgumentTypeError("usa el formato AAAA-MM-DD") from e


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="boletin-alertas",
        description=(
            "Busca tus expedientes en un boletín judicial o lista de acuerdos que tú aportas "
            "y te avisa. No sustituye la revisión del boletín oficial; la notificación válida "
            "es la que hace el tribunal."
        ),
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="orden", required=True)

    r = sub.add_parser("revisar", help="busca tus expedientes en un boletín")
    r.add_argument(
        "--boletin",
        required=True,
        help="ruta a un PDF o texto, '-' para entrada estándar, o una URL https",
    )
    r.add_argument(
        "--expedientes",
        help="archivo TOML con tu lista (si falta, se lee la variable BOLETIN_EXPEDIENTES)",
    )
    r.add_argument("--fecha", type=_fecha, default=None, help="fecha del boletín, AAAA-MM-DD")
    r.add_argument(
        "--aviso",
        action="append",
        choices=["consola", "correo", "issue"],
        help="dónde avisar; se puede repetir (por omisión: consola)",
    )
    r.add_argument(
        "--estado",
        type=Path,
        default=None,
        help="archivo para no repetir avisos (guarda sólo huellas SHA-256)",
    )
    r.add_argument(
        "--extracto",
        action="store_true",
        help="muestra en consola las líneas donde aparece cada expediente",
    )

    v = sub.add_parser("validar", help="revisa que tu lista de expedientes se lea bien")
    v.add_argument("--expedientes", help="archivo TOML (o variable BOLETIN_EXPEDIENTES)")

    sub.add_parser("fuentes", help="muestra las fuentes revisadas y si están activas")
    return p


def _revisar(args: argparse.Namespace) -> int:
    fecha = args.fecha or _hoy()
    try:
        lista = cargar_lista(args.expedientes)
    except ListaInvalida as e:
        print(f"error: {e}", file=sys.stderr)
        return SALIDA_ERROR
    try:
        texto = leer_boletin(args.boletin)
    except PdfRestringido as e:
        print(f"alto: {e}", file=sys.stderr)
        return SALIDA_PDF_RESTRINGIDO
    except BoletinNoLegible as e:
        print(f"error: {e}", file=sys.stderr)
        return SALIDA_ERROR

    coincidencias = buscar(texto, lista)
    nuevas = estado.filtrar_nuevas(args.estado, fecha, coincidencias)
    destinos = args.aviso or ["consola"]

    if "consola" in destinos:
        if not coincidencias:
            print(f"Boletín {fecha}: ninguno de tus {len(lista)} expedientes aparece.")
        elif not nuevas:
            print(f"Boletín {fecha}: {len(coincidencias)} coincidencias ya avisadas antes.")
        else:
            print(avisos.cuerpo(fecha, nuevas, con_alias=True))
            if args.extracto:
                for c in nuevas:
                    print(f"\n--- {c.encontrado}, línea {c.linea}")
                    print(extracto(texto, c.linea))

    codigo = SALIDA_OK
    if nuevas:
        for destino in destinos:
            try:
                if destino == "correo":
                    avisos.por_correo(fecha, nuevas)
                    print("Aviso por correo enviado.", file=sys.stderr)
                elif destino == "issue":
                    url = avisos.por_issue(fecha, nuevas)
                    print(f"Issue abierto: {url}", file=sys.stderr)
            except avisos.AvisoFallido as e:
                print(f"error: {e}", file=sys.stderr)
                codigo = SALIDA_AVISO_FALLIDO
    return codigo


def _validar(args: argparse.Namespace) -> int:
    try:
        lista = cargar_lista(args.expedientes)
    except ListaInvalida as e:
        print(f"error: {e}", file=sys.stderr)
        return SALIDA_ERROR
    print(f"{len(lista)} expedientes leídos:")
    for exp in lista:
        print(f"- {exp.etiqueta()}")
    return SALIDA_OK


def _fuentes() -> int:
    print("Fuentes revisadas (detalle en docs/terminos.md):")
    for f in REVISADAS:
        estado_txt = "activa" if f.activa else "fuera"
        print(f"- {f.clave}: {f.nombre} [{f.semaforo}, {estado_txt}]: {f.motivo}")
    return SALIDA_OK


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.orden == "revisar":
        return _revisar(args)
    if args.orden == "validar":
        return _validar(args)
    return _fuentes()


if __name__ == "__main__":
    raise SystemExit(main())
