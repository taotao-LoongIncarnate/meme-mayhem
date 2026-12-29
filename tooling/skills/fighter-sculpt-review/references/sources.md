# 方法来源与取舍

- Blender Studio，Julien Kaspar 的 [基础头型](https://studio.blender.org/training/stylized-character-workflow/5d3a1bb1d4efee8f4fb28c06/) 和 [Rain 重拓扑](https://studio.blender.org/training/stylized-character-workflow/5d52987f1afa2dafe69820c9/)。应用到先核头颅和全身大形，再按肩部结构与大褶走向调整衣片面流。角色风格与比例由项目原画决定。
- [Blender Studio Pose Shape Keys](https://studio.blender.org/tools/addons/pose_shape_keys)。把问题姿态与修形配对，保留权重可迭代空间。本项目工具只检查蒙皮结果，不依赖扩展，不假设运行时支持修形。
- [CGWORLD 对卡普空 CEDEC 2024 报告的记录](https://cgworld.jp/article/202410-cedec03-sf6.html) 中的服装材质、动作时序和人工修正经验。用于按动作意图验收衣物受力和轮廓，不移用任何角色资产。
- [Khronos 蒙皮教程](https://github.khronos.org/glTF-Tutorials/gltfTutorial/gltfTutorial_020_Skins.html)。用当前骨骼全局矩阵与逆绑定矩阵构造关节变换。本项目 poses.json 由层级 rest 还原逆绑定关系，已给 skin 增量时直接使用，避免重复相乘。
- [Disney Animation 的双四元数蒙皮研究](https://disneyanimation.com/publications/enhanced-dual-quaternion-skinning-for-production-use/)。据此关注扭转体积损失与运行时蒙皮方式的差别。试验使用线性蒙皮，没有把双四元数预览替代实装结果。
- [JCaraballo113 的 blender-character](https://github.com/JCaraballo113/agent-skills/blob/main/skills/blender-character/SKILL.md) 仅参考可重现检查与人工评审的分工。未复制、安装或运行第三方技能。

检查脚本、设定阈值、投影残差与故障对照为项目自写，以上来源未对这些具体阈值或角色质量背书。
