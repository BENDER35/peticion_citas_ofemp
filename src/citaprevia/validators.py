"""Validaciones de datos personales y administrativos españoles."""

from __future__ import annotations

import re

DNI_LETTERS = "TRWAGMYFPDXBNJZSQVHLCKE"
NIE_PREFIX = {"X": "0", "Y": "1", "Z": "2"}
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")


def normalize_document(value: str) -> str:
    """Quita espacios, guiones y puntos; pasa la letra a mayúscula."""
    return re.sub(r"[\s.\-]", "", value or "").upper()


def is_valid_dni(value: str) -> bool:
    doc = normalize_document(value)
    if not re.fullmatch(r"\d{8}[A-Z]", doc):
        return False
    return DNI_LETTERS[int(doc[:8]) % 23] == doc[-1]


def is_valid_nie(value: str) -> bool:
    doc = normalize_document(value)
    if not re.fullmatch(r"[XYZ]\d{7}[A-Z]", doc):
        return False
    number = NIE_PREFIX[doc[0]] + doc[1:8]
    return DNI_LETTERS[int(number) % 23] == doc[-1]


def is_valid_document(value: str) -> bool:
    return is_valid_dni(value) or is_valid_nie(value)


def document_kind(value: str) -> str:
    doc = normalize_document(value)
    if is_valid_dni(doc):
        return "DNI"
    if is_valid_nie(doc):
        return "NIE"
    return ""


def is_valid_postal_code(value: str) -> bool:
    value = (value or "").strip()
    if not re.fullmatch(r"\d{5}", value):
        return False
    province = int(value[:2])
    return 1 <= province <= 52


def is_valid_phone(value: str) -> bool:
    value = re.sub(r"[\s.\-()]", "", value or "")
    if value.startswith("+34"):
        value = value[3:]
    elif value.startswith("0034"):
        value = value[4:]
    return bool(re.fullmatch(r"[679]\d{8}", value))


def is_valid_email(value: str) -> bool:
    return bool(_EMAIL_RE.fullmatch((value or "").strip()))


def normalize_phone(value: str) -> str:
    value = re.sub(r"[\s.\-()]", "", value or "")
    if value.startswith("+34"):
        value = value[3:]
    elif value.startswith("0034"):
        value = value[4:]
    return value


def mask_document(value: str) -> str:
    doc = normalize_document(value)
    if len(doc) < 4:
        return "*" * len(doc)
    return doc[:2] + "*" * (len(doc) - 4) + doc[-2:]
