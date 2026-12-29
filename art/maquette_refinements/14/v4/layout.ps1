# Proof sheets are native-resolution pairs. Never redraw the source images.
param([switch]$Stage)
Add-Type -AssemblyName System.Drawing
$here = if ($Stage) {Join-Path $PSScriptRoot 'studies/final'} else {$PSScriptRoot}
$old = Join-Path (Split-Path $PSScriptRoot) 'v3'
$font=[System.Drawing.Font]::new('Microsoft YaHei UI',18,[System.Drawing.FontStyle]::Bold)
function New-RonaldoPair([string]$source,[string]$dest,[string]$title){
    $a=[System.Drawing.Image]::FromFile((Join-Path $old $source))
    $b=[System.Drawing.Image]::FromFile((Join-Path $here $source))
    if($a.Width -ne $b.Width -or $a.Height -ne $b.Height){throw 'plate mismatch'}
    $sheet=[System.Drawing.Bitmap]::new(($a.Width*2),($a.Height+64),[System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
    $g=[System.Drawing.Graphics]::FromImage($sheet)
    try{
        $g.Clear([System.Drawing.Color]::FromArgb(37,29,33))
        $g.TextRenderingHint=[System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
        $g.DrawString("$left    /    $title",$font,[System.Drawing.Brushes]::White,24,14)
        $g.DrawString("04 B    /    $title",$font,[System.Drawing.Brushes]::Bisque,($a.Width+24),14)
        $g.PageUnit=[System.Drawing.GraphicsUnit]::Pixel
        foreach ($picture in @($a,$b)) {
            $x=if ($picture -eq $a) {0} else {$a.Width}
            $destRect=[System.Drawing.Rectangle]::new($x,64,$picture.Width,$picture.Height)
            $g.DrawImage($picture,$destRect,0,0,$picture.Width,$picture.Height,[System.Drawing.GraphicsUnit]::Pixel)
        }
        $sheet.Save((Join-Path $here $dest),[System.Drawing.Imaging.ImageFormat]::Png)
    } finally { $g.Dispose(); $sheet.Dispose(); $a.Dispose(); $b.Dispose() }
}
try {
    $left='03'
    New-RonaldoPair 'Ronaldo_Studio.png' 'Compare.png' '标准棚拍 · 同机位与灯光'
    New-RonaldoPair 'Ronaldo_Detail.png' 'DetailCompare.png' '面部与肩领 · 同机位与灯光'
    New-RonaldoPair 'Ronaldo_Clay.png' 'ClayCompare.png' '全身灰模 · 同机位与灯光'
    $old = Join-Path $PSScriptRoot 'first'
    $left='04 A'
    New-RonaldoPair 'Ronaldo_Studio.png' 'Passes.png' '第四版 · 全身调整前后'
    New-RonaldoPair 'Ronaldo_Clay.png' 'ClayPasses.png' '第四版 · 全身调整前后'
} finally {$font.Dispose()}
