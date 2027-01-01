"""Cross-lane create-only publication versus native diagnostic output sinks.

Child processes use synthetic DNS/Smart adapters and prohibit socket/process
I/O. These are actual CLI invocations, not hand-copied parser behavior.
"""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


FIXTURE = r'''
import errno
import os
from pathlib import Path
import socket
import stat
import sys
from netscope import smart, report_publication
marker = Path(os.environ['NS_SINK_MARKER'])
def mark(value):
    with marker.open('a', encoding='utf-8') as stream:
        stream.write(value + '\n')
def forbid(event, args):
    if event.startswith('socket.') or event in (
            'subprocess.Popen', 'os.system', 'os.posix_spawn', 'os.exec', 'os.fork'):
        mark('FORBIDDEN:' + event)
        raise AssertionError('external I/O forbidden')
sys.addaudithook(forbid)
def fixture_dns(*args, **kwargs):
    mark('dns')
    return [(socket.AF_INET, socket.SOCK_STREAM, 6, '', ('192.0.2.5', 0))]
def fixture_smart(*args, **kwargs):
    mark('smart')
    return {'status': 'healthy', 'private': 'FIXTURE_PRIVATE'}
socket.getaddrinfo = fixture_dns
smart.diagnose = fixture_smart
if os.environ.get('NS_SINK_FAILURE') == 'final-sync':
    original_sync = os.fsync
    def injected_sync(fd):
        if stat.S_ISDIR(os.fstat(fd).st_mode):
            mark('final-sync')
            raise OSError(errno.EIO, 'FIXTURE_PRIVATE')
        return original_sync(fd)
    os.fsync = injected_sync
mark('ready')
'''


@unittest.skipUnless(
    sys.platform.startswith('linux') and Path('/dev/full').is_char_device(),
    'requires Linux native /dev/full output sink',
)
class CreateOnlySinkContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='ns-create-sink-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.fixture = self.root / 'fixture'
        self.fixture.mkdir()
        (self.fixture / 'sitecustomize.py').write_text(FIXTURE, encoding='utf-8')
        self.project = Path(os.environ.get('NS_CREATE_SINK_PROJECT', Path(__file__).resolve().parent.parent)).resolve()
        self.calls = 0

    def run_cli(self, module, args, *, stdout_full=False, stderr_full=False,
                unbuffered=False, fault='', expected=()):
        self.calls += 1
        marker = self.root / f'call-{self.calls}.log'
        env = dict(os.environ, PYTHONPATH=os.pathsep.join((str(self.fixture), str(self.project))),
                   PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1',
                   NS_SINK_MARKER=str(marker), NS_SINK_FAILURE=fault)
        with ExitStack() as stack:
            stdout = stack.enter_context(open('/dev/full', 'wb')) if stdout_full else subprocess.PIPE
            stderr = stack.enter_context(open('/dev/full', 'wb')) if stderr_full else subprocess.PIPE
            command = [sys.executable] + (['-u'] if unbuffered else []) + ['-m', module, *map(str,args)]
            result = subprocess.run(command, cwd=self.root, env=env, stdout=stdout,
                                    stderr=stderr, timeout=15, check=False)
        self.assertEqual(marker.read_text().splitlines(), ['ready', *expected])
        for stream in (result.stdout, result.stderr):
            if stream is not None:
                self.assertNotIn(b'Traceback', stream)
                self.assertNotIn(b'FIXTURE_PRIVATE', stream)
                self.assertNotIn(b'FIXTURE_PATH', stream)
        return result

    def test_preflight_failed_stderr_never_runs_diagnostic(self):
        for module in ('netscope', 'netscope.cli'):
            with self.subTest(module=module):
                dest = self.root / (module + '-FIXTURE_PATH-occupied.json')
                dest.write_bytes(b'prior evidence\n')
                result = self.run_cli(module, ('dns','fixture.invalid','--json','--output-new',dest),
                                      stderr_full=True)
                self.assertEqual(result.returncode,1)
                self.assertEqual(result.stdout,b'')
                self.assertEqual(dest.read_bytes(),b'prior evidence\n')

    def test_publish_then_failed_confirmation_keeps_json_complete(self):
        for module in ('netscope', 'netscope.cli'):
            for mode in ('dns','diagnose'):
                with self.subTest(module=module,mode=mode):
                    dest = self.root / (module + '-FIXTURE_PATH-' + mode + '.json')
                    args = (mode,'fixture.invalid','--json','--output-new',dest)
                    if mode == 'diagnose':
                        args += ('--status-only',)
                    result = self.run_cli(module,args,stderr_full=True,
                                          expected=('dns' if mode=='dns' else 'smart',))
                    self.assertEqual(result.returncode,1)
                    self.assertEqual(dest.read_bytes(),result.stdout)
                    data=json.loads(result.stdout)
                    if mode=='diagnose':
                        self.assertEqual(set(data),{'status','note'})
                        self.assertEqual(data['status'],'healthy')
                        self.assertEqual(data['note'], 'Status only; not a full diagnostic report or a security assessment.')
                    else:
                        self.assertEqual(data['addresses'],['192.0.2.5'])

    def test_postcommit_uncertainty_with_failed_stderr_keeps_evidence(self):
        for module in ('netscope','netscope.cli'):
            with self.subTest(module=module):
                dest = self.root / (module + '-FIXTURE_PATH-uncertain.json')
                result=self.run_cli(module,('dns','fixture.invalid','--json','--output-new',dest),
                                    stderr_full=True,fault='final-sync',expected=('dns','final-sync'))
                self.assertEqual(result.returncode,1)
                self.assertEqual(dest.read_bytes(),result.stdout)
                self.assertEqual(json.loads(result.stdout)['addresses'],['192.0.2.5'])

    def test_unbuffered_failed_report_never_creates_destination(self):
        for module in ('netscope','netscope.cli'):
            with self.subTest(module=module):
                dest=self.root / (module+'-FIXTURE_PATH-no-output.json')
                result=self.run_cli(module,('dns','fixture.invalid','--json','--output-new',dest),
                                    stdout_full=True,unbuffered=True,expected=('dns',))
                self.assertEqual(result.returncode,1)
                self.assertFalse(dest.exists())
                self.assertIn(b'Could not write complete report output.',result.stderr)
                self.assertNotIn(b'Saved new report',result.stderr)
