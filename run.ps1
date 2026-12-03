$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (-not (Test-Path ".venv")) { python -m venv .venv }
. .\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip --quiet
pip install --quiet bless flask flask-cors qrcode pillow pyside6 requests
python main.py
