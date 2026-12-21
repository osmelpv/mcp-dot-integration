"""Opt-in Codex update manager. Standard library only, Linux and WSL."""
import argparse
import fcntl
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
import time
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler

PRODUCT = "mcp-dot-feedback"
LIMIT = 32 * 1024**2

def require(ok, message):
    if not ok:
        raise ValueError(message)

def version(value):
    m = re.fullmatch(r"(0|[1-9]\d{0,6})\.(0|[1-9]\d{0,6})\.(0|[1-9]\d{0,6})(?:(b|rc)(\d{1,7}))?(?:\.post(\d{1,7}))?", value, re.ASCII)
    require(m, "unsupported version")
    major, minor, patch, stage, serial, post = m.groups()
    return (int(major), int(minor), int(patch), stage is None, stage == "rc",
            int(serial or 0), int(post or -1))

def unique(pairs):
    require(len(dict(pairs)) == len(pairs), "duplicate JSON key")
    return dict(pairs)

def read(data):
    return json.loads(data, object_pairs_hook=unique)

def store(path, value):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as f:
        json.dump(value, f)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, path)

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError("redirect rejected")

def fetch(feed, name, limit):
    url = urlsplit(feed)
    if url.scheme:
        require(url.scheme == "https" and url.hostname and not url.username and not url.password
                and not url.query and not url.fragment and url.path.endswith("/latest.json"), "invalid HTTPS feed")
        source = build_opener(NoRedirect()).open(feed.rsplit("/", 1)[0]+"/"+name, timeout=15)
    else:
        file = Path(feed)
        require(file.is_absolute() and file.name == "latest.json", "absolute latest.json required")
        source = file.with_name(name).open("rb")
    with source:
        data = source.read(limit+1)
    require(len(data) <= limit, "download limit")
    return data

def release(feed):
    data = read(fetch(feed, "latest.json", 32768))
    require(isinstance(data, dict) and set(data) == {"product","version","sha256","summary"}
            and all(type(x) is str for x in data.values()) and data["product"] == PRODUCT
            and re.fullmatch("[0-9a-f]{64}", data["sha256"])
            and data["summary"].isprintable() and 0 < len(data["summary"]) <= 500, "invalid release")
    version(data["version"])
    return data

def probe(venv):
    require(venv.is_absolute() and (venv/"pyvenv.cfg").is_file(), "missing environment")
    py = venv/"bin/python"
    args = dict(check=True, timeout=30, capture_output=True, text=True)
    code = ("from importlib.metadata import distribution; import pathlib,sys; "
            "d=distribution('mcp-dot-feedback'); "
            "assert pathlib.Path(d.locate_file('')).resolve().is_relative_to(pathlib.Path(sys.prefix).resolve()); "
            "print(d.version)")
    value = subprocess.run([py,"-IB","-c",code], **args).stdout.strip()
    version(value)
    subprocess.run([py,"-IB",venv/"bin/dot-feedback","--help"], **args)
    return value

def stage(root, feed, data):
    name = PRODUCT+"-"+data["version"]+".tar.gz"
    raw = fetch(feed, name, LIMIT)
    require(hashlib.sha256(raw).hexdigest() == data["sha256"], "archive digest mismatch")
    dest = Path(tempfile.mkdtemp(prefix="release-",dir=root))
    src = dest/PRODUCT
    with tarfile.open(fileobj=io.BytesIO(raw),mode="r:gz") as tar:
        seen=set()
        size=0
        for f in tar:
            size += f.size
            require(len(seen)<2000 and size<=LIMIT*4 and f.isfile() and f.name.startswith(PRODUCT+"/")
                    and ".." not in Path(f.name).parts and str(Path(f.name)) == f.name
                    and f.name not in seen, "unsafe archive")
            seen.add(f.name)
            tar.extract(f,dest,filter="data")
    env=dict(PATH="/usr/local/bin:/usr/bin:/bin",HOME=str(dest),PIP_NO_INDEX="1",LANG="C.UTF-8")
    def install(*args):
        subprocess.run(["/bin/sh","install.sh",*args],cwd=src,env=env,check=True,
                       capture_output=True,timeout=120)
    install(dest/"venv")
    require(probe(dest/"venv")==data["version"], "unexpected installed version")
    install("--supervisor-runtime",dest/"supervisor")
    if not re.fullmatch(r"0\.\d+\.\d+b[1-9]\d*", data["version"], re.ASCII):
        (dest/"skills").mkdir()
        install("--skill","install",dest/"skills")
        return dest
    # Stage only under the new release. The host's registered skills and
    # any running supervisor have a separate, explicit handoff.
    skills = dest/"skills"
    skills.mkdir(mode=0o700)
    install("--skill","install-pair",skills)
    names = {PRODUCT, "mcp-dot-manager"}
    require(not skills.is_symlink() and {p.name for p in skills.iterdir()} == names,
            "incomplete skill pair")
    for name in names:
        folder = skills/name
        require(folder.is_dir() and not folder.is_symlink(), "incomplete skill pair")
        marker = folder/".mcp-dot-feedback-owned.json"
        require(marker.is_file() and not marker.is_symlink(), "incomplete skill pair")
        record = read(marker.read_bytes())
        require(isinstance(record, dict) and record.get("name") == name
                and record.get("format") == 2, "incomplete skill pair")
        # The paired installer verifies the complete source and both inventories.
        for relative in (("SKILL.md", "resources/operator.py", "resources/update.py")
                         if name == PRODUCT else ("SKILL.md",)):
            asset = folder/relative
            require(asset.is_file() and not asset.is_symlink()
                    and asset.read_bytes() == (src/"skills"/name/relative).read_bytes(),
                    "incomplete skill pair")
    return dest

