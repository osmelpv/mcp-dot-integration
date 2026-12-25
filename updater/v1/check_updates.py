"""Exercise the installed skill using only a disposable HOME and local feed."""
from pathlib import Path
import hashlib, json, subprocess, sys, tarfile, tempfile, fcntl, runpy
if not sys.flags.isolated or not __debug__ or len(sys.argv)!=4:
    sys.exit("Use python3 -IB check_updates.py POST3_OR_POST5_OR_POST7_OR_B1_OR_B2_OR_B3_OR_B4_OR_B5_OR_B6 BETA TRUSTED_BETA_SHA256")
old,new=map(lambda p:Path(p).resolve(), sys.argv[1:3])
pin=sys.argv[3]
baselines={
    '8ab8a243e1f1cb5d29803d040229cc18de250705de1c824a091f769824ae69ca':'0.3.0rc14.post5',
    '3930799386b0797d26564153813de1f8b97cc575289094536a3dbf8d53aa7a71':'0.3.0rc14.post3',
    'ffd8ff6dcb72cee5570333025f493f784fc84ea881d6dacd20a5a16055db1ac6':'0.3.0rc14.post7',
}
oldsha=hashlib.sha256(old.read_bytes()).hexdigest()
before='0.9.0b6' if oldsha=='46b243212a7c2cb7e86b9128574c3b988bef828adac52216aa1ea90ef1f7f506' else '0.9.0b5' if oldsha=='a29af149f18eb7c166eb657bf21543ca2dd204bea845b672333a99767e385e4f' else '0.9.0b4' if oldsha=='69d0aa0053354e7698c59bf134df4266fa2f732fbda204f435418c8efa1cf975' else '0.9.0b3' if oldsha=='fc10c75a4861250a46e014bc385d023489dd013319819a03a59a578c6c18e8cb' else '0.9.0b2' if oldsha=='41d3a36f21387b168246c979b7e86472cb3e80fdbd40bd72be1f180d3ddfb05f' else '0.9.0b1' if oldsha=='ac6169fdd2c40118000af5aa5e022422d2769dc67af6294011f62ebbec051cc3' else baselines[oldsha]
assert hashlib.sha256(new.read_bytes()).hexdigest()==pin
after='1.0.0'

