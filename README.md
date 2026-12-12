# Mirror Status
- GitHub: https://github.com/BENDER35/peticion_citas_ofemp
- GitLab: https://gitlab.com/BENDER_5000/peticion_citas_ofemp

This project is mirrored between GitHub and GitLab for backup and accessibility.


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


## Uso en Windows

- **WSL2 (recomendado):** `wsl --install`, después abre Ubuntu y ejecuta los scripts `.sh` como en Linux.
- **PowerShell nativo:** los scripts de espejo tienen versión `.ps1` en `scripts/`:

```powershell
$env:GITLAB_TOKEN = "tu-token-de-gitlab"
.\scripts\mirror-to-gitlab.ps1
$env:GH_TOKEN = "tu-token-de-github"
.\scripts\mirror-to-github.ps1
```

- Si el script principal solo existe en Bash, ejecútalo desde WSL o Git Bash.


## Uso en Android

- **Termux (recomendado):** instala Termux desde F-Droid y ejecuta `pkg update && pkg install git openssh`; después clona el repositorio con `git clone <url>`.
- **Scripts de espejo para Termux:** están en `scripts/` con el sufijo `.termux.sh`:

```bash
export GITLAB_TOKEN="tu-token-de-gitlab"
./scripts/mirror-to-gitlab.termux.sh
export GH_TOKEN="tu-token-de-github"
./scripts/mirror-to-github.termux.sh
```

- Los scripts `.sh` originales también funcionan en Termux. Si alguna herramienta requiere escritorio, usa `proot-distro install ubuntu`.


## Versión Windows (.NET)

El espejo también está implementado en C#/.NET 10 en `dotnet/MirrorNet`:

```powershell
cd dotnet\MirrorNet
dotnet publish -c Release -r win-x64 --self-contained false
$env:GITLAB_TOKEN = "tu-token-de-gitlab"
.\bin\Release\net10.0\win-x64\publish\MirrorNet.exe --to=gitlab
$env:GH_TOKEN = "tu-token-de-github"
.\bin\Release\net10.0\win-x64\publish\MirrorNet.exe --to=github
```

Los repositorios de destino ya vienen configurados en `mirror.json`; también puedes indicarlos con `--repo=owner/name.git`.

<!-- PLATAFORMAS:INICIO -->
## Plataformas: Windows · Android (APK) · Termux y espejo GitHub <-> GitLab

| Plataforma | Versión en este repo | Uso |
|---|---|---|
| Linux | Programa principal del repo (`dotnet/CitaPreviaWindows/CitaPreviaWindows.csproj`) | Ejecuta el programa como indica el README principal |
| Windows | `windows/peticion-citas-ofemp.cmd` / `windows/peticion-citas-ofemp.ps1`, o el proyecto .NET: `dotnet/CitaPreviaWindows/CitaPreviaWindows.csproj` | `powershell -ExecutionPolicy Bypass -File windows\peticion-citas-ofemp.ps1 --list` · `windows\peticion-citas-ofemp.cmd` |
| Android (APK) | `android/peticion-citas-ofemp.apk` (WebView + puente a Termux) | Instala el APK y pulsa «Ejecutar en Termux» (requiere Termux de F-Droid) |
| Termux | `termux/peticion-citas-ofemp.sh` | `bash termux/peticion-citas-ofemp.sh --install` · `bash termux/peticion-citas-ofemp.sh --list` · `bash termux/peticion-citas-ofemp.sh --run 1` |

- **Espejo bidireccional automático:** GitHub: https://github.com/BENDER35/peticion_citas_ofemp · GitLab: https://gitlab.com/BENDER_5000/peticion_citas_ofemp
- GitLab → GitHub: *push mirror* nativo de GitLab (Settings → Repository → Mirroring) + respaldo `mirror-pull-gitlab.yml`.
- GitHub → GitLab: workflow `mirror-to-gitlab.yml` + `scripts/mirror.sh --to gitlab` (sin `--force`; si diverge, avisa).
- Verificar sin escribir: `bash scripts/mirror.sh --to gitlab --verify` y `bash scripts/mirror.sh --to github --verify`.
- Detalle completo y comandos de compilación: [`PLATAFORMAS.md`](PLATAFORMAS.md).
<!-- PLATAFORMAS:FIN -->
