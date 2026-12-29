# 离线复用条件

## 版本与来源

| 输入或产物 | SHA-256 |
|---|---|
| 1.2 掌垫版 GLB | `30107a1dceec06b351b154f33a8961fd4ff4e7f05cef71f4268d426d72042b0d` |
| 1.2 对应 Blender 工程 | `05d7ba724dd41881712a97309bbd2c02ed3ee314c8e38a9ef175e1493e4034ed` |
| 旧 proof 增量，仅留指纹 | `bf9bd7863ca59a1655631ab8f7a53f66d57cc8513e05e815a48f6a16e9cce4b6` |
| 选定 relief 增量 | `f9422e2707b7f29815d78ae742c8c220d437648c95f378bf9e550a240aac4b86` |

GLB 和原工程沿用已有的 `art/playable/echo_v12/bearing/` 资产，无需在交接区再保存角色。动作输入来自冻结试玩 2b866e6d 的 5414d48c。原始矩阵来源指纹在 [poses.json](evidence/poses.json) 的 source 字段。归档时仅把该字段中的 14 个本机绝对路径缩短为原文件名，保留全部摘要。其余 live、capture 和 previous 三个字段与原始输入逐项一致。原始和归档输入的文件摘要分别见 [lineage.json](evidence/lineage.json)。

## 实际改动

[relief/delta.json](relief/delta.json) 记录以米为单位、Y 朝上的 glTF 静息坐标。from 是旧位置，to 是绝对目标位置。prior 和 weights 是改动前后的整组权重。id 限于其 zone 指定的面组，不能当作 Blender 全局点号。1,250 条记录含 UV 拆点，分布在 986 个不同的源位置。同位置条目的目标和权重已核对一致。

- Skin 只改右掌 159 个坐标，最大位移 6.07 毫米。拇指尖、四长指、手腕、左手握板和肩袖保持原状。
- Canvas 双侧后袋下方 52 个裤片坐标向内收，最大约 4.19 毫米。1,091 个导出顶点调整骨盆与原侧大腿间的权重，单点最大转移 49.47 个百分点。坐标和权重计数有重合。没有按帧切换或新增骨骼。
- [relax.py](scripts/relax.py) 中左髋的 fan 与 spread 为 42 和 0.62，后片 strength、side、back、relief 分别为 0.49、0.47、20、4.2。最终内侧过渡从中轴外 84 毫米开始，横向跨度 74 毫米，高度从 721 至 813 毫米渐变。两侧袋片均在 813 毫米以上。所选值见 [stretch.json](relief/stretch.json) 的 selected.point。

## 需要复用时

本次没有运行 Blender。以下为原脚本的输入约定。使用单独的临时目录，不直接在已归档目录运行。按项目共用队列约定核准具体工作目录、输入指纹和命令，只使用后台 CPU，队列只允许一个任务运行。旧队列票与旧核准路径不适用于新副本。

1. 在独立目录中保留下述层级。把 [apply.py](scripts/apply.py) 和**仅此次选定的** [delta.json](relief/delta.json) 放在同一级，脚本不会自动寻找 relief 子目录。先校验原始 blend 文件的实际 SHA-256，脚本本身只核对增量声明，外部调用方负责验证原件。
2. 在 repair 目录，以项目的 Blender 4.5.18 执行 `-b -t 2 --factory-startup --disable-autoexec --python-exit-code 1 -P apply.py --`。原脚本按 `(x,-z,y)` 还原坐标，检查位置、旧权重、骨骼、拓扑、材质和 UV 名称，目标文件为同级 `echo_repaired.blend`，已存在则拒绝覆盖。本轮没有执行此步，不提供已通过 Blender 实际写入的保证。
3. 若只复核数值，可将 [relax.py](scripts/relax.py) 与 [poses.json](evidence/poses.json) 放入另一个同结构的空 repair 工作副本，使用经核准的 `python.exe -B -X utf8 relax.py`。会按顺序生成张力记录、常规记录、独立样本、增量和两张对照图。脚本只读取原 GLB，不导出游戏文件。失败分支会提前返回，不能仅凭退出码判断通过。旧 [proof.py](scripts/proof.py) 仅存档，不参与选定增量的应用。

```text
playable/
  echo_v12/bearing/echo.blend
  echo_v12/bearing/echo.glb
  echo_v13/repair/apply.py
  echo_v13/repair/delta.json
```

[逐姿势 CSV](evidence/poses.csv) 中每个姿势按原件、proof、relief 三行排列。新增计数均相对同姿势原件。保留原始报告里的 legacy 子项，可与最早被拦截的试形对照。全档文件指纹见 [SHA256SUMS.txt](SHA256SUMS.txt)。
