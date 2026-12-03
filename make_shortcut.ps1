$s = New-Object -ComObject WScript.Shell
$lnk = $s.CreateShortcut("$env:USERPROFILE\Desktop\Windrop.lnk")
$lnk.TargetPath = "C:\Users\xabio\Desktop\jb\windrop\.venv\Scripts\pythonw.exe"
$lnk.Arguments  = "main.py"
$lnk.WorkingDirectory = "C:\Users\xabio\Desktop\jb\windrop"
$lnk.IconLocation = "C:\Users\xabio\Desktop\jb\windrop\icon.ico,0"
$lnk.Save()
Write-Host "shortcut: $env:USERPROFILE\Desktop\Windrop.lnk"
