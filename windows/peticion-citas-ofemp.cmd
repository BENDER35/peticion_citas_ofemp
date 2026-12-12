@echo off
rem Lanzador Windows para Actualizar el listado de oficinas descarga desde la web del SEPE (delega en el .ps1 de esta carpeta)
setlocal
powershell -ExecutionPolicy Bypass -File "%~dp0peticion-citas-ofemp.ps1" %*
exit /b %ERRORLEVEL%
