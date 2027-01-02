"""Independent CLI acceptance with actual subprocess module launch.

All diagnostics explicitly stubbed in the child. A child Python audit guard
forbids all socket operations and any process spawn. Files are synthetic,
local, ephemeral. No environment/service credentials are required.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HOST = 'fiction.invalid'
ADDRESS = '192.0.2.42'
CALLER_DATA = 'PRIVATE_FIXTURE_DO_NOT_ECHO'
PATH_DATA = 'PRIVATE_FIXTURE_PATH_DO_NOT_ECHO'
OLD = b'fictional previous export\n'
MODULES = ('netscope', 'netscope.cli')

# The child actually runs -m (not a substitute copy of the parser/main).
# sitecustomize is loaded locally by standard Python startup. Its startup
# marker must be present for every case; the audit guard is in addition to the
# inert adapter. The real DNS wrapper consumes the offline fake sockaddr.
CHILD_FIXTURE = r"""
import errno
import importlib.abc
import importlib.machinery
import os
from pathlib import Path
import socket
import stat
import sys

log = Path(os.environ["NS_FIXTURE_LOG"])
def record(line):
    with log.open("a", encoding="utf-8") as stream:
        stream.write(line + "\n")

def forbid(event, args):
    if event.startswith("socket.") or event in (
            "subprocess.Popen", "os.system", "os.posix_spawn",
            "os.exec", "os.fork", "os.spawn"):
        record("FORBIDDEN:" + event)
        raise AssertionError("synthetic diagnostic attempted external I/O")
sys.addaudithook(forbid)
record("boot")

def fixture_dns(*args, **kwargs):
    record("dns")
    return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("192.0.2.42", 0))]
socket.getaddrinfo = fixture_dns

# Avoid importing netscope.cli before runpy launches the real module. Wrap
# the smart loader once at normal import so diagnosis is inert as well.
class SmartLoader(importlib.abc.Loader):
    def __init__(self, real):
        self.real = real
    def create_module(self, spec):
        return self.real.create_module(spec)
    def exec_module(self, module):
        self.real.exec_module(module)
        def diagnose(host, timeout, lang):
            record("diagnose")
            return {"status":"healthy", "data":"PRIVATE_FIXTURE_DO_NOT_ECHO"}
        module.diagnose = diagnose

class SmartFinder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path, target=None):
        if fullname != "netscope.smart":
            return None
        spec = importlib.machinery.PathFinder.find_spec(fullname, path, target)
        if spec is not None and spec.loader is not None:
            spec.loader = SmartLoader(spec.loader)
        return spec
sys.meta_path.insert(0, SmartFinder())

mode = os.environ.get("NS_FIXTURE_FAULT", "")
if mode:
    from netscope import report_publication as rp
    if mode in ("stage-sync", "final-sync"):
        real_sync = os.fsync
        def injected_sync(fd):
            is_directory = stat.S_ISDIR(os.fstat(fd).st_mode)
            if is_directory == (mode == "final-sync"):
                record("fault:" + mode)
                raise OSError(errno.EIO, "PRIVATE_FIXTURE_DO_NOT_ECHO")
            return real_sync(fd)
        os.fsync = injected_sync
    elif mode == "unavailable":
        rp._supported = lambda: False
    elif mode == "race":
        real_publish = rp._publish
        def publish(stage, proc, parent, name):
            fd = os.open(name, os.O_CREAT | os.O_EXCL | os.O_WRONLY,
                         0o600, dir_fd=parent)
            with os.fdopen(fd, "wb") as out:
                out.write(b"fictional previous export\n")
            record("fault:race")
            real_publish(stage, proc, parent, name)
        rp._publish = publish
    else:
        raise AssertionError("unexpected fixture mode")
