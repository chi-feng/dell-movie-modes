$ErrorActionPreference = 'Stop'
$python = (Get-Command pythonw.exe).Source
$app = (Resolve-Path (Join-Path $PSScriptRoot 'MovieModes.pyw')).Path
$shell = New-Object -ComObject WScript.Shell
foreach ($folder in 'Desktop','Programs') {
    $file = Join-Path ([Environment]::GetFolderPath($folder)) 'Movie Modes.lnk'
    $link = $shell.CreateShortcut($file)
    if ((Test-Path $file) -and ($link.Arguments -notlike '*MovieModes.pyw*')) { throw "Existing shortcut at $file" }
    $link.TargetPath = $python
    $link.Arguments = '-I "' + $app + '"'
    $link.WorkingDirectory = $PSScriptRoot
    $icon = 'C:\Program Files (x86)\K-Lite Codec Pack\MPC-HC64\mpc-hc64.exe'
    if (Test-Path $icon) { $link.IconLocation = "$icon,0" }
    if ($folder -eq 'Desktop') { $link.Hotkey = 'CTRL+ALT+M' }
    $link.Save()
    Write-Output "$file  $($shell.CreateShortcut($file).Hotkey)"
}
