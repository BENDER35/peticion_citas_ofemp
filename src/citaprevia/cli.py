"""Interfaz de línea de comandos de CitaPrevia ES."""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import sys
import urllib.request
import webbrowser
from pathlib import Path

from . import __version__
from .browser import SEPE_URL, BrowserError, NoAvailability
from .config import (
    default_profile_path,
    ensure_utf8_console,
    load_profile,
    profile_errors,
    save_profile,
)
from .models import Profile
from .offices import OfficeRepository
from .regions import all_regions, find_region
from .validators import (
    document_kind,
    is_valid_postal_code,
    mask_document,
    normalize_document,
    normalize_phone,
)

DESCRIPTION = """\
CitaPrevia ES: asistente libre para pedir cita en las oficinas de empleo.

- Descubre todas las oficinas del SEPE y los portales autonómicos.
- Rellena el formulario oficial del SEPE en un navegador visible.
- Nunca resuelve CAPTCHA, nunca verifica SMS y nunca confirma por ti.
"""


def _print_table(headers: list[str], rows: list[list[str]]) -> None:
    widths = [len(h) for h in headers]
    for row in rows:
        for index, value in enumerate(row):
            widths[index] = min(max(widths[index], len(value)), 60)
    line = "  ".join(h.ljust(widths[i]) for i, h in enumerate(headers))
    print(line)
    print("  ".join("-" * widths[i] for i in range(len(headers))))
    for row in rows:
        cells = []
        for index, value in enumerate(row):
            value = value.replace("\n", " ")
            if len(value) > widths[index]:
                value = value[: max(0, widths[index] - 1)] + "…"
            cells.append(value.ljust(widths[index]))
        print("  ".join(cells))


