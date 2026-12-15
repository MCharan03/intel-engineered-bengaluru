Add-Type -AssemblyName System.Drawing
$labels=@('ಮಲ್ಲಿಗೆ','ಉಡುಪಿ ದರ್ಶಿನಿ','ನಗರ ಕೇಂದ್ರ','ಪುಸ್ತಕ ಮನೆ','ಬಸವನಗುಡಿ','ಸಹಕಾರಿ','ಮಾರುಕಟ್ಟೆ','ಲಕ್ಷ್ಮಿ','ಕೆರೆ ಉದ್ಯಾನ','ವಿವೇಕ')
for($i=0;$i -lt $labels.Length;$i++){
 $file=Join-Path $PSScriptRoot "../assets/district/sign$i.png"
 $source=[Drawing.Image]::FromFile((Resolve-Path $file))
 $bmp=[Drawing.Bitmap]::new($source); $source.Dispose()
 $g=[Drawing.Graphics]::FromImage($bmp)
 $g.TextRenderingHint=[Drawing.Text.TextRenderingHint]::AntiAliasGridFit
 $font=[Drawing.Font]::new('Nirmala UI',25,[Drawing.FontStyle]::Bold)
 $g.DrawString($labels[$i],$font,[Drawing.Brushes]::AntiqueWhite,36,21)
 $g.Dispose();$font.Dispose();$bmp.Save((Resolve-Path $file),[Drawing.Imaging.ImageFormat]::Png);$bmp.Dispose()
}
