# 双人材质接入 · Godot 4.8

已接入 visual2 的工程只刷新 **fighter_material.gd**。与 1fab8b0f 相比增加 5 行，在 Body 存续期间保留镜片和平板灯的材质引用。着色器、参数、接口均未改变。以 SHA256SUMS 文件为准。

只取 `visual/fighter_material.gd` 和 `visual/fighter_surface.gdshader`，保持两者在 `res://visual/`。不要导入 work、checks 和 evidence。沿用 15:48 的 INTERFACE.md，调用方持有每个 Body 的独立实例。移除旧的复制、rim、_paints 和 _tint 整段，避免二次染色。示意代码如下。

```gdscript
var finish := preload("res://visual/fighter_material.gd").new()

# Body.setup 收齐未覆盖的 GLB 网格后调用一次。
finish.setup(meshes, role)

# Body.show_pose，含重赛第一帧和恢复姿态的帧。
var alt: bool = f.index == 1 and pair.size() == 2 and pair[0].id == pair[1].id
finish.update(alt, 0.0 if reduce_flash else clampf(float(f.flash) / 4.0, 0.0, 1.0))
```

恢复时撤回上述挂接并恢复对应版本的原材质段，重新创建 Body。不要对已覆盖的实例再套旧材质。没有存档、导入配置或网格需要回退。

## 设计与边界

- 按当前 GLB 的材质名识别表面，允许 Canvas 与 Signal 交换序号。未知表面保持原样。两套模型底色乘数均为白，涂色来自线性 COLOR_0，按顶点转为显示色一次。织纹复用原始 albedo 纹理和 UV。橙色工装在同角第二席改为青蓝，紫色夹克和相应鞋面改为琥珀色，尽量保留深裤、白衣和饰边。皮肤、发色、红拳套和金属不参与换色。
- 固定横版镜头下，采用按视空间法线计算的独立明暗，右上冷补、左后暖边，保留双面并对掠射角过渡。布、皮、发、眼、金属分别设置高光宽度和强度。只给法线变化快的像素削弱高光，未取屏幕图像或模糊颜色。过亮部分用平滑曲线收束，受击混色在其后。材质值只在状态改变时更新。
- 取舍是这些不透明表面使用 unshaded 自算光照，不接收舞台动态光照或实时投影，尤其需复看高画质下手臂与脸之间的遮挡层次。没有调整模型的投影开关、地影、世界光、镜头、抗锯齿、帧率或垂直同步。镜片单独透明混合，保留深度测试，不写深度，避免预写遮眼。平板 Signal 沿用原自发光颜色并限制强度。两者都不跟随闪白。
- 不新增描边、网格、全屏处理或额外材质 pass。两人共用着色器，按实例复制参数，布料、肤色等表面每片元最多一次原纹理采样。实际开销和视觉效果以专人复拍为准。

## 可复核的观察

1. 首张实帧为 cpu-preview 的 20261227-153915-722621/view.png，1280×720。旧回响脸部框有 473/594 像素至少一通道达 255，T 恤框为 171/180，裤腿框 RGB 中位数为 54、32、18。框选包含相邻细节，不能当作精确材质分割。见 evidence/formal2.txt。
2. 已核对 hero_review 中 155733-147074 与 160027-032174 两张 Blender CPU 校样的 GLB 摘要，均与 formal2 的 6f263b0b、a4078bb4 相同。浅光版橙衣、薄荷发、冷灰裤均可辨，强暖光版明显偏红。布光、姿态、色调映射不同，不能用它们替代 Godot 验收。
3. 旧回响 Skin 原始线性均值约 (0.7932,0.2746,0.1431)，导入后 (0.7915,0.2724,0.1410)，逐点转 sRGB 后均值约 (0.8810,0.5291,0.4040)。导入标志 paint=true、sRGB=false。未发现导入重复转色的证据。两人原材质均双面，镜片 transparency=4，旧平板白色发光能量 2.0。日志见 evidence/imported.log。lod 是导入数组长度，不能直接当作实际绘制级数。
4. 原始网格未发现完全同位的重复三角面或长度偏差超过 1% 的法线。回响 Enamel 仍有 28 个退化三角形，Satin 中面方向与平均顶点法线相反的数量在 6f263b0b 为 250、d887dacd 为 99。局部面朝向、窄片重叠、自动 LOD、镜像和采样均值得复查，现有证据不足以把针眼归因于其中某一项。未动几何和导入设置。

