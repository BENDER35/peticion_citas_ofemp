# CitaPrevia ES Guía Didàctica

## Introducción

CitaPrevia ES ye unha herramienta llibera pa solicitar cita previa nos oficiníes d'empleo d'España, tanto del SEPE como d'organismos autonómiques. Esta guía explica como instalar, actualizar y usar la ferramienta.

## Instalación

1. Clone o descarrega this repositoriu.
2. Asigurar que tien Python 3.10 o versionesuperior instaláu.
3. Instal·len les dependencies:

```bash
pip install -r requirements.txt
```

4. Instal·len los navegadores precisos para Playwright (usáu pol CLI):

```bash
playwright install chromium
```

## Actualizar la llista d'oficines

La llista d'oficines ye descarregada automáticamente de la web oficial del SEPE.

```bash
python scripts/actualizar_oficinas.py
```

Esto generará un `src/citaprevia/data/oficinas_sepe.json` cola información de toles oficiníes.

## Solicitar cita previa

### Modu interactivu

```bash
python -m citaprevia solicitar
```

El script te guiará pa crear o cargar un perfil colos sos datos (nome, DNI, codi postal, etc.). Després, abrirá el navegador cola páxina de cita previa. **La ferramienta nun rellena el CAPTCHA nin confirma la reserva**; solo ye d'accès.

### Modu de simulacru (solo comprovar disponibilidá)

```bash
python -m citaprevia solicitar --simulacru
```

Esto comprobará si hai huecos disponibles sin rellenar los datos nin reservar.

### Filtrar pol oficina o dientro de serviciu

```bash
python -m citaprevia solicitar --oficina "Oficina X" --serviciu "buscar trabayu"
```

## Oficines y rexones

### Llista d'oficines

```bash
python -m citaprevia oficines
```

### Filtrar pol provincia

```bash
python -m citaprevia oficines --provincia Xixón
```

### Ver rexones autonómiques

```bash
python -m citaprevia rexones
```

## Escribir un perfil

```bash
python -m citaprevia perfil --crear
```

Aparecerá una serie de preguntes pa llenar los sos datos. El perfil gardarase en `~/.config/citaprevia/profile.json`.

## Llicencia

This project ye baxo la llicencia MIT. Consulta el fitxer `LICENSE` p'afitar más detalles.
