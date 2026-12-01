"""Directorio de servicios públicos de empleo de las comunidades autónomas.

Las URL se comprobaron el 2026-12-01. Los portales cambian con frecuencia:
si una dirección deja de funcionar, abre el portal principal y busca
«cita previa». La columna ``cobertura`` indica el nivel de ayuda real:

- ``directa``: enlace de cita previa verificado.
- ``portal``: portal oficial; la cita previa se solicita desde él.
- ``sepe``: la cita se pide en la aplicación del SEPE.
"""

from __future__ import annotations

import unicodedata

from .models import Region

VERIFIED_ON = "2026-12-01"

REGIONS: tuple[Region, ...] = (
    Region(
        id="andalucia",
        nombre="Andalucía",
        portal="https://www.juntadeandalucia.es/servicioandaluzdeempleo/",
        cita_previa="https://www.juntadeandalucia.es/servicioandaluzdeempleo/web/websae/portal/es/ciudadania/citaPrevia/",
        cobertura="directa",
        nota="Servicio Andaluz de Empleo (SAE).",
        comprobado_en=VERIFIED_ON,
    ),
    Region(
        id="aragon",
        nombre="Aragón",
        portal="https://www.aragon.es/temas/empleo-empresa-entidades",
        cita_previa="",
        cobertura="portal",
        nota="Instituto Aragonés de Empleo (INAEM). Busca «cita previa INAEM» en el portal.",
        comprobado_en=VERIFIED_ON,
    ),
    Region(
        id="asturias",
        nombre="Asturias",
        portal="https://www.asturias.es/temas/empleo",
        cita_previa="",
        cobertura="portal",
        nota="Servicio Público de Empleo del Principado de Asturias. También trabajastur.es.",
        comprobado_en=VERIFIED_ON,
    ),
    Region(
        id="baleares",
        nombre="Illes Balears",
        portal="https://soib.es/",
        cita_previa="https://soib.es/citaprevia/",
        cobertura="directa",
        nota="Servei d'Ocupació de les Illes Balears (SOIB).",
        comprobado_en=VERIFIED_ON,
    ),
    Region(
        id="canarias",
        nombre="Canarias",
        portal="https://www.gobiernodecanarias.org/empleo/sce/",
        cita_previa="",
        cobertura="portal",
        nota="Servicio Canario de Empleo (SCE). Algunos trámites usan la app del SEPE.",
        comprobado_en=VERIFIED_ON,
    ),
    Region(
        id="cantabria",
        nombre="Cantabria",
        portal="https://www.empleacantabria.com/",
        cita_previa="",
        cobertura="portal",
        nota="Servicio Cántabro de Empleo (EMCAN).",
        comprobado_en=VERIFIED_ON,
    ),
    Region(
        id="castilla-la-mancha",
        nombre="Castilla-La Mancha",
        portal="https://www.castillalamancha.es/temas/empleo",
        cita_previa="",
        cobertura="portal",
        nota="Servicio Público de Empleo de Castilla-La Mancha (SEPECAM).",
        comprobado_en=VERIFIED_ON,
    ),
    Region(
        id="castilla-y-leon",
        nombre="Castilla y León",
        portal="https://www.empleo.jcyl.es/",
        cita_previa="",
        cobertura="portal",
        nota="Servicio Público de Empleo de Castilla y León (ECYL).",
        comprobado_en=VERIFIED_ON,
    ),
    Region(
        id="catalunya",
        nombre="Catalunya",
        portal="https://serveiocupacio.gencat.cat/",
        cita_previa="https://citaprevia.serveiocupacio.gencat.cat/",
        cobertura="directa",
        nota="Servei d'Ocupació de Catalunya (SOC).",
        comprobado_en=VERIFIED_ON,
    ),
    Region(
        id="extremadura",
        nombre="Extremadura",
        portal="https://www.juntaex.es/temas/trabajo-y-empleo",
        cita_previa="",
        cobertura="portal",
        nota="Servicio Extremeño Público de Empleo (SEXPE).",
        comprobado_en=VERIFIED_ON,
    ),
    Region(
        id="galicia",
        nombre="Galicia",
        portal="https://emprego.xunta.gal/",
        cita_previa="https://emprego.xunta.gal/gl/demandantes/contacto-persoas-demandantes",
        cobertura="directa",
        nota="Consellería de Emprego, Comercio e Emigración.",
        comprobado_en=VERIFIED_ON,
    ),
    Region(
        id="la-rioja",
        nombre="La Rioja",
        portal="https://www.larioja.org/empleo/es",
        cita_previa="",
        cobertura="portal",
        nota="Servicio Riojano de Empleo.",
        comprobado_en=VERIFIED_ON,
    ),
    Region(
        id="madrid",
        nombre="Madrid",
        portal="https://www.comunidad.madrid/servicios/empleo",
        cita_previa="https://www.comunidad.madrid/servicios/empleo/cita-previa-oficinas-empleo",
        cobertura="directa",
        nota="Oficinas de empleo de la Comunidad de Madrid.",
        comprobado_en=VERIFIED_ON,
    ),
    Region(
        id="murcia",
        nombre="Murcia",
        portal="https://www.sefcarm.es/",
        cita_previa="",
        cobertura="portal",
        nota="Servicio Regional de Empleo y Formación (SEF).",
        comprobado_en=VERIFIED_ON,
    ),
    Region(
        id="navarra",
        nombre="Navarra",
        portal="https://www.navarra.es/es/empleo",
        cita_previa="",
        cobertura="portal",
        nota="Servicio Navarro de Empleo (SNE).",
        comprobado_en=VERIFIED_ON,
    ),
    Region(
        id="pais-vasco",
        nombre="País Vasco",
        portal="https://www.lanbide.euskadi.eus/",
        cita_previa="",
        cobertura="portal",
        nota="Lanbide – Servicio Vasco de Empleo.",
        comprobado_en=VERIFIED_ON,
    ),
    Region(
        id="ceuta",
        nombre="Ceuta",
        portal="https://www.sepe.es/",
        cita_previa="https://citaprevia-sede.sepe.gob.es/citapreviasepe/?origen=sepe&codidioma=es",
        cobertura="sepe",
        nota="El SEPE gestiona la cita previa en Ceuta.",
        comprobado_en=VERIFIED_ON,
    ),
    Region(
        id="melilla",
        nombre="Melilla",
        portal="https://www.sepe.es/",
        cita_previa="https://citaprevia-sede.sepe.gob.es/citapreviasepe/?origen=sepe&codidioma=es",
        cobertura="sepe",
        nota="El SEPE gestiona la cita previa en Melilla.",
        comprobado_en=VERIFIED_ON,
    ),
)


def _normalize(value: str) -> str:
    value = unicodedata.normalize("NFKD", value or "")
    value = "".join(c for c in value if not unicodedata.combining(c))
    return value.lower().replace("ñ", "n").strip()


def all_regions() -> list[Region]:
    return list(REGIONS)


def find_region(value: str) -> Region | None:
    key = _normalize(value)
    for region in REGIONS:
        if key in {_normalize(region.id), _normalize(region.nombre)}:
            return region
    for region in REGIONS:
        if key and key in _normalize(region.nombre):
            return region
    return None
