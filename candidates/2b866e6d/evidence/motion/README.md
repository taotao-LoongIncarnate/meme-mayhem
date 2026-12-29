# 动作作者记录与连掌补采 · 5414d48c

[动作原件](../../game/visual/fighter_motion.gd) · [六项输入](strike_5414d48c/hashes.json) · [动作差异](strike_5414d48c/changes.diff) · [作者原说明](strike_5414d48c/README.md)

[单招记录](strike_5414d48c/final_result.json) · [双侧峰值](strike_5414d48c/final_both.json) · [连掌峰值](strike_5414d48c/links_final_both.json) · [几何选帧](strike_5414d48c/geometry.tsv) · [补采 20 份索引](links_5414d48c/index.tsv) · [补采校验](links_5414d48c/validation.json)

作者的连掌表摘要与本版补采记录对应，20 份姿态 JSON 在首次交接时逐件对照摘要。作者核对 80 行，字段差异 0，关节最大误差约 0.000075 毫米。间隔 6 步仅一侧有蒙皮图。原始大表与姿态保留在主项目的 [.runs 原动作目录](../../../../.runs/next_fighters/motion/strike_5414d48c/) 和 [补采目录](../../../../.runs/next_fighters/motion/links_5414d48c/)。复跑需作者原环境，索引不含完整轨迹。作者原说明中的相对制作命令按原目录理解。

[近投与连掌独立短评](../review/近投与连掌_5414d48c.md) · [穿掌回归用法](../review/穿掌回归_用法.md) · [原始姿态摘要](../review/strike5414_pose_index.json) · [双侧回归数据](../review/strike5414_regression.json) · [手指深度](../review/strike5414_touch.json)

近投上提时的肘位移已回到阈值内。收势却存在真实穿掌。双席第 190 步均为投影重叠，未发现内部点。第 191、193 步分别有 581、869 个点在拳套主体内，拇指最深 59.92、93.98 毫米。深度是单点至最近壳面的距离，不能按此数值整体平移手掌。对应[分离样本](../review/strike_touch_r190_preflight.json)和[穿入样本](../review/strike_touch_r191_positive.json)。该回归入口测到已知穿入时应返回 1，证据不足返回 2。

本节为动作作者和独立几何审查员的局部证据。图版基于骨骼与蒙皮计算，游戏真实视口图另见[采集索引](../frames/capture-index.json)。[独立玩法与骨骼复测](../qa/归档.md)已接收。