## 材质验证记录

- 隔离的 visual2 副本，正式导入 d887dacd / 49a27ae5，另外用 GLTFDocument 加载 6f263b0b / a4078bb4、9e929df0 / f9134d3e、34f46837 / f9134d3e。每个角色建立两个共享网格的独立实例，每组 10 种姿态 × 2 个朝向 × 8 个值。共 8 组、1,280 次姿态更新，含重复调用、越界和非数值、同角换色、重置、材质独立和原纹理复用。Godot 无头返回四个预期 uniform，16,903 项断言通过。以 **evidence/verify-accents.log** 为准。
- 早期的 verify-detached、verify-live 和 verify-reuse 日志为失败对照。第一版额外释放技师克隆时可复现 Dummy 后端 material_get_instance_shader_parameters 空引用，每个克隆两条。先入树、跳过重复绑定均未消除。最终只新增两份固定材质的引用保活，同样的测试中不再报错。该问题与实帧中的针眼无已证实的因果关系。
- 最新两份模型的遮罩复算见 evidence/core-palette.txt。回响 Canvas 有 12,937 / 29,225 个顶点换色权重大于 0.5，誓约 Twill 为 12,321 / 14,967。中性色定义为显示 RGB 最大与最小分量差小于 0.085，两者共 13,801 个中性色顶点，均未出现超过 0.01 的换色通道差。这是顶点分析，未计纹理、插值或灯光。

## 复验

用独立复制并已导入的工程。把两个运行文件放入 visual，把 checks/verify.gd 放工程根。使用项目的共享串行器，隔离用户路径。下例中 $q、$godot、$copy、$log 分别指串行器、Godot 4.8 控制台程序、工程副本和副本外的日志文件。

```powershell
python -B $q -- $godot --headless --audio-driver Dummy --single-threaded-scene --max-fps 60 --path $copy --log-file $log --script res://verify.gd --quit-after 32
```

默认检测 res://fighters。可在末尾附加 `-- res://old res://fighters` 及额外 GLB 文件夹的绝对路径。res:// 目录用导入资源，其他目录用 GLTFDocument 动态导入。每目录需有 echo.glb 和 oath.glb。每轮应同时检查退出码、FINISH 汇总行和错误日志。checks/audit.gd 用于输出 old 和 fighters 两个目录的导入属性。checks/glb.py、palette.py 使用 NumPy，参数为一个或多个原始 GLB。前者针对本项目未交错压缩的三角网格，后者用 CPU 复算换色遮罩，不代表屏幕输出。checks/sample.py 需要 Pillow 和 NumPy，仅适用于同构图的 1280×720 原图。

已有 visual2 接线时，把 checks/body_test.gd 放入副本工程根，命令中的 verify.gd 换成 body_test.gd，使用新的日志路径。检查 Body.show_pose 在更换对手、重赛、换向及减闪开关切换后是否仍给出预期参数。预期 216 次，errors=0，日志无引擎报错。

复拍宜固定模型、机位、帧号、画质和灯组，仅更换材质。依次检查两侧脸与牙齿、眼镜透眼、发髻高光、白鞋和 T 恤褶皱、裤腿冷灰、橙衣明暗与金属弹簧。再交换朝向、近景出拳、同角 2P 和 F4 减闪，逐帧看针眼是否随距离或镜像改变。无头测试无法代替实帧、显卡性能和稳定性验证。

最终在 visual2 隔离副本上以同一份交付文件重跑。evidence/body-active.log 记录 216 次 Body 调用、0 错误，evidence/verify-accents.log 和该日志均无 ERROR 或 WARNING。旧 evidence/verify.log 是首轮失败对照，与 verify-detached.log 相同。所有本组 Godot 测试均为隔离用户目录的 Dummy 无头进程。

截至交接，另组 multi-20261227-162045-893120 的 inputs.json 记录了同一着色器和增加引用保活前的脚本。metrics.json 记录运行上限 214 秒、实际 214.531 秒、退出码 1，目录内没有成片。未据此推断原因。新材质效果仍待复拍。
