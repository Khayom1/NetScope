"""Actual interpreter-startup closed stdout/stderr, not an open /dev/full sink.

Child startup records native stream absence, installs a synthetic Smart
collector and rejects all socket/native subprocess operations. A local Python
exec wrapper closes the selected inheritable descriptors before interpreter
startup without parent-side preexec callbacks or changing the test process.
"""
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import unittest


FIXTURE = r'''
import importlib.abc, importlib.machinery
import os
from pathlib import Path
import sys
marker=Path(os.environ['NS_ABSENT_STDIO_MARKER'])
def record(value):
    with marker.open('a',encoding='utf-8') as stream:
        stream.write(value+'\n')
record('startup:'+str(sys.stdout is None and sys.__stdout__ is None)+':'+str(sys.stderr is None and sys.__stderr__ is None))
def forbid(event,args):
    if event.startswith('socket.') or event in ('subprocess.Popen','os.system','os.fork','os.exec','os.posix_spawn'):
        record('FORBIDDEN:'+event)
        raise AssertionError('external I/O forbidden')
sys.addaudithook(forbid)
class Loader(importlib.abc.Loader):
    def __init__(self,real): self.real=real
    def create_module(self,spec): return self.real.create_module(spec)
    def exec_module(self,module):
        self.real.exec_module(module)
        def diagnose(host,timeout,lang):
            record('collect')
            if os.environ.get('NS_ABSENT_STDIO_FAULT')=='interrupt':
                raise KeyboardInterrupt
            return {'status':'limited','private':'SYNTHETIC_PRIVATE'}
        module.diagnose=diagnose
class Finder(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname=='netscope.smart':
            spec=importlib.machinery.PathFinder.find_spec(fullname,path,target)
            if spec is not None and spec.loader is not None:
                spec.loader=Loader(spec.loader)
            return spec
sys.meta_path.insert(0,Finder())
record('ready')
'''
EXEC = r'''
import os,sys
for fd in sys.argv[1].split(','):
    os.close(int(fd))
os.execv(sys.executable,[sys.executable,'-B','-m',*sys.argv[2:]])
'''


