#!/usr/bin/env python3
"""Actualiza el directorio de oficinas del SEPE desde la web oficial.

Uso:
    python scripts/actualizar_oficinas.py            # descarga las 52 provincias
    python scripts/actualizar_oficinas.py --limit 2  # solo para pruebas

El resultado se guarda en src/citaprevia/data/oficinas_sepe.json y se incrusta
también en la versión .NET durante la compilación.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

BASE = "https://www.sepe.es"
INDEX_URL = (
    BASE
    + "/HomeSepe/que-es-el-sepe/que-es-el-sepe-conocenos/Red-de-oficinas.html"
)
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "src" / "citaprevia" / "data" / "oficinas_sepe.json"

PROVINCE_LINK_RE = re.compile(
    r'href="(/HomeSepe/que-es-el-sepe/Red-de-oficinas/ResultadosBusqueda\.html[^"]*)"'
)
TITLE_RE = re.compile(r"<h3>\s*Provincia de\s*(.*?)\s*</h3>", re.I | re.S)
PROVINCIAL_RE = re.compile(
    r'<div class=datos-oficina>.*?'
    r'<dt class="nombre-oficina">.*?<a href="([^"]+)"[^>]*>(.*?)</a>.*?'
    r'<dd class="direccion-oficina">(.*?)</dd>.*?'
    r'<dd class="codigoPostal-oficina">(.*?)</dd>',
    re.I | re.S,
)
ROW_RE = re.compile(r"<tr>(.*?)</tr>", re.I | re.S)
NAME_RE = re.compile(r'<a href="([^"]+)"[^>]*>(.*?)</a>', re.I | re.S)
ADDRESS_RE = re.compile(
    r'<a href="[^"]+"[^>]*>.*?</i>\s*(.*?)</a>', re.I | re.S
)


def clean(value: str) -> str:
    value = re.sub(r"<[^>]+>", " ", value)
    value = html.unescape(value)
    return re.sub(r"\s+", " ", value).strip()


def slug(value: str) -> str:
    value = unicodedata.normalize("NFKD", value)
    value = "".join(c for c in value if not unicodedata.combining(c))
    value = value.lower().replace("ñ", "n")
    return re.sub(r"[^a-z0-9]+", "-", value).strip("-")


def fetch(url: str, tries: int = 3) -> str:
    last_error: Exception | None = None
    for attempt in range(1, tries + 1):
        try:
            request = urllib.request.Request(
                url, headers={"User-Agent": USER_AGENT, "Accept-Language": "es-ES,es"}
            )
            with urllib.request.urlopen(request, timeout=45) as response:
                charset = response.headers.get_content_charset() or "utf-8"
                return response.read().decode(charset, errors="replace")
        except Exception as exc:  # noqa: BLE001 - reintentamos cualquier fallo de red
            last_error = exc
            time.sleep(attempt * 1.5)
    raise RuntimeError(f"No se pudo descargar {url}: {last_error}")


def extract_province_links(index_html: str) -> list[tuple[str, str]]:
    seen: set[str] = set()
    links: list[tuple[str, str]] = []
    for match in PROVINCE_LINK_RE.finditer(index_html):
        path = html.unescape(match.group(1))
        if path in seen:
            continue
        seen.add(path)
        query = urllib.parse.parse_qs(urllib.parse.urlsplit(path).query)
        name = query.get("provinciaNombre", ["Desconocida"])[0]
        links.append((name, urllib.parse.quote(BASE + path, safe=":/?&=#%+")))
    return sorted(links, key=lambda item: item[0].lower())


def parse_province(province: str, page: str, source: str) -> list[dict]:
    title_match = TITLE_RE.search(page)
    province = clean(title_match.group(1)) if title_match else province
    province = province.title()
    offices: list[dict] = []

    provincial = PROVINCIAL_RE.search(page)
    if provincial:
        detail_url, name, address, postal = provincial.groups()
        postal = clean(postal)
        cp, _, municipality = postal.partition(" - ")
        offices.append(
            {
                "id": "sepe-" + detail_url.rsplit("=", 1)[-1],
                "nombre": clean(name),
                "direccion": clean(address),
                "codigo_postal": cp.strip(),
                "municipio": municipality.strip(),
                "provincia": province,
                "tipo": "direccion-provincial",
                "url_detalle": urllib.parse.urljoin(BASE, html.unescape(detail_url)),
                "fuente": source,
            }
        )

    # Las filas de la tabla contienen las oficinas de empleo de la provincia.
    for row in ROW_RE.findall(page):
        name_match = NAME_RE.search(row)
        address_match = ADDRESS_RE.search(row)
        if not name_match or not address_match:
            continue
        href, raw_name = name_match.groups()
        name = clean(raw_name)
        address = clean(address_match.group(1))
        if not name or name.lower().startswith("oficinas de empleo"):
            continue
        offices.append(
            {
                "id": "sepe-" + href.rsplit("=", 1)[-1],
                "nombre": name,
                "direccion": address,
                "codigo_postal": "",
                "municipio": "",
                "provincia": province,
                "tipo": "oficina-empleo",
                "url_detalle": urllib.parse.urljoin(BASE, html.unescape(href)),
                "fuente": source,
            }
        )
    return offices


CP_RE = re.compile(
    r"C[oó]digo postal:\s*</div>\s*<div[^>]*>\s*(\d{5})", re.I | re.S
)
PHONE_RE = re.compile(r"Tel[eé]fono:\s*</div>\s*<div[^>]*>\s*([^<]+)", re.I | re.S)


def enrich_office(office: dict) -> None:
    """Completa CP y teléfono desde la ficha oficial de la oficina."""
    if office.get("codigo_postal") and office.get("telefono"):
        return
    page = fetch(office["url_detalle"])
    if not office.get("codigo_postal"):
        match = CP_RE.search(page)
        if match:
            office["codigo_postal"] = match.group(1)
    match = PHONE_RE.search(page)
    if match:
        office["telefono"] = clean(match.group(1))


def deduplicate(offices: Iterable[dict]) -> list[dict]:
    result: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for office in offices:
        key = (office["id"], office["nombre"])
        if key in seen:
            continue
        seen.add(key)
        result.append(office)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=0, help="limitar provincias")
    parser.add_argument("--delay", type=float, default=0.8, help="segundos entre peticiones")
    parser.add_argument(
        "--detalles",
        action="store_true",
        help="visitar cada ficha para completar código postal y teléfono",
    )
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()

    index = fetch(INDEX_URL)
    links = extract_province_links(index)
    if args.limit:
        links = links[: args.limit]
    if not links:
        print("No se encontraron provincias en la página del SEPE", file=sys.stderr)
        return 1

    all_offices: list[dict] = []
    for number, (province, url) in enumerate(links, start=1):
        print(f"[{number:02d}/{len(links):02d}] {province} ...", flush=True)
        page = fetch(url)
        all_offices.extend(parse_province(province, page, url))
        time.sleep(args.delay)

    all_offices = deduplicate(all_offices)
    if args.detalles:
        pending = [o for o in all_offices if not o.get("codigo_postal")]
        for number, office in enumerate(pending, start=1):
            if number % 25 == 0:
                print(f"    detalle {number}/{len(pending)} ...", flush=True)
            enrich_office(office)
            time.sleep(args.delay)
    payload = {
        "generado_en": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "fuente": INDEX_URL,
        "total": len(all_offices),
        "oficinas": all_offices,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    provinces = len({o["provincia"] for o in all_offices})
    print(f"OK: {len(all_offices)} oficinas de {provinces} provincias -> {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
