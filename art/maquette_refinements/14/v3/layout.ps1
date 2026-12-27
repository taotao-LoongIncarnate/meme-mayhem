# Run with PowerShell 7. Two static proof sheets. Source images are read-only.
Add-Type -AssemblyName System.Drawing
$here = $PSScriptRoot
$art = (Get-Item -LiteralPath $here).Parent.Parent.Parent.FullName
$old = Join-Path $art 'maquettes/ronaldo'
$concept = Join-Path $art 'concepts/克里斯蒂亚诺·罗纳尔多_Siuuu_三维卡通人物设定手板_主姿势与三视图.png'
$font = [System.Drawing.Font]::new("Microsoft YaHei UI",23,[System.Drawing.FontStyle]::Bold)
$small = [System.Drawing.Font]::new("Microsoft YaHei UI",14)
function New-RonaldoProof([string] $name, [bool] $reference) {
    $bitmap = [System.Drawing.Bitmap]::new(1920,1336,[System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
    $g = [System.Drawing.Graphics]::FromImage($bitmap)
    $g.Clear([System.Drawing.Color]::FromArgb(38,29,34))
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $left = if($name -eq 'Passes.png'){ Join-Path (Split-Path $here) 'Ronaldo_Studio.png' } elseif($reference){ $concept } else { Join-Path $old 'Ronaldo_Studio.png' }
    $a = [System.Drawing.Image]::FromFile($left)
    $b = [System.Drawing.Image]::FromFile((Join-Path $here 'Ronaldo_Studio.png'))
    try {
        if($reference){
            $g.DrawString('14   /   手板主姿势',$font,[System.Drawing.Brushes]::White,30,11)
            $g.DrawString('取设定图左栏，等比排版。手板与模型的透视及用光各自保留。',$small,[System.Drawing.Brushes]::Wheat,33,56)
            $g.InterpolationMode=[System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
            $sourceWidth=[int]($a.Width*0.316)
            $height=1192
            $width=[int]($height*$sourceWidth/$a.Height)
            $rect=[System.Drawing.Rectangle]::new([int]((960-$width)/2),120,$width,$height)
            $g.DrawImage($a,$rect,0,0,$sourceWidth,$a.Height,[System.Drawing.GraphicsUnit]::Pixel)
        } else {
            $label = if($name -eq 'Passes.png'){'14   /   第二轮候选'}else{'14   /   原归档'}
            $g.DrawString($label,$font,[System.Drawing.Brushes]::White,30,11)
            $g.DrawString('原版全身图原尺寸排版',$small,[System.Drawing.Brushes]::Wheat,33,56)
            $g.DrawImage($a,[System.Drawing.Rectangle]::new(0,96,960,1240),0,0,960,1240,[System.Drawing.GraphicsUnit]::Pixel)
        }
        $g.DrawString('14   /   第三轮精修',$font,[System.Drawing.Brushes]::White,990,11)
        $sub = if($reference){'固定姿势三维雕塑   ·   正交相机'}else{'同一正交角度、画幅、四盏面光和色彩管理   ·   960 × 1240'}
        $g.DrawString($sub,$small,[System.Drawing.Brushes]::Wheat,993,56)
        $g.DrawImage($b,[System.Drawing.Rectangle]::new(960,96,960,1240),0,0,960,1240,[System.Drawing.GraphicsUnit]::Pixel)
        $bitmap.Save((Join-Path $here $name),[System.Drawing.Imaging.ImageFormat]::Png)
    } finally {
        $a.Dispose()
        $b.Dispose()
        $g.Dispose()
        $bitmap.Dispose()
    }
}
try {
    New-RonaldoProof 'Compare.png' $false
    New-RonaldoProof 'Reference.png' $true
    New-RonaldoProof 'Passes.png' $false
} finally {
    $font.Dispose()
    $small.Dispose()
}
