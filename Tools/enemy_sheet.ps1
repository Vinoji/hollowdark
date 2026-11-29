# Chapter 1 enemy sheet: Saved/Shots/enemy_lineup.png (Saved/enemy_sheet.py) + names and notes
#   -> Saved/Shots/Chapter1_Enemy_Sheet.png
Add-Type -AssemblyName System.Drawing
$root = Split-Path -Parent $PSScriptRoot
$src = [System.Drawing.Image]::FromFile("$root\Saved\Shots\enemy_lineup.png")
$W = 1600; $H = 770
$bmp = New-Object System.Drawing.Bitmap $W, $H
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = 'AntiAlias'; $g.TextRenderingHint = 'AntiAliasGridFit'; $g.InterpolationMode = 'HighQualityBicubic'
$g.Clear([System.Drawing.Color]::FromArgb(11, 15, 20))

$white = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(242, 246, 255))
$dim = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(150, 160, 178))
$red = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(211, 47, 47))
$fT = New-Object System.Drawing.Font 'Segoe UI', 30, ([System.Drawing.FontStyle]::Bold)
$fS = New-Object System.Drawing.Font 'Segoe UI', 13
$fN = New-Object System.Drawing.Font 'Segoe UI', 13, ([System.Drawing.FontStyle]::Bold)
$fB = New-Object System.Drawing.Font 'Segoe UI', 10.5

$g.DrawString('THE LOST FOREST', $fT, $white, 40, 26)
$g.FillRectangle($red, 44, 82, 90, 4)
$g.DrawString('Chapter 1  -  Enemies   (the boy on the left for size)', $fS, $dim, 42, 96)

# line-up: the band with the figures
$g.DrawImage($src, (New-Object System.Drawing.Rectangle 0, 140, 1600, 360), (New-Object System.Drawing.Rectangle 0, 250, 1600, 360), 'Pixel')

$cards = @(
  @(70,   'THE BOY',      'hero, ~95 cm', "Sneak: Ctrl`nHide: still in tall reeds"),
  @(255,  'HUNTER',       'x4: first water, drowned forest, searchlight stretch, camp patrol', "Patrols, searches noises`nSees 11.5 m ahead`nHears running / splashing"),
  @(450,  'SECURITY BOT', 'guard at the first fence', "Stands, turns every 6 s`nSees 8 m`nPass: reeds beside him"),
  @(665,  'ENFORCER',     'crate-yard patrol', "Walks the yard behind the wall`nHears crates scrape"),
  @(885,  'RIOT UNIT',    'camp guard by the lantern', "Stands, turns every 6 s`nSees 8 m`nPass: reeds beside him"),
  @(1165, 'HOUND',        'drowned-forest water patrol', "Fast patrol (135)`nSplashes - you hear it coming"),
  @(1470, 'SENTRY DOG',   'the ambush', "Waits in the dark, charges`nRun and jump the logs`nStops at the high ground")
)
$y0 = 520
foreach ($c in $cards) {
  $cx = [int]$c[0]; $cw = 200; $x = [Math]::Max(8, [Math]::Min($W - $cw - 8, $cx - $cw / 2))
  $g.FillRectangle($red, $x, $y0, 26, 3)
  $g.DrawString($c[1], $fN, $white, $x, $y0 + 8)
  $g.DrawString($c[2], $fB, $dim, (New-Object System.Drawing.RectangleF $x, ($y0 + 34), $cw, 60))
  $g.DrawString($c[3], $fB, $white, (New-Object System.Drawing.RectangleF $x, ($y0 + 100), $cw, 120))
}
$g.DrawString('All enemies: black shapes, light shines out of the eyes (hunters: night-vision goggles) - white when calm, red when they spot you; the beam shows where they look.  Chase 410 (dog 425), the boy runs 380: jump obstacles to escape.', $fB, $dim, 40, ($H - 50))
$out = "$root\Saved\Shots\Chapter1_Enemy_Sheet.png"
$bmp.Save($out, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose(); $src.Dispose()
"SHEET $out"
