$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

Write-Host ""
Write-Host "PERSONA - Romanian Voice Studio / instalare Windows CPU" -ForegroundColor Cyan
Write-Host "Configuratie CPU recomandata pentru placi video cu numai 2 GB VRAM." -ForegroundColor Yellow
Write-Host ""

$Python = "py"
try {
    & $Python -3.10 --version
    if ($LASTEXITCODE -ne 0) { throw "Python 3.10 nu este disponibil." }
} catch {
    Write-Host "Nu gasesc Python 3.10 prin launcher-ul 'py'." -ForegroundColor Red
    Write-Host "Instaleaza Python 3.10 x64 de la https://www.python.org/downloads/ si bifeaza Add Python to PATH."
    exit 1
}

$DriveLetter = (Get-Location).Path.Substring(0,1)
$FreeGB = [math]::Round((Get-PSDrive -Name $DriveLetter).Free / 1GB, 1)
Write-Host "Spatiu liber pe disc: $FreeGB GB"
if ($FreeGB -lt 8) {
    throw "Sunt necesari cel putin 8 GB liberi. Elibereaza spatiu si reincearca."
}

$Venv = ".venv-xtts"
if (-not (Test-Path "$Venv\Scripts\python.exe")) {
    & $Python -3.10 -m venv $Venv
}
$PyExe = Join-Path (Get-Location) "$Venv\Scripts\python.exe"

function Invoke-Pip {
    param([string[]]$Arguments)
    & $PyExe -m pip @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Comanda pip a esuat: $($Arguments -join ' ')" }
}

Write-Host "[1/4] Actualizez pip..." -ForegroundColor Cyan
Invoke-Pip @("install", "--upgrade", "pip", "setuptools", "wheel")

if (Test-Path "requirements.txt") {
    Write-Host "[2/4] Instalez dependentele aplicatiei..." -ForegroundColor Cyan
    Invoke-Pip @("install", "-r", "requirements.txt")
} else {
    Write-Host "Nu gasesc requirements.txt in folderul curent." -ForegroundColor Red
    exit 1
}

Write-Host "[3/4] Instalez PyTorch CPU 2.1.2..." -ForegroundColor Cyan
Invoke-Pip @("install", "torch==2.1.2", "torchaudio==2.1.2", "--index-url", "https://download.pytorch.org/whl/cpu")

Write-Host "[4/4] Instalez dependentele XTTS..." -ForegroundColor Cyan
Invoke-Pip @("install", "-r", "requirements-xtts.txt")

Write-Host ""
Write-Host "Verific instalarea..." -ForegroundColor Cyan
& $PyExe -c "import torch; print('PyTorch:', torch.__version__); print('CUDA disponibil:', torch.cuda.is_available()); import TTS; print('Coqui TTS: import OK')"
if ($LASTEXITCODE -ne 0) {
    throw "Verificarea dependintelor a esuat. Copiaza eroarea completa pentru diagnostic."
}

Write-Host ""
Write-Host "Instalarea de baza s-a incheiat." -ForegroundColor Green
Write-Host "Patch-urile specifice modelului romanesc trebuie validate/aplicate inainte de prima generare."
Write-Host "Pornire aplicatie:"
Write-Host '  $env:PERSONA_TTS_DEVICE = "cpu"'
Write-Host '  .\.venv-xtts\Scripts\python.exe -m streamlit run app.py'
Write-Host "Modelul (aprox. 2,3 GB) se descarca la prima folosire."
