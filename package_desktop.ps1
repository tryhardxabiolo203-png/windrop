$ErrorActionPreference = "Stop"
$dst = "$env:USERPROFILE\Desktop\Windrop App"
New-Item -ItemType Directory -Force -Path $dst | Out-Null

Copy-Item -Force "C:\Users\xabio\Desktop\jb\windrop\dist\Windrop.exe" "$dst\Windrop.exe"
Copy-Item -Force "C:\Users\xabio\Desktop\jb\windrop\icon.ico"          "$dst\icon.ico"
Copy-Item -Force "C:\Users\xabio\Desktop\jb\windrop\icon.png"          "$dst\icon.png"
Copy-Item -Force "C:\Users\xabio\Desktop\jb\windrop\install.ps1"       "$dst\instalar_arranque.ps1"
Copy-Item -Force "C:\Users\xabio\Desktop\jb\windrop\build_exe.ps1"     "$dst\rebuild.ps1"

$src = "C:\Users\xabio\Desktop\jb\windrop"
foreach ($f in @("main.py","server.py","ble.py","make_icon.py","make_shortcut.ps1")) {
    Copy-Item -Force "$src\$f" "$dst\$f"
}

$readme = @'
WINDROP - iPhone a Windows
==========================

Windrop.exe   -> ejecutable listo, doble clic para abrir.
icon.ico      -> icono de la app.
instalar_arranque.ps1 -> registra arranque automatico al iniciar sesion.
rebuild.ps1   -> recompila el exe desde las fuentes (requiere Python + venv).
*.py          -> fuentes de la app (Python + PySide6 + Flask).

Arranque automatico ya instalado en:
  %APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\Windrop.lnk

Para quitar del arranque: borra ese Windrop.lnk de la carpeta Startup.

Desde el iPhone: conecta a la misma WiFi, abre la URL que muestra la app.
Carpeta de entrantes aceptados: Escritorio\Fotos y Videos iPhones
'@
$readme | Out-File -Encoding utf8 "$dst\LEEME.txt"

Write-Host "carpeta: $dst"
Get-ChildItem $dst | Select-Object Name, @{N='KB';E={[math]::Round($_.Length/1KB,0)}}
