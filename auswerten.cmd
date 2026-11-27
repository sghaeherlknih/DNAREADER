@echo off
rem Auswertung starten: ".\auswerten.cmd <Pfad zur Rohdatei>" oder eine Rohdatei auf diese Datei ziehen.
rem Ohne Datei wird das Dashboard mit der zuletzt ausgewerteten Datei geoeffnet.
setlocal
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0auswerten.ps1" %*
set "RC=%errorlevel%"
rem Aus dem Explorer gestartet (Doppelklick oder Datei draufgezogen) und fehlgeschlagen?
rem Dann das Fenster offen halten, damit die Fehlermeldung lesbar bleibt.
setlocal enabledelayedexpansion
set "AUFRUF=!cmdcmdline!"
if not "%RC%"=="0" if /i not "!AUFRUF:%~f0=!"=="!AUFRUF!" pause
endlocal & exit /b %RC%
