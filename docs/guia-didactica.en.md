# CitaPrevia ES Didactic Guide

## Introduction

CitaPrevia ES is a free tool to request pre-appointment at Spain's employment offices, both SEPE and regional. This guide explains how to install, update, and use the tool.

## Installation

1. Clone or download this repository.
2. Make sure you have Python 3.10 or newer installed.
3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Install the browsers needed by Playwright (used by the CLI):

```bash
playwright install chromium
```

## Updating the offices list

The office list is automatically downloaded from the official SEPE website.

```bash
python scripts/actualizar_oficinas.py
```

This will generate `src/citaprevia/data/oficinas_sepe.json` with all offices.

## Requesting a pre-appointment

### Interactive mode

```bash
python -m citaprevia solicitar
```

The script will guide you to create or load a profile with your data (name, ID, postal code, etc.). Then it will open the browser at the pre-appointment page. **The tool does not fill CAPTCHA or confirm the reservation**; it only provides access.

### Simulation mode (check availability only)

```bash
python -m citaprevia solicitar --simulacro
```

This checks for available slots without filling data or reserving.

### Filter by office or service

```bash
python -m citaprevia solicitar --office "Office X" --service "job search"
```

## Offices and regions

### List offices

```bash
python -m citaprevia offices
```

### Filter by province

```bash
python -m citaprevia offices --province Madrid
```

### View regional offices

```bash
python -m citaprevia regions
```

## Writing a profile

```bash
python -m citaprevia profile --create
```

A series of questions will appear to fill in your data. The profile will be saved in `~/.config/citaprevia/profile.json`.

## License

This project is under the MIT license. See the `LICENSE` file for more details.