@unittest.skipUnless(os.name == 'posix', 'requires POSIX exec/closed-descriptor fixture')
class NativeAbsentStdioTests(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory(prefix='ns-absent-stdio-')
        self.addCleanup(temporary.cleanup)
        self.root=Path(temporary.name).resolve()
        self.guard=self.root/'guard'; self.guard.mkdir()
        (self.guard/'sitecustomize.py').write_text(FIXTURE,encoding='utf-8')
        self.project=Path(os.environ.get('NS_ABSENT_STDIO_PROJECT',Path(__file__).resolve().parent.parent)).resolve()
        self.calls=0

    def run_cli(self,module,closed,*args,expected=(),fault=''):
        self.calls+=1
        marker=self.root/f'event-{self.calls}.log'
        env=dict(os.environ,PYTHONPATH=os.pathsep.join((str(self.guard),str(self.project))),
                 PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1',
                 NS_ABSENT_STDIO_MARKER=str(marker),NS_ABSENT_STDIO_FAULT=fault)
        result=subprocess.run([sys.executable,'-I','-S','-c',EXEC,','.join(map(str,closed)),module,*map(str,args)],
                              cwd=self.root,env=env,capture_output=True,timeout=15,check=False)
        self.assertEqual(marker.read_text().splitlines(),[f'startup:{1 in closed}:{2 in closed}','ready',*expected])
        for value in (result.stdout,result.stderr):
            self.assertNotIn(b'Traceback',value)
            self.assertNotIn(b'SYNTHETIC_PRIVATE',value)
        if 1 in closed: self.assertEqual(result.stdout,b'')
        if 2 in closed: self.assertEqual(result.stderr,b'')
        return result

    def test_missing_stderr_never_spills_confirmation_into_status_json(self):
        for module in ('netscope','netscope.cli'):
            with self.subTest(module=module):
                dest=self.root/f'{module}-report.json'
                value=self.run_cli(module,(2,),'diagnose','fixture.invalid','--status-only','--json','--output',dest,expected=('collect',))
                self.assertEqual(value.returncode,1)
                self.assertEqual(dest.read_bytes(),value.stdout)
                result=json.loads(value.stdout)
                self.assertEqual(set(result),{'status','note'})
                self.assertEqual(result['status'],'limited')

    def test_missing_stdout_fails_before_diagnostic_or_save(self):
        for module in ('netscope','netscope.cli'):
            with self.subTest(module=module):
                dest=self.root/f'{module}-absent-output.json'
                value=self.run_cli(module,(1,),'diagnose','fixture.invalid','--status-only','--json','--output',dest)
                self.assertEqual(value.returncode,1)
                self.assertFalse(dest.exists())
                self.assertIn(b'Could not write complete',value.stderr)

    def test_help_version_and_guide_never_fall_back_to_stderr(self):
        for module in ('netscope','netscope.cli'):
            for args in (('--help',),('--version',),('guide','--locale','en'),('guide','--locale','tg','--utf8')):
                with self.subTest(module=module,args=args):
                    value=self.run_cli(module,(1,),*args)
                    self.assertEqual(value.returncode,1)
                    self.assertNotIn(b'usage: python -m netscope',value.stderr)
                    self.assertIn(b'Could not write complete',value.stderr)

    def test_missing_stderr_offline_read_error_has_no_stdout(self):
        for module in ('netscope','netscope.cli'):
            for args in ((),('--locale','en'),('--locale','tg','--utf8')):
                with self.subTest(module=module,args=args):
                    result=self.run_cli(module,(2,),'report-status','absent-report.json',*args)
                    self.assertEqual(result.returncode,1)
                    self.assertEqual(result.stdout,b'')

    def test_usage_and_cancellation_code_unchanged_with_absent_streams(self):
        for module in ('netscope','netscope.cli'):
            for closed in ((1,),(2,),(1,2)):
                with self.subTest(module=module,closed=closed):
                    invalid=self.run_cli(module,closed,'--bad-option')
                    self.assertEqual(invalid.returncode,2)
                    self.assertEqual(invalid.stdout,b'')
            # A diagnostic that started with stdout present must remain a
            # cancellation even if its warning cannot be delivered.
            cancelled=self.run_cli(module,(2,),'diagnose','fixture.invalid','--json',expected=('collect',),fault='interrupt')
            self.assertEqual(cancelled.returncode,130)
            self.assertEqual(cancelled.stdout,b'')

    @unittest.skipUnless(sys.platform.startswith('linux') and hasattr(os,'O_TMPFILE'),
                         'requires Linux anonymous publication fixture')
    def test_create_only_confirmation_absent_stderr_preserves_published_evidence(self):
        # The test fixture must support anonymous inode creation. Unsupported
        # filesystems are independently covered by the create-only contract.
        try:
            stage=os.open(self.root,os.O_TMPFILE|os.O_RDWR,0o600)
        except OSError as exc:
            self.skipTest(f'anonymous staging unavailable: {type(exc).__name__}')
        os.close(stage)
        for module in ('netscope','netscope.cli'):
            with self.subTest(module=module):
                dest=self.root/f'{module}-new-status.json'
                result=self.run_cli(module,(2,),'diagnose','fixture.invalid','--status-only','--json','--output-new',dest,expected=('collect',))
                self.assertEqual(result.returncode,1)
                self.assertEqual(dest.read_bytes(),result.stdout)
                self.assertEqual(json.loads(result.stdout)['status'],'limited')
                unsaved=self.root/f'{module}-never-new-status.json'
                blocked=self.run_cli(module,(1,),'diagnose','fixture.invalid','--status-only','--json','--output-new',unsaved)
                self.assertEqual(blocked.returncode,1)
                self.assertFalse(unsaved.exists())

    def test_missing_stderr_does_not_block_plain_successful_json(self):
        for module in ('netscope','netscope.cli'):
            with self.subTest(module=module):
                result=self.run_cli(module,(2,),'diagnose','fixture.invalid','--status-only','--json',expected=('collect',))
                self.assertEqual(result.returncode,0)
                self.assertEqual(json.loads(result.stdout)['status'],'limited')
                help_result=self.run_cli(module,(2,),'--help')
                self.assertEqual(help_result.returncode,0)
                self.assertIn(b'usage: python -m netscope',help_result.stdout)
                version=self.run_cli(module,(2,),'--version')
                self.assertEqual(version.returncode,0)
                self.assertTrue(version.stdout.startswith(b'netscope '))
