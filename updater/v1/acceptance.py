"""Run with the verified 1.x venv from its archive root. Synthetic transport only."""
import sys
import runpy
from pathlib import Path
from unittest.mock import patch

assert sys.flags.isolated and __debug__
sys.path.insert(0, str(Path.cwd()/'tests'))
from test_automatic_context import Lifecycle
from test_notices import Native, e

review = runpy.run_path('skills/mcp-dot-feedback/resources/operator.py')['permission_review']
f, ctx = Native(), Lifecycle()
f.setUp()
ctx.setUp()
try:
    ctx.host.greet(f.operator, require_memories=True)
    assert ctx.active.codex and not ctx.active.project
    task = ctx.host.activate(ctx.a, f.operator, require_memories=True)
    job = f.job['id']
    task(job, f.dispatch)
    assert ctx.active.project == 'only-alpha'
    with e.live.loop.private_root(str(f.root)) as fd:
        e.live.loop.atomic_json(fd,e.live.loop.STATE,dict(instance="abc"))
        with patch.object(e.windows,"verify_executable"), patch.object(e.live.loop,"view",return_value={"state":"alive"}), patch.object(e.windows.subprocess,"Popen") as launch:
            launch.return_value.wait.return_value = 0
            def receive(kind, expected):
                launch.reset_mock()
                f.queue.deliver(fd)
                f.queue.deliver(fd)
                assert launch.call_count == len(expected)
                for call in launch.call_args_list:
                    a = call.args[0]
                    token, thread = a[5].split()[1], a[3]
                    expected.remove(thread)
                    result = f.queue.receive(token,thread,expected_job=e.receipt._sha(job))
                    assert result['ok'] and result['kind'] == kind
                    assert not f.queue.receive(token,thread)['ok']
                assert not expected
            for kind in ('question','permission'):
                stream = f.open_dialog(kind)
                receive(kind, {f.origin,f.operator})
                ctx.host.refresh()
                decisions = []
                for scope in ('project','codex','native'):
                    ctx.grants[scope] = None
                    with ctx.assertRaises(RuntimeError):
                        task.decide(job, lambda: decisions.append('unsafe'))
                    assert not decisions and ctx.active is None
                    ctx.grants[scope] = 2
                ctx.left.content = 'updated-' + kind
                task.decide(job,lambda: decisions.append(ctx.active.project))
                assert decisions == ['updated-' + kind]
                if kind == 'permission':
                    dialog = dict(id=job, auto_denied=False, routine=True, delegated=True, critical=False, destructive=False, provider_consent=False)
                    decision = task.decide(job,lambda: review(dict(dialog=dialog)))
                    assert decision['decision']=='delegated_routine_review' and not decision['authorizes_execution']
                stream.close()
                Path(stream.name).unlink()
                f.now += 1
            f.now += 4
            f.queue._window_proof=lambda *a:dict(session_sha256=f.session,user_sha256=f.wire,
                ack_sha256=e.receipt._sha('ACUSE-Q1'),file_sha256='f'*64)
            assert f.queue.tick(f)['acknowledged']==1
            receive('completion',{f.origin})
            assert len(f.sent)==1 and not f.offers()
    ctx.host.invalidate()
    with ctx.assertRaises(RuntimeError):
        task(job, f.dispatch)
    print('PASS strict context, six missing-source blocks, question, permission review, final receipt, one offline dispatch')
finally:
    f.doCleanups()
    ctx.doCleanups()
