# Einmalige Einrichtung von DNAREADER (Windows 10/11, 64 Bit, Python 3.12 oder neuer).
# Kann jederzeit erneut gestartet werden, auch nach "git pull": Vorhandenes bleibt erhalten,
# Fehlendes wird nachgeholt.
#
# Lädt ausschließlich öffentliche Referenzdaten herunter (zusammen rund 5,5 GB Download,
# danach rund 9 GB auf der Platte). Eigene DNA-Daten verlassen den Rechner nie.
#
# Aufruf im Projektordner:   .\einrichten.cmd
# (oder: powershell -ExecutionPolicy Bypass -File .\einrichten.ps1)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

function Schritt($text, [scriptblock]$befehl) {
    Write-Host ""
    Write-Host "== $text" -ForegroundColor Cyan
    & $befehl
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Abgebrochen bei: $text" -ForegroundColor Red
        Write-Host "Das Skript kann einfach erneut gestartet werden; fertige Downloads bleiben erhalten."
        exit 1
    }
}

# Python suchen: erst der Starter "py", dann "python" im Suchpfad
$python = $null
foreach ($kandidat in @(@("py", "-3"), @("python"))) {
    if (-not (Get-Command $kandidat[0] -ErrorAction SilentlyContinue)) { continue }
    $argumente = @($kandidat | Select-Object -Skip 1) + @("-c", "import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)")
    $ErrorActionPreference = "Continue"
    & $kandidat[0] @argumente 2>$null
    $ErrorActionPreference = "Stop"
    if ($LASTEXITCODE -eq 0) { $python = $kandidat; break }
}
if (-not $python) {
    Write-Host "Python 3.12 oder neuer wurde nicht gefunden." -ForegroundColor Red
    Write-Host "Installieren mit:  winget install Python.Python.3.12"
    Write-Host "oder von https://www.python.org (dabei 'Add python.exe to PATH' ankreuzen),"
    Write-Host "dann ein neues Terminal öffnen und das Skript erneut starten."
    exit 1
}

if (-not (Test-Path .\.venv\Scripts\python.exe)) {
    $argumente = @($python | Select-Object -Skip 1) + @("-m", "venv", ".venv")
    Schritt "Python-Umgebung anlegen" { & $python[0] @argumente }
}
Schritt "Programm und Bibliotheken installieren" { .\.venv\Scripts\python.exe -m pip install --quiet -e . }

# yhaplo (Y-Haplogruppe) liegt nicht auf PyPI. Scheitert der Schritt, läuft alles andere trotzdem.
$ErrorActionPreference = "Continue"
& .\.venv\Scripts\python.exe -c "import importlib.util, sys; sys.exit(0 if importlib.util.find_spec('yhaplo') else 1)"
if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "== Werkzeug für die Y-Haplogruppe installieren" -ForegroundColor Cyan
    $env:SETUPTOOLS_SCM_PRETEND_VERSION = "2.1.17"
    & .\.venv\Scripts\python.exe -m pip install --quiet "https://github.com/23andMe/yhaplo/archive/refs/tags/2.1.17.zip"
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Nicht gelungen - die väterliche Linie wird dann nicht bestimmt, alles andere schon." -ForegroundColor Yellow
    }
    Remove-Item Env:SETUPTOOLS_SCM_PRETEND_VERSION
}
$ErrorActionPreference = "Stop"

Schritt "Datenbanken laden (ClinVar, GWAS Catalog, PGS Catalog)" { .\.venv\Scripts\dnareader.exe fetch-data }
Schritt "Referenzpanel und Werkzeuge laden (dauert je nach Leitung 30 bis 90 Minuten)" { .\.venv\Scripts\dnareader.exe fetch-reference }

Write-Host ""
Write-Host "Fertig eingerichtet. Auswertung starten mit:" -ForegroundColor Green
Write-Host "  .\auswerten.cmd <Pfad zur Rohdatei>"