record("ready")
"""

class CLIContract(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='ns-cli-contract-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.fixture = self.root/'fixture'
        self.fixture.mkdir()
        (self.fixture/'sitecustomize.py').write_text(CHILD_FIXTURE, encoding='utf-8')
        self.outputs = self.root/'outputs'
        self.outputs.mkdir()
        self.project = Path(__file__).resolve().parent.parent
        # Accept a standalone test artifact runner without copying into source.
        override = os.environ.get('NS_CONTRACT_PROJECT')
        if override:
            self.project = Path(override).resolve()
        self.calls=0
    def run_cli(self, module,*args, fault='', expected=()):
        self.calls += 1
        marker=self.root/f'call-{self.calls}.log'
        env=dict(os.environ,
                 PYTHONPATH=os.pathsep.join((str(self.fixture), str(self.project))),
                 PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1',
                 NS_FIXTURE_LOG=str(marker), NS_FIXTURE_FAULT=fault)
        # stdout/stderr are the real child OS streams. Do not patch CLI I/O.
        result=subprocess.run([sys.executable,'-m',module,*map(str,args)], cwd=self.outputs,
                              env=env,capture_output=True,text=True,encoding='utf-8',
                              timeout=15,check=False)
        self.assertTrue(marker.exists(), 'child startup guard did not run')
        self.assertEqual(marker.read_text().splitlines(), ['boot','ready',*expected],
                         result.stderr)
        self.assertNotIn('Traceback',result.stderr)
        return result
    def path(self, module, suffix):
        return self.outputs/(module.replace('.','-')+'-'+PATH_DATA+suffix)
    def assert_no_path(self, result):
        self.assertNotIn(PATH_DATA,result.stdout)
        self.assertNotIn(PATH_DATA,result.stderr)
        self.assertNotIn(str(self.outputs),result.stderr)
        self.assertNotIn(CALLER_DATA,result.stderr)
    def test_entrypoint_help_advertises_all_modes_without_probe(self):
        for module in MODULES:
            for command in ('summary','dns','port','ping','ipv6','trace','diagnose'):
                with self.subTest(module=module,command=command):
                    r=self.run_cli(module,command,'--help')
                    self.assertEqual(r.returncode,0,r.stderr)
                    self.assertEqual(r.stderr,'')
                    self.assertIn('--output-new PATH',r.stdout)
                    self.assertIn('--output PATH',r.stdout)
    def test_new_json_output_stdout_is_only_json(self):
        for module in MODULES:
            with self.subTest(module=module):
                dest = self.path(module,'.json')
                r=self.run_cli(module,'dns',HOST,'--json','--output-new',dest,expected=('dns',))
                self.assertEqual(r.returncode,0,r.stderr)
                self.assertEqual(r.stderr,'Saved new report.\n')
                data=json.loads(r.stdout)
                self.assertEqual(data['host'],HOST)
                self.assertEqual(data['addresses'],[ADDRESS])
                self.assertTrue(data['ok'])
                self.assertEqual(dest.read_bytes(),r.stdout.encode())
                self.assert_no_path(r)
    def test_explicit_save_formats_and_text_confirmation(self):
        for module in MODULES:
            for fmt in ('json','text','markdown'):
                with self.subTest(module=module,fmt=fmt):
                    dest = self.path(module,f'.format-{fmt}')
                    r=self.run_cli(module,'dns',HOST,'--output-new',dest,'--save-format',fmt,
                                   expected=('dns',))
                    self.assertEqual(r.returncode,0,r.stderr)
                    self.assertEqual(r.stderr,'')
                    self.assertTrue(r.stdout.endswith('Saved new report.\n'))
                    payload=dest.read_text()
                    self.assertIn(ADDRESS,payload)
                    if fmt=='json':
                        self.assertEqual(json.loads(payload)['host'],HOST)
                    elif fmt=='text':
                        self.assertTrue(payload.startswith('NetScope Report\n'))
                    else:
                        self.assertTrue(payload.startswith('# NetScope Report\n'))
                        self.assertIn('\n    {\n',payload)
                    self.assert_no_path(r)
    def test_legacy_abbreviations_still_overwrite_and_use_existing_reporting(self):
        for module in MODULES:
            for prefix in ('--output','--o','--ou','--out','--outp','--outpu'):
                with self.subTest(module=module,prefix=prefix):
                    dest=self.path(module,'-'+prefix[2:]+'.json')
                    dest.write_bytes(OLD)
                    r=self.run_cli(module,'dns',HOST,'--json',prefix+'='+str(dest),
                                   expected=('dns',))
                    self.assertEqual(r.returncode,0,r.stderr)
                    self.assertEqual(dest.read_bytes(),r.stdout.encode())
                    self.assertEqual(json.loads(r.stdout)['addresses'],[ADDRESS])
                    self.assertIn('Saved report:',r.stderr)
    def test_occupied_destination_rejected_before_diagnostic(self):
        for module in MODULES:
            dest=self.path(module,'.json')
            dest.write_bytes(OLD)
            for args in (('dns',HOST),('diagnose',HOST,'--status-only')):
                with self.subTest(module=module,args=args):
                    r=self.run_cli(module,*args,'--json','--output-new',dest)
                    self.assertEqual(r.returncode,1,r.stderr)
                    self.assertEqual(r.stdout,'')
                    self.assertEqual(r.stderr,'Could not save new report. Destination already exists.\n')
                    self.assertEqual(dest.read_bytes(),OLD)
                    self.assert_no_path(r)
    def test_no_ordinary_or_offline_probe_on_invalid_combinations(self):
        for module in MODULES:
            dest=self.path(module,'.json')
            cases=(
                ('dns',HOST,'--output-new',dest,'--output-new',dest),
                ('dns',HOST,'--output-new',dest,'--output',dest),
                ('dns',HOST,'--output',dest,'--output-new',dest),
                ('dns',HOST,'--out',dest,'--output-new',dest),
                ('dns',HOST,'--output-ne',dest),
                ('dns',HOST,'--output-n',dest),
                ('dns',HOST,'--output-',dest),
                ('dns',HOST,'--save-format','json'),
                ('dns',HOST,'--output-new',str(self.outputs)+'/../traversal.json'),
                ('--output-new',dest,'dns',HOST),
                ('guide','--output-new',dest),
                ('report-status',dest,'--output-new',dest),
            )
            for args in cases:
                with self.subTest(module=module,args=args[:2]):
                    r=self.run_cli(module,*args)
                    self.assertEqual(r.returncode,2,r.stderr)
                    self.assertEqual(r.stdout,'')
                    self.assertFalse(dest.exists())
                    self.assertFalse((self.root/'traversal.json').exists())
    def test_missing_folder_and_unsupported_fail_preflight(self):
        for module in MODULES:
            path=self.outputs/'missing'/PATH_DATA
            r=self.run_cli(module,'dns',HOST,'--output-new',path)
            self.assertEqual(r.returncode,1,r.stderr)
            self.assertEqual(r.stdout,'')
            self.assert_no_path(r)
            dest=self.path(module,'.json')
            r=self.run_cli(module,'dns',HOST,'--output-new',dest,fault='unavailable')
            self.assertEqual(r.returncode,1,r.stderr)
            self.assertEqual(r.stdout,'')
            self.assertIn('unavailable',r.stderr)
            self.assert_no_path(r)
            self.assertFalse(dest.exists())
    def test_status_only_never_copies_untrusted_details(self):
        for module in MODULES:
            dest=self.path(module,'.json')
            r=self.run_cli(module,'diagnose',HOST,'--status-only','--json','--output-new',dest,
                           expected=('diagnose',))
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertEqual(r.stderr,'Saved status-only report.\n')
            self.assertEqual(dest.read_bytes(),r.stdout.encode())
            self.assertEqual(set(json.loads(r.stdout)),{'status','note'})
            self.assertEqual(json.loads(r.stdout)['status'],'healthy')
            self.assertNotIn(CALLER_DATA,r.stdout)
            self.assert_no_path(r)
    def test_precommit_sync_failure_no_saved_confirmation_no_file(self):
        for module in MODULES:
            dest=self.path(module,'.json')
            r=self.run_cli(module,'dns',HOST,'--json','--output-new',dest,
                           fault='stage-sync',expected=('dns','fault:stage-sync'))
            self.assertEqual(r.returncode,1,r.stderr)
            self.assertEqual(json.loads(r.stdout)['addresses'],[ADDRESS])
            self.assertNotIn('Saved',r.stderr)
            self.assertNotIn('published',r.stderr)
            self.assert_no_path(r)
            self.assertFalse(dest.exists())
    def test_postcommit_sync_uncertainty_not_reported_as_no_file_or_success(self):
        for module in MODULES:
            dest=self.path(module,'.json')
            r=self.run_cli(module,'dns',HOST,'--json','--output-new',dest,
                           fault='final-sync',expected=('dns','fault:final-sync'))
            self.assertEqual(r.returncode,1,r.stderr)
            self.assertEqual(r.stderr,'New report was published. Final sync or close failed; inspect before retrying.\n')
            self.assertEqual(dest.read_bytes(),r.stdout.encode())
            self.assert_no_path(r)
            # Retrying must not repeat the diagnosis, overwrite the file, or
            # treat the first call's ambiguous return as a missing destination.
            before=dest.read_bytes()
            retry=self.run_cli(module,'dns',HOST,'--json','--output-new',dest)
            self.assertEqual(retry.returncode,1,retry.stderr)
            self.assertEqual(retry.stdout,'')
            self.assertIn('already exists',retry.stderr)
            self.assertEqual(dest.read_bytes(),before)
    def test_concurrent_creator_after_preflight_never_replaced(self):
        for module in MODULES:
            dest=self.path(module,'.json')
            r=self.run_cli(module,'dns',HOST,'--json','--output-new',dest,
                           fault='race',expected=('dns','fault:race'))
            self.assertEqual(r.returncode,1,r.stderr)
            self.assertEqual(r.stderr,'Could not save new report. Destination already exists.\n')
            self.assertEqual(dest.read_bytes(),OLD)
            self.assert_no_path(r)

if __name__=='__main__':
    unittest.main()
