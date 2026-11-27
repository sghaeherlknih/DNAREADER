# Wertet eine Rohdatei vollständig aus und öffnet danach das Dashboard im Browser.
# Alles läuft auf diesem Rechner; es wird nichts hochgeladen.
#
# Aufruf im Projektordner:   .\auswerten.cmd <Pfad zur Rohdatei>
# Ohne Pfad wird nur das Dashboard mit der zuletzt ausgewerteten Datei geöffnet.

param([string]$Datei)

$ErrorActionPreference = "Stop"
if ($Datei) {
    if (-not (Test-Path -LiteralPath $Datei -PathType Leaf)) {
        Write-Host "Datei nicht gefunden: $Datei" -ForegroundColor Red
        exit 1
    }
    $Datei = (Resolve-Path -LiteralPath $Datei).Path
}
Set-Location $PSScriptRoot

if (-not (Test-Path .\.venv\Scripts\dnareader.exe)) {
    Write-Host "DNAREADER ist noch nicht eingerichtet. Zuerst .\einrichten.cmd ausführen." -ForegroundColor Red
    exit 1
}
if ($Datei) {
    & .\.venv\Scripts\dnareader.exe analyze $Datei
    if ($LASTEXITCODE -ne 0) { exit 1 }
    Write-Host ""
    Write-Host "Abstammung, Imputation und Risikoscores werden berechnet (etwa 20 bis 60 Minuten) ..." -ForegroundColor Cyan
    & .\.venv\Scripts\dnareader.exe build-reference
    if ($LASTEXITCODE -ne 0) { exit 1 }
}
& .\.venv\Scripts\dnareader.exe serve
