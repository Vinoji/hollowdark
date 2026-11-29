# Package Hollowlight for Windows (Shipping) into Build\Windows\Hollowlight.exe.
# Close the Unreal editor first (RunUAT fails with OtherCompilationError while it is open).
# Run:  powershell -ExecutionPolicy Bypass -File Tools\package_windows.ps1
$ErrorActionPreference = "Stop"
$proj = Split-Path -Parent $PSScriptRoot
$ue = (Get-ChildItem "C:\Program Files\Epic Games" -Directory | Where-Object Name -like "UE_5.8*" | Select-Object -First 1).FullName
if (Get-Process UnrealEditor -ErrorAction SilentlyContinue) { throw "Close the Unreal editor first." }
& "$ue\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun `
    -project="$proj\Hollowlight.uproject" -noP4 -platform=Win64 -clientconfig=Shipping `
    -build -cook -stage -pak -archive -archivedirectory="$proj\Build" `
    -map=/Game/Forest/Lvl_Forest01+/Game/Ruins/Lvl_Ruins02+/Game/Desert/Lvl_Desert03 -utf8output -unattended
if ($LASTEXITCODE -ne 0) { throw "RunUAT failed: $LASTEXITCODE" }
# credits and licences next to the exe
Copy-Item "$proj\Docs\Credits.txt", "$proj\Docs\OFL_CrimsonText.txt" "$proj\Build\Windows\" -Force
Write-Output "PACKAGE_OK $proj\Build\Windows\Hollowlight.exe"