def cmd_oficinas(args: argparse.Namespace) -> int:
    repo = OfficeRepository()
    offices = repo.search(
        provincia=args.provincia or "",
        codigo_postal=args.cp or "",
        texto=args.texto or "",
    )
    if args.limite:
        offices = offices[: args.limite]
    if args.json:
        print(
            json.dumps(
                {
                    "total": len(offices),
                    "meta": repo.meta,
                    "oficinas": [o.to_dict() for o in offices],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    if not offices:
        print("No se encontraron oficinas con esos filtros.", file=sys.stderr)
        print(f"Provincias disponibles: {', '.join(repo.provinces())}", file=sys.stderr)
        return 1

    print(f"{len(offices)} oficina(s) encontradas.")
    current = None
    for office in offices:
        if office.provincia != current:
            current = office.provincia
            print(f"\n{current}")
        place = ", ".join(x for x in [office.municipio, office.codigo_postal] if x)
        details = " | ".join(x for x in [office.direccion, place, office.telefono] if x)
        print(f"  - {office.nombre}")
        if details:
            print(f"      {details}")
        if office.url_detalle:
            print(f"      {office.url_detalle}")
    return 0


def cmd_regiones(args: argparse.Namespace) -> int:
    regions = all_regions()
    if args.json:
        print(
            json.dumps(
                [region.__dict__ for region in regions], ensure_ascii=False, indent=2
            )
        )
        return 0
    rows = []
    for region in regions:
        rows.append(
            [
                region.nombre,
                {"directa": "cita directa", "portal": "portal", "sepe": "SEPE"}[
                    region.cobertura
                ],
                region.url_preferida,
            ]
        )
    _print_table(["Comunidad", "Cobertura", "Enlace oficial"], rows)
    print(
        "\nNota: los portales autonómicos cambian. Si un enlace falla, abre el "
        "portal principal y busca «cita previa»."
    )
    return 0


def cmd_perfil(args: argparse.Namespace) -> int:
    path = Path(args.ruta).expanduser() if args.ruta else default_profile_path()
    if args.crear:
        current = Profile()
        if path.exists():
            try:
                current = load_profile(path)
                print(f"Editando el perfil existente: {path}")
            except (ValueError, json.JSONDecodeError):
                print("El perfil existente no es válido; se creará uno nuevo.")
        print("Datos para la cita (puedes dejar en blanco lo opcional).")
        fields = [
            ("nombre", "Nombre"),
            ("apellidos", "Apellidos"),
            ("dni", "DNI/NIE"),
            ("telefono", "Teléfono"),
            ("email", "Correo electrónico"),
            ("provincia", "Provincia"),
            ("codigo_postal", "Código postal"),
            ("servicio", "Trámite preferido (texto libre)"),
            ("oficina_preferida", "Oficina preferida (texto libre)"),
            ("observaciones", "Comentarios para el formulario"),
        ]
        values = current.to_dict()
        for key, label in fields:
            default = str(values.get(key, ""))
            hint = f" [{default}]" if default else ""
            answer = input(f"{label}{hint}: ").strip()
            values[key] = answer or default
        profile = Profile.from_dict(values)
        errors = profile_errors(profile)
        if errors:
            print("\nRevisa estos puntos:")
            for error in errors:
                print(f"  - {error}")
            if input("¿Guardar de todos modos? [s/N]: ").strip().lower() not in {
                "s",
                "si",
                "sí",
                "y",
            }:
                return 1
        saved = save_profile(profile, path)
        print(f"Perfil guardado en {saved}")
        print("Permisos: solo tu usuario debería poder leerlo.")
        return 0

    try:
        profile = load_profile(path)
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    if args.validar:
        errors = profile_errors(profile)
        if errors:
            for error in errors:
                print(f"  - {error}", file=sys.stderr)
            return 1
        print("Perfil válido.")
        return 0
    data = profile.redacted()
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(f"Perfil: {path}")
        for key, value in data.items():
            print(f"  {key}: {value}")
        print("\nLos datos sensibles se muestran enmascarados.")
    return 0


def cmd_solicitar(args: argparse.Namespace) -> int:
    path = Path(args.perfil).expanduser() if args.perfil else default_profile_path()
    try:
        profile = load_profile(path)
    except FileNotFoundError:
        print(
            f"No existe el perfil {path}.\n"
            "Créalo primero con: citaprevia perfil --crear",
            file=sys.stderr,
        )
        return 1
    except (ValueError, json.JSONDecodeError) as exc:
        print(f"El perfil no es válido: {exc}", file=sys.stderr)
        return 1

    if args.cp:
        if not is_valid_postal_code(args.cp):
            print("El código postal indicado no es válido.", file=sys.stderr)
            return 1
        profile.codigo_postal = args.cp
    if args.servicio:
        profile.servicio = args.servicio
    if args.oficina:
        profile.oficina_preferida = args.oficina
    if args.nombre:
        profile.nombre = args.nombre
    if args.apellidos:
        profile.apellidos = args.apellidos
    if args.dni:
        profile.dni = normalize_document(args.dni)
    if args.telefono:
        profile.telefono = normalize_phone(args.telefono)
    if args.email:
        profile.email = args.email

    if not profile.codigo_postal:
        print(
            "Falta el código postal. Añádelo al perfil o usa --cp 28001.",
            file=sys.stderr,
        )
        return 1
    if not is_valid_postal_code(profile.codigo_postal):
        print("El código postal del perfil no es válido.", file=sys.stderr)
        return 1

    errors = profile_errors(profile)
    if errors:
        print("El perfil tiene errores:", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 1

    if args.sin_cabecera and not args.simulacro:
        print(
            "El modo sin cabecera no permite resolver el CAPTCHA ni el SMS.\n"
            "Úsalo solo junto con --simulacro.",
            file=sys.stderr,
        )
        return 1

    kind = document_kind(profile.dni)
    print("Resumen de la solicitud asistida")
    print(f"  Persona:      {profile.nombre} {profile.apellidos}")
    print(f"  Documento:    {kind} {mask_document(profile.dni)}")
    print(f"  Teléfono:     {profile.telefono}")
    print(f"  Correo:       {profile.email}")
    print(f"  Código postal:{profile.codigo_postal}")
    if profile.servicio:
        print(f"  Trámite:      {profile.servicio}")
    if profile.oficina_preferida:
        print(f"  Oficina:      {profile.oficina_preferida}")
    print("\nLa herramienta NO resuelve CAPTCHA, NO lee SMS y NO confirma la cita.")
    print("Esas comprobaciones las harás tú en el navegador.")

    if not args.si:
        if not sys.stdin.isatty():
            print(
                "\nEntorno no interactivo: añade --si para confirmar la apertura.",
                file=sys.stderr,
            )
            return 1
        answer = input("\n¿Abrir el navegador y continuar? [s/N]: ").strip().lower()
        if answer not in {"s", "si", "sí", "y"}:
            print("Cancelado.")
            return 0

    from .providers import sepe

    try:
        result = sepe.run(
            profile,
            headless=args.sin_cabecera,
            channel_browser=args.navegador,
            service=args.servicio or "",
            office=args.oficina or "",
            dry_run=args.simulacro,
        )
    except NoAvailability as exc:
        print(f"\nSin huecos disponibles: {exc}", file=sys.stderr)
        print(
            "Prueba otro trámite (--servicio), otro código postal (--cp) u otra "
            "oficina (--oficina).",
            file=sys.stderr,
        )
        return 3
    except BrowserError as exc:
        print(f"\nError del navegador: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\nCancelado por la persona usuaria.", file=sys.stderr)
        return 130

    print("\nResultado")
    print(f"  Oficina:  {result.office}")
    print(f"  Trámite:  {' > '.join(result.services)}")
    print(f"  Hueco:    {result.selected_slot or result.first_slot}")
    if result.form_filled:
        print("  Formulario rellenado. Falta que TÚ resuelvas el CAPTCHA y confirmes.")
    if result.receipt:
        print("  Justificante detectado en pantalla.")
    return 0


def cmd_abrir(args: argparse.Namespace) -> int:
    if args.sepe:
        url = SEPE_URL
        label = "SEPE"
    else:
        if not args.region:
            print("Indica --region ID o --sepe.", file=sys.stderr)
            return 1
        region = find_region(args.region)
        if not region:
            print(f"No conozco la región «{args.region}».", file=sys.stderr)
            print("Usa `citaprevia regiones` para ver los identificadores.")
            return 1
        url = region.url_preferida
        label = region.nombre
    print(f"Abriendo {label}: {url}")
    if not webbrowser.open(url):
        print("No se pudo abrir el navegador. Copia la URL manualmente.")
        return 1
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    ok = True
    print(f"CitaPrevia ES {__version__}")
    print(f"Python: {platform.python_version()} ({platform.system()})")
    if sys.version_info < (3, 10):
        print("  ERROR: se requiere Python 3.10 o superior.")
        ok = False
    else:
        print("  OK: versión de Python compatible.")

    try:
        repo = OfficeRepository()
        print(f"  OK: {len(repo.offices)} oficinas del SEPE cargadas.")
        print(f"  Datos actualizados: {repo.meta.get('generado_en', 'desconocido')}")
    except Exception as exc:  # noqa: BLE001
        print(f"  ERROR: no se pudieron cargar las oficinas: {exc}")
        ok = False

    try:
        import playwright  # noqa: F401

        print("  OK: Playwright instalado.")
    except ImportError:
        print("  AVISO: Playwright no está instalado (solo necesario para solicitar).")
        print("         pip install -r requirements.txt && playwright install chromium")

    browser = None
    for candidate in ("google-chrome", "google-chrome-stable", "chromium", "msedge"):
        if shutil.which(candidate):
            browser = candidate
            break
    if browser:
        print(f"  OK: navegador encontrado: {browser}")
    else:
        print("  AVISO: no se encontró Chrome/Edge en PATH.")

    try:
        request = urllib.request.Request(
            SEPE_URL,
            headers={"User-Agent": "CitaPrevia-ES/1.0 (comprobación)"},
        )
        with urllib.request.urlopen(request, timeout=20) as response:
            print(f"  OK: SEPE responde HTTP {response.status}.")
    except Exception as exc:  # noqa: BLE001
        print(f"  AVISO: no se pudo conectar con el SEPE: {exc}")
        ok = False

    docs = [
        Path("README.md"),
        Path("docs/guia-didactica.es.md"),
        Path("docs/guia-didactica.en.md"),
        Path("docs/guia-didactica.ast.md"),
    ]
    missing = [str(path) for path in docs if not path.exists()]
    if missing:
        print(f"  AVISO: faltan documentos: {', '.join(missing)}")
    else:
        print("  OK: documentación en español, inglés y bable presente.")

    print("\nDiagnóstico:", "correcto" if ok else "revisa los avisos")
    return 0 if ok else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="citaprevia",
        description=DESCRIPTION,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--version", action="version", version=f"citaprevia {__version__}"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    p = subparsers.add_parser("oficinas", help="buscar oficinas del SEPE")
    p.add_argument("--provincia", help="filtrar por provincia")
    p.add_argument("--cp", help="código postal (5 dígitos)")
    p.add_argument("--texto", help="buscar en nombre o dirección")
    p.add_argument("--limite", type=int, default=0, help="máximo de resultados")
    p.add_argument("--json", action="store_true", help="salida JSON")
    p.set_defaults(func=cmd_oficinas)

    p = subparsers.add_parser("regiones", help="ver servicios autonómicos")
    p.add_argument("--json", action="store_true", help="salida JSON")
    p.set_defaults(func=cmd_regiones)

    p = subparsers.add_parser("perfil", help="crear o revisar el perfil local")
    p.add_argument("--ruta", help="ruta alternativa del perfil")
    p.add_argument("--crear", action="store_true", help="crear o editar el perfil")
    p.add_argument("--mostrar", action="store_true", help="mostrar el perfil enmascarado")
    p.add_argument("--validar", action="store_true", help="validar el perfil")
    p.add_argument("--json", action="store_true", help="salida JSON")
    p.set_defaults(func=cmd_perfil)

    p = subparsers.add_parser("solicitar", help="asistente para pedir cita en el SEPE")
    p.add_argument("--perfil", help="ruta del perfil JSON")
    p.add_argument("--cp", help="sobrescribir el código postal")
    p.add_argument("--servicio", help="texto del trámite que prefieres")
    p.add_argument("--oficina", help="nombre parcial de la oficina preferida")
    p.add_argument("--nombre", help="sobrescribir el nombre")
    p.add_argument("--apellidos", help="sobrescribir los apellidos")
    p.add_argument("--dni", help="sobrescribir el DNI/NIE")
    p.add_argument("--telefono", help="sobrescribir el teléfono")
    p.add_argument("--email", help="sobrescribir el correo")
    p.add_argument(
        "--navegador",
        default="auto",
        choices=["auto", "chrome", "msedge", "chromium"],
        help="navegador a usar",
    )
    p.add_argument(
        "--sin-cabecera",
        action="store_true",
        help="sin ventana (solo para --simulacro)",
    )
    p.add_argument(
        "--simulacro",
        action="store_true",
        help="comprobar disponibilidad sin rellenar datos ni reservar",
    )
    p.add_argument("--si", action="store_true", help="no pedir confirmación previa")
    p.set_defaults(func=cmd_solicitar)

    p = subparsers.add_parser("abrir", help="abrir un portal oficial")
    p.add_argument("--region", help="id o nombre de la comunidad")
    p.add_argument("--sepe", action="store_true", help="abrir la app del SEPE")
    p.set_defaults(func=cmd_abrir)

    p = subparsers.add_parser("doctor", help="comprobar instalación y conectividad")
    p.set_defaults(func=cmd_doctor)

    return parser


def main(argv: list[str] | None = None) -> int:
    ensure_utf8_console()
    parser = build_parser()
    args = parser.parse_args(argv)
    if getattr(args, "command", "") == "perfil" and not any(
        [args.crear, args.validar, args.mostrar, args.json]
    ):
        args.mostrar = True
    try:
        return int(args.func(args))
    except BrokenPipeError:
        return 0
    except KeyboardInterrupt:
        print("\nCancelado.", file=sys.stderr)
        return 130


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
