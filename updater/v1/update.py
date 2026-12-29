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

def version(value, *, local=False, stable=False):
    """Return an ordering key. Only a local baseline or rollback can be legacy."""
    require(type(value) is str, "unsupported version")
    if stable or local:
        match = re.fullmatch(r"1\.(0|[1-9]\d{0,6})\.(0|[1-9]\d{0,6})", value, re.ASCII)
        if match:
            return (1, int(match[1]), int(match[2]), 1, 0)
        require(not stable, "canonical 1.x stable release required")
    if local and value in ("0.3.0rc14.post3", "0.3.0rc14.post5", "0.3.0rc14.post7"):
        return (0, 3, 0, 1, int(value[-1]))
    m = re.fullmatch(r"0\.(0|[1-9]\d{0,6})\.(0|[1-9]\d{0,6})b([1-9]\d{0,6})", value, re.ASCII)
    require(m, "only 0.x beta previews are supported")
    minor, patch, serial = m.groups()
    return (0, int(minor), int(patch), 0, int(serial))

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

def release(feed, *, stable=False):
    data = read(fetch(feed, "latest.json", 32768))
    require(isinstance(data, dict) and set(data) == {"product","version","sha256","summary"}
            and all(type(x) is str for x in data.values()) and data["product"] == PRODUCT
            and re.fullmatch("[0-9a-f]{64}", data["sha256"])
            and data["summary"].isprintable() and 0 < len(data["summary"]) <= 500, "invalid release")
    version(data["version"], stable=stable)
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
    version(value, local=True)
    subprocess.run([py,"-IB",venv/"bin/dot-feedback","--help"], **args)
    return value

def stage(root, feed, data, *, stable=False):
    version(data["version"], stable=stable)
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

def managed(path):
    return (os.path.lexists(path/"supervisor-origin.json") or
            os.path.lexists(path/"supervisor/supervisor-local"))


def select(root, candidate, wanted, *, rollback=False, project=None):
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
    if prior and managed(prior):
        require(project is not None,"linked installation requires --project")
        import runpy
        source=prior if rollback else candidate
        module=runpy.run_path(str(source/"mcp-dot-feedback/update_link.py"))
        def activate(folder):
            switch(folder)
            require(probe(active/"venv")==probe(folder/"venv"),"activation failed")
        module["handoff"](prior,candidate,project,activate,rollback)
        return True
    require(not managed(candidate),"refusing to adopt an unrelated supervisor")
    switch(candidate)
    try:
        require(probe(active/"venv")==wanted,"activation failed")
    except BaseException:
        if prior:
            switch(prior)
        else:
            active.unlink()
        raise

RC3 = "36250793dd1dfa31dc20e545943b4511ed29a7d70af05db495261141c9f743f0"

RC4="931272f4abc0bcd64f6bc9d7c247fd1c7a276e82a671c4123748f016be5b1ef8"

def rc3(folder):
    manifest=folder/PRODUCT/"SHA256SUMS"
    return manifest.is_file() and not manifest.is_symlink() and hashlib.sha256(manifest.read_bytes()).hexdigest()==RC3

def rc4(folder):
    marker=folder/PRODUCT/"candidate.json"
    return marker.is_file() and not marker.is_symlink() and read(marker.read_bytes())==dict(
        version="1.0.0",revision=4,previous_manifest=RC3)

def prior4(folder):
    manifest=folder/PRODUCT/"SHA256SUMS"
    return rc4(folder) and manifest.is_file() and not manifest.is_symlink() and hashlib.sha256(manifest.read_bytes()).hexdigest()==RC4

def rc5(folder):
    marker=folder/PRODUCT/"candidate.json"
    return marker.is_file() and not marker.is_symlink() and read(marker.read_bytes())==dict(
        version="1.0.0",revision=5,previous_manifest=RC4)

RC5="2cbaa1e428263ed002186208b3bebe6a8f9994d160b8787b5239f7b69422dd53"
def prior5(folder):
    manifest=folder/PRODUCT/"SHA256SUMS"
    return rc5(folder) and manifest.is_file() and not manifest.is_symlink() and hashlib.sha256(manifest.read_bytes()).hexdigest()==RC5

def rc6(folder):
    marker=folder/PRODUCT/"candidate.json"
    return marker.is_file() and not marker.is_symlink() and read(marker.read_bytes())==dict(
        version="1.0.0",revision=6,previous_manifest=RC5)

RC6="6679a9d4dc3d770f9d153fc52c8cf46f3e116be58320e91e0f9b72c6afbc49da"
def prior6(folder):
    manifest=folder/PRODUCT/"SHA256SUMS"
    return rc6(folder) and manifest.is_file() and not manifest.is_symlink() and hashlib.sha256(manifest.read_bytes()).hexdigest()==RC6

def rc7(folder):
    marker=folder/PRODUCT/"candidate.json"
    return marker.is_file() and not marker.is_symlink() and read(marker.read_bytes())==dict(
        version="1.0.0",revision=7,previous_manifest=RC6)

