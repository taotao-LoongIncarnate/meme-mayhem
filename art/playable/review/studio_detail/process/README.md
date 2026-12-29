# Snow 与回响 · 原生细分对照

[离线页](../index.html) · [首图](../compare.png) · [记录](../surface/record.json) · [相机与曲线](../method.json)

## 取材

- Snow Rig (CC) Blender Foundation | studio.blender.org · [发布页 v5](https://studio.blender.org/characters/snow/v5/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。本地为包内 Snow v4.3，设计与建模 Julien Kaspar，绑定 Demeter Dzadik。原件位于项目 .runs/next_fighters/pro_reference/Snow v4.3/snow_v4.3.blend。保留着装与遮罩，使用原姿，只做静态灰模和对读标注，不包含工程与网格。
- [原专业图版](../../pro_reference/index.html)的抓取脚本设置了视口细分上限，不能当作作者渲染级别的证据。[左拳对照](../../fist_reference/index.html)记录了视口 0 级，另用不同手势和灯位。本页采用人物自身右手的原始张掌，避免左右镜像和手型差异影响同一人物的细分对比。
- 回响取 art/playable/echo_v12/bearing/echo.glb 30107a1d 的[已交付灰模](../../v12/tiles/echo/evidence.json)。上轮采样使用的工作树原件与主项目登记指纹相同。直接引用 eye、palm、angle 三图，不重复求值，不增补材质。镜片未作为不透明遮挡物，保留眼镜框。

## 数据流程

在已通过项目指纹核对的 Blender 5.3.1，禁网、禁用内嵌及自动脚本。单线程、无窗口、独占队列、隔离用户配置，CPU 读取。禁止重新保存 Snow，禁止安装插件。脚本只在内存中改动细分视口开关和级别。头和眉、眼球、身体均保留原修改器、折痕属性和顺序。视口级别设为 0 的对照仍有姿势、遮罩及修形，控制面计数取求值后的网格，不等于未经过遮罩的编辑网格总数。

未交给 Cycles 或实时渲染器。逐个局部取原生求值面，之后才用 loop_triangles 投影。相机基每列分别是图右、图上、指向观察者，Blender 的 X、Z、−Y 组成统一基。每幅按 816 × 816 深度缓冲求最近可见面，二倍采样取平均缩至 408 × 408。用与旧图版相同的顶点法线插值和三项相机光照，附轻度屏幕空间接触明暗。不能由灰度直接量取深度。

曲线样本取自未缩图的深度，单位毫米，像素索引从 0 起，左上为原点。眼部按列 384、行 [430,642) 取样，右掌按行 578、列 [353,660)，斜视按行 578、列 [380,649)。实际绘图的子段与缩放在 method.json 的 band。只在两面均有有效深度的位置求差。眼球和眼皮或掌指相互遮挡时，视线可能换到另一片面，这个差值不能替代实体截面、顶点位移或全局误差。右栏只作造型参考，未将两人相减。

## 复做

灰模检视只允许在输出不存在、已核准并由调度器检查输入、内存和 Job 限额时执行。已交付的目录不要重投。命令从主项目根目录执行。

~~~powershell
$q='.runs/next_fighters/tools/run_serial.py'
$b='.runs/next_fighters/tools/blender-5.3.1-windows-x64/blender.exe'
$d='art/playable/review/studio_detail'
# 首阶段仅产出 0 级三图，读取细分后原始面数的保护断言停止了后续输出。保留其控制网格图，不重投。
python -B $q --require-review -- $b --background --factory-startup --disable-autoexec --offline-mode --threads 1 --python-exit-code 9 --python "$d/process/snow.py"
# 第二阶段用同一源文件显式求值，同时抓取两阶段深度。目标为独立 surface 文件夹。
python -B $q --require-review -- $b --background --factory-startup --disable-autoexec --offline-mode --threads 1 --python-exit-code 9 --python "$d/process/surface.py"
~~~

已有投影时，后续版面步骤只用本机 Pillow、微软雅黑与 Node，读数字与原尺寸图，无浏览器或显卡测试。

~~~powershell
python -B "$d/process/cover.py"
python -B "$d/process/page.py"
# page.py 在写入前调用 check.js，在内存检查交互。
~~~

## 实际执行范围

首阶段 snowdetail 等候 190.9 秒，以 515 / 516 MiB 工作集和提交峰值完成控制图。原始 ob.data 读到的细分面数未全部增长，保护断言终止，不能当作交付成功。修订阶段 snowsurface 等候 348.1 秒，560 / 570 MiB，退出 0。两次均为 680 MiB Job 上限。修订入口只截取控制级的深度记录用于曲线，不再另保存控制图。

原文件视口头、身体和眼球为 0 级，眉为 1 级，渲染均为 2 级，简化的渲染上限 6。控制对照均设为 0。四个源网格的原修改器都启用了折痕读取，原属性中正值边、正值点计数均为零。头部、眉和身体采用原修改器链并以 to_mesh 显式求值，控制面到细分后分别是 3633 → 58120、188 → 3008、3250 → 52000，身体数据包含衣物遮罩后的可见部位，不是单手面数。

仅眼球在等级设为 2 时仍为 1410 面。为保留眼部遮挡，内存中复制其经晶格变形、尚未细分的多边形控制面及数据层，按原 Catmull-Clark 参数细分到 22304 面。这一步在原晶格之后，原链顺序是先细分后晶格。眼球是有明确限制的局部实验。未用三角平滑、插画补画或脚本执行源文件中的自动代码替代真实几何。

两级图分别存于 snow 和 surface 文件夹。控制图的右掌与斜视对应上轮 Snow 原姿图指纹，眼图因眉改用 0 级略有不同。控制级与细分级的曲线来自同一修订进程。0 级几何统计见 [控制级记录](../surface/control.json)。
