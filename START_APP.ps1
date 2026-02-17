$ErrorActionPreference = "Stop"

# folder projektu = folder gdzie jest ten plik
$projectPath = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectPath

# aktywuj venv
& "$projectPath\.venv\Scripts\Activate.ps1"

# log do pliku
$log = Join-Path $projectPath "run.log"
"=== START $(Get-Date) ===" | Out-File -Encoding utf8 $log

# uruchom streamlit i zapisuj log
streamlit run app.py --server.address=0.0.0.0 --server.port=8501 *>> $log
