param([Parameter(Mandatory)][string]$Game)
$ErrorActionPreference='Stop'
$Game=(Resolve-Path -LiteralPath $Game).Path
$base=Split-Path $PSScriptRoot
$dst=Join-Path $base 'work/game'
$pin=@{
    'visual/sparks.gd'='5a4d2f5786e96944831503cf09b68da21255e968b88f914cfc35d13b12d06a64'
    'stage/market.gd'='cf110bf9686d5a102792d6a988c31d3e90561a15e7406990fcee7b485a0f14d8'
    'visual/fighter_surface.gdshader'='ae2b23afda403f7d218b881077a43e05d71b2011fab2c7d5b5fb9753709ac454'
    'fighters/echo.glb'='30107a1dceec06b351b154f33a8961fd4ff4e7f05cef71f4268d426d72042b0d'
    'fighters/oath.glb'='406a4aac4623171d0478d0ac028c31b19e42d16f9731192f8b9e80d784a3a797'
}
foreach ($file in $pin.Keys) {
    if ((Get-FileHash -LiteralPath "$Game/$file").Hash -ne $pin[$file]) { throw "Wrong baseline $file" }
}
New-Item -Path "$dst/stage","$dst/visual","$base/work/profile","$base/evidence" -ItemType Directory -Force | Out-Null
foreach($file in 'visual/fighter_material.gd','stage/halo.gdshader','stage/steam.gdshader','visual/guard_field.gd'){
    Copy-Item -LiteralPath "$Game/$file" -Destination "$dst/$file"
}
Copy-Item -LiteralPath "$Game/stage/market.gd" -Destination "$dst/stage/baseline.gd"
Copy-Item -LiteralPath "$base/fx/visual/sparks.gd" -Destination "$dst/visual/sparks.gd"
foreach ($file in 'stage/market.gd','visual/fighter_surface.gdshader'){
    Copy-Item -LiteralPath "$base/$file" -Destination "$dst/$file"
}
Copy-Item -LiteralPath "$PSScriptRoot/probe.gd" -Destination "$dst/probe.gd"
Copy-Item -LiteralPath "$PSScriptRoot/lighting.gd" -Destination "$dst/lighting.gd"
Copy-Item -LiteralPath "$base/evidence/frames.jsonl" -Destination "$dst/frames.jsonl"
(Get-Content -LiteralPath "$Game/project.godot" -Encoding utf8 | Where-Object { $_ -notmatch '^theme/custom=|^run/main_scene=|^config/name=' }) | Set-Content -LiteralPath "$dst/project.godot" -Encoding utf8
