import runpy, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

run = runpy.run_path(str(Path(__file__).with_name("update.py")))["run"]
ns = run.__globals__

class Beta(unittest.TestCase):
    def test_interrupted_after_settings(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp).resolve()
            root=base/"updates"
            root.mkdir()
            old=base/"baseline"
            old.mkdir()
            save=ns["store"]
            def interrupt(path, value):
                save(path,value)
                if path.name=="settings.json":
                    raise OSError("interrupted")
            init=SimpleNamespace(action="init",venv=old,feed="fixture",preview=True)
            check=SimpleNamespace(action="check",force=True)
            with patch.dict(ns,probe=lambda _:"0.3.0rc14.post5",
                            release=lambda _:dict(version="0.9.0b1",sha256="f"*64)):
                with patch.dict(ns,store=interrupt), self.assertRaises(OSError):
                    run(root,init)
                journal=root/"initializing.json"
                intent=ns["read"](journal.read_bytes())
                save(journal,dict(intent,feed="different"))
                with self.assertRaisesRegex(ValueError,"inconsistent"):
                    run(root,check)
                self.assertFalse((root/"offer.json").exists())
                save(journal,intent)
                self.assertEqual(run(root,check)["status"],"ask")
                self.assertFalse(journal.exists())
                self.assertEqual((root/"current/venv").resolve(),old)

    def test_github_pin(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            (root/"prior").mkdir()
            (root/"current").symlink_to("prior")
            args=SimpleNamespace(action="check",force=True,github_commit="a"*40)
            data=dict(version="0.9.0b1",sha256="b"*64)
            urls=[]
            with patch.dict(ns,probe=lambda _: "0.3.0rc14.post5",
                            release=lambda url: urls.append(url) or data):
                ns["store"](root/"settings.json",dict(feed="fixture",preview=False))
                with self.assertRaises(ValueError):run(root,args)
                ns["store"](root/"settings.json",dict(feed="fixture",preview=True))
                args.github_commit="main"
                with self.assertRaises(ValueError):run(root,args)
                self.assertEqual(urls,[])
                args.github_commit="a"*40
                for blocked in ("1.0.0","1.0.0b1","0.9.0rc1","0.9.0b0"):
                    data["version"]=blocked
                    with self.assertRaisesRegex(ValueError,"0.x beta"):run(root,args)
                urls.clear()
                data["version"]="0.9.0b1"
                self.assertEqual(run(root,args)["status"],"ask")
                self.assertEqual(urls,["https://raw.githubusercontent.com/osmelpv/mcp-dot-integration/"+'a'*40+"/channels/preview/latest.json"])
                args.action="apply"
                args.confirm=data["version"]
                args.sha256=data["sha256"]
                args.github_commit="c"*40
                with self.assertRaisesRegex(ValueError,"new check"):run(root,args)
                self.assertEqual(ns["read"]((root/"settings.json").read_bytes())["feed"],"fixture")
    def test_order(self):
        versions = ["0.3.0rc14.post5","0.3.0rc14.post7","0.9.0b1","0.9.0b2",
                    "0.9.0b10","0.9.0rc1","0.9.0","0.9.0.post1"]
        keys = [ns["version"](v) for v in versions]
        self.assertTrue(all(a < b for a,b in zip(keys,keys[1:])))
    def test_channel(self):
        for preview,installed,expected in [(False,"0.3.0rc14.post5","current"),
                (True,"0.3.0rc14.post5","ask"),(True,"0.9.0b1","current"),
                (True,"0.9.0rc1","current")]:
            with tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp).resolve()
                (root/"prior").mkdir()
                (root/"current").symlink_to("prior")
                ns["store"](root/"settings.json",dict(feed="fixture",preview=preview))
                data=dict(version="0.9.0b1",sha256="a"*64)
                with patch.dict(ns,probe=lambda _:installed,release=lambda _:data):
                    result=run(root,SimpleNamespace(action="check",force=True))
                self.assertEqual(expected,result["status"])
                self.assertEqual((root/"offer.json").exists(),expected=="ask")

unittest.main()