def run(root, args):
    cfg=root/"settings.json"
    current=root/"current"
    journal=root/"initializing.json"
    if args.action=="init":
        stable = args.stable is True
        require((args.preview is True) != stable, "explicit channel required")
        require(not cfg.exists() and not cfg.is_symlink(),"already configured")
        linked=current.exists() or current.is_symlink()
        require(not linked or journal.is_file(),"untracked installation; inspect first")
        feed=args.feed
        info=release(feed, stable=stable)
        settings=dict(feed=feed,channel="stable") if stable else dict(feed=feed,preview=True)
        prior=args.venv.resolve(strict=True)
        installed=probe(prior)
        require(not prior.is_relative_to(root), "choose a separate managed root")
        intent=dict(settings,venv=str(prior),version=installed)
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
        store(cfg,settings)
        journal.unlink()
        return dict(status="configured",installed=installed,available=info["version"],launcher=str(current/"venv/bin/dot-feedback"))
    if not cfg.exists():
        require(args.action=="check","not configured")
        if journal.exists() or current.exists() or current.is_symlink():
            return dict(status="incomplete",retry_original_init=journal.exists())
        return dict(status="unconfigured")
    settings=read(cfg.read_bytes())
    stable = isinstance(settings,dict) and set(settings)=={"feed","channel"} and settings["channel"]=="stable"
    require(stable or (isinstance(settings, dict) and set(settings)=={"feed","preview"}
            and settings["preview"] is True), "explicit channel required")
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
        require(isinstance(intent,dict)
                and intent==dict(settings,folder=str(folder),venv=str(prior),
                                 version=intent.get("version")),
                "inconsistent initialization")
        installed=probe(prior)
        require(installed==intent["version"],"initial version changed")
        journal.unlink()
    else:
        installed=probe(current/"venv")
    if args.action=="switch-stable":
        require(args.idle and not stable, "idle preview installation required")
        info=release(args.feed, stable=True)
        require(info["version"]==args.confirm and info["sha256"]==args.sha256
                and version(args.confirm, stable=True)>version(installed, local=True),
                "release changed; ask again")
        (root/"offer.json").unlink(missing_ok=True)
        store(cfg,dict(feed=args.feed,channel="stable"))
        return dict(status="configured",installed=installed,available=args.confirm)
    if args.action=="rollback":
        require(args.idle,"confirm idle installation")
        require((current/"previous.json").is_file(),"no previous release")
        previous=read((current/"previous.json").read_bytes())
        require(args.confirm==previous["version"] and
                (version(args.confirm, local=True)<version(installed, local=True) or
                 (args.confirm==installed=="1.0.0" and getattr(args,"from_rc7",False)
                  and rc7(current) and Path(previous["folder"]).name==previous["folder"]
                  and prior6(root/previous["folder"]))),
                "confirm previous version")
        (root/"offer.json").unlink(missing_ok=True)
        select(root,root/previous["folder"],args.confirm,rollback=True,project=getattr(args,"project",None))
        return dict(status="rolled_back",installed=args.confirm)
    feed=settings["feed"]
    data=release(feed,stable=stable)
    target=data["version"]
    revision=getattr(args,"rc7",False)
    if revision:
        require(stable and installed==target=="1.0.0" and prior6(current),"RC6 installation required")
    if not revision and version(target,stable=stable)<=version(installed, local=True):
        require(args.action=="check","not eligible")
        return dict(status="current",installed=installed,scope="cli",
                    supervisor_state="present_unverified" if managed(current)
                    else "registration_not_found", readiness="not_checked")
    pin=data["sha256"]
    decision=root/"decision.json"
    offer=root/"offer.json"
    expected=dict(installed=installed, release=data, feed=feed)
    if revision:
        expected["revision"]=7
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
    candidate=stage(root,feed,data,stable=stable)
    require(release(feed,stable=stable)==data and probe(current/"venv")==installed,"release changed; ask again")
    if revision:
        require(prior6(current) and rc7(candidate),"candidate lineage mismatch")
    linked=select(root,candidate,target,project=getattr(args,"project",None))
    if linked:
        return dict(status="updated",installed=target,previous=installed,active=str(current),
                    restart_required=False,supervisor="running_matching",skills="staged",
                    registration="linked",delivery="not_tested")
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
    init.add_argument("--stable",action="store_true")
    init.add_argument("--preview",action="store_true")
    check=actions.add_parser("check")
    check.add_argument("--rc7",action="store_true")
    check.add_argument("--force",action="store_true")
    for name in ("later","skip","apply","rollback","switch-stable"):
        sub=actions.add_parser(name)
        if name=="rollback":
            sub.add_argument("--from-rc7",action="store_true")
        elif name!="switch-stable":
            sub.add_argument("--rc7",action="store_true")
        sub.add_argument("--confirm",required=True)
        if name!="rollback":
            sub.add_argument("--sha256",required=True)
        if name in ("apply","rollback"):
            sub.add_argument("--project",type=Path)
        if name=="switch-stable":
            sub.add_argument("--feed",required=True)
        if name in ("apply","rollback","switch-stable"):
            sub.add_argument("--idle",action="store_true")
    args=parser.parse_args()
    root=args.root.absolute()
    if args.action=="check" and not root.exists():
        return dict(status="unconfigured")
    require(root.resolve()==root,"unsafe root")
    if args.action=="init":
        stable = args.stable is True
        require((args.preview is True) != stable, "explicit channel required")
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
