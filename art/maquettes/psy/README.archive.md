# 41 朴载相（PSY）｜骑马舞

> 仓库副本。带本机路径的棚拍图仅保留脱敏预览。脚本复验须在具备原件的独立副本执行，并确保 Blender 4.5 LTS 可由命令行找到。

[棚拍主图](preview/PSY_Studio.png) · [正侧背三视图](PSY_Views.png) · [脸与交腕近景](preview/PSY_Detail.png)
可编辑 Blender 场景（本机原件 `PSY.blend`） · [独立 GLB](PSY.glb) · [建模脚本](sculpt.py) · [复验脚本](verify.py) · [数据与摘要](validation.json)

## 观看与编辑

主图从正面向人物右侧偏约 10°，让上层右拳、下层左拳和黑领结分别可见。三视图从左到右是同一件雕塑的正面、朝画面左侧的侧面和背面。近景从另一侧查看墨镜、笑纹、牙齿、领结和两层袖口。所有图片均由真实网格在 Blender 4.5.18 LTS 中用 Cycles CPU 渲染。

以主项目 `art/concepts/朴载相_骑马舞_三维卡通人物设定手板_主姿势与三视图.png` 和 `第三组_库里与朴载相_静态手板交接.md` 为依据。按交接稿将舞台蓝礼服与交腕、抬腿、黑白鞋组合。取首列的开怀笑和单脚屈膝姿势，用其余三列比对轮廓、发型和服装。没有另做站姿或表情变体。

- 在 Blender 中直接展开 01 至 08 集合，可分别调整面部、墨镜、发型、上衣、领结、双臂、裤袜和鞋。部分衣物、镜片保留厚度和倒角修改器。拳掌及裤腿已合并重塑，调整指节和褶皱可编辑网格或重建。
- 90 集合包含正交相机、四盏面光和无缝棚拍地面。GLB 仅含人物和 PBR 材质，保留基色、金属度和粗糙度。Blender 的程序化皮肤与织物微纹理、灯光及 AgX 显色不会随 GLB 导出，外部查看器的反光和色调会不同。
- 独立静态数字雕塑，无骨骼、动作、驱动器、NLA 轨道、形态键、音频、视频或游戏接入。

## 接触和误差

采用米制，Z 向上，正脸朝 −Y。成品姿势从鞋底到最高发梢约 1.717 米，仅表示数字模型尺度。左脚为唯一支撑脚，鞋跟与前掌均在 Z = 0 平面，棚拍地面下移 0.01 毫米以避免重面。右鞋最低点约 205 毫米。交腕以视觉贴合为准，两手与手腕的双向顶点至对侧表面最近采样距离约 0.41 毫米，保留极小空隙。这是采样估计，不能作为加工公差。

与手板相比，脸颊、下巴和拳指较饱满，梳发分束更规整，膝部褶皱更简化。镜片高光会随光位变化。姿势与面部是卡通化手塑取舍，没有真人扫描数据。

## 复验

两种格式各读回 50 个角色网格、597,518 个三角面、31 种材质。报告不计摄影棚。逐件检查网格合法性、有限坐标、三角面面积、材质分配、包围盒和表面积，并核对 GLB 二进制索引、法线与 PBR 参数。脚本检查 29 组关键曲面之间的三角面交叉，涵盖两手、袖筒、袖扣和袖口与两手的关系，以及两片衣摆与裤装的关系。碰撞检查仅覆盖列明的配对，非全场景自交或封闭性证明。发束、缝线、衣物等有独立或重叠的装饰壳体。未验证实物承重、重心、打印壁厚或支架，不能据此判断实体能否单脚站稳。

在本目录用 Blender 4.5.18 自带的 Python 执行。下面的 PowerShell 命令用低优先级后台进程复验现有文件，成功时更新 `validation.json`。若只想检查两种模型且不写入报告，将最后一行的 `'--images'` 换成 `'check'`。

```powershell
$blender = (Get-Command blender -CommandType Application -ErrorAction Stop).Source
function Invoke-PsyBlender([string]$scriptName, [string]$mode) {
    $arguments = @('-b','-t','2','--factory-startup','--python-exit-code','1','-P',$scriptName,'--',$mode)
    $task = Start-Process -FilePath $blender -ArgumentList $arguments -WorkingDirectory (Get-Location).Path -WindowStyle Hidden -PassThru
    $task.PriorityClass = 'BelowNormal'
    $task.WaitForExit()
    if ($task.ExitCode -ne 0) { throw "Blender exit $($task.ExitCode)" }
}
Invoke-PsyBlender 'verify.py' '--images'
```

如需重建，先在副本中运行 `Invoke-PsyBlender 'sculpt.py' 'final'`，再运行复验。重建会覆盖同名模型和三张图片，试样与中间文件位于 `.runs/`。脚本不联网，不依赖外部贴图。渲染和网格重塑结果可能受 Blender 构建、硬件和降噪影响，交付文件以报告中的 SHA-256 为准。
