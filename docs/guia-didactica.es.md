# Guía didáctica de CitaPrevia ES

## Introducción

CitaPrevia ES es una herramienta diseñada para facilitar la solicitud de cita previa en las oficinas de empleo de España. Esta guía explica cómo instalar, actualizar y usar la herramienta.

## Instalación

1. Clona o descarga este repositorio.
2. Asegúrate de tener Python 3.10 o superior instalado.
3. Instala las dependencias:

```bash
pip install -r requirements.txt
```

4. Instala los navegadores necesarios para Playwright (usado por la CLI):

```bash
playwright install chromium
```

## Actualizar el directorio de oficinas

El listado de oficinas se descarga automáticamente desde la web oficial del SEPE.

```bash
python scripts/actualizar_oficinas.py
```

Esto generará un archivo `src/citaprevia/data/oficinas_sepe.json` con la información de todas las oficinas.

## Solicitar cita previa

### Modo interactivo

```bash
python -m citaprevia solicitar
```

El script te guiará para crear o cargar un perfil con tus datos (nombre, DNI, código postal, etc.). Después, abrirá el navegador con la página de cita previa. **La herramienta no rellena el CAPTCHA ni confirma la reserva**; solo facilita el acceso.

### Modo simulacro (solo ver disponibilidad)

```bash
python -m citaprevia solicitar --simulacro
```

Esto comprobará si hay huecos disponibles sin rellenar los datos ni reservar.

### Filtrar por oficina o servicio

```bash
python -m citaprevia solicitar --oficina "Oficina de Empleo X" --servicio "buscar trabajo"
```

## Ver oficinas y regiones

### Listar oficinas

```bash
python -m citaprevia oficinas
```

### Filtrar por provincia

```bash
python -m citaprevia oficinas --provincia Madrid
```

### Ver regiones autonómicas

```bash
python -m citaprevia regiones
```

## Escribir un perfil

```bash
python -m citaprevia perfil --crear
```

Se abrirá una serie de preguntas para rellenar tus datos. El perfil se guardará en `~/.config/citaprevia/profile.json`.

## Licencia

Este proyecto está bajo la licencia MIT. Consulta el archivo `LICENSE` para más detalles.
