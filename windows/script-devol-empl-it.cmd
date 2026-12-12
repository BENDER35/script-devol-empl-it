@echo off
rem Lanzador Windows para Crear y activar entorno virtual (delega en el .ps1 de esta carpeta)
setlocal
powershell -ExecutionPolicy Bypass -File "%~dp0script-devol-empl-it.ps1" %*
exit /b %ERRORLEVEL%
