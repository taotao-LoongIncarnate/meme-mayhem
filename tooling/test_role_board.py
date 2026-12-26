"""Synthetic handoffs only. No changes to the project files."""
from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO
import json
import struct
import tempfile
import unittest
from unittest.mock import patch

import role_board
from role_board import Board, digest


class Handoffs(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.cfg = {"路线": "静态", "手办目录": "art/maquettes/test"}
        self.art = self.file("art/concepts/样例_三视图.png")

    def file(self, path, data=b"example"):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return target

    def sign(self, stage, state, inputs, outputs=()):
        def hashes(files):
            return {p.relative_to(self.root).as_posix(): digest(p) for p in files}
        record = {"状态": state, "负责人": "甲", "输入": hashes(inputs), "输出": hashes(outputs)}
        self.file(f"design/角色交接记录/05/{stage}.json", json.dumps(record).encode())

    def board(self):
        b = Board(self.root)
        b.character("05", "样例", self.cfg, True)
        return b

    def test_text_only_and_queue(self):
        b = self.board()
        b.character("06", "新卡", {}, True)
        self.assertIn("文字提案 | 文字池，暂无下游", b.rows[1])
        self.file("art/concepts/样例乙_三视图.png")
        b.character("07", "样例乙", self.cfg, True)
        self.assertEqual(b.waiting["静态雕塑组"], ["样例", "样例乙"])

    def test_queued_team_with_preparatory_script(self):
        job = "静态雕塑一组"
        self.cfg["指定雕塑组"] = job
        self.file("art/maquettes/test/sculpt.py")
        b = self.board()
        self.assertEqual(b.waiting[job], ["样例"])
        self.assertIn("排队待接手", b.rows[0])
        self.assertNotIn("sculpt.py", b.rows[0])
        self.file("art/maquettes/test/source.blend")
        self.assertEqual(self.board().active[job], ["样例"])

    def test_draft_and_review(self):
        model = self.file("art/maquettes/test/source.blend")
        self.file("art/maquettes/test/study.png")
        self.assertIn("静态雕塑组", self.board().active)
        preview = self.file("art/maquettes/test/front.png")
        self.assertIn("美术验收", self.board().waiting)
        self.sign("美术验收", "退回", [model, preview])
        self.assertIn("退回", self.board().errors[0])
        self.sign("美术验收", "通过", [model, preview])
        self.assertIn("本路线已验收", self.board().rows[0])
        model.write_bytes(b"changed")
        self.assertIn("哈希变化", self.board().errors[0])

    def test_no_jump_and_concept_revision(self):
        self.cfg["概念基准"] = digest(self.art)
        self.art.write_bytes(b"new version")
        b = self.board()
        self.assertTrue(b.errors)
        self.assertFalse(b.waiting)
        self.assertNotIn("已验收", b.rows[0])

    def test_original_chain(self):
        self.cfg = {"路线": "原创"}
        upstream = [self.art]
        for stage in ("建模组", "绑定组", "动作组"):
            self.assertIn(stage, self.board().waiting)
            self.sign(stage, "已接手", upstream)
            self.assertIn(stage, self.board().active)
            files = [self.file(f"art/{stage}/demo.glb")]
            self.sign(stage, "已交付", upstream, files)
            upstream = files
        self.assertIn("引擎验收", self.board().waiting)
        self.sign("引擎验收", "通过", upstream)
        self.assertIn("本路线已验收", self.board().rows[0])

    def test_relay_missing_and_changed(self):
        source = self.file("pipeline_demo/model/Relay.blend")
        self.file("pipeline_demo/model/verification.json", json.dumps({
            "roundtrip": "PASS", "sha256": {source.name: "0" * 64}
        }).encode())
        b = Board(self.root)
        b.relay()
        self.assertIn("哈希变化", b.errors[0])
        self.assertIn("缺验收报告", b.errors[1])
        self.assertEqual(len(b.errors), 4)

    def test_watch_and_read_only(self):
        self.file(role_board.CONFIG, json.dumps({"05": self.cfg}).encode())
        self.file(role_board.INDEX, '[05 样例](#fighter-05)\n<a id="fighter-05"></a>\n### 05 样例\n正文'.encode())
        target = self.root / role_board.BOARD
        updates = []

        def tick(seconds):
            updates.append(target.read_bytes())
            if len(updates) == 2:
                raise KeyboardInterrupt
            self.file("art/maquettes/test/sculpt.py")

        with patch.object(role_board, "ROOT", self.root), patch.object(Board, "relay"), redirect_stdout(StringIO()):
            with patch.object(role_board.time, "sleep", tick), self.assertRaises(KeyboardInterrupt):
                role_board.run(watch=True)
            self.assertNotEqual(*updates)
            self.assertEqual(role_board.run(check=True), 0)
            self.file("art/maquettes/test/source.blend")
            self.file("art/maquettes/test/front.png")
            self.assertEqual(role_board.run(check=True), 1)
            self.assertEqual(target.read_bytes(), updates[-1])

    def test_orphan_receipt(self):
        self.cfg = {"路线": "原创"}
        self.sign("引擎验收", "通过", [])
        b = self.board()
        self.assertIn("暂不生效", b.errors[0])
        self.assertIn("建模组", b.waiting)

    def test_internal_only(self):
        inputs = [self.file("art/maquettes/test/example.blend"), self.file("art/maquettes/test/front.png")]
        self.sign("美术验收", "通过", inputs)
        path = self.root / "design/角色交接记录/05/美术验收.json"
        record = json.loads(path.read_bytes())
        record.update({"验收性质": "内部验收", "用户确认": False, "审看图": "art/maquettes/test/front.png"})
        path.write_text(json.dumps(record), encoding="utf8")
        board = self.board()
        self.assertIn("内部验收通过（非用户确认）", board.rows[0])
        self.assertEqual((board.cards, len(board.reviewed), board.routes["原创"]), (1, 1, 0))
        inputs[1].write_bytes(b"revised")
        self.assertFalse(self.board().reviewed)
        inputs[1].write_bytes(b"example")
        record["用户确认"] = True
        path.write_text(json.dumps(record), encoding="utf8")
        self.assertTrue(self.board().errors)

    def test_claim_then_delivery(self):
        cfg = dict(self.cfg, 概念接手="概念美术对话", 手板别名=["乙"])
        for delivered in (False, True):
            if delivered:
                self.file("art/concepts/乙_静态手板.png")
            board = Board(self.root)
            board.character("04", "乙方", cfg, True)
            if delivered:
                self.assertIn("静态雕塑组", board.waiting)
            else:
                self.assertIn("概念组", board.active)
                self.assertFalse(board.waiting)

    def test_batches_and_bad_entries(self):
        self.file(role_board.CONFIG, b"{}")
        def people(index):
            self.file(role_board.INDEX, index.encode())
            board = Board(self.root)
            board.people()
            return board
        index = "首批进度 1 / 100\n[05 甲](#fighter-05)\n<a id=\"fighter-05\"></a>\n### 05 甲\n正文\n"
        self.assertTrue(people(index).errors)
        index = index.replace("05", "01")
        self.file(role_board.CONFIG, json.dumps({"01": self.cfg}).encode())
        second = '[101 乙](#fighter-101)\n<a id="fighter-101"></a>\n### 101 乙\n正文\n'
        self.assertFalse(people(index + second).errors)
        self.assertTrue(people(index + second.replace("乙", "甲")).errors)
        self.assertTrue(people(index + second.replace("#fighter-101", "#fighter-102")).errors)
        self.assertTrue(people(index + second + second).errors)

    def test_static_report_and_actual_mesh(self):
        folder = self.cfg["手办目录"] + "/"
        self.cfg.update({"正式文件": ["model.blend", "model.glb", "front.png"],
                         "校验报告": "check.json", "网格数": 1})
        body = json.dumps({"meshes": [{"primitives": [{"indices": 0}]}], "nodes": [{"mesh": 0}],
                           "materials": [{}], "accessors": [{"count": 3}]}).encode()
        body += b" " * (-len(body) % 4)
        glb = self.file(folder + "model.glb", struct.pack("<4sIII4s", b"glTF", 2, 20 + len(body),
                                                        len(body), b"JSON") + body)
        model = self.file(folder + "model.blend")
        front = self.file(folder + "front.png")
        report = {"static_only": True, "roundtrip": "PASS", "meshes": 1, "materials": 1,
                  "triangles": 1, "sha256": {p.name: digest(p) for p in (model, glb, front)}}
        self.file(folder + "check.json", json.dumps(report).encode())
        board = self.board()
        self.assertIn("静态雕塑完成", board.rows[0])
        self.assertIn("美术验收 · 待审", board.rows[0])
        self.assertNotIn("静态雕塑组", board.waiting)
        self.assertEqual(board.reviewed, [])
        script = self.file(folder + "verify.py", b"# static")
        self.cfg["校验脚本基准"] = digest(script)
        self.cfg["概念基准"] = digest(self.art)
        for concept in (digest(self.art), {self.art.name: digest(self.art)}):
            report["concept_sha256"] = concept
            self.file(folder + "check.json", json.dumps(report).encode())
            self.assertFalse(self.board().errors)
        script.write_bytes(b"# changed")
        self.assertIn("哈希变化", self.board().errors[0])
        script.write_bytes(b"# static")
        self.cfg["网格数"] = report["meshes"] = 2
        self.file(folder + "check.json", json.dumps(report).encode())
        self.assertIn("GLB 静态结构", self.board().errors[0])
        front.write_bytes(b"stale")
        self.assertIn("哈希变化", self.board().errors[0])


if __name__ == "__main__":
    unittest.main()
