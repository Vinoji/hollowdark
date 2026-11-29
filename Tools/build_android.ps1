# Builds, cooks and packages the Android APK (arm64, ASTC) into Builds\Android and checks the result.
# Uses JDK 21 (Android Studio's JDK 25 breaks Gradle 8.13). Close the editor first.
# Usage: build_android.ps1   (log: Saved\Logs\build_android.log)
param([switch]$Iterative)
$cookOptions = @()
if ($Iterative) { $cookOptions += '-iterativecooking' }
$project = "C:\vinoji\Unreal\Hollowlight\Hollowlight.uproject"
$log = "C:\vinoji\Unreal\Hollowlight\Saved\Logs\build_android.log"
$env:JAVA_HOME = "C:\Program Files\Microsoft\jdk-21.0.12.101-hotspot"
& "C:\Program Files\Epic Games\UE_5.8\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun "-project=$project" -noP4 `
    -platform=Android -cookflavor=ASTC -clientconfig=Development -build -cook @cookOptions -stage -pak -package `
    -archive "-archivedirectory=C:\vinoji\Unreal\Hollowlight\Builds\AndroidArchive" -utf8output -unattended *> $log
$code = $LASTEXITCODE
"UAT exit code: $code"
Select-String -Path $log -Pattern "BUILD SUCCESSFUL|BUILD FAILED|AutomationTool exiting with ExitCode|Error:" | Select-Object -Last 8 | ForEach-Object { $_.Line }
if ($code -ne 0) { exit $code }
$apk = Get-ChildItem "C:\vinoji\Unreal\Hollowlight\Builds\AndroidArchive" -Recurse -Filter *.apk -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if ($code -eq 0 -and $apk) {
    New-Item -ItemType Directory -Force "C:\vinoji\Unreal\Hollowlight\Builds\Android" | Out-Null
    Copy-Item $apk.FullName "C:\vinoji\Unreal\Hollowlight\Builds\Android\Hollowdark-arm64.apk" -Force
    "APK {0}  {1:N0} MB  {2}" -f $apk.Name, ($apk.Length / 1MB), $apk.LastWriteTime
    # game data lives in the OBB (bPackageDataInsideApk=False): install pushes it to Android/obb/<package>/
    $obb = Get-ChildItem "C:\vinoji\Unreal\Hollowlight\Builds\AndroidArchive" -Recurse -Filter *.obb -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($obb) {
        Copy-Item $obb.FullName "C:\vinoji\Unreal\Hollowlight\Builds\Android\$($obb.Name)" -Force
        "OBB {0}  {1:N0} MB" -f $obb.Name, ($obb.Length / 1MB)
    }
}
