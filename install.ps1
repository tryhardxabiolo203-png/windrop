$ErrorActionPreference = "Stop"
$exeSrc  = "C:\Users\xabio\Desktop\jb\windrop\dist\Windrop.exe"
$instDir = "$env:LOCALAPPDATA\Windrop"
$exeDst  = "$instDir\Windrop.exe"
$icoSrc  = "C:\Users\xabio\Desktop\jb\windrop\icon.ico"
$icoDst  = "$instDir\icon.ico"
$startup = [Environment]::GetFolderPath('Startup')
$startupLnk = "$startup\Windrop.lnk"
$desktopLnk = "$env:USERPROFILE\Desktop\Windrop.lnk"

New-Item -ItemType Directory -Force -Path $instDir | Out-Null
Copy-Item -Force $exeSrc $exeDst
Copy-Item -Force $icoSrc $icoDst

function Make-Lnk($path) {
    $s = New-Object -ComObject WScript.Shell
    $lnk = $s.CreateShortcut($path)
    $lnk.TargetPath       = $exeDst
    $lnk.WorkingDirectory = $instDir
    $lnk.IconLocation     = "$icoDst,0"
    $lnk.Description      = "Windrop - iPhone a Windows"
    $lnk.Save()
}

Make-Lnk $startupLnk
Make-Lnk $desktopLnk

Write-Host "exe:     $exeDst"
Write-Host "startup: $startupLnk"
Write-Host "desktop: $desktopLnk"
