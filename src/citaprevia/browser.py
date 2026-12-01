"""Automatización asistida del portal de cita previa del SEPE.

La persona usuaria mantiene el control: el programa rellena los pasos
mecánicos, pero nunca resuelve el CAPTCHA ni confirma la cita por su cuenta.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import Callable

from .models import Profile
from .validators import normalize_document

SEPE_URL = (
    "https://citaprevia-sede.sepe.gob.es/citapreviasepe/"
    "?origen=sepe&codidioma=es"
)
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


class BrowserError(RuntimeError):
    """Error controlado de la automatización."""


class NoAvailability(BrowserError):
    """No hay huecos para la combinación solicitada."""


@dataclass
class OfficeSlot:
    office_id: str
    name: str
    first_slot: str


@dataclass
class BookingResult:
    office_name: str
    service_name: str
    slot: str
    form_filled: bool
    finished: bool
    receipt_text: str = ""


def _norm(value: str) -> str:
    import unicodedata

    value = unicodedata.normalize("NFKD", value or "")
    value = "".join(c for c in value if not unicodedata.combining(c))
    return " ".join(value.lower().replace("ñ", "n").split())


def _score(preferred: str, option: str) -> int:
    """Puntuación simple por palabras en común."""
    words = {w for w in re.findall(r"[a-z0-9]+", _norm(preferred)) if len(w) > 2}
    if not words:
        return 0
    text = _norm(option)
    return sum(1 for word in words if word in text)


class SepeBrowser:
    """Navegador guiado para la app oficial de cita previa del SEPE."""

    def __init__(
        self,
        headless: bool = False,
        channel: str = "auto",
        timeout_ms: int = 30_000,
        out=print,
        ask: Callable[[str], str] = input,
    ) -> None:
        self.headless = headless
        self.channel = channel
        self.timeout_ms = timeout_ms
        self.out = out
        self.ask = ask
        self._playwright = None
        self._browser = None
        self._context = None
        self.page = None

    # ------------------------------------------------------------------
    # Ciclo de vida
    # ------------------------------------------------------------------
    def __enter__(self) -> "SepeBrowser":
        try:
            from playwright.sync_api import sync_playwright
        except ImportError as exc:  # pragma: no cover - depende del entorno
            raise BrowserError(
                "Falta Playwright. Instala las dependencias con:\n"
                "  pip install -r requirements.txt\n"
                "  playwright install chromium"
            ) from exc

        self._playwright = sync_playwright().start()
        launch_args = {
            "headless": self.headless,
            "args": ["--disable-blink-features=AutomationControlled"],
        }
        errors: list[str] = []
        channels = (
            [self.channel]
            if self.channel not in {"auto", ""}
            else ["chrome", "msedge", "chromium"]
        )
        for channel in channels:
            try:
                if channel == "chromium":
                    self._browser = self._playwright.chromium.launch(**launch_args)
                else:
                    self._browser = self._playwright.chromium.launch(
                        channel=channel, **launch_args
                    )
                break
            except Exception as exc:  # noqa: BLE001 - probamos el siguiente canal
                errors.append(f"{channel}: {exc}")
        if self._browser is None:
            self._playwright.stop()
            self._playwright = None
            raise BrowserError(
                "No se encontró un navegador compatible. Instala Google Chrome, "
                "Microsoft Edge o ejecuta `playwright install chromium`.\n"
                + "\n".join(errors[:3])
            )

        self._context = self._browser.new_context(
            locale="es-ES",
            user_agent=USER_AGENT,
            viewport={"width": 1366, "height": 900},
            accept_downloads=True,
        )
        self._context.set_default_timeout(self.timeout_ms)
        self.page = self._context.new_page()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:  # noqa: D401
        try:
            if self._context is not None:
                self._context.close()
        finally:
            if self._browser is not None:
                self._browser.close()
            if self._playwright is not None:
                self._playwright.stop()

    # ------------------------------------------------------------------
    # Utilidades
    # ------------------------------------------------------------------
    def open(self) -> None:
        self.page.goto(SEPE_URL, wait_until="domcontentloaded")
        self.page.wait_for_timeout(1200)
        if "403" in self.page.title():
            raise BrowserError(
                "El SEPE ha devuelto 403 Forbidden. Abre el navegador en modo "
                "visible, actualiza Google Chrome y evita ejecutar en segundo plano."
            )
        if not self.page.query_selector("#datosCodigoPostal"):
            raise BrowserError(
                "No se reconoce la página del SEPE. Puede haber cambiado el portal."
            )

    def _wait_for(self, selector: str, timeout: int | None = None) -> None:
        self.page.wait_for_selector(
            selector, state="visible", timeout=timeout or self.timeout_ms
        )

    def _wait_any(self, selectors: list[str], timeout: int | None = None) -> str:
        limit = timeout or self.timeout_ms
        step = 250
        elapsed = 0
        while elapsed <= limit:
            for selector in selectors:
                element = self.page.query_selector(selector)
                if element and element.is_visible():
                    return selector
            self.page.wait_for_timeout(step)
            elapsed += step
        raise BrowserError(f"No apareció ninguno de estos elementos: {selectors}")

    def pause(self, message: str) -> None:
        self.out("")
        self.out(message)
        self.ask("Pulsa Enter para continuar...")

    # ------------------------------------------------------------------
    # Paso 1: código postal, trámite y documento
    # ------------------------------------------------------------------
    def select_postal_code(self, postal_code: str) -> None:
        postal_code = postal_code.strip()
        if not re.fullmatch(r"\d{5}", postal_code):
            raise ValueError("El código postal debe tener 5 dígitos.")
        self._wait_for("#select2-datosCodigoPostal-container")
        self.page.click("#select2-datosCodigoPostal-container")
        self.page.keyboard.type(postal_code[:3], delay=60)
        self.page.wait_for_timeout(700)
        results = self.page.query_selector("#select2-datosCodigoPostal-results")
        if not results:
            raise BrowserError("No se desplegó el selector de códigos postales.")
        option = self.page.query_selector(
            f'#select2-datosCodigoPostal-results li:has-text("{postal_code}")'
        )
        if not option:
            raise BrowserError(
                f"El código postal {postal_code} no aparece en el listado del SEPE."
            )
        option.click()
        self.page.wait_for_timeout(1500)

    def _option_texts(self, selector: str) -> list[tuple[str, str]]:
        element = self.page.query_selector(selector)
        if not element:
            return []
        return element.eval_on_selector_all(
            "option",
            "els => els.filter(e => e.value).map(e => [e.value, e.textContent.trim()])",
        )

    def select_service(self, preferred: str = "") -> list[str]:
        """Recorre los combos de trámite y elige la mejor coincidencia."""
        chosen: list[str] = []
        deadline = time.time() + 25
        level = 1
        last_signature = None
        while level <= 6:
            selector = f"#comboNivelServicio{level}"
            if not self.page.query_selector(selector):
                break
            options = self._option_texts(selector)
            signature = (selector, tuple(v for v, _ in options))
            if signature == last_signature:
                self.page.wait_for_timeout(500)
                deadline -= 0.5
                if time.time() > deadline:
                    break
                continue
            last_signature = signature
            if len(options) > 1:
                best = max(options, key=lambda item: _score(preferred, item[1]))
                if _score(preferred, best[1]) == 0:
                    best = options[0]
                self.page.select_option(selector, value=best[0])
                chosen.append(best[1])
                self.page.wait_for_timeout(1500)
            elif len(options) == 1:
                chosen.append(options[0][1])
            level += 1

        # Algunos trámites terminan en comboTiposServicios (subtrámite).
        if self.page.query_selector("#comboTiposServicios"):
            options = self._option_texts("#comboTiposServicios")
            if options:
                best = max(options, key=lambda item: _score(preferred, item[1]))
                if _score(preferred, best[1]) == 0:
                    best = options[0]
                self.page.select_option("#comboTiposServicios", value=best[0])
                chosen.append(best[1])
                self.page.wait_for_timeout(1200)

        self._wait_for("#inputDNI")
        return chosen

    def fill_document(self, document: str) -> None:
        document = normalize_document(document)
        self._wait_for("#inputDNI")
        self.page.fill("#inputDNI", document)

    def continue_from_step1(self) -> None:
        self.page.click("#btnContinuar1")
        self.page.wait_for_timeout(1800)

        captcha = self.page.query_selector("#recaptcha_response_field_datosPrevioMapa")
        if captcha and captcha.is_visible():
            self.pause(
                "El SEPE pide un CAPTCHA antes de continuar.\n"
                "Escríbelo en la ventana del navegador y pulsa Continuar."
            )
            self.page.click("#btnContinuar1")
            self.page.wait_for_timeout(1800)

        self._wait_any(["#comboCanales", "#cntOficinas", "#mensajeInfo_generico0"])

    # ------------------------------------------------------------------
    # Paso 2: canal, oficina y primer hueco
    # ------------------------------------------------------------------
    def choose_channel(self, channel: str = "Presencial") -> None:
        if not self.page.query_selector("#comboCanales"):
            return
        options = self._option_texts("#comboCanales")
        match = None
        for value, text in options:
            if _norm(channel) in _norm(text):
                match = (value, text)
                break
        if match is None and options:
            match = options[0]
        if match:
            self.page.select_option("#comboCanales", value=match[0])
            self.page.wait_for_timeout(2500)

    def list_offices(self) -> list[OfficeSlot]:
        slots: list[OfficeSlot] = []
        for checkbox in self.page.query_selector_all(".chkOficinas"):
            office_id = checkbox.get_attribute("id-oficina") or ""
            container = self.page.query_selector(f"#cntOficina_{office_id}")
            if not container:
                continue
            title = container.query_selector(".tit-oficina")
            name = title.inner_text().strip() if title else ""
            name = re.sub(r"^[A-Z]\.\s*", "", name)
            slot_el = container.query_selector(".cnt-primer-hueco p")
            first_slot = slot_el.inner_text().strip() if slot_el else ""
            slots.append(OfficeSlot(office_id, name, first_slot))
        return slots

    def select_office(self, preferred: str = "") -> OfficeSlot:
        self._wait_any([".chkOficinas", "#info-franja-disponible"])
        slots = self.list_offices()
        if not slots:
            message = ""
            info = self.page.query_selector("#info-franja-disponible")
            if info:
                message = re.sub(r"\s+", " ", info.inner_text()).strip()
            raise NoAvailability(
                message
                or "No hay citas disponibles para ese trámite en la oficina elegida."
            )

        chosen = max(slots, key=lambda s: _score(preferred, s.name)) if preferred else slots[0]
        if preferred and _score(preferred, chosen.name) == 0:
            chosen = slots[0]

        label = self.page.query_selector(f'label[for="chkOficina_{chosen.office_id}"]')
        if label is None:
            raise BrowserError("No se pudo seleccionar la oficina en el listado.")
        label.click()
        self.page.wait_for_timeout(400)
        self.page.click("#btnContinuarMapa")
        self.page.wait_for_timeout(2500)
        return chosen

    # ------------------------------------------------------------------
    # Paso 3-4: correo y calendario
    # ------------------------------------------------------------------
    def maybe_fill_email(self, email: str) -> None:
        field = self.page.query_selector("#datosCorreoVerificacion")
        if field and field.is_visible() and email:
            field.fill(email)
            self.page.click("#btnContinuar")
            self.page.wait_for_timeout(1800)

    def pick_first_slot(self) -> str:
        self._wait_any(["#calendarioDia", "#btnContinuar22"])
        selected = self.page.query_selector(".body-franja-libre.selected")
        if selected is None:
            free = self.page.query_selector(".body-franja-libre")
            if free is None:
                days = self.page.query_selector_all(
                    'a[id^="dia_"]:not(.no-disponible):not(.ocupado)'
                )
                if days:
                    days[0].click()
                    self.page.wait_for_timeout(1800)
                    free = self.page.query_selector(".body-franja-libre")
            if free is not None:
                free.click()
                self.page.wait_for_timeout(500)
        selected = self.page.query_selector(".body-franja-libre.selected")
        slot = selected.get_attribute("abbr") if selected else ""
        self.page.click("#btnContinuar22")
        self.page.wait_for_timeout(2500)
        return slot or ""

    # ------------------------------------------------------------------
    # Paso 5: datos personales (sin confirmar)
    # ------------------------------------------------------------------
    def fill_personal_form(self, profile: Profile) -> None:
        self._wait_any(["#nombre", "#contenido5"])
        if not self.page.query_selector("#nombre"):
            raise BrowserError(
                "No se pudo cargar el formulario de datos personales. "
                "Puede que el portal haya cambiado o que falte algún paso."
            )

        def set_value(selector: str, value: str) -> None:
            if not value:
                return
            field = self.page.query_selector(selector)
            if field and field.is_visible():
                field.fill(value)

        set_value("#nombre", profile.nombre)
        set_value("#apellido1", profile.apellidos.split(" ")[0] if profile.apellidos else "")
        set_value(
            "#apellido2",
            " ".join(profile.apellidos.split(" ")[1:]) if profile.apellidos else "",
        )
        set_value("#documento", normalize_document(profile.dni))
        set_value("#telefono", profile.telefono)
        set_value("#email", profile.email)
        set_value("#comentarios", profile.observaciones)

        # Tipo de documento: intenta DNI/NIE según el valor.
        select = self.page.query_selector("#tipoDocumento")
        if select and profile.dni:
            expected = "DNI" if len(normalize_document(profile.dni)) == 9 else "NIE"
            try:
                self.page.select_option("#tipoDocumento", label=expected)
            except Exception:  # noqa: BLE001 - el portal decide el valor por defecto
                pass

        checkbox = self.page.query_selector("#datosPrivacidad")
        if checkbox and checkbox.is_visible() and not checkbox.is_checked():
            checkbox.check()

        self.page.wait_for_timeout(300)
        self.out(
            "Formulario rellenado. NO se ha pulsado «Finalizar» ni se ha confirmado nada."
        )

    def wait_for_human_finish(self) -> BookingResult:
        self.out("")
        self.out("=" * 72)
        self.out("ÚLTIMO PASO (lo haces tú en el navegador):")
        self.out("  1. Revisa nombre, apellidos, DNI/NIE, teléfono y correo.")
        self.out("  2. Escribe el CAPTCHA que aparece en la imagen.")
        self.out("  3. Marca la casilla del aviso de privacidad si no lo está.")
        self.out("  4. Pulsa «Finalizar» y completa la verificación por SMS o correo.")
        self.out("  5. Guarda el justificante que muestra el SEPE.")
        self.out("=" * 72)
        self.ask("Cuando hayas terminado, pulsa Enter para cerrar el navegador...")

        receipt = ""
        element = self.page.query_selector("#cntCitaResguardo")
        if element:
            receipt = element.inner_text().strip()
        finished = bool(receipt) or "cita" in _norm(self.page.title())
        return BookingResult("", "", "", True, finished, receipt)
