"""Directorio de oficinas del SEPE (datos abiertos de la web oficial)."""

from __future__ import annotations

import json
import unicodedata
from importlib import resources
from pathlib import Path
from typing import Iterable

from .models import Office

PROVINCE_BY_CP_PREFIX = {
    "01": "Araba/Alava",
    "02": "Albacete",
    "03": "Alicante/Alacant",
    "04": "Almeria",
    "05": "Avila",
    "06": "Badajoz",
    "07": "Illes Balears",
    "08": "Barcelona",
    "09": "Burgos",
    "10": "Caceres",
    "11": "Cadiz",
    "12": "Castellon/Castello",
    "13": "Ciudad Real",
    "14": "Cordoba",
    "15": "A Coruna/La Coruna",
    "16": "Cuenca",
    "17": "Girona/Gerona",
    "18": "Granada",
    "19": "Guadalajara",
    "20": "Gipuzkoa/Guipuzcoa",
    "21": "Huelva",
    "22": "Huesca",
    "23": "Jaen",
    "24": "Leon",
    "25": "Lleida/Lerida",
    "26": "La Rioja",
    "27": "Lugo",
    "28": "Madrid",
    "29": "Malaga",
    "30": "Murcia",
    "31": "Navarra",
    "32": "Ourense/Orense",
    "33": "Asturias",
    "34": "Palencia",
    "35": "Las Palmas",
    "36": "Pontevedra",
    "37": "Salamanca",
    "38": "Santa Cruz de Tenerife",
    "39": "Cantabria",
    "40": "Segovia",
    "41": "Sevilla",
    "42": "Soria",
    "43": "Tarragona",
    "44": "Teruel",
    "45": "Toledo",
    "46": "Valencia",
    "47": "Valladolid",
    "48": "Bizkaia/Vizcaya",
    "49": "Zamora",
    "50": "Zaragoza",
    "51": "Ceuta",
    "52": "Melilla",
}


def normalize(value: str) -> str:
    """Minúsculas, sin acentos y con separadores simples."""
    value = unicodedata.normalize("NFKD", value or "")
    value = "".join(c for c in value if not unicodedata.combining(c))
    value = value.lower().replace("ñ", "n")
    return " ".join(value.replace("/", " ").replace("-", " ").split())


class OfficeRepository:
    """Carga y consulta el catálogo empaquetado con la aplicación."""

    def __init__(self, path: Path | None = None) -> None:
        self._path = path
        self._offices: list[Office] = []
        self._meta: dict = {}
        self._load()

    def _load(self) -> None:
        if self._path is not None:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
        else:
            data = resources.files("citaprevia.data").joinpath("oficinas_sepe.json")
            raw = json.loads(data.read_text(encoding="utf-8"))
        self._meta = {k: v for k, v in raw.items() if k != "oficinas"}
        self._offices = [Office.from_dict(item) for item in raw.get("oficinas", [])]

    @property
    def meta(self) -> dict:
        return dict(self._meta)

    @property
    def offices(self) -> list[Office]:
        return list(self._offices)

    def provinces(self) -> list[str]:
        return sorted({o.provincia for o in self._offices}, key=normalize)

    def get(self, office_id: str) -> Office | None:
        for office in self._offices:
            if office.id == office_id:
                return office
        return None

    def search(
        self,
        provincia: str = "",
        codigo_postal: str = "",
        texto: str = "",
    ) -> list[Office]:
        cp = (codigo_postal or "").strip()
        province_key = normalize(provincia)
        text_key = normalize(texto)
        results: list[Office] = []

        for office in self._offices:
            if province_key and province_key not in normalize(office.provincia):
                continue

            if cp:
                if office.codigo_postal:
                    if not office.codigo_postal.startswith(cp):
                        continue
                else:
                    expected = PROVINCE_BY_CP_PREFIX.get(cp[:2], "")
                    if not expected or normalize(expected) not in normalize(office.provincia):
                        continue

            if text_key:
                haystack = normalize(
                    " ".join(
                        [
                            office.nombre,
                            office.direccion,
                            office.municipio,
                            office.provincia,
                            office.codigo_postal,
                        ]
                    )
                )
                if text_key not in haystack:
                    continue

            results.append(office)

        return sorted(results, key=lambda o: (normalize(o.provincia), normalize(o.nombre)))


def group_by_province(offices: Iterable[Office]) -> dict[str, list[Office]]:
    grouped: dict[str, list[Office]] = {}
    for office in offices:
        grouped.setdefault(office.provincia, []).append(office)
    return grouped
