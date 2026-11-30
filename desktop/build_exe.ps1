$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
python -m pip install -r requirements.txt pyinstaller
python -m PyInstaller --noconfirm --onefile --windowed --name "ClashRuleOptimizer" app.py
Write-Host "Build complete: $PSScriptRoot\dist\ClashRuleOptimizer.exe"
