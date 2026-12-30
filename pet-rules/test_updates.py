from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pet_kernel import Kernel, KernelError


def manifest(name, version="1.0.0", requires=()):
    return dict(schema=1, id=name, name=name, version=version, requires=list(requires),
                rules=[dict(event="click", action="wave")])


class ReviewedUpdates(unittest.TestCase):
    def test_restart_restore_and_remove(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.json"
            k = Kernel(path)
            k.install_reviewed(manifest("a"), None)
            first = k.get("a")
            k.install_reviewed(manifest("a", "2.0.0"), first)
            other = Kernel(path)
            other.load()
            second = other.get("a")
            self.assertEqual(other.previous("a"), first)
            other.restore_previous("a", second, first)
            self.assertEqual(other.get("a"), first)
            self.assertEqual(other.previous("a"), second)
            self.assertFalse(other.is_enabled("a"))
            other.remove("a")
            other.install(manifest("a"))
            self.assertIsNone(other.previous("a"))

    def test_active_or_stale_review_rejected(self):
        k = Kernel()
        k.install(manifest("a"), enabled=True)
        old = k.get("a")
        new = manifest("a", "2.0.0")
        with self.assertRaises(KernelError):
            k.install_reviewed(new, old)
        k.disable("a")
        k.install_reviewed(new, old)
        with self.assertRaises(KernelError):
            k.install_reviewed(manifest("a", "3.0.0"), old)
        with self.assertRaises(KernelError):
            k.restore_previous("a", k.get("a"), new)
        self.assertEqual(k.previous("a"), old)

    def test_preview_and_commit_reject_cycle(self):
        k = Kernel()
        k.install(manifest("a"))
        k.install(manifest("b", requires=["a"]))
        candidate = manifest("a", requires=["b"])
        before = k.list_modules()
        with self.assertRaises(KernelError):
            k.check_install_dependencies(candidate)
        with self.assertRaises(KernelError):
            k.install_reviewed(candidate, k.get("a"))
        self.assertEqual(before, k.list_modules())

    def test_legacy_import_and_export_guards(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            old, new, extra = [root / f"{name}.json" for name in ("old","new","extra")]
            Kernel(old).install(manifest("a"))
            source = old.read_bytes()
            k = Kernel(new, legacy_path=old, protected_exports=[extra])
            k.load()
            k.save()
            for file in [new, old, extra]:
                with self.assertRaises(KernelError):
                    k.export_file("a", file)
            self.assertFalse(extra.exists())
            self.assertEqual(old.read_bytes(), source)