def select(root, candidate, wanted, *, rollback=False):
    active = root/"current"
    require(active.is_symlink() or not active.exists(), "unmanaged target")
    prior=active.resolve(strict=True) if active.is_symlink() else None
    require(candidate.parent==root and candidate.is_dir() and not candidate.is_symlink()
            and candidate.name.startswith("release-"), "invalid release path")
    require(probe(candidate/"venv")==wanted, "version changed")
    def switch(folder):
        with tempfile.TemporaryDirectory(dir=root) as d:
            link=Path(d)/"next"
            link.symlink_to(folder.name)
            os.replace(link, active)
    if prior and not rollback:
        store(candidate/"previous.json",dict(folder=prior.name,version=probe(prior/"venv")))
    switch(candidate)
    try:
        require(probe(active/"venv")==wanted,"activation failed")
    except BaseException:
        if prior:
            switch(prior)
        else:
            active.unlink()
        raise

def run(root, args):
    cfg=root/"settings.json"
    current=root/"current"
    journal=root/"initializing.json"
    if args.action=="init":
        require(not cfg.exists() and not cfg.is_symlink(),"already configured")
        linked=current.exists() or current.is_symlink()
        require(not linked or journal.is_file(),"untracked installation; inspect first")
        feed=args.feed
        info=release(feed)
        prior=args.venv.resolve(strict=True)
        installed=probe(prior)
        require(not prior.is_relative_to(root), "choose a separate managed root")
        intent=dict(feed=feed,preview=args.preview,venv=str(prior),version=installed)
        if journal.exists():
            saved=read(journal.read_bytes())
            name=saved["folder"]
            require(re.fullmatch(r"release-[a-z0-9_]+",name) and saved==dict(intent,folder=name),
                    "repeat the original setup unchanged")
            folder=root/name
            require(folder.is_dir() and not folder.is_symlink() and (folder/"venv").is_symlink()
                    and (folder/"venv").readlink()==prior,"staged environment changed")
        else:
            folder=Path(tempfile.mkdtemp(prefix="release-",dir=root))
            (folder/"venv").symlink_to(prior)
            store(journal,dict(intent,folder=folder.name))
        if linked:
            require(current.is_symlink() and current.readlink()==Path(folder.name),"selector changed")
        else:
            select(root,folder,installed)
        store(cfg,dict(feed=feed,preview=args.preview))
        journal.unlink()
        return dict(status="configured",installed=installed,available=info["version"],launcher=str(current/"venv/bin/dot-feedback"))
    if not cfg.exists():
        require(args.action=="check","not configured")
        if journal.exists() or current.exists() or current.is_symlink():
            return dict(status="incomplete",retry_original_init=journal.exists())
        return dict(status="unconfigured")
    settings=read(cfg.read_bytes())
    require(isinstance(settings,dict) and set(settings)=={"feed","preview"}
            and type(settings["preview"]) is bool, "invalid settings")
    require(current.is_symlink() and current.resolve(strict=True).parent==root,"invalid selector")
    if journal.exists() or journal.is_symlink():
        # Reconcile only the last cleanup step after both commits. Never
        # reselect, replace settings, or fetch a feed from an uncertain state.
        require(args.action=="check" and journal.is_file() and not journal.is_symlink()
                and not cfg.is_symlink(), "review incomplete initialization")
        folder=current.readlink()
        original=current/"venv"
        require(re.fullmatch(r"release-[a-z0-9_]+",str(folder)) and original.is_symlink(),
                "changed initial selector")
        prior=original.resolve(strict=True)
        require(original.readlink()==prior and not prior.is_relative_to(root),
                "changed initial environment")
        intent=read(journal.read_bytes())
        require(isinstance(intent,dict) and intent.get("preview") is settings["preview"]
                and intent==dict(settings,folder=str(folder),venv=str(prior),
                                 version=intent.get("version")),
                "inconsistent initialization")
        installed=probe(prior)
        require(installed==intent["version"],"initial version changed")
        journal.unlink()
    else:
        installed=probe(current/"venv")
    if args.action=="rollback":
        require((current/"previous.json").is_file(),"no previous release")
        previous=read((current/"previous.json").read_bytes())
        require(args.confirm==previous["version"] and version(args.confirm)<version(installed),
                "confirm previous version")
        (root/"offer.json").unlink(missing_ok=True)
        select(root,root/previous["folder"],args.confirm,rollback=True)
        return dict(status="rolled_back",installed=args.confirm)
    feed=settings["feed"]
    commit=getattr(args,"github_commit",None)
    if commit is not None:
        require(settings.get("preview") is True and re.fullmatch("[0-9a-f]{40}",commit),
                "preview and full GitHub commit required")
        feed=("https://raw.githubusercontent.com/osmelpv/mcp-dot-integration/"
              +commit+"/channels/preview/latest.json")
    data=release(feed)
    target=data["version"]
    if commit is not None:
        require(re.fullmatch(r"0\.\d+\.\d+b[1-9]\d*",target,re.ASCII),
                "GitHub preview requires a 0.x beta")
    if version(target)<=version(installed) or (not settings["preview"] and not version(target)[3]):
        require(args.action=="check","not eligible")
        return dict(status="current",installed=installed)
    pin=data["sha256"]
    decision=root/"decision.json"
    offer=root/"offer.json"
    expected=dict(installed=installed, release=data, feed=feed)
    if args.action=="check":
        if decision.exists() and not args.force:
            saved=read(decision.read_bytes())
            if saved["pin"]==pin and (saved["until"] is None or time.time()<saved["until"]):
                return dict(status="deferred",installed=installed)
        store(offer,expected)
        return dict(status="ask",installed=installed,**data)
    require(args.confirm==target and args.sha256==pin,"release changed; ask again")
    require(offer.is_file() and read(offer.read_bytes())==expected,"new check required")
    offer.unlink()
    if args.action in ("later","skip"):
        store(decision,dict(pin=pin,until=None if args.action=="skip" else time.time()+86400))
        return dict(status=args.action,installed=installed)
    require(args.action=="apply" and args.idle,"confirm idle installation")
    candidate=stage(root,feed,data)
    require(release(feed)==data and probe(current/"venv")==installed,"release changed; ask again")
    select(root,candidate,target)
    return dict(status="updated",installed=target,previous=installed,active=str(current),
                restart_required=True,supervisor_and_skill="staged only")

