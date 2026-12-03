$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
. .\.venv\Scripts\Activate.ps1
pip install --quiet pyinstaller
Remove-Item -Recurse -Force build, dist, Windrop.spec -ErrorAction SilentlyContinue
pyinstaller `
    --noconfirm --clean --onefile --windowed `
    --name Windrop `
    --icon icon.ico `
    --add-data "icon.png;." `
    --add-data "icon.ico;." `
    --hidden-import PySide6.QtNetwork `
    main.py
Write-Host ""
Write-Host "built: $PSScriptRoot\dist\Windrop.exe"
