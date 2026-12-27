# 正式角色统一骨架 v1

**入口**　P/tooling/next_fighters/rig/fighter_rig.py。两位角色共用骨名、层级及建模轴。米制，Blender +Z 上、−Y 前、角色自身左 +X，.L 为角色左。脚底 Z=0，root 两脚中点。A 姿掌指向斜外下，双肘略向后，膝盖略向前。不得预转游戏朝向。

```python
import sys
from pathlib import Path
# P 为主仓，示例在主仓根目录运行
sys.path.insert(0, str(Path.cwd() / "tooling/next_fighters/rig"))
import fighter_rig as rig
P = rig.anchors("oath")  # 或 echo。值为 (x,y,z)，模型空间
B = rig.bones("oath")    # {骨名: (起点, 终点, 父骨名或 None)}
arm = rig.create_armature("oath")
# 网格创建后，任选一种绑定
rig.bind(obj, arm, "head")  # 刚性件
rig.bind(obj, arm, lambda p: rig.chain_weights(p, B, ["upper_arm.L","forearm.L","hand.L"], .075))
# 或 rig.bind(obj, arm, 每顶点一个字典的列表) 例如 [{"chest":.8,"spine":.2}, ...]
```

## 关节点和造型范围

坐标为左侧，右侧镜像 X。头顶不含发型。外形目标是上半幅原画中的壮汉与成年技师，鞋、脸、衣料按轮廓加厚。统一在骨架静置姿态建模。

| anchors 键 | oath | echo |
|---|---|---|
| pelvis | 0,0,.95 | 0,0,.91 |
| spine | 0,0,1.13 | 0,0,1.06 |
| chest | 0,0,1.36 | 0,0,1.25 |
| neck | 0,0,1.62 | 0,0,1.44 |
| head | 0,−.025,1.70 | 0,−.016,1.52 |
| crown | 0,−.025,2.06 | 0,−.016,1.84 |
| eye.L | .078,−.196,1.91 | .068,−.162,1.696 |
| shoulder.L | .355,0,1.55 | .235,0,1.39 |
| elbow.L | .665,.035,1.29 | .494,.028,1.18 |
| wrist.L | .940,−.025,1.055 | .724,−.024,.989 |
| palm.L | 1.030,−.045,.978 | .795,−.040,.930 |
| hip.L | .155,0,.95 | .119,0,.91 |
| knee.L | .204,−.046,.515 | .159,−.040,.484 |
| ankle.L | .238,0,.135 | .185,0,.108 |
| toe.L | .238,−.206,.065 | .185,−.173,.050 |

## 骨名及分工

- root → pelvis → spine → chest → neck → head。头部有 jaw、eye.L/R、lid.L/R、brow.L/R、hair.L/R，牙齿上下分绑 head / jaw，眼镜绑 head，镜片后眼球独立转动。眼睑、眉毛沿头部上下滑动。丸子头各绑 hair。
- chest → clavicle.L → upper_arm.L → forearm.L → hand.L，两侧同名换 .R。手掌下有 thumb、fingers、palm_socket、prop_socket，均带侧缀。pelvis → thigh → shin → foot → toe，均带侧缀。背包用 pack_socket，腰包用 belt_socket。
- **oath 左手红色弹簧拳**。护筒绑 forearm.L，线圈从 wrist.L 到 glove.L 锚点，沿长度用 hand.L → glove.L 两骨渐变。拳套绑 glove.L，沿自身 +Y 平移伸缩，打点用 fist_socket.L。右拳绑 hand.R。**echo 右手出掌**，掌心特效用 palm_socket.R，左手平板绑 prop_socket.L。挂点为骨名，对应锚点可直接查 P。两人同骨架，非必需骨保留。
- 静置局部 +Y 沿骨头到骨尾。局部 +Z 对齐角色正前方在垂直于骨向平面上的投影，骨向近平行前后时改用世界 +Z。X = Y × Z。相对静置旋转使用四元数。Godot 启用 glTF +Y Up，位置映射 (x,z,−y)，前向 +Z，角色左 +X。导入后按骨名查 Skeleton3D，使用本地 rest.basis × 局部增量，位移加到 rest.origin。游戏父层按 f.face 镜像 X 并沿用 imported.rotation.y = PI × .445，勿重复翻转。骨架只管画面，位移跳跃和判定仍归 Duel。
- 肩腋、肘、胯、膝必须有连续网格和跨缝渐变权重。皮肤与衣料每顶点正权重至多 4 项，归一化。肘膝周围至少各 3 圈，中心双骨各半，两侧约 6–9 厘米完成过渡。肩从 chest 经 clavicle 到 upper_arm，裤裆中心归 pelvis，两腿按所属侧独立过渡。别将整件外套刚绑 chest。配件可刚绑。对象变换先应用，骨架单位缩放，不使用负缩放建模。
- 缩放使用 rig.anchors(role, scale=1, width=1) 或同参数 bones / create_armature。scale 统一缩放，width 额外缩放横向。正式共用默认值，局部改点用 overrides={"eye.L":(...)}，右侧需一起改，骨架与模型须使用同一参数。

