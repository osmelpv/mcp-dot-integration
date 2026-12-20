"""Run with python3 -IB test_setup.py from the downloaded updater directory."""
from pathlib import Path
import json, runpy, tempfile, unittest
from unittest.mock import patch
from types import SimpleNamespace

run = runpy.run_path(str(Path(__file__).with_name("update.py")))["run"]
ns = run.__globals__

class Setup(unittest.TestCase):
    def test_resume(self):
        for fail_at in ("before_select", "settings.json"):
            with self.subTest(fail_at=fail_at), tempfile.TemporaryDirectory() as tmp:
                home = Path(tmp).resolve()
                root, venv = home / "updates", home / "venv"
                root.mkdir()
                venv.mkdir()
                feed = home / "latest.json"
                feed.write_text(json.dumps(dict(product="mcp-dot-feedback", version="1.0.1",
                                                sha256="a"*64, summary="Fixture")))
                args = SimpleNamespace(action="init", feed=str(feed), venv=venv, preview=False)
                store, select = ns["store"], ns["select"]
                def save(p, obj):
                    if p.name == fail_at:
                        raise OSError("interrupted")
                    store(p, obj)
                def switch(*a):
                    if fail_at == "before_select":
                        raise OSError("interrupted")
                    select(*a)
                with patch.dict(ns, probe=lambda _: "1.0.0"):
                    with patch.dict(ns, store=save, select=switch), self.assertRaises(OSError):
                        run(root, args)
                    self.assertEqual(run(root, SimpleNamespace(action="check"))["status"], "incomplete")
                    args.preview = True
                    with self.assertRaises(ValueError):
                        run(root, args)
                    args.preview = False
                    self.assertEqual(run(root, args)["status"], "configured")
                    self.assertEqual((root/"current/venv").resolve(), venv)
                    self.assertEqual(len(list(root.glob("release-*"))), 1)
                    with self.assertRaises(ValueError):
                        run(root, args)
                    self.assertEqual(run(root, SimpleNamespace(action="check",force=False))["status"], "ask")
    def test_untracked_selector_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"current").symlink_to("untracked")
            with self.assertRaises(ValueError):
                run(root, SimpleNamespace(action="init"))
            self.assertEqual((root/"current").readlink(), Path("untracked"))

if __name__ == "__main__":
    unittest.main()
