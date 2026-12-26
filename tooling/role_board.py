"""Read project evidence and render design/角色交接看板.md. Python 3.9+, standard library."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys
from tempfile import TemporaryDirectory
import time

ROOT = Path(__file__).resolve().parents[1]
BOARD = Path("design/角色交接看板.md")
CONFIG = Path("design/角色交接配置.json")
INDEX = Path("design/人物索引.md")
DEMO = Path("pipeline_demo")
ROUTES = {
    "静态": ("概念组", "静态雕塑组", "美术验收"),
    "原创": ("概念组", "建模组", "绑定组", "动作组", "引擎验收"),
    "文字": (),
}
IMAGE = {".png", ".jpg", ".jpeg", ".webp"}
SKIP = {".godot", ".runs", ".exports", ".local", "__pycache__", ".venv"}


def link(path, label=None, anchor=""):
    path = Path(path)
    if path.suffix == ".blend":
        return f"`{path.as_posix()}`（本机原件）"
    preview = path.parent / "preview" / path.name
    if path.suffix == ".png" and (ROOT / preview).is_file():
        label = label or f"{path.as_posix()}（脱敏预览）"
        path = preview
    href = path.as_posix().replace("%", "%25").replace(" ", "%20").replace("#", "%23")
    return f"[{label or path.as_posix()}](../{href}{anchor})"


def read(path):
    obj = json.loads(path.read_bytes())
    if not isinstance(obj, dict):
        raise ValueError(f"{path.name} 应为 JSON 对象")
    return obj


def digest(path):
    h = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def present(p):
    return p.is_file() and p.stat().st_size > 0


class Board:
    def __init__(self, root):
        self.root = root
        self.hashes = {}
        self.waiting = defaultdict(list)
        self.active = defaultdict(list)
        self.errors = []
        self.rows = []
        self.demo = []
        self.routes = defaultdict(int)
        self.cards = 0
        self.reviewed = []

    def check(self, path, expected):
        f = self.root / path
        if not present(f):
            raise ValueError(f"缺件 {path.as_posix()}")
        if path not in self.hashes:
            self.hashes[path] = digest(f)
        actual = self.hashes[path]
        if not isinstance(expected, str) or not re.fullmatch("[a-fA-F0-9]{64}", expected):
            raise ValueError(f"缺有效 SHA-256 {path.as_posix()}")
        if actual != expected.lower():
            raise ValueError(f"{path.as_posix()} 哈希变化 {expected[:12]} → {actual[:12]}")

    def files(self, folder, pattern="*"):
        return sorted(p.relative_to(self.root) for p in (self.root / folder).glob(pattern)
                      if not SKIP.intersection(p.relative_to(self.root).parts) and present(p))

    def receipt(self, stage, record, upstream, data=None):
        """A human-authored record pins the exact prior and outgoing files."""
        if data is None:
            data = read(self.root / record)
        state = data["状态"]
        if state not in ("已接手", "已交付", "通过", "退回"):
            raise ValueError("回执状态无效")
        if not str(data.get("负责人") or "").strip():
            raise ValueError("回执缺负责人")
        if set(data.get("输入", {})) != {p.as_posix() for p in upstream}:
            raise ValueError("回执输入与当前上游文件不一致")
        for p in upstream:
            self.check(p, data["输入"][p.as_posix()])
        if state == "退回":
            raise ValueError("已退回，按回执修订")
        if state == "已接手":
            return [], f"{data['负责人']} 已接手"
        review = stage.endswith("验收")
        if review and state != "通过":
            raise ValueError("验收须有明确通过记录")
        outputs = []
        deliverables = data.get("输出", {})
        extras = data.get("配套文件", {})
        if set(deliverables) & set(extras):
            raise ValueError("配套文件与正式输出重名")
        for name, sha in {**deliverables, **extras}.items():
            path = Path(name)
            if (path.anchor or ".." in path.parts or SKIP.intersection(path.parts)
                    or self.root.resolve() not in (self.root / path).resolve().parents):
                raise ValueError("回执须引用项目内正式文件")
            self.check(path, sha)
            if name in deliverables:
                outputs.append(path)
        if not review and not outputs:
            raise ValueError("回执缺交付文件")
        if stage == "美术验收" and data.get("验收性质") == "内部验收":
            if data.get("用户确认") is not False or data.get("审看图") not in data["输入"]:
                raise ValueError("内部验收需明确用户未确认，并绑定实际审看图")
            return outputs or [record], f"{data['负责人']}内部验收通过（非用户确认）"
        return outputs or [record], f"{data['负责人']} {state}"

    def maquette(self, cfg, folder, upstream):
        """Check original reports and the delivered GLB without launching Blender."""
        report = read(self.root / folder / cfg["校验报告"])
        if "native" in report:
            stats = report["native"]
            ok = (report["static"] is True and report["per_object_geometry_and_material_counts_match"] is True
                  and stats == report["imported_glb"])
            self.check(folder / "sculpt.py", report["sha256"]["sculpt.py"])
        else:
            stats = report
            ok = report["static_only"] is True and report["roundtrip"] == "PASS"
            if "sculpt.py" in report["sha256"]:
                self.check(folder / "sculpt.py", report["sha256"]["sculpt.py"])
        if "verify.py" in report["sha256"] or "校验脚本基准" in cfg:
            self.check(folder / "verify.py", report["sha256"].get("verify.py", cfg.get("校验脚本基准")))
        concept = report.get("concept_sha256")
        if isinstance(concept, dict):
            for filename, expected in concept.items():
                if Path(filename).name != filename:
                    raise ValueError("手板文件名不合法")
                self.check(Path("art/concepts") / filename, expected)
            if len(concept) != 1:
                raise ValueError("手办须对应一张独立手板")
            concept = next(iter(concept.values()))
        if concept is not None:
            if (len(upstream) != 1 or concept != cfg.get("概念基准", concept)
                    or concept != digest(self.root / upstream[0])):
                raise ValueError("手办报告与当前概念基准不一致")
        if not ok or stats["meshes"] <= 0 or ("网格数" in cfg and stats["meshes"] != cfg["网格数"]):
            raise ValueError("静态模型报告状态或网格数不符")
        for name in cfg["正式文件"]:
            key = report["sha256"].get(name) or cfg.get("预览基准", {}).get(name)
            self.check(folder / name, key)
        glb, = [self.root / folder / n for n in cfg["正式文件"] if n.endswith(".glb")]
        with glb.open("rb") as f:
            header = f.read(20)
            if len(header) != 20:
                raise ValueError("GLB 文件头不完整")
            magic, version, size, n, tag = struct.unpack("<4sIII4s", header)
            if (magic, version, size, tag) != (b"glTF", 2, glb.stat().st_size, b"JSON") or n > size - 20:
                raise ValueError("GLB 文件头无效")
            data = json.loads(f.read(n))
        meshes = data["meshes"]
        parts = [p for m in meshes for p in m["primitives"]]
        indices = [p["indices"] for p in parts]
        if (len(meshes) != stats["meshes"] or len(data["materials"]) != stats["materials"]
                or sorted(node["mesh"] for node in data["nodes"]) != list(range(len(meshes)))
                or data.get("animations") or data.get("skins")
                or any(p.get("targets") or p.get("mode", 4) != 4 for p in parts)
                or any(not 0 <= i < len(data["accessors"]) for i in indices)
                or sum(data["accessors"][i]["count"] for i in indices) != 3 * stats["triangles"]):
            raise ValueError("GLB 静态结构、网格、材质或三角面与报告不符")
        return f"静态雕塑完成（{len(meshes)} 个网格，{stats['triangles']:,} 个三角面）"

    def character(self, num, name, cfg, card):
        route = cfg.get("路线", "文字")
        review = self.root / "design/角色交接记录" / num / "美术验收.json"
        if route != "静态" and ("手办目录" in cfg or present(review)):
            raise ValueError(f"{num} 与当前约定的路线冲突")
        stages = ROUTES[route]
        self.routes[route] += 1
        evidence = [link(INDEX, f"人物卡 {num}", f"#fighter-{num}")]
        if card:
            self.cards += 1
        done = ["文字提案"]
        next_job = "文字池，暂无下游" if not stages else "本路线已验收"
        upstream = []
        if not card:
            self.errors.append(f"{name} 缺人物卡正文或锚点")
            done, next_job, stages = ["人物卡待补"], "人物设计组补卡", ()
        for i, stage in enumerate(stages):
            rec = Path("design/角色交接记录") / num / f"{stage}.json"
            job = stage
            sources = []
            label = ""
            try:
                verified = ""
                receipt = read(self.root / rec) if (self.root / rec).exists() else None
                claimed = receipt is not None and receipt.get("状态") == "已接手"
                revision = receipt.get("返修说明") if claimed and stage == "静态雕塑组" else None
                if stage == "静态雕塑组":
                    job = receipt.get("负责人", stage) if claimed else cfg.get("指定雕塑组", stage)
                # Old files remain in place while the artist revises the piece.
                if stage == "静态雕塑组" and cfg.get("校验报告") and not revision:
                    folder = Path(cfg["手办目录"])
                    report = folder / cfg["校验报告"]
                    # A worktree claim assigns the job, but only main-project files count as delivered.
                    partial = claimed and not all(present(self.root / folder / p) for p in cfg["正式文件"])
                    if present(self.root / report) and not partial:
                        if claimed:
                            evidence.append(f"待交付报告 `{report.as_posix()}`（本机在制）")
                        else:
                            evidence.append(link(report))
                        verified = self.maquette(cfg, folder, upstream)
                    elif not present(self.root / report) and ("网格数" in cfg or present(review)):
                        raise ValueError(f"缺校验报告 {report.as_posix()}")
                if receipt is not None:
                    evidence.append(link(rec))
                    sources, label = self.receipt(stage, rec, upstream, receipt)
                    if stage == "静态雕塑组" and claimed:
                        if receipt.get("手办目录", cfg["手办目录"]) != cfg["手办目录"]:
                            raise ValueError("接手目录与配置不一致")
                        location = receipt.get("工作区", "主项目")
                        progress = "主仓已核验到件，待交付回执" if verified else "待交件"
                        if revision:
                            progress = f"返修中，{revision}"
                        label = f"已接手（{location}），{progress}"
                        evidence.append(f"主仓接收目录 `{cfg['手办目录']}/`")
                    if stage == "静态雕塑组" and receipt.get("交接说明") and not cfg.get("交接说明"):
                        note = Path(receipt["交接说明"])
                        if note.parent != Path("art/concepts") or not present(self.root / note):
                            raise ValueError("缺概念组交接说明")
                        evidence.append(link(note, "手板交接说明"))
                    if stage == "静态雕塑组" and sources and cfg.get("校验报告") and not verified:
                        raise ValueError(f"缺校验报告 {report.as_posix()}")
                    if stage == "美术验收" and "内部验收通过" in label:
                        next_job = "静态样稿内部验收通过，止于手办"
                        self.reviewed.append(link(rec, name))
                    if verified and sources:
                        if set(sources) != {folder / p for p in cfg["正式文件"]}:
                            raise ValueError("交付回执与正式文件清单不符")
                        label = verified
                elif stage == "概念组":
                    prefixes = tuple(n + "_" for n in [name, *cfg.get("手板别名", [])])
                    sources = [p for p in self.files("art/concepts")
                               if p.stem.startswith(prefixes) and p.suffix.lower() in IMAGE
                               and re.search("三视图|静态手板|设定手板", p.stem)
                               and not re.search("草稿|试稿|draft", p.stem, re.I)]
                    if len(sources) > 1:
                        evidence.extend(map(link, sources))
                        raise ValueError("多份独立三视图，请用回执指定交付版")
                    if not sources and cfg.get("概念基准"):
                        raise ValueError("已登记的独立三视图缺失或改名")
                    # A candidate image alone is not a confirmed handoff. Pin its approved
                    # SHA-256 in the config or supply a delivery receipt before queueing.
                    candidate = bool(sources and cfg.get("手板需确认") and not cfg.get("概念基准"))
                    if candidate:
                        evidence.append(link(sources[0], "候选手板"))
                        sources = []
                    if sources:
                        evidence.append(link(sources[0]))
                        if cfg.get("概念基准"):
                            self.check(sources[0], cfg["概念基准"])
                        label = "独立静态手板到件"
                        if cfg.get("交接说明"):
                            note = Path(cfg["交接说明"])
                            if note.parent != Path("art/concepts") or not present(self.root / note):
                                raise ValueError("缺概念组交接说明")
                            evidence.append(link(note, "手板交接说明"))
                            if cfg.get("概念基准"):
                                label = "独立静态手板审图通过"
                    elif cfg.get("概念接手"):
                        pending = "候选图待交接确认" if candidate else "待交静态手板"
                        label = f"{cfg['概念接手']}已接手，{pending}"
                        evidence.append(link(CONFIG, "接手登记"))
                        if route == "静态":
                            evidence.append(f"雕塑预定目录 `{cfg['手办目录']}/`")
                elif stage == "静态雕塑组":
                    folder = Path(cfg["手办目录"])
                    items = self.files(folder, "**/*")
                    models = [p for p in items if p.suffix.lower() == ".blend"]
                    previews = [p for p in items if p.suffix.lower() in IMAGE
                                and not re.search("study|draft|side|test|草稿|试渲染", p.stem, re.I)]
                    work = [p for p in items if p.suffix.lower() in {".py", ".blend", ".glb"}]
                    expected = [folder / name for name in cfg.get("正式文件", [])]
                    missing = [p.name for p in expected if p not in items]
                    if cfg.get("校验报告") and not verified:
                        missing.append(cfg["校验报告"])
                    if not missing and (expected or (len(models) == 1 and previews)):
                        sources = expected or (models + previews)
                        label = verified or "手办源件与预览到件"
                    # A queued team may prepare scripts before taking the job.
                    # Explicit claims are handled above. Otherwise require a model
                    # before inferring that a designated team has started.
                    elif work and (not cfg.get("指定雕塑组") or
                                   any(p.suffix.lower() in {".blend", ".glb"} for p in work)):
                        label = "制作中，待交付" + (f" {len(missing)} 件" if missing else "源件与预览")
                        evidence.extend(f"`{p.as_posix()}`（本机在制）" for p in work[:3])
                    else:
                        evidence.append(f"交付至 `{folder.as_posix()}/`")
                if not sources:
                    pending = [s for s in stages[i + 1:]
                               if (self.root / rec.with_name(s + ".json")).is_file()]
                    if pending:
                        self.errors.append(f"{name} · {stage} 尚未交付，{'、'.join(pending)}回执暂不生效")
                    (self.active if label else self.waiting)[job].append(name)
                    pending_label = "待审" if stage.endswith("验收") else "待接手确认"
                    if stage == "静态雕塑组" and cfg.get("指定雕塑组"):
                        pending_label = "排队待接手"
                    next_job = f"{job} · {label or pending_label}"
                    if i + 1 < len(stages):
                        next_job += f" → {stages[i + 1]}"
                    break
                for path in sources:
                    if link(path) not in evidence:
                        evidence.append(link(path))
                upstream = sources
                done.append(f"{stage} {label}")
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as err:
                self.errors.append(f"{name} · {stage} · {err}")
                next_job = f"{stage} 复核，暂停向下交接"
                break
        self.rows.append(f"| {num} {name} | {route} | {' → '.join(done)} | {next_job} | {'<br>'.join(evidence)} |")

    def people(self):
        config = read(self.root / CONFIG)
        index = (self.root / INDEX).read_text(encoding="utf-8-sig")
        listed = re.findall(r"\[(\d+)\s+([^\]]+)\]\(#fighter-([\w-]+)\)", index)
        parts = re.split(r'<a id="fighter-([\w-]+)"></a>', index)
        sections = dict(zip(parts[1::2], parts[2::2]))
        if len(sections) != len(parts[1::2]):
            self.errors.append("人物卡锚点重复")
        progress = re.search(r"首批进度\s*(\d+)\s*/", index)
        if progress:
            required = {f"{i:02d}" for i in range(1, int(progress[1]) + 1)}
            missing = required - {num for _, _, num in listed}
            if missing:
                self.errors.append("首批缺少人物入口 " + "、".join(sorted(missing)))
        seen, names = set(), set()
        for printed, name, num in listed:
            if printed != num:
                self.errors.append(f"入口编号 {printed} 与锚点 {num} 不符")
            if name in names:
                self.errors.append(f"人物姓名重复 {name}")
            names.add(name)
            if num in seen:
                self.errors.append(f"人物编号重复 {num}")
                continue
            seen.add(num)
            cfg = config.get(num, {})
            if cfg.get("姓名", name) != name:
                raise ValueError(f"{num} 与配置姓名不一致")
            section = sections.get(num, "")
            heading = re.search(r"^### ([^\n]+)\n\s*\S", section, re.M)
            matches = heading and heading[1].split("｜")[0].split("（")[0].strip() == f"{num} {name}"
            self.character(num, name, cfg, bool(matches))
        for num in sorted(sections.keys() - seen):
            self.errors.append(f"人物卡 {num} 缺索引入口")
        for num in sorted(config.keys() - seen):
            self.errors.append(f"索引缺少已配置人物 {num}")
        if not listed:
            self.errors.append("人物索引未识别到任何角色")
        pair = self.files("art/concepts", "王境泽与俞涛_*.png")
        self.reference = "未找到首组双人参考图"
        if pair:
            image = pair[0]
            note = image.with_suffix(".md")
            self.reference = link(image, "双人造型对照图")
            if present(self.root / note):
                self.reference += " · " + link(note, "出处与说明")
                match = re.search(r"SHA-256[^\n]*?([0-9a-fA-F]{64})", (self.root / note).read_text(encoding="utf-8-sig"))
                if match:
                    try:
                        self.check(image, match[1])
                    except ValueError as e:
                        self.errors.append(str(e))

    def relay(self):
        model = DEMO / "model"
        rig = DEMO / "rig"
        motion = DEMO / "motion"
        clip = "Relay_Straight_R"
        upstream_ok = True
        for stage, report, assets in [
            ("建模组", model / "verification.json", [model / "Relay.blend", model / "Relay.glb", model / "joints.json"]),
            ("绑定组", rig / "validation.json", [rig / "Relay_Rig.blend", rig / "Relay_Rig.glb"]),
            ("动作组", motion / "validation.json", [motion / (clip + ".blend"), motion / (clip + ".glb")]),
            ("引擎验收", motion / "godot_samples.json", [motion / "blender_samples.json"]),
        ]:
            try:
                if not present(self.root / report):
                    raise ValueError("缺验收报告")
                r = read(self.root / report)
                if stage == "建模组":
                    ok = r["roundtrip"] == "PASS"
                    for p in assets:
                        self.check(p, r["sha256"][p.name])
                elif stage == "绑定组":
                    ok = r["status"] == "PASS"
                    for name in ("Relay.blend", "joints.json"):
                        self.check(model / name, r["input_sha256"][name])
                    outputs = {Path(k.replace("\\", "/")).name: v for k, v in r["outputs"].items()}
                    for p in assets:
                        self.check(p, outputs[p.name])
                elif stage == "动作组":
                    ok = r["status"] == "PASS" and r["animation"]["name"] == clip and r["sample_count"] == 61
                    self.check(model / "Relay.blend", r["model_sha256"])
                    self.check(rig / "Relay_Rig.blend", r["rig_sha256"])
                    self.check(assets[0], r["blend_sha256"])
                    self.check(assets[1], r["glb_sha256"])
                else:
                    b = read(self.root / assets[0])
                    self.check(model / "Relay.blend", b["model_sha256"])
                    self.check(rig / "Relay_Rig.blend", b["source_sha256"])
                    for data, field in ((b, "glb_sha256"), (r, "sha256")):
                        self.check(motion / (clip + ".glb"), data[field])
                    ok = (r["ok"] is True and not r["errors"] and b["clip"] == clip
                          and any(a["name"] == clip and a["tracks"] > 0 for a in r["animations"])
                          and len(b["frames"]) == len(r["poses_60hz"]) == 61)
                if not ok:
                    raise ValueError("记录未通过或样本不符")
                state = "记录通过，版本一致" if upstream_ok else "本环节记录匹配，上游待复核"
            except (OSError, KeyError, ValueError, TypeError, AttributeError) as err:
                self.errors.append(f"Relay · {stage} · {err}")
                state = "待复核"
                upstream_ok = False
            paths = [link(p) if present(self.root / p) else f"缺 `{p.as_posix()}`" for p in [report] + assets]
            self.demo.append(f"| {stage} | {state} | {'<br>'.join(paths)} |")

    def render(self):
        self.people()
        self.relay()
        queue = []
        for job in sorted(set(self.waiting) | set(self.active)):
            waiting = self.waiting[job]
            working = self.active[job]
            hint = "建议增开并行对话" if waiting and len(waiting + working) > 1 else "确认接手" if waiting else "跟进交付"
            if job != "静态雕塑组" and job.startswith("静态雕塑") and waiting and working:
                hint = "待" + "、".join(working) + "交件后接手" + "、".join(waiting)
            if job.endswith("验收") and waiting:
                hint = "可并行审看" if len(waiting) > 1 else "待审"
            queue.append(f"| {job} | {'、'.join(waiting) or '—'} | {'、'.join(working) or '—'} | {hint} |")
        lines = [
            "# 角色交接看板", "",
            "由本地文件生成。更改交接信息请看[维护说明](角色交接说明.md)。完整哈希复核需要[首批本机原件](../docs/本地保留清单.md)和[后续归档原件](../docs/阶段归档-9a0c9e3d.md)，仓库预览仅供查看。",
            "", f"[人物索引](人物索引.md)收录 **{self.cards} 份文字人物卡**。其中 {self.routes['静态']} 人进入静态手办路线，{self.routes['文字']} 人仅有文字提案，{self.routes['原创']} 人登记原创可玩路线。",
            "", f"**{len(self.reviewed)} 件独立静态美术样稿通过主创统筹内部验收**，未获用户确认，不计入可玩角色。"
                + (" · ".join(self.reviewed) if self.reviewed else ""),
            "", "造型与材质限制以每件当前版本的内部验收记录为准。GLB 的材质细节较 Blender 原生工程简化。"
                "原件恢复见[卡比掌色精修、强森与索拉](../docs/静态美术归档-03-09-69.md)"
                "、[俞涛托盘精修、罗纳尔多与阿斯特利](../docs/静态美术归档-02-14-43.md)"
                "及[阿拉托](../docs/静态美术归档-67.md)。",
            "", "## 当前排队", "",
            "| 负责岗位 | 待处理或待审 | 已接手或已有制作文件 | 建议 |",
            "| --- | --- | --- | --- |", *(queue or ["| — | — | — | 暂无可派发项 |"]),
            "", "### 异常与版本变化", "",
            *([f"- {e}" for e in self.errors] or ["未发现已登记的版本或验收异常。"]),
            "", "## 人物交接", "",
            "| 编号与姓名 | 路线 | 已有依据 | 当前岗位与下一棒 | 文件（相对项目根目录） |",
            "| --- | --- | --- | --- | --- |", *self.rows, "",
            f"{self.reference}。双人图仅供对照。静态路线按独立静态手板 → 静态雕塑 → 美术验收交接，止于手办。空目录不能证明已接手。",
            "", "原创可玩路线为人物设计 → 概念 → 建模 → 绑定 → 动作 → 引擎验收。未登记下游交付时，进度停在最后一个有依据的环节。",
            "", "## Relay · 独立技术验证", "",
            "仅核对现有报告、输入输出哈希及采样数量。未重跑 Blender 或 Godot。通过范围限于机械练习人和右直拳导入采样，不代表角色可玩或美术通过。",
            "", "| 岗位 | 复核结果 | 报告与文件 |", "| --- | --- | --- |", *self.demo,
            "", "更新 `python tooling/role_board.py` · 只读核验 `python tooling/role_board.py --check` · 持续刷新 `python tooling/role_board.py --watch`", "",
        ]
        return "\n".join(lines)


def run(check=False, watch=False):
    target = ROOT / BOARD
    previous = None
    while True:
        try:
            board = Board(ROOT)
            content = board.render()
            changed = not target.exists() or target.read_text(encoding="utf-8") != content
            if changed and not check:
                with TemporaryDirectory(dir=target.parent, prefix=".role_board-") as folder:
                    temp = Path(folder) / target.name
                    with temp.open("w", encoding="utf-8", newline="\n") as f:
                        f.write(content)
                    temp.replace(target)
            if content != previous or changed:
                print("看板已过期" if changed and check else "看板已更新" if changed else "看板一致",
                      f"· {len(board.rows)} 人 · {sum(map(len, board.active.values()))} 已接手或制作中"
                      f" · {sum(map(len, board.waiting.values()))} 待接手或待审 · {len(board.errors)} 异常")
                print(content.split("## 当前排队")[1].split("## 人物交接")[0].strip(), flush=True)
            previous = content
            code = int(bool(board.errors) or (changed and check))
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
            print(f"读取或生成失败，请检查文件：{e}", file=sys.stderr)
            code = 2
        if not watch:
            return code
        time.sleep(30)


if __name__ == "__main__":
    if not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--check", action="store_true", help="只读检查异常与看板是否过期")
    modes.add_argument("--watch", action="store_true", help="每 30 秒刷新，Ctrl+C 停止")
    try:
        sys.exit(run(**vars(parser.parse_args())))
    except KeyboardInterrupt:
        pass
