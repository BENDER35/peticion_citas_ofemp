# CitaPrevia ES

**CitaPrevia ES** es una herramienta libre para solicitar cita previa en las oficinas de empleo de España, tanto del SEPE como de las oficinas autonómicas.

## Características

- Descubre todas las oficinas del SEPE y los portales autonómicos.
- Rellena el formulario oficial del SEPE en un navegador visible.
- Nunca resuelve CAPTCHA, nunca verifica SMS y nunca confirma por ti.
- Disponible en español, inglés y bable/asturiano.

## Scripts incluidos

| Script | Descripción |
|--------|-------------|
| `scripts/actualizar_oficinas.py` | Actualiza el directorio de oficinas del SEPE desde la web oficial. |
| `scripts/solicitar_todas.py` | Itera sobre todas las oficinas y abre la URL de cita previa en el navegador. |

## Aplicación .NET para Windows

Una aplicación de consola en .NET 8 (`dotnet/CitaPreviaWindows/`) que permite listar, buscar y ver las URLs de cita previa de las oficinas del SEPE. Compilable y ejecutable en Windows (y también en Linux/macOS).

## Documentación didáctica

- [`docs/guia-didactica.es.md`](docs/guia-didactica.es.md) — Español
- [`docs/guia-didactica.en.md`](docs/guia-didactica.en.md) — English
- [`docs/guia-didactica.ast.md`](docs/guia-didactica.ast.md) — Bable (asturiano)

## Uso básico

```bash
# Actualizar el listado de oficinas (descarga desde la web del SEPE)
python scripts/actualizar_oficinas.py

# Probar con solo 2 provincias
python scripts/actualizar_oficinas.py --limit 2

# Solicitar cita en todas las oficinas (abre los navegadores)
python scripts/solicitar_todas.py

# Filtrar por provincia
python scripts/solicitar_todas.py --provincia Madrid

# Usar la aplicación .NET
dotnet run --project dotnet/CitaPreviaWindows -- --provincia Sevilla
```

## Licencia

Este proyecto está bajo la licencia MIT. Consulta el archivo `LICENSE` para más detalles.
