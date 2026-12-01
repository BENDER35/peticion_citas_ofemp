"""Perfil local del usuario y utilidades de configuración."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from .models import Profile
from .validators import (
    is_valid_document,
    is_valid_email,
    is_valid_phone,
    is_valid_postal_code,
    normalize_document,
    normalize_phone,
)

APP_NAME = "citaprevia"


def config_dir() -> Path:
    if os.name == "nt":
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        return Path(base) / "CitaPrevia"
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / APP_NAME


def default_profile_path() -> Path:
    return config_dir() / "perfil.json"


def load_profile(path: Path | str | None = None) -> Profile:
    profile_path = Path(path).expanduser() if path else default_profile_path()
    if not profile_path.exists():
        raise FileNotFoundError(
            f"No existe el perfil {profile_path}. Créalo con: citaprevia perfil --crear"
        )
    data = json.loads(profile_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("El perfil debe ser un objeto JSON")
    return Profile.from_dict(data)


def save_profile(profile: Profile, path: Path | str | None = None) -> Path:
    profile_path = Path(path).expanduser() if path else default_profile_path()
    profile_path.parent.mkdir(parents=True, exist_ok=True)
    profile_path.write_text(
        json.dumps(profile.to_dict(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    try:
        os.chmod(profile_path, 0o600)
    except OSError:
        pass
    return profile_path


def profile_errors(profile: Profile, require_contact: bool = True) -> list[str]:
    """Devuelve una lista de problemas; vacía si el perfil es utilizable."""
    errors: list[str] = []
    if not profile.nombre.strip():
        errors.append("Falta el nombre.")
    if not profile.apellidos.strip():
        errors.append("Faltan los apellidos.")
    profile.dni = normalize_document(profile.dni)
    if not is_valid_document(profile.dni):
        errors.append("El DNI/NIE no es válido (letra de control incorrecta).")
    profile.telefono = normalize_phone(profile.telefono)
    if not is_valid_phone(profile.telefono):
        errors.append("El teléfono no es válido (9 dígitos, empieza por 6, 7 o 9).")
    if require_contact and not is_valid_email(profile.email):
        errors.append("El correo electrónico no es válido.")
    if profile.codigo_postal and not is_valid_postal_code(profile.codigo_postal):
        errors.append("El código postal no es válido (5 dígitos, provincia 01-52).")
    return errors


def ensure_utf8_console() -> None:
    """Evita UnicodeEncodeError en consolas Windows antiguas."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        except (AttributeError, OSError):
            pass


def profile_template() -> Profile:
    return Profile(
        nombre="Nombre",
        apellidos="Apellidos",
        dni="12345678Z",
        telefono="600000000",
        email="correo@example.com",
        provincia="Madrid",
        codigo_postal="28001",
        servicio="Prestaciones",
        oficina_preferida="",
        observaciones="",
    )
