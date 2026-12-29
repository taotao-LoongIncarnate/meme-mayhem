"""Summarize deterministic Godot takes without drawing or modifying game data."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent
out = root / "reports"
data = json.loads((out / "takes.json").read_text(encoding="utf-8"))
rows = data["takes"]
checks = 0


def require(ok, why):
    global checks
    checks += 1
    if not ok:
        raise ValueError(why)


def pose(key, tick, variant="candidate"):
    return rows[key][tick][variant]


def drift(take, key):
    values = [t[key] for t in take]
    return max(values) - min(values)


def mdrow(*fields):
    return "| " + " | ".join(str(x) for x in fields) + " |"


require(not data["errors"] and len(rows) == 25, "Godot replay")
report = [
    "# 原创机械测试机 · 动作目标帧",
    "",
    f"Godot 无头，对照整合版与候选。{len(rows)} 组输入均跑两个朝向，共 {data['ticks']:,} 个逻辑帧，{data['checks']:,} 次检查。表内列正向样本。",
    "",
    "T 从指令输入当帧起算，F 是招式状态帧，均从 0 开始。卡停期间 F 保持，投中 T18 与投空 T8 同为 F8。KO 在胜负帧切换至 win F0。距离单位为厘米。",
    "",
    "## 目标帧对照",
    "",
    "拳心越线为沿攻击方向相对对方脚底中心的有符号距离，负值表示还在身前。拳高和髋高相对角色根部，靴底相对地面。表内记录的是关节采样，无法证明所有外壳均无交叠。",
    "",
    mdrow("镜头", "T / F", "观察量", "整合版", "候选", "双方状态", "对方 HP"),
    "|---|---|---|---:|---:|---|---:|",
]


def mark(key, tick, label, measure, field):
    b, c = [pose(key, tick, v) for v in ("base", "candidate")]
    show = lambda x: f"{100 * x[field]:.1f}"
    report.append(mdrow(label, f"{tick} / {c['f']}", measure, show(b), show(c),
                        f"{c['state']} / {c['enemy']}", c["hp"]))


for name, label in [("oath_", "誓约"), ("echo_", "回响")]:
    mark(name+"close", 5, label+"贴身轻拳", "拳心越线", "depth_x")
    mark(name+"close", 5, label+"贴身轻拳", "前拳高度", "y")
    require(pose(name+"close", 5)["depth_x"] < -.2, name+"contact depth")
    require(pose(name+"close", 4)["hp"] == 100 and pose(name+"close", 5)["hp"] == 95, name+"light")
    require(pose(name+"guard", 5)["enemy"] == "block", name+"guard")
    require(pose(name+"tech", 5)["state"] == pose(name+"tech", 5)["enemy"] == "block", name+"tech")
    require(pose(name+"throw", 5)["hp"] == 86 and pose(name+"miss", 8)["hp"] == 100, name+"throw")
    require(pose(name+"throw", 18)["f"] == pose(name+"miss", 8)["f"] == 8, name+"matched frame")
    require(pose(name+"throw", 18)["y"] - pose(name+"miss", 8)["y"] > .4, name+"release")
    land = [pose(name+"jump", i) for i in range(42, 51)]
    for side in ("front", "rear"):
        require(drift(land, side+"_x") < .0002 and max(p[side+"_y"] for p in land) < .002, name+"landing")
    for action in ("close", "guard", "tech", "throw", "hit", "ko"):
        require(min(t["candidate"]["gloves"] for t in rows[name+action]) > .24, name+action+" glove centers")

mark("heavy_guard", 11, "重拳被挡", "拳心越线", "depth_x")
mark("heavy_guard", 19, "格挡回弹", "髋部前移", "hip_x")
mark("heavy_hit", 11, "重拳命中", "后拳前伸", "x")
mark("heavy_miss", 14, "挥空有效末帧", "后拳前伸", "x")
mark("heavy_miss", 19, "挥空收势", "后拳高度", "y")
mark("heavy_miss", 19, "挥空收势", "髋高", "hip_y")
mark("upper", 10, "回响上挑", "后拳高度", "y")
mark("oath_throw", 5, "近投抓取", "双腕高差", "wrist_gap_y")
mark("oath_throw", 18, "近投送出", "前拳高度", "y")
mark("oath_miss", 8, "起跳躲投", "前拳高度", "y")
mark("oath_tech", 4, "互投拆解前", "前手到对方最近拳心", "gloves")
mark("oath_tech", 5, "互投拆解", "前手到对方最近拳心", "gloves")
mark("step", 5, "推掌换脚", "前靴底", "front_y")
mark("step", 5, "推掌换脚", "后靴底", "rear_y")
mark("oath_jump", 42, "跳跃落地", "髋高", "hip_y")
mark("heavy_ko", 11, "致胜重拳", "后拳前伸", "x")
mark("heavy_ko", 15, "胜势定格末帧", "后拳前伸", "x")
mark("heavy_ko", 58, "倒地终局", "败者头部离地", "defender_head_y")
require(pose("heavy_guard", 11)["depth_x"] < -.39, "guard")
require(pose("heavy_ko", 58)["defender_head_y"] < .4, "KO")
for tick in range(11, 15):
    for prop in ("x", "y", "hip_x", "hip_y"):
        require(abs(pose("heavy_miss", tick)[prop] - pose("heavy_miss", tick, "base")[prop]) < .00001, "no early recovery")
require(pose("heavy_miss", 19)["y"] < pose("heavy_miss", 19, "base")["y"]-.20, "whiff")
for prefix, tick in (("oath_", 5), ("echo_", 5), ("heavy_", 11)):
    for offset in range(5):
        for prop in ("x", "y", "hip_x", "hip_y", "front_y", "rear_y"):
            require(abs(pose(prefix+"ko", tick+offset)[prop] - pose(prefix+"hit", tick)[prop]) < .00001, prefix+"KO hold "+prop)

report += ["", "## 换脚支撑", "", "每段以支撑侧脚踝世界横坐标的极差估计滑动。只统计启动到首个有效帧，避开接触后战斗本身的推退。", "",
           mdrow("动作", "换脚 T", "前段支撑漂移（毫米）", "后段支撑漂移（毫米）", "较低靴底最高点（毫米）"), "|---|---:|---:|---:|---:|"]
for key, label in (("step", "远距推掌"), ("step_mid", "中距推掌"), ("step_close", "贴身推掌被挡"), ("evade", "闪反后撤")):
    half = 7 if key=="evade" else 6
    early, late = ("front", "rear") if half==7 else ("rear", "front")
    seq = [pose(key, i) for i in range(half*2+1)]
    a = drift(seq[:half], early+"_x")
    b = drift(seq[half-1:], late+"_x")
    y = max(min(p["front_y"], p["rear_y"]) for p in seq)
    require(max(a,b) < .0002 and y < .002, key+" support")
    report.append(mdrow(label, half-1, f"{a*1000:.3f}", f"{b*1000:.3f}", f"{y*1000:.2f}"))
report += ["", "跳跃输入仅首帧给方向。两机 T42–50 落地时双脚水平漂移均低于 0.2 毫米。", "",
           f"以上另做 {checks} 项数值检查，全部通过。未采集屏幕、GPU 帧时或玩家主观评价。",
           "", "候选 SHA256 `"+hashlib.sha256((root/"game/visual/body.gd").read_bytes()).hexdigest()+"`", ""]
(out/"targets.md").write_text("\n".join(report), encoding="utf-8")
print("Target checks", checks, "OK")

