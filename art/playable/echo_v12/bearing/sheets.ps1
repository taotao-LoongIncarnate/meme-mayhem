# Place each camera pair at native pixel size.
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$root=Join-Path $PSScriptRoot 'wrist_views'
function New-HandBoard([string]$name,[string[]]$rows) {
 $out=[Drawing.Bitmap]::new(1120,(72+528*$rows.Length))
 $g=[Drawing.Graphics]::FromImage($out)
 $g.Clear([Drawing.Color]::FromArgb(14,22,34))
 $font=[Drawing.Font]::new('Consolas',16,[Drawing.FontStyle]::Bold)
 $small=[Drawing.Font]::new('Microsoft YaHei UI',12)
 $g.DrawString('1.1    103a78bb',$font,[Drawing.Brushes]::Wheat,120,19)
 $g.DrawString('1.2    30107a1d',$font,[Drawing.Brushes]::Aquamarine,656,19)
 $kind=if ($name -eq 'left'){'38e88d29   ·   894 旧帧'}elseif($name -eq 'right'){'38e88d29  原动作'}else{'静置  ·  CPU'}
 $g.DrawString($kind,$small,[Drawing.Brushes]::LightSteelBlue,893,21)
 $r=0
 foreach ($key in $rows) {
   $y=66+528*$r
   $labels=@{'palmar'='掌心';'dorsal'='掌背';'thenar'='虎口';'web'='指根';'grip'='指腹';'reverse'='拇指';'sidewall'='侧壁';'idle'='待机';'block'='格挡';'light'='轻击';'release'='释放';'hit'='受击';'seal'='seal';'ninth'='ninth';'894'='894'}
   $g.DrawString($labels[$key],$small,[Drawing.Brushes]::WhiteSmoke,9,$y)
   $i=0
   foreach($v in 'A','C') {
    $stem=$v+'_'+$key
    $img=[Drawing.Bitmap]::FromFile("$root/$stem.png")
    $g.DrawImageUnscaled($img,(76+524*$i),$y)
    $img.Dispose()
    $i++
   }
   $r++
 }
 $out.Save("$PSScriptRoot/$name.png",[Drawing.Imaging.ImageFormat]::Png)
 $g.Dispose()
 $font.Dispose()
 $small.Dispose()
 $out.Dispose()
}
New-HandBoard 'palm' @('palmar','dorsal')
New-HandBoard 'web' @('thenar','web')
New-HandBoard 'grip' @('grip','reverse','sidewall')
New-HandBoard 'right' @('idle','block','light','release')
New-HandBoard 'left' @('hit','seal','ninth','894')