def main():
    os.umask(0o077)
    parser=argparse.ArgumentParser()
    parser.add_argument("--root",type=Path,default=Path.home()/".local/share/mcp-dot-feedback/updates")
    actions=parser.add_subparsers(dest="action",required=True)
    init=actions.add_parser("init")
    init.add_argument("--venv",required=True,type=Path)
    init.add_argument("--feed",required=True)
    init.add_argument("--preview",action="store_true")
    check=actions.add_parser("check")
    check.add_argument("--force",action="store_true")
    check.add_argument("--github-commit")
    for name in ("later","skip","apply","rollback"):
        sub=actions.add_parser(name)
        if name!="rollback":
            sub.add_argument("--github-commit")
        sub.add_argument("--confirm",required=True)
        if name!="rollback":
            sub.add_argument("--sha256",required=True)
        if name=="apply":
            sub.add_argument("--idle",action="store_true")
    args=parser.parse_args()
    root=args.root.absolute()
    if args.action=="check" and not root.exists():
        return dict(status="unconfigured")
    require(root.resolve()==root,"unsafe root")
    if args.action=="init":
        root.mkdir(parents=True,exist_ok=True)
    st=root.stat()
    require(st.st_uid==os.getuid() and st.st_mode & 0o077==0,"private root required")
    with (root/"lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        return run(root,args)

if __name__=="__main__":
    try:
        print(json.dumps(main()))
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError,tarfile.TarError) as exc:
        print(json.dumps(dict(status="stopped",reason=str(exc) if type(exc) is ValueError else type(exc).__name__)))
        sys.exit(1)
