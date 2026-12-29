# Einar · 静态形体检视

[图版](../index.html) · [原始对照组](../../pro_reference/index.html) · [本机原件检查记录](../../../../../.runs/next_fighters/pro_reference/einar/README.md)

以下以项目根目录为工作目录。已完成的文件按只读证据保留，无需刷新。输入与输出均限定项目私有目录，发布时间与文章署名见页面。请勿把模型、缓存、贴图或源工程复制进游戏。脚本不会尝试让 Blender 运行原作的任何内容。禁用了模型执行，不能把文件来源审查替换为脚本安全承诺。

## 取数

- 原包 einar.zip 只在私有原件目录，SHA-256 已锁定。source.py 按固定指纹检查 ZIP 路径和逐文件 CRC，从唯一 .blend 提取二进制副本，以 zstandard 流式解码为 einar.raw。无需下载第二次。保留其余 63 张原始纹理在 ZIP 中。没有调用第三方角色代码。
- dna.py 仅接受 3.5 小端 64 位该文件。按 DNA1 的结构描述索引对象、矩阵和所需几何层。取出 222 个候选记录，包括着装、右手、机械臂和面部。场景脚本、背景、动态发丝、伤效和控制物不进入静态展示。筛选看名称与数据层，不等同于影片的可见性求值。
- section.py 只切一份头部网格和 Echo 1.0 皮肤图元。取每个多边形与竖切面相交的两端，记录在 section.json。chart.py 用原断面坐标写出静态 SVG，两个轴的比例一致。眼线以下 0.08 F 和 0.20 F 的差值取该高度前表面交点计算。所选位置均为单交点；多交点处未据此判断形变。眼线为手动近似位置。
- 本次只需已有 ZIP、项目原版 Echo GLB、原图版与 Python 3.12，早期原包解码用本机 zstandard，拼版用 Pillow 与微软雅黑。设定脚本禁止离开串行保护直接计算图像。没有运行 Blender、Godot、浏览器或 GPU。

## 相机与光照

坐标转为 X 横向、Y 竖直、Z 朝观察者。手背与掌心用同中心、相反朝向，整手画幅 2.64 W，斜视 42°，指根视图绕掌轴 −57°，画幅 1.03 W。W 为参考掌宽 104 mm，取含手套的四指根部大致横向外宽。F 为近似脸宽 155 mm。正侧脸画幅 1.70 F，眼位以 −18° 拍 0.55 F，嘴位以 18° 拍 0.63 F。全身正侧背画幅 1.30 H，肩胸与髋膝各 0.51 H 和 0.53 H。肩锚局部立方观察窗口宽 455 mm，和曲面局部大图只用于看装配关系。比例与方向详见每视角记录。

原始 MPoly 以多边形首点扇形三角化供正交深度测试，面积加权顶点法线在像素间插值，叠线跳过临时三角化的内对角线。原始法线硬边、细分、凹多边形三角化和材质细节可能与工作室渲染不同。旧图版与新图版的主光、边光、灰模颜色和标尺一致，旧图有轻度屏幕空间接触明暗与二倍采样，新图选用单采样及无额外接触明暗，不能按灰度明暗或边缘锯齿比较材质与精细度。

## 运行记录与复做

共享调度器只接收环境组复核过的固定版本与输入。先确认没有已有输出或同任务等待票；已完成或有同名产物时请直接查看，不要删除、覆盖或重排。仅全新输出目录及符合审核条件的版本可运行下面相应步骤。如 --plan 输出 other 或内存不足，保留原门槛并等待，不伪造环境变量。

```powershell
$q = '.runs/next_fighters/tools/run_serial.py'
$o = 'art/playable/review/einar'
python -B $q --plan -- python.exe -I -S -B -X utf8 art/playable/review/einar/process/eye_sample.py
python -B $q --require-review -- python.exe -I -S -B -X utf8 art/playable/review/einar/process/eye_sample.py
python -B $q --plan -- python.exe -I -S -B -X utf8 art/playable/review/einar/process/panels.py
python -B $q --require-review -- python.exe -I -S -B -X utf8 art/playable/review/einar/process/panels.py
python -B "$o/process/compare.py"
python -B "$o/process/page.py"
```

眼眶首样在 einareye 专项队列一次完成，工作集峰值 22 MiB、提交峰值 14 MiB。该图单独读取头部和右眼，无眉毛、发丝、角膜反射等其他件。原图 [eye_sample.png](../eye_sample.png) 为 224×224，SHA-256 为 3c37211fda74e89cce33545c93e6106d729ae5da409431dc22195ee20a44d168。正式图多人共用队列，一次一个视角，每次一个物件。inspect_einar.py 仅为早期未执行的 NumPy 方案，不是本图版运行入口，未用于任何图像。

正式 einarpanels 单次完成，退出 0，直接进程实测工作集峰值 40 MiB、提交峰值 32 MiB。只读取 203 个入选对象，输出 21 个独立视角与 views.json。wire、jaw、mesh 的边长为 448 像素，其他视角边长为 408。原 MPoly 的边按逐面循环恢复，未把临时三角化的对角线当作原始边。Einar 物体模型的显隐、毛发和绑定状态未求值，侧视悬空杆件、胡须遮挡、掌面腰包均非可直接推断缺陷的依据。对照引用旧图版的相对路径，保持两个目录并列。

非渲染的第二个截面由 chin.py、chin_chart.py 读取 Einar 基础头及 Oath 1.0 的 Warm 与 Stubble 图元。X = −0.105 F，以眼线下方 0.20 F 最靠前的点对齐。遇多交点，仅以相同高度 Z 最大值描述沿该切面最前轮廓；不用来估算穿入深度或本体厚度。Oath 分件边界会影响读数。图纸不连接两侧不相邻的线。两个截面均不取 V12。
