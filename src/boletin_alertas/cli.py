"""Línea de comandos: ``boletin-alertas``."""

from __future__ import annotations

import argparse
import os
import sys
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from . import __version__, avisos, estado, lector
from .buscar import buscar, extracto
from .expedientes import ENV_EXPEDIENTES, Expediente, ListaInvalida, cargar_lista
from .fuentes import REVISADAS, cdmx, scjn
from .fuentes.base import Documento, FuenteNoDisponible
from .lector import BoletinNoLegible, PdfRestringido, leer_boletin

ZONA = ZoneInfo("America/Mexico_City")

SALIDA_OK = 0
SALIDA_ERROR = 2
SALIDA_PDF_RESTRINGIDO = 3
SALIDA_AVISO_FALLIDO = 4


def _hoy() -> date:
    return datetime.now(ZONA).date()


def _fecha(valor: str) -> date:
    try:
        return datetime.strptime(valor, "%Y-%m-%d").date()
    except ValueError as e:
        raise argparse.ArgumentTypeError("usa el formato AAAA-MM-DD") from e


def _opciones_de_aviso(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "--aviso",
        action="append",
        choices=["consola", "correo", "issue"],
        help="dónde avisar; se puede repetir (por omisión: consola)",
    )
    p.add_argument(
        "--estado",
        type=Path,
        default=None,
        help="archivo para no repetir avisos (guarda sólo huellas SHA-256)",
    )


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="boletin-alertas",
        description=(
            "Busca tus expedientes en publicaciones judiciales y te avisa. No sustituye la "
            "revisión del boletín oficial; la notificación válida es la que hace el tribunal."
        ),
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="orden", required=True)

    r = sub.add_parser("revisar", help="busca tus expedientes en una lista o boletín")
    origen = r.add_mutually_exclusive_group(required=True)
    origen.add_argument(
        "--boletin",
        help="ruta a un PDF o texto, '-' para entrada estándar, o una URL https",
    )
    origen.add_argument(
        "--fuente",
        choices=["scjn"],
        help="fuente oficial aprobada: scjn (listas oficiales del Pleno de la SCJN)",
    )
    r.add_argument(
        "--expedientes",
        help=f"archivo TOML con tu lista (si falta, se lee la variable {ENV_EXPEDIENTES})",
    )
    r.add_argument(
        "--fecha",
        type=_fecha,
        default=None,
        help="AAAA-MM-DD: fecha del boletín (--boletin) o de la sesión (--fuente scjn)",
    )
    r.add_argument(
        "--dias",
        type=int,
        default=7,
        help="con --fuente y sin --fecha: listas publicadas en los últimos N días (7)",
    )
    _opciones_de_aviso(r)
    r.add_argument(
        "--extracto",
        action="store_true",
        help="muestra en consola las líneas donde aparece cada expediente",
    )

    pub = sub.add_parser("publicado", help="avisa cuando sale un boletín que no se puede leer")
    pub.add_argument("--fuente", choices=["cdmx"], required=True)
    pub.add_argument("--fecha", type=_fecha, default=None, help="AAAA-MM-DD (por omisión, hoy)")
    pub.add_argument(
        "--expedientes",
        help="opcional: tu lista, para recordarte qué revisar a mano",
    )
    _opciones_de_aviso(pub)

    v = sub.add_parser("validar", help="revisa que tu lista de expedientes se lea bien")
    v.add_argument("--expedientes", help=f"archivo TOML (o variable {ENV_EXPEDIENTES})")

    sub.add_parser("fuentes", help="muestra las fuentes revisadas y qué se hace con cada una")
    return p


def _documentos(args: argparse.Namespace, hoy: date) -> list[Documento]:
    if args.boletin:
        texto = leer_boletin(args.boletin)
        url = args.boletin if args.boletin.startswith("https://") else ""
        fecha = (args.fecha or hoy).isoformat()
        return [Documento("archivo", "Boletín", fecha, url, texto)]
    return scjn.documentos(lector.descargar, fecha_sesion=args.fecha, hoy=hoy, dias=args.dias)


def _enviar(destinos: list[str], asunto: str, texto_correo: str, texto_issue: str) -> int:
    codigo = SALIDA_OK
    for destino in destinos:
        try:
            if destino == "correo":
                avisos.enviar_correo(asunto, texto_correo)
                print("Aviso por correo enviado.", file=sys.stderr)
            elif destino == "issue":
                url = avisos.abrir_issue(asunto, texto_issue)
                print(f"Issue abierto: {url}", file=sys.stderr)
        except avisos.AvisoFallido as e:
            print(f"error: {e}", file=sys.stderr)
            codigo = SALIDA_AVISO_FALLIDO
    return codigo


