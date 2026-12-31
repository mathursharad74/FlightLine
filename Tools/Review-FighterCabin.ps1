param(
    [string]$ValidationDir = (Join-Path $PSScriptRoot '../WindowsBuild/Flightline/Saved/Validation'),
    [string]$Output = (Join-Path $PSScriptRoot '../Saved/Validation/fighter-angle-contact-sheet.png')
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$source = (Resolve-Path -LiteralPath $ValidationDir).Path
$reportFile = Get-Item -LiteralPath (Join-Path $source 'unreal-cabin-gap-review.json')
$report = Get-Content -LiteralPath $reportFile.FullName -Raw | ConvertFrom-Json
$expected = @('forward-wide','left','right','rear','floor','roof','lean-left','lean-right','lean-forward-floor','lean-rear-roof','panel-close','panel-oblique','door-left-framed','door-right-framed','left-console','right-console','sun-direct','sun-edge','sun-away')
$rows = @($report.captures)
if ($rows.Count -ne $expected.Count) { throw "Expected $($expected.Count) angles; got $($rows.Count)." }
$cellW = 480; $cellH = 293; $cols = 4
$sheet = [System.Drawing.Bitmap]::new($cellW * $cols, $cellH * [int][Math]::Ceiling($expected.Count / $cols))
$gfx = [System.Drawing.Graphics]::FromImage($sheet)
$font = [System.Drawing.Font]::new('Segoe UI',12)
$sun = @{}
try {
    $gfx.Clear([System.Drawing.Color]::FromArgb(17,22,25))
    $gfx.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    for ($i=0; $i -lt $expected.Count; ++$i) {
        $name = $expected[$i]
        $row = $rows[$i]
        if (!$row.saved -or $row.file -ne "cabin-$name.png") { throw "Missing or out-of-order capture: $name" }
        $shot = Get-Item -LiteralPath (Join-Path $source $row.file)
        if ($shot.LastWriteTimeUtc -gt $reportFile.LastWriteTimeUtc -or $shot.LastWriteTimeUtc -lt $reportFile.LastWriteTimeUtc.AddSeconds(-100)) { throw "Stale capture: $name" }
        $bmp = [System.Drawing.Bitmap]::FromFile($shot.FullName)
        try {
            if ($bmp.Width -ne $row.width -or $bmp.Height -ne $row.height) { throw "Resolution mismatch: $name" }
            $x = $cellW * ($i % $cols); $y = $cellH * [int][Math]::Floor($i / $cols)
            $gfx.DrawImage($bmp,$x,$y,$cellW,270)
            $gfx.DrawString(('{0:D2}  {1}' -f ($i+1),$name),$font,[System.Drawing.Brushes]::Gainsboro,$x+10,$y+270)
            if ($name.StartsWith('sun-')) {
                # Relative image comparison only. Atmosphere, clouds and specular lighting
                # change as well; these samples cannot isolate the material by themselves.
                $samples = [System.Collections.Generic.List[double]]::new()
                for ($py=[int]($bmp.Height*.13);$py -lt [int]($bmp.Height*.44);$py+=5) {
                    for ($px=[int]($bmp.Width*.45);$px -lt [int]($bmp.Width*.68);$px+=5) {
                        $c=$bmp.GetPixel($px,$py)
                        $samples.Add(.2126*$c.R+.7152*$c.G+.0722*$c.B)
                    }
                }
                $samples.Sort()
                $sun[$name]=[Math]::Round($samples[[int][Math]::Floor(($samples.Count-1)*.95)],2)
            }
        } finally { $bmp.Dispose() }
    }
    $destination = [System.IO.Path]::GetFullPath($Output)
    [System.IO.Directory]::CreateDirectory([System.IO.Path]::GetDirectoryName($destination)) | Out-Null
    $sheet.Save($destination,[System.Drawing.Imaging.ImageFormat]::Png)
    [pscustomobject]@{ angles=$expected.Count; adapter=$report.adapter; rhi=$report.rhi; sun_roi_p95_luma=$sun; contact_sheet=$destination } | ConvertTo-Json -Depth 4
} finally { $gfx.Dispose(); $font.Dispose(); $sheet.Dispose() }
