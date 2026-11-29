param([string]$Device = '')
# Update the APK, OBB and memory-mapped game files; preserve the app's save data.
# 'Continue': adb writes progress and "No such file" (size checks) to stderr; failures are caught by exit codes below
$ErrorActionPreference = 'Continue'
$adb = 'C:\Users\vinov\AppData\Local\Android\Sdk\platform-tools\adb.exe'
$pkg = 'com.lifeglitchtoons.hollowdark'
$root = Split-Path $PSScriptRoot -Parent
$staged = Join-Path $root 'Saved\StagedBuilds\Android_ASTC\Hollowlight'
$remote = "/sdcard/Android/data/$pkg/files/UnrealGame/Hollowlight/Hollowlight"
function Invoke-DeviceAdb {
    param([string[]]$AdbArgs)
    $targetArgs = @()
    if ($Device) { $targetArgs = @('-s', $Device) }
    # adb prints transfer progress on stderr: with 'Stop' that became a terminating error; rely on the exit code
    $ErrorActionPreference = 'Continue'
    $result = & $adb @targetArgs @AdbArgs 2>&1
    $exitCode = $LASTEXITCODE
    $result | ForEach-Object { Write-Output "$_" }
    if ($exitCode -ne 0) { throw "ADB failed ($exitCode): $($AdbArgs -join ' ')" }
}
Invoke-DeviceAdb -AdbArgs @('get-state')
Invoke-DeviceAdb -AdbArgs @('shell', 'am', 'force-stop', $pkg)
Invoke-DeviceAdb -AdbArgs @('install', '-r', (Join-Path $root 'Builds\Android\Hollowdark-arm64.apk'))
Invoke-DeviceAdb -AdbArgs @('shell', 'mkdir', '-p', "/sdcard/Android/obb/$pkg")
$obb = Get-ChildItem (Join-Path $root "Builds\Android") -Filter "main.*.$pkg.obb" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
function Push-Verified {
    param([string]$LocalFile, [string]$RemoteFile)
    # already there and identical (e.g. a re-run after a dropped Wi-Fi link): skip the transfer. Same size alone is not
    # enough (a rebuilt OBB can keep its size), so compare MD5 checksums.
    $existing = (& $adb @targetArgs shell stat -c '%s' $RemoteFile 2>$null | Select-Object -Last 1) -as [long]
    if ($existing -eq (Get-Item -LiteralPath $LocalFile).Length) {
        $remoteMd5 = ("$(& $adb @targetArgs shell md5sum $RemoteFile 2>$null)" -split '\s+')[0]
        if ($remoteMd5 -and $remoteMd5 -eq (Get-FileHash -LiteralPath $LocalFile -Algorithm MD5).Hash.ToLower()) {
            Write-Output "UNCHANGED $RemoteFile"
            return
        }
    }
    for ($attempt = 1; $attempt -le 3; $attempt++) {
        try {
            Invoke-DeviceAdb -AdbArgs @('push', $LocalFile, $RemoteFile)
            $remoteLength = (Invoke-DeviceAdb -AdbArgs @('shell', 'stat', '-c', '%s', $RemoteFile) | Select-Object -Last 1) -as [long]
            if ($remoteLength -eq (Get-Item -LiteralPath $LocalFile).Length) {
                Write-Output "VERIFIED $RemoteFile ($remoteLength bytes)"
                return
            }
        } catch {
            if ($attempt -eq 3) { throw }
            Write-Output "Retrying transfer $attempt"
        }
    }
    throw "File size mismatch: $RemoteFile"
}
Push-Verified $obb.FullName "/sdcard/Android/obb/$pkg/$($obb.Name)"
foreach ($dir in @('Content/Paks', 'Content/Movies')) {
    $local = Join-Path $staged $dir
    if (-not (Test-Path -LiteralPath $local)) { continue }
    Invoke-DeviceAdb -AdbArgs @('shell', 'mkdir', '-p', "$remote/$dir")
    foreach ($file in Get-ChildItem -LiteralPath $local -File) {
        Push-Verified $file.FullName "$remote/$dir/$($file.Name)"
    }
}
Invoke-DeviceAdb -AdbArgs @('shell', 'dumpsys', 'package', $pkg)
Write-Output 'GAME_UPDATE_DEPLOYED'
