param([string]$Folder, [string]$Out, [int]$Width = 1200)
Add-Type -AssemblyName System.Drawing
New-Item -ItemType Directory -Force -Path $Out | Out-Null
Get-ChildItem -Path $Folder -Filter *.png | ForEach-Object {
    $image = [System.Drawing.Image]::FromFile($_.FullName)
    $height = [int]($image.Height * $Width / $image.Width)
    $bitmap = New-Object System.Drawing.Bitmap $Width, $height
    $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
    $graphics.InterpolationMode = 'HighQualityBicubic'
    $graphics.DrawImage($image, 0, 0, $Width, $height)
    $target = Join-Path $Out ($_.BaseName + '.jpg')
    $bitmap.Save($target, [System.Drawing.Imaging.ImageFormat]::Jpeg)
    $graphics.Dispose(); $bitmap.Dispose(); $image.Dispose()
    Write-Output $target
}