def verify_pair(folder, source):
    names={'mcp-dot-feedback','mcp-dot-manager'}
    assert set(p.name for p in folder.iterdir())==names
    for name in names:
        src=source/name
        dst=folder/name
        assert (dst/'SKILL.md').is_file() and not dst.is_symlink()
        marker='.mcp-dot-feedback-owned.json'
        expected={p.relative_to(src).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
                  for p in src.rglob('*') if p.is_file()}
        assert json.loads((dst/marker).read_bytes())==dict(name=name,format=2,files=expected)
        assert {p.relative_to(dst).as_posix() for p in dst.rglob('*') if p.is_file()}==set(expected)|{marker}
        for filename,digest in expected.items():
            path=dst/filename
            assert not path.is_symlink() and hashlib.sha256(path.read_bytes()).hexdigest()==digest
    assert (folder/'mcp-dot-feedback/resources/update.py').is_file()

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
    previous=home/'0/mcp-dot-feedback'
    candidate=home/'1/mcp-dot-feedback'
    run('sh',previous/'install.sh',oldenv)
    run('sh',previous/'install.sh','--skill','install-pair' if before.endswith(('.post7','0.9.0b1','0.9.0b2','0.9.0b3','0.9.0b4','0.9.0b5','0.9.0b6')) else 'install',skills)
    manager=skills/'mcp-dot-feedback/resources/update.py'
    def check(*args,good=True):
        return json.loads(run(sys.executable,'-IB',manager,*args,good=good))
    feed=home/'latest.json'
    data=dict(product='mcp-dot-feedback',version=after,sha256=pin,summary="Synthetic update")
    def publish(**kwargs):
        feed.write_text(json.dumps(data|kwargs))
    publish()
    target=home/('mcp-dot-feedback-'+after+'.tar.gz')
    target.write_bytes(new.read_bytes())
    flags=['--confirm',after,'--sha256',pin]
    init=['init','--venv',oldenv,'--feed',feed]
    if before.endswith(('.post7','0.9.0b1','0.9.0b2','0.9.0b3','0.9.0b4','0.9.0b5','0.9.0b6')):
        verify_pair(skills,previous/'skills')
    # Install the candidate helper in this disposable skills root first.
    # The older environments are CLI baselines, never catalog targets.
    run('sh',candidate/'install.sh','--skill','update-pair',skills)
    verify_pair(skills,candidate/'skills')
    assert 'resources/update.py check' in (manager.parents[1]/'SKILL.md').read_text()
    root=home/'.local/share/mcp-dot-feedback/updates'
    current=root/'current'
    assert check('check')['status']=='unconfigured'
    stable=['--root',home/'stable']
    assert check(*stable,*init,good=False)['reason']=='explicit channel required'
    assert not (home/'stable').exists()
    for i,settings in enumerate(({'preview':False},{'preview':1},{'channel':'unknown'},
                                 {'preview':True,'channel':'stable'})):
        other=home/f'other-{i}'
        other.mkdir(mode=0o700)
        cfg=other/'settings.json'
        cfg.write_text(json.dumps(dict(feed=str(feed),**settings)))
        original_cfg=cfg.read_bytes()
        assert check('--root',other,'check',good=False)['reason']=='explicit channel required'
        assert cfg.read_bytes()==original_cfg and not (other/'current').exists()
    helper=runpy.run_path(str(manager))
    key=helper['version']
    assert key('0.3.0rc14.post3', local=True) < key('0.3.0rc14.post5', local=True) < key('0.3.0rc14.post7', local=True) < key(after,stable=True)
    invalid=['0.9.0','0.9.0a1','0.9.0rc1','0.9.0.post1','0.9.0.dev1',
             '1.0.0b1','1.0.0','2.0.0b1','0.9.0b1.post1','0.9.0b1+local',
             '0.9.0b','0.9.0b0','0.9.0b01','0.09.0b1','0.9.00b1','0.9.0B1',
             '0.9.0b1\n','0.9.0b\u0661','0.9.0b1/extra','0.3.0rc14.post6']
    for value in invalid+list(baselines.values()):
        for local in (False,True):
            if local and value==after:
                assert key(value,local=True)==key(after,stable=True)
                continue
            if local and value in baselines.values():
                assert key(value,local=True)<key(after,stable=True)
                continue
            try:
                key(value,local=local)
            except ValueError:
                pass
            else:
                raise AssertionError((value,local))
    assert key(before,local=True)<key(after,stable=True)
    assert key('0.8.99b99')<key('0.9.0b1')<key('0.9.0b2')<key('0.9.0b7')<key('0.9.0b10')<key('0.9.1b1')<key('0.10.0b1')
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
            start(trial,SimpleNamespace(action='init',venv=oldenv,feed=str(feed),preview=False,stable=True))
        except OSError as exc:
            assert str(exc)=='interrupted'
        else:
            raise AssertionError('missing fault injection')
    first=(trial/'current').resolve(strict=True)
    t=['--root',trial]
    assert check(*t,'check')['status']=='incomplete'
    check(*t,*init,good=False)
    assert check(*t,*init,'--stable')['status']=='configured'
    assert first==(trial/'current').resolve() and len(list(trial.glob('release-*')))==1
    check(*t,*init,'--stable',good=False)
    assert check(*t,'check')['status']=='ask'
    # The selector and settings were committed but cleanup did not happen.
    pending=home/'after-settings'
    pending.mkdir(mode=0o700)
    def after_settings(path,value):
        save(path,value)
        if path.name=='settings.json':
            raise OSError('interrupted cleanup')
    with patch.dict(start.__globals__,store=after_settings):
        try:
            start(pending,SimpleNamespace(action='init',venv=oldenv,feed=str(feed),preview=False,stable=True))
        except OSError as exc:
            assert str(exc)=='interrupted cleanup'
        else:
            raise AssertionError('missing post-commit interruption')
    journal=pending/'initializing.json'
    state=journal.read_bytes()
    selector=(pending/'current').readlink()
    t=['--root',pending]
    journal.write_text(json.dumps(json.loads(state)|{'feed':str(home/'different')}))
    check(*t,'check',good=False)
    assert journal.exists() and not (pending/'offer.json').exists()
    journal.write_bytes(state)
    assert check(*t,'check')['status']=='ask'
    assert not journal.exists() and (pending/'current').readlink()==selector
    assert len(list(pending.glob('release-*')))==1
    publish(version='0.9.0b7')
    assert check(*init,'--preview')['installed']==before
    assert check('check')['status']=='ask'
    switch=['switch-stable','--feed',feed,*flags,'--idle']
    check(*switch,good=False)
    publish()
    check(*switch[:-1],good=False)
    check(*switch[:-2],'0'*64,'--idle',good=False)
    assert json.loads((root/'settings.json').read_bytes())['preview'] is True
    assert check(*switch)['status']=='configured'
    check(*switch,good=False)
    original=current.resolve()
    for value in ['0.9.0','1.0.0b1','0.9.0rc1',*baselines.values()]:
        publish(version=value)
        assert check('check',good=False)['reason']=='canonical 1.x stable release required'
        assert check('apply',*flags,'--idle',good=False)['reason']=='canonical 1.x stable release required'
        assert current.resolve()==original and not (root/'offer.json').exists()
    publish(channel='stable')
    assert check('check',good=False)['reason']=='invalid release'
    publish()
    assert check('apply',*flags,'--idle',good=False)['reason']=='new check required'
    assert check('check')['status']=='ask'
    assert check('apply','--confirm',before,'--sha256',pin,'--idle',good=False)['reason']=='release changed; ask again'
    assert check('apply','--confirm',after,'--sha256','0'*64,'--idle',good=False)['reason']=='release changed; ask again'
    assert current.resolve()==original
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
    publish(version='0.3.0b2')
    check('check','--force',good=False)
    publish()
    with (root/'lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        check('check',good=False)
    assert check('check','--force')['status']=='ask'
    # Simulate an installer that reports success but prepares only one skill.
    # The selector must remain untouched and a new offer must be required.
    actual_run=subprocess.run
    injected=[]
    def missing_manager(cmd,*args,**kwargs):
        if list(cmd[:4])==['/bin/sh','install.sh','--skill','install-pair']:
            injected.append(cmd[4])
            cmd=[*cmd[:3],'install',cmd[4]]
        return actual_run(cmd,*args,**kwargs)
    with patch.object(subprocess,'run',missing_manager):
        try:
            start(root,SimpleNamespace(action='apply',confirm=after,sha256=pin,idle=True))
        except ValueError as exc:
            assert str(exc)=='incomplete skill pair',exc
        else:
            raise AssertionError('selected an incomplete staging directory')
    assert len(injected)==1 and current.resolve()==original
    assert not (original/'previous.json').exists()
    verify_pair(skills,candidate/'skills')
    assert check('apply',*flags,'--idle',good=False)['reason']=='new check required'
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
    health=check('check')
    assert health['status']=='current' and health['scope']=='cli'
    assert health['supervisor_state']=='registration_not_found' and health['readiness']=='not_checked'
    selected=current.resolve(strict=True)
    publish(version='1.0.1')
    assert check('check','--force')['status']=='ask'
    publish(version='1.0.0')
    assert check('check','--force')['status']=='current'
    publish()
    verify_pair(selected/'skills',candidate/'skills')
    verify_pair(skills,candidate/'skills')
    assert len(list((current/'supervisor').glob('runtime-*')))==1
    assert not list((current/'supervisor').rglob('queue.sqlite'))
    check('apply',*flags,'--idle',good=False)
    check('rollback','--confirm',after,'--idle',good=False)
    check('rollback','--confirm',before,good=False)
    assert check('rollback','--confirm',before,'--idle')==dict(status='rolled_back',installed=before)
    assert current.resolve()==original and (current/'venv').resolve()==oldenv
    verify_pair(selected/'skills',candidate/'skills')
    verify_pair(skills,candidate/'skills')
    check('rollback','--confirm',after,'--idle',good=False)
    assert current.resolve()==original and not (original/'previous.json').exists()
    check('apply',*flags,'--idle',good=False)
    assert check('check','--force')['installed']==before
    print('PASS',before,'to',after,'and back: explicit stable migration, paired skills, consent, postponement, skip, changed offer, corrupt archive, downgrade, lock, incomplete pair refusal, health failure, repeat refusal, rollback')
