"""Proveedor del SEPE basado en navegador (asistido, nunca desatendido)."""

from __future__ import annotations

from dataclasses import dataclass

from ..browser import SepeBrowser
from ..models import Profile


@dataclass
class AssistanceResult:
    postal_code: str
    services: list[str]
    channel: str
    office: str
    first_slot: str
    selected_slot: str
    form_filled: bool
    receipt: str = ""


def run(
    profile: Profile,
    *,
    headless: bool = False,
    channel_browser: str = "auto",
    service: str = "",
    office: str = "",
    dry_run: bool = False,
    out=print,
    ask=input,
) -> AssistanceResult:
    """Ejecuta el flujo asistido del SEPE.

    Se detiene siempre antes de pulsar «Finalizar». La persona usuaria
    resuelve el CAPTCHA, la verificación SMS/correo y la confirmación.
    """
    with SepeBrowser(
        headless=headless, channel=channel_browser, out=out, ask=ask
    ) as browser:
        out("Abriendo la sede del SEPE...")
        browser.open()

        out(f"Seleccionando código postal {profile.codigo_postal}...")
        browser.select_postal_code(profile.codigo_postal)

        out("Seleccionando el trámite...")
        services = browser.select_service(service or profile.servicio)
        out("Trámite: " + " > ".join(services))

        browser.fill_document(profile.dni)
        browser.continue_from_step1()

        browser.choose_channel("Presencial")
        out("Buscando oficinas con hueco disponible...")
        office_slot = browser.select_office(office or profile.oficina_preferida)
        out(f"Oficina: {office_slot.name}")
        out(f"Primer hueco: {office_slot.first_slot or 'no indicado'}")

        browser.maybe_fill_email(profile.email)
        slot = browser.pick_first_slot()
        if slot:
            out(f"Hueco seleccionado: {slot}")

        if dry_run:
            out("Simulacro: se detiene aquí. No se han rellenado datos ni se ha reservado nada.")
            return AssistanceResult(
                postal_code=profile.codigo_postal,
                services=services,
                channel="Presencial",
                office=office_slot.name,
                first_slot=office_slot.first_slot,
                selected_slot=slot,
                form_filled=False,
            )

        browser.fill_personal_form(profile)
        result = browser.wait_for_human_finish()

        return AssistanceResult(
            postal_code=profile.codigo_postal,
            services=services,
            channel="Presencial",
            office=office_slot.name,
            first_slot=office_slot.first_slot,
            selected_slot=slot,
            form_filled=result.form_filled,
            receipt=result.receipt_text,
        )
