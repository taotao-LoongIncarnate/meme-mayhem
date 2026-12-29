# 仓库交接 · 回响 1.2 掌垫版

唯一模型工作树为 `art/playable/echo_v12/`。仓库组只取下表两个文件为掌垫版成品。没有变更仓库和游戏代码。

| 用途 | 工作树内来源 | SHA-256 |
|---|---|---|
| 游戏导入 | [bearing/echo.glb](bearing/echo.glb) | 30107a1dceec06b351b154f33a8961fd4ff4e7f05cef71f4268d426d72042b0d |
| 可编辑 Blender 4.5.18 LTS 源工程 | [bearing/echo.blend](bearing/echo.blend) | 05d7ba724dd41881712a97309bbd2c02ed3ee314c8e38a9ef175e1493e4034ed |

**不要按文件名扁平复制。** 根部 echo.glb 和 echo.blend 是只读的掌垫修正前输入，须保留原相对路径供重现与回退。1.1 已单独封存在同级 echo_v11。保留原游戏资源路径、现有骨名、镜像及挂点约定。右掌 palm_socket.R，左板 prop_socket.L。没有新运行时材质、资源插件、形态键、动作配置或游戏脚本。45 骨、7 表面、122,000 三角形、内置 1 张织纹。Godot 4.8 无头导入结果见 [bearing/headless.log](bearing/headless.txt)。

## 变更边界

1. 1.1 → 1.2 基础件。换下独立掌、指、指纹细管和椭球指甲，重新构造连续掌面与拇指开口、三条指蹼沟、五指侧壁和甲床。手指不是逐节独立骨骼，本体用约定的共用手指组。所有静置坐标和原角色设定仍采用米制、+Z 上、−Y 前、+X 自身左。
2. 基础件 → 当前成品。唯一动到的顶点是左掌 49 个备查坐标中的 27 个，调整 hand.L、prop_socket.L 两项分配。GLB 二进制有 168 字节差异。手掌建模形状、拇指和中间两根指腹的支撑面、平板、袖口及其余模型均保留。最终脚本写出前检查了 120 个非静置姿势键，旧版有 4 键手与平板三角相交，新件 0 键，已有腕手自交无增加。详见 [逐点及逐帧记录](bearing/weights.json) 与 [导出日志](bearing.txt)。
3. 原动作存在手腕过扭，见 [诊断](WRIST.md)。本次改动只处理板件相交，腕部过扭由动作组处理。本作者未把初步离线校正混入正式取证。原动作为 38e88d29bcf0f296c27eefbc0344bcbe94683d701c8fc9205388f3a94e9ec22b。动作组的最终提交与本件组合后应以其复验结果为准。

## 正式图版

[掌心掌背](bearing/palm.png) · [虎口与指根](bearing/web.png) · [板正、反面与指侧](bearing/grip.png) · [张掌动作](bearing/right.png) · [持板动作](bearing/left.png) · [30 张单机位原图](bearing/wrist_views/)

左列是 1.1 GLB 103a78bb，右列是掌垫版 30107a1d。普通动作重用 38e88d29 的骨骼矩阵，894 是留存 contact.json 的 894 旧实战姿势。图版用实际 GLB 的顶点、法线、顶点色与权重，手腕局部正交镜头，CPU 逐三角光栅化。省略织物纹理、阴影和后处理。没有游戏截图或帧率结论。用于审查的几何记录、照片与角色源文件分目录保存。

## 复现所需文件

- **基础原稿**。本目录根部 echo.py、portrait.py、cut.py、hair.py、tailor.py、kit.py、palm.py、stance.py、studio.py 和主项目 .runs/next_fighters/rig/fighter_rig.py。基础导出日志 asset3.log。此步可从参数重建模型。不同保存时间、导出器与 Blender 版本可能导致文件摘要变化。
- **确定性增量输入**。根部 echo.blend 和 echo.glb 原始二进制，以及 bearing.py、pad_probe.py、wrist_probe.py、branches.py、sections.py、audit.py、heel_math.json、hand_C.json、live_motion.json、contact.json，外加主项目共享骨架与 motion/contact_fix/live_motion.json。保存目录层级。当前增量脚本要求输入与原二进制指纹精确相符，重做底模需重新建立坐标映射并验证，不能照抄旧索引。[BEARING_INPUTS.txt](BEARING_INPUTS.txt) 与 [WRIST_INPUTS.txt](WRIST_INPUTS.txt) 记录采用的关键版本。另存 heel_math.py、profile_unit.py、hand_audit.py、wrist_math.py 和同级 echo_v11/echo.glb 以重建备查数据。
- **最终证据**。保留 bearing/ 成品两件、weights.json、ASSETS.txt、headless.log、live_motion.json、inspect.ps1、inspect_echo.gd、sheets.ps1、wrist_views/ 与五张图版，以及根部 bearing_views.py、README.md、WRIST.md、HANDOFF.md、BUILD.md、proof/、wrist_angles.json、wrist_report.json、hand_A.json、hand_C.json、branches.json。由手部组开发的旧实验脚本和未执行的额外回读脚本不作为验收证据。.lab/、临时配置目录与等待超时日志无需入库。
- **重建方式**。由唯一作者把上述输入放入干净的副本，不带已有 bearing/，使用项目 run_serial.py 规定的 CPU 单队列，按 QUEUE.md 中 bearing.py 的单次入口执行。脚本先在内存更新指定 GLB 权重通道，复算穿插，再把同样的权重写入已有源工程的副本。仅生成新目录，不覆盖旧件。图版由 bearing_views.py 单次生成，再由 bearing/sheets.ps1 并排排版。运行中不得启动其他 Blender、Godot 或帧图作业。正式验收采用目录中已留下的实测结果。


## 读图结论与未结项

15 组、30 张 512×512 图已由 [单次队列](bearing/views.txt) 写出，直接峰值 80 MiB。新版静置时掌背到四指的硬台阶已去除，虎口与拇指根连成连续表面，板侧能看清四指间隙。局部仍有偏直的握板指节与较尖的虎口转折。右手待机、轻击和释放中腕根肉眼可见明显收尖，左手受击时也有折叠。以上均为旧动作实证。本次只交付掌垫修正版和该批正式图版，不宣称腕扭修正通过，也未另行重开新文件做第二次读盘审查。复核要以动作组正式版和独立审核为准。

本项目的眼镜、织物、角色外形和主游戏资产均不依赖外部示范人体。参考来源与署名见 README.md，请随源文件保留。