## 现成文件和驱动

仓库交接只保留骨架源码、两套骨表、复核脚本和最小工程。下述空骨架、探针、日志均为原制作环境的生成物，须在隔离副本运行 verify_blender.py 后另行生成。

- 可从 oath_rest.blend、echo_rest.blend 直接追加 FighterRig。工程只有骨架，60 fps，无模型或关键帧。oath.json 和 echo.json 含 anchors、bones，rest 为 Blender 空间按行排列的 4×4 矩阵，axes 依次为局部 X、Y、Z 在模型空间中的方向。P["glove.L"] 为誓约拳套中心，距腕 .218 m。沿前臂的线圈可用 rig.bind(obj,arm,lambda p:rig.spring_weights(p,P))，控制 glove.L 平移；护筒端与线圈起点需重叠，不能裸露腕缝。
- 连续衣料可分区域调用 chain_weights，radius 是过渡半宽，按骨与骨之间的关节划分。上衣竖向可选 pelvis、spine、chest、neck；袖口单用 upper_arm 或 forearm，腋下用 clavicle 与胸背底权过渡。不要让竖向躯干链延伸进手臂。刚性套件、眼白和眉毛按归属分组，整片面部只对下唇和下颌给 jaw 渐变。导出前应用非蒙皮修改器并复查权重。
- 运行时可使用独立的 rig_pose.gd。加载后 new() 并 setup(skeleton)，返回 true 再驱动。纯 FK 用 reset() 后调用 local_delta("forearm.R",Quaternion(Vector3.RIGHT,1.15))，誓约用 spring(.24) 将拳套向手指方向延伸 24 厘米，socket_world("fist_socket.L") 返回世界变换。expression(眨眼量,抬眉量,张嘴量,视线四元数) 控制头部。眨眼与抬眉振幅需结合最终脸型复核。local_delta 设置相对静置的绝对姿态，勿与同骨烘焙轨道重复叠加。角色模型导出 GLB 时保留全部骨，自动叶骨关闭，不要删除零权重挂点。
- Blender 骨局部平移 d 在 Godot 中为 rest.origin + rest.basis * d。骨的本地坐标轴已经由 GLB 保留，不要再转换 d。只有模型空间点需要映射 (x,z,−y)。运行时根的角色位移、朝向和比赛时钟均以程序侧为准。
- 以 candidates/f0d3fa29/game/visual/body.gd 为基准，工程识别 fighters/oath.glb 和 fighters/echo.glb，烘焙动作走 AnimationPlayer，招式按 f.frame / f.duration() 寻址。使用局部驱动时由程序侧单独接线，避免叠加默认无动画时的躯干压缩与旋转。这里未改动主程序。

## 复核记录

Blender 4.5.18 后台两线程 verify_blender.py 分别导出空骨架工程与 checks 内的蒙皮测试条，检查静置矩阵、双肩 55°、双肘 90°、双髋 45°、双膝 −65°、归位、五段位移。checks/*-blender.json 是实测记录。checks/*.glb 只供复核，严禁作为人物资产交付。Godot 4.8 --headless --audio-driver Dummy --max-fps 60 --single-threaded-scene 在 checks 工程运行 res://verify.gd，使用 GLTFDocument 加载两份 GLB，检查 45 根骨名层级、局部轴、眼睑眉毛、两种朝向的出拳及掌心挂点和归位。详见 checks/godot.log。各程序都必须通过 P/.runs/next_fighters/tools/run_serial.py 的绝对路径串行启动。正式网格、衣料变形及镜头穿插须等建模交件后复测。
