# Builds ONE shareable APK with all game data inside (no OBB) -> Builds\Share\Hollowdark.apk
# Turns bPackageDataInsideApk on only for this build and restores DefaultEngine.ini afterwards, so the normal
# build_android.ps1 / deploy_android.ps1 (APK + OBB) keep working. Close the editor first.
# Install on any arm64 phone (Android 10+): copy the APK over, open it, allow "Install unknown apps".
# Usage: build_android_share.ps1   (log: Saved\Logs\build_android_share.log)
$root = "C:\vinoji\Unreal\Hollowlight"
$project = "$root\Hollowlight.uproject"
$ini = "$root\Config\DefaultEngine.ini"
$log = "$root\Saved\Logs\build_android_share.log"
$archive = "$root\Builds\AndroidShareArchive"
$env:JAVA_HOME = "C:\Program Files\Microsoft\jdk-21.0.12.101-hotspot"

$original = [IO.File]::ReadAllText($ini)
try {
    [IO.File]::WriteAllText($ini, $original.Replace("bPackageDataInsideApk=False", "bPackageDataInsideApk=True"))
    & "C:\Program Files\Epic Games\UE_5.8\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun "-project=$project" -noP4 `
        -platform=Android -cookflavor=ASTC -clientconfig=Development -build -cook -stage -pak -package `
        -archive "-archivedirectory=$archive" -utf8output -unattended *> $log
    $code = $LASTEXITCODE
}
finally {
    [IO.File]::WriteAllText($ini, $original)
}
"UAT exit code: $code"
Select-String -Path $log -Pattern "BUILD SUCCESSFUL|BUILD FAILED|AutomationTool exiting with ExitCode|Error:" | Select-Object -Last 8 | ForEach-Object { $_.Line }
$apk = Get-ChildItem $archive -Recurse -Filter *.apk -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if ($code -eq 0 -and $apk) {
    New-Item -ItemType Directory -Force "$root\Builds\Share" | Out-Null
    Copy-Item $apk.FullName "$root\Builds\Share\Hollowdark.apk" -Force
    "SHARE APK {0:N0} MB  {1}" -f ($apk.Length / 1MB), "$root\Builds\Share\Hollowdark.apk"
    $obb = Get-ChildItem $archive -Recurse -Filter *.obb -ErrorAction SilentlyContinue
    if ($obb) { "WARNING: an OBB was still produced: $($obb.FullName)" }
}
