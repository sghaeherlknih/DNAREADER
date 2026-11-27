@echo off
rem Einmalige Einrichtung: Doppelklick oder im Terminal ".\einrichten.cmd".
setlocal
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0einrichten.ps1" %*
set "RC=%errorlevel%"
rem Per Doppelklick aus dem Explorer gestartet (cmd /c mit dem Pfad dieser Datei)?
rem Dann das Fenster offen halten, sonst sind Fehler- und Erfolgsmeldung sofort weg.
setlocal enabledelayedexpansion
set "AUFRUF=!cmdcmdline!"
if /i not "!AUFRUF:%~f0=!"=="!AUFRUF!" pause
endlocal & exit /b %RC%
