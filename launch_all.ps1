$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$py = Join-Path $PSScriptRoot 'venv\Scripts\python.exe'
if (!(Test-Path $py)) { throw 'Create venv and install requirements first.' }
& $py setup_keys.py
if ($LASTEXITCODE -ne 0) { throw 'Key initialization failed.' }
foreach ($p in 5001..5005) {
    Start-Process powershell -WorkingDirectory $PSScriptRoot -ArgumentList '-NoExit','-Command',"& '.\venv\Scripts\python.exe' app.py --port $p"
}
Start-Sleep -Seconds 2
foreach ($p in 5001..5005) {
    $ui = $p + 3500
    Start-Process powershell -WorkingDirectory $PSScriptRoot -ArgumentList '-NoExit','-Command',"& '.\venv\Scripts\python.exe' -m streamlit run streamlit_app.py --server.address 127.0.0.1 --server.port $ui -- --node $p"
}
