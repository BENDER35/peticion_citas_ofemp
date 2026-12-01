"""Modelos de datos compartidos por la CLI y los proveedores."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class Office:
    """Oficina de empleo del SEPE."""

    id: str
    nombre: str
    direccion: str
    codigo_postal: str
    municipio: str
    provincia: str
    tipo: str
    url_detalle: str
    telefono: str = ""
    fuente: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Office":
        return cls(
            id=str(data.get("id", "")),
            nombre=str(data.get("nombre", "")),
            direccion=str(data.get("direccion", "")),
            codigo_postal=str(data.get("codigo_postal", "")),
            municipio=str(data.get("municipio", "")),
            provincia=str(data.get("provincia", "")),
            tipo=str(data.get("tipo", "oficina-empleo")),
            url_detalle=str(data.get("url_detalle", "")),
            telefono=str(data.get("telefono", "")),
            fuente=str(data.get("fuente", "")),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @property
    def resumen(self) -> str:
        place = self.municipio or self.provincia
        return f"{self.nombre} ({place})"


@dataclass(frozen=True)
class Region:
    """Servicio público de empleo autonómico o gestor equivalente."""

    id: str
    nombre: str
    portal: str
    cita_previa: str
    cobertura: str
    nota: str = ""
    comprobado_en: str = ""

    @property
    def url_preferida(self) -> str:
        return self.cita_previa or self.portal


@dataclass
class Profile:
    """Datos mínimos para rellenar la solicitud. Nunca se envían a terceros."""

    nombre: str = ""
    apellidos: str = ""
    dni: str = ""
    telefono: str = ""
    email: str = ""
    fecha_nacimiento: str = ""
    provincia: str = ""
    codigo_postal: str = ""
    servicio: str = ""
    oficina_preferida: str = ""
    observaciones: str = ""
    extras: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Profile":
        known = {f for f in cls.__dataclass_fields__ if f != "extras"}
        values = {k: v for k, v in data.items() if k in known}
        extras = data.get("extras") or {}
        if not isinstance(extras, dict):
            extras = {}
        return cls(**values, extras={str(k): str(v) for k, v in extras.items()})

    def redacted(self) -> dict[str, str]:
        """Devuelve el perfil sin datos sensibles completos."""
        def mask(value: str, keep: int = 3) -> str:
            value = value.strip()
            if len(value) <= keep:
                return "*" * len(value)
            return value[:keep] + "*" * (len(value) - keep)

        return {
            "nombre": self.nombre,
            "apellidos": mask(self.apellidos, 1),
            "dni": mask(self.dni, 3),
            "telefono": mask(self.telefono, 3),
            "email": mask(self.email, 2),
            "provincia": self.provincia,
            "codigo_postal": self.codigo_postal,
            "servicio": self.servicio,
            "oficina_preferida": self.oficina_preferida,
        }
