# 19 麦凯拉·马罗尼｜不为所动

> 仓库副本。带本机路径的棚拍图仅保留脱敏预览。脚本复验须在具备原件的独立副本执行，并确保 Blender 4.5 LTS 可由命令行找到。

[棚拍全身](preview/Maroney_Studio.png) · [正面、侧面、背面](Maroney_Views.png) · [表情、银牌与双手](preview/Maroney_Detail.png)

可编辑 Blender 场景（本机原件 `Maroney.blend`） · [独立 GLB](Maroney.glb) · [建模和棚拍脚本](sculpt.py) · [复验脚本](verify.py) · [验证结果](validation.json)

## 作品

依据主项目 `art/concepts/麦凯拉·马罗尼_不为所动_三维卡通人物设定手板_主姿势与三视图.png` 及 `第四组_姚明与麦凯拉·马罗尼_静态手板交接.md` 制作。交接稿所述的领奖瞬间是这件作品的表现范围。表情仅指这一瞬间，不推断人物性格。

保留灰色立领拉链外套、宽松深色运动裤、运动鞋、高马尾、紫色绶带、银牌和花束。以手板第一列为准，人物左侧嘴角向画面右方收紧，邻近面颊上提，两边眉形和唇线略有差别。鼻尖和下巴仍在中线附近。右手握花，左手从下方托住右臂。三视图沿用同一件抱臂持花雕塑，便于检查交叠处。参考图其余三列用于校对服饰与体型。

## 文件与编辑

- `Maroney.blend` 使用 Blender 4.5.18 LTS。01 至 08 集合依次管理肖像、发型、外套、裤装、鞋、手臂、花束、奖牌。衣袖、绶带等保留厚度和倒角修改器。手与手腕、裤装主体已经分别合并塑形。可在网格层编辑，或调整脚本中的截面、曲线和接触参数进行重建。
- 90 集合包含四盏柔光、正交相机和无缝棚拍地面。预览采用 Cycles、CPU 双线程与 AgX 显色。地面下移 0.01 毫米，避免与鞋底重面。
- `Maroney.glb` 为 glTF 2.0 单一二进制文件，几何、法线和基础 PBR 材质内置，无需其他文件。只导出人物与随身物件。Blender 程序化织纹、微表面、灯光及显色设置不会随 GLB 导出，独立查看器中材质细节与棚拍会有差异。
- 静态数字雕塑。未做骨骼、动作、驱动器、音轨、视频或游戏接入。

## 复验范围

两份模型分别打开，检查 42 个角色网格、580,142 个三角面与 48 种材质。场景地面不计入。检测无效索引、非有限坐标、零面积三角面、法线和材质分配，逐件核对包围盒及表面积，比较两种文件的基色、金属度和粗糙度。检查动作、NLA 轨道、驱动器、形态键、外部依赖及序列片段。另验三张 PNG 的像素尺寸和分栏有效性。文件摘要列于 `validation.json`。

采用米制，Z 向上，正面朝 −Y。鞋底至发梢约 1.639 米，仅代表模型尺度。两只鞋的前掌和后跟均位于 Z = 0。最高花瓣比下巴低 128.07 毫米。101 组指定曲面之间未检测到穿插，另检 16 个指甲与指节纹部件均接触对应的手。绶带末端与银牌吊环按固定连接处理，两者网格在接合处相交，单独记录为 `ribbon_mount_triangles_touch`。

| 位置 | 近表面间距（毫米） |
| --- | ---: |
| 右手与花茎 | 0.434 |
| 左手与右肘衣袖 | 0.706 |
| 两前臂衣袖 | 0.794 |
| 银牌与上层袖子 | 0.977 |

双向顶点至表面的最近采样值用于检查视觉贴合，保留微小间距，不能用作实体加工公差。

## 复现

将两个脚本和交付文件放在同一目录。以下 PowerShell 示例从该目录以后台低优先级启动 Blender，脚本无需联网或安装第三方包。

```powershell
$blender = (Get-Command blender -CommandType Application -ErrorAction Stop).Source
function Invoke-MaroneyBlender([string]$scriptName, [string]$mode) {
    $arguments = @('-b','-t','2','--factory-startup','--python-exit-code','1','-P',$scriptName,'--',$mode)
    $task = Start-Process -FilePath $blender -ArgumentList $arguments -WorkingDirectory (Get-Location).Path -WindowStyle Hidden -PassThru
    $task.PriorityClass = 'BelowNormal'
    $task.WaitForExit()
    if ($task.ExitCode -ne 0) { throw "Blender exit $($task.ExitCode)" }
}
Invoke-MaroneyBlender 'verify.py' 'check'
```

- `Invoke-MaroneyBlender 'verify.py' '--images'` 同时校验图片，成功时重写验证报告。
- `Invoke-MaroneyBlender 'sculpt.py' 'final'` 覆盖模型及三张图，建议在副本中执行。完成后重新执行带图片的校验命令。脚本以自身目录为输出位置，临时文件在 `.runs/`。不同构建或降噪环境产生的文件摘要可能不同。

## 局限

本作是手板的三维卡通演绎。眼睑、眉形和唇角比参考更利落，马尾分束更规整。花束采用七朵分层花，部分后排花头与拇指被遮挡。胸章、银牌浮雕、织纹及鞋面经过简化，没有逐字或逐帧考据。发丝、衣物滚边、花瓣和奖牌连接件由多层网格组合。指定配对的检查不保证全模型无自交或水密，未做打印、承重和稳定性测试。
