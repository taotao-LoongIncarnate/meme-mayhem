# Proof sheets are native-resolution pairs. Never redraw the source images.
Add-Type -AssemblyName System.Drawing
$here = $PSScriptRoot
$old = Join-Path (Split-Path $here) 'v3'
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
        $g.DrawString("03    /    $title",$font,[System.Drawing.Brushes]::White,24,14)
        $g.DrawString("04    /    $title",$font,[System.Drawing.Brushes]::Bisque,($a.Width+24),14)
        $g.DrawImageUnscaled($a,0,64)
        $g.DrawImageUnscaled($b,$a.Width,64)
        $sheet.Save((Join-Path $here $dest),[System.Drawing.Imaging.ImageFormat]::Png)
    } finally { $g.Dispose(); $sheet.Dispose(); $a.Dispose(); $b.Dispose() }
}
try {
    New-RonaldoPair 'Ronaldo_Studio.png' 'Compare.png' '标准棚拍 · 同机位与灯光'
    New-RonaldoPair 'Ronaldo_Detail.png' 'DetailCompare.png' '面部与肩领 · 同机位与灯光'
    New-RonaldoPair 'Ronaldo_Clay.png' 'ClayCompare.png' '全身灰模 · 同机位与灯光'
} finally {$font.Dispose()}
