# OATH-v1.0.0　稳定联调版

主项目相对路径副本。下表为本地文件，原始压缩工程的 SHA-256 为 d3e26c8ab0ff68cd0b6198f1ca709bfa1dcaec308b661f22a7eae9140a13e976。原始游戏模型逐字节保留。

2026-12-27 · FighterRig v1 · 原创快递员

游戏取顶层 [oath.glb](oath.glb)，编辑取 [oath.blend](oath.blend)。[英雄镜头同姿势](hero.png)　[完整预览](index.html)　[交接与重建](README.md)　[数据检查](inspection.json)　[Godot 实测](engine.log)

| 文件 | SHA-256 |
| --- | --- |
| oath.glb | `65610C876E5C0E489269D95D767AD1DAC0D265D51D2B0FD368EE5FDDF57CFC04` |
| oath.blend | `5DDE9248F16CD44B7A08AC0AD48F396FF62714DB5041E3016668723FA1F0B13D` |

- GLB 大小 6,395,028 字节，1 个蒙皮网格、105,330 个三角形、87,359 个导出顶点、7 个材质表面、6 张内嵌纹理。45 骨，单顶点最多 4 骨，最大权重和偏差 1.2×10⁻⁷，退化三角形 0。静置脚底 0 米，含发型高 2.259 米。
- 沿左拳轴测得，拳套最前顶点超出 `fist_socket.L` 约 0.77 毫米。钢丝按截面渐变，护筒刚绑前臂，拳面随拳骨刚性平移。Godot 4.8 无头验证左右朝向各自伸长 4、12、18、24 厘米并归位，护筒保持，镜像与眨眼骨通过。无头检查未测 GPU 性能。
- 主项目接收独立美术件，未替换游戏版本。核验版本以 GLB 的 SHA-256 为准。早期对照件只在交付方存放在 review_v3 和 review_v4，不要混用。