def _revisar(args: argparse.Namespace) -> int:
    hoy = _hoy()
    try:
        lista = cargar_lista(args.expedientes)
    except ListaInvalida as e:
        print(f"error: {e}", file=sys.stderr)
        return SALIDA_ERROR
    try:
        docs = _documentos(args, hoy)
    except PdfRestringido as e:
        print(f"alto: {e}", file=sys.stderr)
        return SALIDA_PDF_RESTRINGIDO
    except (BoletinNoLegible, FuenteNoDisponible) as e:
        print(f"error: {e}", file=sys.stderr)
        return SALIDA_ERROR

    destinos = args.aviso or ["consola"]
    if not docs:
        if "consola" in destinos:
            cuando = (
                f"de la sesión {args.fecha}" if args.fecha else f"de los últimos {args.dias} días"
            )
            print(f"SCJN: no hay listas oficiales {cuando}.")
        return SALIDA_OK

    codigo = SALIDA_OK
    consultado = hoy.isoformat()
    for doc in docs:
        coincidencias = buscar(doc.texto, lista, organo_fijo=doc.organo)
        huellas = [
            estado.huella(
                doc.fuente, doc.fecha, doc.url, str(c.encontrado), c.organo or "", str(c.linea)
            )
            for c in coincidencias
        ]
        mascara = estado.son_nuevas(args.estado, huellas)
        nuevas = [c for c, nueva in zip(coincidencias, mascara, strict=True) if nueva]
        url = doc.url or None
        if "consola" in destinos:
            if not coincidencias:
                print(f"{doc.encabezado}: ninguno de tus {len(lista)} expedientes aparece.")
            elif not nuevas:
                print(f"{doc.encabezado}: {len(coincidencias)} coincidencias ya avisadas antes.")
            else:
                print(
                    avisos.cuerpo(
                        doc.encabezado, nuevas, con_alias=True, url=url, consultado=consultado
                    )
                )
                if args.extracto:
                    for c in nuevas:
                        print(f"\n--- {c.encontrado}, línea {c.linea}")
                        print(extracto(doc.texto, c.linea))
        if nuevas:
            resultado = _enviar(
                destinos,
                avisos.titulo(doc.encabezado, nuevas),
                avisos.cuerpo(
                    doc.encabezado, nuevas, con_alias=True, url=url, consultado=consultado
                ),
                avisos.cuerpo(
                    doc.encabezado, nuevas, con_alias=False, url=url, consultado=consultado
                ),
            )
            codigo = max(codigo, resultado)
    return codigo


def _lista_opcional(ruta: str | None) -> list[Expediente]:
    if ruta is None and not os.environ.get(ENV_EXPEDIENTES):
        return []
    return cargar_lista(ruta)


def _publicado(args: argparse.Namespace) -> int:
    dia = args.fecha or _hoy()
    try:
        lista = _lista_opcional(args.expedientes)
    except ListaInvalida as e:
        print(f"error: {e}", file=sys.stderr)
        return SALIDA_ERROR
    try:
        pub = cdmx.publicacion_del_dia(lector.descargar, dia)
    except (BoletinNoLegible, FuenteNoDisponible) as e:
        print(f"error: {e}", file=sys.stderr)
        return SALIDA_ERROR

    destinos = args.aviso or ["consola"]
    if pub is None:
        if "consola" in destinos:
            print(f"Aún no aparece el {cdmx.DESCRIPCION} del {dia.isoformat()}.")
        return SALIDA_OK
    fecha = pub.fecha.isoformat()
    (nueva,) = estado.son_nuevas(args.estado, [estado.huella("cdmx-publicado", fecha)])
    if not nueva:
        if "consola" in destinos:
            print(f"Ya se avisó del {cdmx.DESCRIPCION} del {fecha}.")
        return SALIDA_OK
    asunto = avisos.titulo_publicacion(cdmx.DESCRIPCION, fecha)
    con_alias = avisos.cuerpo_publicacion(cdmx.DESCRIPCION, fecha, pub.url, lista, con_alias=True)
    sin_alias = avisos.cuerpo_publicacion(cdmx.DESCRIPCION, fecha, pub.url, lista, con_alias=False)
    if "consola" in destinos:
        print(con_alias)
    return _enviar(destinos, asunto, con_alias, sin_alias)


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
        print(f"- {f.clave} [{f.semaforo}]: {f.nombre}")
        print(f"    uso: {f.uso}")
        print(f"    por qué: {f.motivo}")
    return SALIDA_OK


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.orden == "revisar":
        return _revisar(args)
    if args.orden == "publicado":
        return _publicado(args)
    if args.orden == "validar":
        return _validar(args)
    return _fuentes()


if __name__ == "__main__":
    raise SystemExit(main())
