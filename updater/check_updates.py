"""Exercise the installed skill using only a disposable HOME and local feed."""
from pathlib import Path
import hashlib, json, subprocess, sys, tarfile, tempfile, fcntl, runpy
if not sys.flags.isolated or not __debug__:
    sys.exit("Use python3 -IB check_updates.py POST3 POST5 TRUSTED_POST5_SHA256")
old,new=map(lambda p:Path(p).resolve(), sys.argv[1:3])
pin=sys.argv[3]
assert hashlib.sha256(old.read_bytes()).hexdigest()=='3930799386b0797d26564153813de1f8b97cc575289094536a3dbf8d53aa7a71'
assert hashlib.sha256(new.read_bytes()).hexdigest()==pin
before='0.3.0rc14.post3'
after='0.3.0rc14.post5'
with tempfile.TemporaryDirectory() as td:
    home=Path(td)
    env=dict(HOME=td,PATH='/usr/local/bin:/usr/bin:/bin',LANG='C.UTF-8',TMPDIR=td,PIP_NO_INDEX='1')
    def run(*args,good=True):
        r=subprocess.run(args,env=env,cwd=td,timeout=120,capture_output=True,text=True)
        assert (r.returncode==0)==good,(args,r.stdout[-300:],r.stderr[-500:])
        return r.stdout
    skills=home/'skills'
    skills.mkdir(mode=0o700)
    oldenv=home/'old'
    for i,archive in enumerate((old,new)):
        with tarfile.open(archive) as a:
            a.extractall(home/str(i),filter='data')
        installer=home/str(i)/'mcp-dot-feedback/install.sh'
        if not i:
            run('sh',installer,oldenv)
        run('sh',installer,'--skill','update' if i else 'install',skills)
    manager=skills/'mcp-dot-feedback/resources/update.py'
    assert 'resources/update.py check' in (manager.parents[1]/'SKILL.md').read_text()
    def check(*args,good=True):
        return json.loads(run(sys.executable,'-IB',manager,*args,good=good))
    feed=home/'latest.json'
    data=dict(product='mcp-dot-feedback',version=after,sha256=pin,summary="Synthetic update")
    def publish(**kwargs):
        feed.write_text(json.dumps(data|kwargs))
    publish()
    target=home/('mcp-dot-feedback-'+after+'.tar.gz')
    target.write_bytes(new.read_bytes())
    root=home/'.local/share/mcp-dot-feedback/updates'
    current=root/'current'
    assert check('check')['status']=='unconfigured'
    stable=['--root',home/'stable']
    init=['init','--venv',oldenv,'--feed',feed]
    # Abort after the selector changes but before settings are committed.
    from types import SimpleNamespace
    from unittest.mock import patch
    trial=home/'interrupted'
    trial.mkdir(mode=0o700)
    start=runpy.run_path(str(manager))['run']
    save=start.__globals__['store']
    def interrupt(path,value):
        if path.name=='settings.json':
            raise OSError('interrupted')
        save(path,value)
    with patch.dict(start.__globals__,store=interrupt):
        try:
            start(trial,SimpleNamespace(action='init',venv=oldenv,feed=str(feed),preview=True))
        except OSError as exc:
            assert str(exc)=='interrupted'
        else:
            raise AssertionError('missing fault injection')
    first=(trial/'current').resolve(strict=True)
    t=['--root',trial]
    assert check(*t,'check')['status']=='incomplete'
    check(*t,*init,good=False)
    assert check(*t,*init,'--preview')['status']=='configured'
    assert first==(trial/'current').resolve() and len(list(trial.glob('release-*')))==1
    check(*t,*init,'--preview',good=False)
    assert check(*t,'check')['status']=='ask'
    check(*stable,*init)
    assert check(*stable,'check')['status']=='current'
    check(*init,'--preview')
    original=current.resolve()
    flags=['--confirm',after,'--sha256',pin]
    assert check('apply',*flags,'--idle',good=False)['reason']=='new check required'
    assert check('check')['status']=='ask'
    assert check('apply',*flags,good=False)['reason']=='confirm idle installation'
    check('check','--force')
    check('later',*flags)
    assert check('check')['status']=='deferred'
    check('check','--force')
    check('skip',*flags)
    assert check('check')['status']=='deferred'
    assert current.resolve()==original
    check('check','--force')
    publish(summary='Changed offer')
    assert check('apply',*flags,'--idle',good=False)['reason']=='new check required'
    publish()
    check('check','--force')
    target.write_bytes(b'invalid')
    assert check('apply',*flags,'--idle',good=False)['reason']=='archive digest mismatch'
    assert current.resolve()==original
    target.write_bytes(new.read_bytes())
    publish(version='0.3.0rc9')
    assert check('check','--force')['status']=='current'
    publish()
    with (root/'lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        check('check',good=False)
    assert check('check','--force')['status']=='ask'
    # Exercise the real selector on a post-switch health failure without launching a service.
    namespace=runpy.run_path(str(manager))
    select=namespace['select']
    trial=root/'release-failure-fixture'
    trial.mkdir(mode=0o700)
    def fake_probe(where):
        if where==current/'venv':
            assert current.resolve()==trial
            raise ValueError('simulated health failure')
        return after if where==trial/'venv' else before
    select.__globals__['probe']=fake_probe
    try:
        select(root,trial,after)
    except ValueError as exc:
        assert str(exc)=='simulated health failure'
    else:
        raise AssertionError('unexpected activation')
    assert current.resolve()==original
    result=check('apply',*flags,'--idle')
    assert result['installed']==after and current.resolve()!=original
    assert check('check')['status']=='current'
    assert (current/'skills/mcp-dot-feedback/resources/update.py').is_file()
    assert len(list((current/'supervisor').glob('runtime-*')))==1
    assert not list((current/'supervisor').rglob('queue.sqlite'))
    check('apply',*flags,'--idle',good=False)
    check('rollback','--confirm',after,good=False)
    check('rollback','--confirm',before)
    assert current.resolve()==original and (current/'venv').resolve()==oldenv
    check('rollback','--confirm',after,good=False)
    assert current.resolve()==original and not (original/'previous.json').exists()
    check('apply',*flags,'--idle',good=False)
    assert check('check','--force')['installed']==before
    print('PASS: installed skill, stable channel, request, postponement, skip, changed offer, corrupt archive, downgrade, lock, upgrade, staging, repeat refusal, rollback')
