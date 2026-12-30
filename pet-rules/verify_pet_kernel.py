"""Synthetic-only offline contract regression for the standalone pet module kernel."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from pet_kernel import (ACTIONS, EMOTIONS, EVENTS, Kernel, KernelError, parse,
                        validate, read_manifest, MAX_BYTES)


def sample(mid="hello.wave", **kwargs):
    doc = dict(schema=1, id=mid, name="打招呼", version="1.0.0", requires=[],
               rules=[dict(event="chat", contains="你好", action="wave",
                           emotion="开心", intensity=.8, message="你好呀")])
    doc.update(kwargs)
    return doc


class Contract(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "独立配置" / "registry.json"
        self.k = self.make()

    def make(self):
        k = Kernel(self.path)
        k.register_builtin("core.rig", "绑定", lambda val: val)
        k.register_builtin("core.motion", "动作", requires=("core.rig",))
        k.load()
        return k

    def test_lifecycle(self):
        k = self.k
        doc = sample()
        self.assertEqual(k.install(doc), doc['id'])
        doc["rules"][0]["action"] = "look"
        self.assertFalse(k.is_enabled(doc["id"]))
        self.assertEqual(k.dispatch("chat", text="你好"), [])
        k.enable(doc["id"])
        values = k.dispatch("chat", text="你好！", mood="开心", ignored="sensitive")
        self.assertEqual(values, [dict(id="hello.wave", action="wave", emotion="开心",
                                       intensity=.8, message="你好呀")])
        self.assertNotIn("sensitive", self.path.read_text("utf8"))
        self.assertEqual(self.make().list_modules(), k.list_modules())
        exported = self.path.parent / "单件.json"
        k.export_file("hello.wave", exported)
        self.assertEqual(read_manifest(exported), validate(sample()))
        k.remove("hello.wave")
        self.assertEqual(len(self.make().list_modules()), 2)
        k.import_file(exported)
        self.assertFalse(k.is_enabled("hello.wave"))
        for invalid in (self.path, self.path.with_suffix(".py")):
            with self.assertRaises(KernelError):
                k.export_file("hello.wave", invalid)

    def test_replace(self):
        k = self.k
        k.install(sample(), enabled=True)
        with self.assertRaises(KernelError):
            k.install(sample())
        before = self.path.read_bytes()
        with self.assertRaises(KernelError):
            k.install(sample(version="2.0.0", requires=["missing"]), replace=True)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertTrue(k.is_enabled("hello.wave"))
        k.install(sample(version="2.0.0", rules=[dict(event="click", action="turn")]), replace=True)
        self.assertFalse(k.is_enabled("hello.wave"))
        k.enable("hello.wave")
        self.assertEqual(k.dispatch("chat", text="你好"), [])
        self.assertEqual(k.dispatch("click"), [dict(id="hello.wave", action="turn")])
        k.register_builtin("core.rig", "新绑定", lambda val: val + 1, replace=True)
        self.assertEqual(k.invoke("core.rig", 42), 43)
        with self.assertRaises(KernelError):
            k.remove("core.rig")
        with self.assertRaises(KernelError):
            k.export_file("core.rig", self.path.with_name("out.json"))

    def test_graph(self):
        k = self.k
        k.install(sample("a", requires=["core.motion"]))
        k.install(sample("b", requires=["a"]))
        with self.assertRaises(KernelError):
            k.enable("b")
        with self.assertRaises(KernelError):
            k.install(sample("a", requires=["b"]), replace=True)
        k.enable("a")
        k.enable("b")
        for mid in ("a", "core.rig", "core.motion"):
            with self.assertRaises(KernelError):
                k.disable(mid)
        k.disable("b")
        with self.assertRaises(KernelError):
            k.remove("a")
        k.remove("b")
        k.remove("a")
        k.disable("core.motion")
        k.disable("core.rig")
        self.assertFalse(self.make().is_enabled("core.rig"))
        self.assertEqual(k.invoke("core.rig", 2, fallback=9), 9)

    def test_missing_not_saved(self):
        k = self.k
        k.install(sample(requires=["core.motion"]), enabled=True)
        k.mark_unavailable("core.rig", "缺少绑定文件")
        self.assertTrue(all(not x["available"] and x["requested"] for x in k.list_modules()))
        with self.assertRaises(KernelError):
            k.enable("hello.wave")
        self.assertEqual(k.dispatch("chat", text="你好"), [])
        k.save()
        restored = self.make()
        self.assertTrue(restored.is_enabled("hello.wave"))
        k.mark_available("core.rig")
        self.assertEqual(k.list_modules(), restored.list_modules())

    def test_isolation(self):
        k = self.k
        changes = []
        k.subscribe(lambda: 1 / 0)
        cancel = k.subscribe(lambda: changes.append(1))
        def fail():
            raise ValueError("private-example")
        k.register_builtin("core.other", "失败", fail)
        self.assertEqual(k.invoke("core.other", fallback=7), 7)
        self.assertEqual(k.invoke("core.rig", 12), 12)
        self.assertTrue(k.list_modules()[-1]["error"])
        self.assertNotIn("private-example", str(k.list_modules()))
        cancel()
        k.disable("core.other")
        self.assertEqual(changes, [1, 1])
        k.install(sample())
        k.get("hello.wave")["rules"].clear()
        k.list_modules()[-1]["rules"].clear()
        self.assertEqual(k.get("hello.wave"), validate(sample()))

    def test_file_failure(self):
        k = self.k
        k.install(sample())
        old = self.path.read_bytes()
        names = set(self.path.parent.iterdir())
        with patch("pet_kernel.os.replace", side_effect=PermissionError("test")):
            with self.assertRaises(KernelError):
                k.enable("hello.wave")
        self.assertFalse(k.is_enabled("hello.wave"))
        self.assertEqual(old, self.path.read_bytes())
        self.assertEqual(names, set(self.path.parent.iterdir()))
        other = self.make()
        k.enable("hello.wave")
        with self.assertRaises(KernelError):
            other.remove("hello.wave")
        self.assertEqual(k.list_modules(), self.make().list_modules())

    def test_corrupt_state(self):
        k = self.k
        k.install(sample())
        before = k.list_modules()
        for data in (b'{', b'{"schema":1,"builtins":{"core.rig":"yes"},"extensions":[]}', b'\xff'):
            self.path.write_bytes(data)
            with self.assertRaises(KernelError):
                k.load()
            self.assertEqual(k.list_modules(), before)
            with self.assertRaises(KernelError):
                k.save()
            self.assertEqual(self.path.read_bytes(), data)

    def test_rules(self):
        self.k.install(sample(rules=[
            dict(event="reply", contains="APPLE", hour=9, mood="开心", action="nod"),
            dict(event="reply", message="回退"),
            dict(event="hour", hour=12, emotion="困倦")]), enabled=True)
        self.assertEqual(self.k.dispatch("reply", text="apple", hour=9, mood="开心")[0]["action"], "nod")
        self.assertEqual(self.k.dispatch("reply", text="apple", hour=6, mood="开心")[0]["message"], "回退")
        self.assertEqual(self.k.dispatch("hour", hour=12)[0]["emotion"], "困倦")
        self.assertFalse(self.k.dispatch("hour", hour=13))
        for e in EVENTS:
            for a in ACTIONS:
                validate(sample(rules=[dict(event=e, action=a)]))
            for mood in EMOTIONS:
                validate(sample(rules=[dict(event=e, emotion=mood)]))

    def test_strict_rejection(self):
        for raw in (b'{', b'{"schema":1,"schema":1}', 'a'* (MAX_BYTES+1), '['*2000+']'*2000,
                    b'\xff', None, json.dumps(sample()).replace('0.8', 'NaN')):
            with self.assertRaises(KernelError):
                parse(raw)
        for bad in (dict(schema=True),dict(schema=2),dict(requires=["a","a"]),
                    dict(requires=["hello.wave"]),dict(version="1.1"),
                    dict(id="../escape"),dict(id="core.chat"),dict(id="con:out"),dict(id="x..y"),
                    dict(name="x\n"),dict(command="noop"),dict(rules=[]),dict(rules=[{}]*25)):
            with self.assertRaises(KernelError):
                validate(sample(**bad))
        for prop in (dict(event="network"),dict(action="shell"),dict(intensity=True),
                     dict(intensity=-.1),dict(emotion="unknown"),dict(hour=24),
                     dict(hour=True),dict(path="x"),dict(contains="x"),dict(url="x"),
                     dict(message="x\u202e"),dict(message="x"*101),dict(script="noop")):
            rule = dict(event="click", action="wave")
            rule.update(prop)
            with self.assertRaises(KernelError):
                validate(sample(rules=[rule]))

    def test_standalone_host(self):
        source = Path(__file__).resolve().parent
        isolated = self.path.parent
        isolated.mkdir()
        for name in ("pet_kernel.py", "minimal_host.py", "hello.wave.json"):
            shutil.copyfile(source / name, isolated / name)
        env = {k:v for k,v in os.environ.items() if k.upper() in ("PATH", "WINDIR", "SYSTEMROOT")}
        for args, action in (([], "wave"), (["--event", "click", "--hour", "12"], "nod"),
                             (["--event", "click", "--hour", "16"], None)):
            run = subprocess.run([sys.executable, "-E", "-S", "-X", "utf8", "-B",
                                  "minimal_host.py", "hello.wave.json", *args],
                                 cwd=isolated, env=env, timeout=10, check=True,
                                 capture_output=True, stdin=subprocess.DEVNULL)
            data = json.loads(run.stdout.decode("utf-8"))
            self.assertEqual(data["导入后"], [])
            self.assertEqual([m["action"] for m in data["启用后"]], [action] if action else [])
            self.assertEqual(data["停用后"], [])
            self.assertEqual(data["移除后模块数"], 0)
        self.assertEqual(len(list(isolated.iterdir())), 3)


if __name__ == "__main__":
    unittest.main()
