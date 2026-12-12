# Windows — Actualizar el listado de oficinas descarga desde la web del SEPE

Versión Windows de este repo.

- Proyecto .NET (Windows): `dotnet/CitaPreviaWindows/CitaPreviaWindows.csproj`

Uso:

```powershell
 powershell -ExecutionPolicy Bypass -File windows\peticion-citas-ofemp.ps1 --list
 windows\peticion-citas-ofemp.cmd
```

El lanzador detecta .exe publicado, proyecto .NET, lanzador PowerShell/CMD de la raíz, Python, Java o shell vía WSL (ver PLATAFORMAS.md).
