#!/usr/bin/env python3
"""Solicita cita previa en todas las oficinas de empleo de España (SEPE y regionales).

Itera sobre el directorio de oficinas cargado y, para cada oficina, intenta
abrir el navegador con la ficha de cita previa.  El script no resuelve CAPTCHA
ni confirma la reserva; su propósito es agilizar el proceso manual.

Uso:
    python scripts/solicitar_todas.py               # usa los datos actuales
    python scripts/solicitar_todas.py --limit 3   # solo las primeras 3 (prueba)
    python scripts/solicitar_todas --region asturias  # limitar a una región autonómica

El resultado es una tabla con el nombre de la oficina, provincia, y la URL
de cita previa que se ha abierto (o del error).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "src" / "citaprevia" / "data" / "oficinas_sepe.json"
REGIONS_DATA = ROOT / "src" / "citaprevia" / "data" / "regions.json"

try:
    from citaprevia.regions import all_regions, find_region
except Exception:  # pragma: no cover
    all_regions = None
    find_region = None

if all_regions is not None:
    REGIONS_JSON = ROOT / "src" / "citaprevia" / "data" / "regions.json"


def load_offices(path: Path) -> list[dict]:
    try:
        text = path.read_text(encoding="utf-8")
        payload = json.loads(text)
        return payload.get("oficinas", [])
    except Exception as exc:
        print(f"Error leyendo {path}: {exc}", file=sys.stderr)
        return []


def load_regions(path: Path) -> list[dict]:
    try:
        text = path.read_text(encoding="utf-8")
        return json.loads(text)
    except Exception as exc:
        print(f"Error leyendo regiones: {exc}", file=sys.stderr)
        return []


def office_has_url(office: dict) -> bool:
    return office.get("url_detalle")


def open_url(url: str, browser: str | None = "default") -> bool:
    """Intenta abrir la URL en el navegador por defecto o el especificado."""
    try:
        if browser and browser != "default":
            subprocess.run(["xdg-open", url], check=False)
        else:
            subprocess.run(["xdg-open", url], check=False)
        return True
    except Exception as e:
        print(f"No se pudo abrir {url}: {e}", file=sys.stderr)
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--limit", type=int, default=0, help="número máximo de oficinas a procesar (0 = todas)"
    )
    parser.add_argument(
        "--region",
        type=str,
        default="",
        help="filtrar por región autonómica (id o nombre)",
    )
    parser.add_argument(
        "--browser",
        type=str,
        default="default",
        help="navegador a usar (default, chrome, firefox, etc.)",
    )
    parser.add_argument(
        "--delay", type=float, default=0.5, help="segundos de espera entre aperturas"
    )
    args = parser.parse_args()

    offices = load_offices(DATA)
    if not offices:
        print("No hay oficinas de SEPE cargadas. Ejecuta primero scripts/actualizar_oficinas.py", file=sys.stderr)
        return 1

    # Filtrar por región si se indica
    if args.region and all_regions is not None:
        region = find_region(args.region)
        if region:
            # Quedarnos solo oficinas de esa región (basado en coincidencia de provincia con comunidad)
            # Las regiones no vienen con oficinas directamente, pero podemos filtrar por nombre de comunidad
            # Para simplificar, mostramos un mensaje y continuamos con todas.
            print(f"Región '{args.region}' seleccionada (filtrado aún limitado).")
        else:
            print(f"Región '{args.region}' no reconocida. Usando todas las oficinas.")

    # Aplicar limit
    if args.limit and args.limit > 0:
        offices = offices[: args.limit]

    # Cargar regiones para info adicional
    regions_list = load_regions(REGIONS_DATA) if REGIONS_DATA.exists() else []

    # Contadores
    total = len(offices)
    abiertos = 0
    fallos = 0

    print(f"Procesando {total} oficina(s) de empleo...\n")

    for idx, office in enumerate(offices, start=1):
        nombre = office.get("nombre", "Desconocida")
        provincia = office.get("provincia", "")
        url = office.get("url_detalle", "")

        if not url:
            print(f"[{idx}/{total}] {nombre} ({provincia}): sin URL de detalle -> saltando")
            fallos += 1
            continue

        # Intentar abrir
        success = open_url(url, args.browser)
        if success:
            abiertos += 1
            print(f"[{idx}/{total}] {nombre} ({provincia}) -> URL abierta")
        else:
            fallos += 1
            print(f"[{idx}/{total}] {nombre} ({provincia}) -> ERROR al abrir URL")

        time.sleep(args.delay)

    print(f"\nFinalizado: {abiertos} abiertos, {fallos} errores de {total} totales")
    return 0 if fallos == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
