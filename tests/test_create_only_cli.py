"""Offline CLI integration: inject every diagnostic; do not start a probe or native tool."""
import errno
import io
import json
import os
import stat
import sys
import tempfile
import unittest
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from netscope import cli, report_publication as pub, smart

DATA = {"status": "healthy", "checks": [], "detail": "мисол"}
CMDS = (["summary"], ["dns", "fixture.test"], ["port","fixture.test","80"], ["ping","fixture.test"],
        ["ipv6"], ["trace","fixture.test"], ["diagnose","fixture.test"])
DIAGS = [(cli, n) for n in ("build_report", "dns_lookup", "check_port", "ping_host", "ipv6_check", "traceroute_host")] + [(smart, "diagnose")]


class CreateOnlyCLI(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def invoke(self, args, *, effect=None):
        out, err = io.StringIO(), io.StringIO()
        with ExitStack() as stack:
            for op in ("getaddrinfo", "create_connection", "socket"):
                stack.enter_context(patch.object(cli.socket, op, side_effect=AssertionError("network forbidden")))
            stack.enter_context(patch.object(cli.subprocess, "run", side_effect=AssertionError("native process forbidden")))
            handlers = [stack.enter_context(patch.object(mod, name, side_effect=effect, return_value=DATA)) for mod, name in DIAGS]
            stack.enter_context(patch.object(sys, "argv", ["netscope", *args]))
            stack.enter_context(redirect_stdout(out))
            stack.enter_context(redirect_stderr(err))
            try:
                cli.main()
            except SystemExit as exc:
                code = exc.code
            else:
                code = 0
            return code, out.getvalue(), err.getvalue(), sum(h.call_count for h in handlers)

    def test_report_workflow_documents_opt_in_creation_and_uncertain_publication(self):
        docs = (Path(__file__).resolve().parents[1] /
                "docs/report-workflow.md").read_text(encoding="utf-8")
        self.assertIn("`--output-new PATH`", docs)
        self.assertIn("Mutually exclusive with `--output`", docs)
        self.assertIn("requires either `--output` or `--output-new`", docs)
        self.assertIn("`O_TMPFILE`", docs)
        self.assertIn("without falling back to overwrite", docs)
        self.assertIn("does not reserve", docs)
        self.assertIn("inspect the destination before retrying", docs)
        self.assertIn("(save-new-report.md)", docs)

    def test_all_commands_and_formats_keep_matching_bytes(self):
        if not pub._supported():
            self.skipTest("requires Linux create-only publication")
        for i, cmd in enumerate(CMDS):
            for fmt in [None, "json", "text", "markdown"]:
                with self.subTest(command=cmd[0], fmt=fmt):
                    target = self.root / f"private-{i}-{fmt}.json"
                    opts = ["--json"] + (["--save-format",fmt] if fmt else [])
                    code, out, err, calls = self.invoke(cmd + opts + ["--output-new", str(target)])
                    self.assertEqual((code,calls,err), (0,1,"Saved new report.\n"))
                    self.assertEqual(json.loads(out), DATA)
                    ref = self.root / "baseline.json"
                    cli.save_report(DATA, str(ref), save_format=fmt)
                    self.assertEqual(target.read_bytes(),ref.read_bytes())
                    self.assertEqual(stat.S_IMODE(target.stat().st_mode) & 0o177,0)

    def test_conflicting_destinations_and_invalid_spelling_prevent_all_probes(self):
        key = str(self.root / "private-marker.json")
        invalid = [
            ["--output",key,"--output-new",key], ["--output-new",key,"--output",key],
            [f"--output-new={key}", "--output-new",key], ["--output-new="], ["--output-new",key+"/"],
            ["--output-new",str(self.root/".."/"secret")], ["--output-new"], ["--save-format","text"],
            ["--output-",key], ["--output-n",key], ["--output-ne",key],
            [f"--output-ne={key}"],["--output-new",key,"--save-format","bogus"],
            ["--o",key,"--output-new",key], ["--output-new",key,"--out="+key],
        ]
        for cmd in CMDS:
            for options in invalid:
                with self.subTest(command=cmd[0],options=options):
                    code, out, err, calls = self.invoke(cmd + options)
                    self.assertEqual((code,out,calls), (2,"",0))
                    self.assertNotIn(key,err)
                    self.assertEqual(list(self.root.iterdir()),[])

    def test_legacy_abbreviations_write_existing_file(self):
        for abbr in ("--o", "--ou", "--out", "--outp", "--outpu", "--output"):
            for equals in (False, True):
                with self.subTest(abbr=abbr,equals=equals):
                    dest = self.root/"overwrite.json"
                    dest.write_bytes(b"old")
                    opts = [abbr+"="+str(dest)] if equals else [abbr, str(dest)]
                    code, out, err, calls = self.invoke(CMDS[1]+["--json",*opts])
                    self.assertEqual((code,calls,err), (0,1,f"Saved report: {dest}\n"))
                    self.assertEqual(json.loads(out),DATA)
                    self.assertEqual(json.loads(dest.read_bytes()),DATA)

    def test_positional_and_ineligible_commands(self):
        for options in (["guide","--output-new","private-marker"],["report-status","local.json","--output-new","private-marker"],
                        ["--output-new","private-marker","dns","fixture.test"]):
            code, out, err, calls = self.invoke(options)
            self.assertEqual((code,out,calls), (2,"",0))
            self.assertNotIn("private-marker",err)
        code,_,err,calls = self.invoke(["dns","--","--output-ne"])
        self.assertEqual((code,calls),(2,0))
        self.assertIn("argument host", err)
        self.assertNotIn("spell --output-new", err)
        for opt in ("--help", "--version"):
            target = self.root/"no-write"
            code, _, err, n = self.invoke(["dns","--output-new",str(target),opt])
            self.assertEqual((code,err,n), (0,"",0))
            self.assertFalse(target.exists())

    @unittest.skipUnless(sys.platform.startswith("linux"), "POSIX entries in Linux fixture")
    def test_existing_files_hardlinks_symlinks_fifo_directory_before_probe(self):
        original = self.root/"report"
        original.write_bytes(b"old")
        os.link(original,self.root/"alias")
        (self.root/"dangling").symlink_to(self.root/"absent")
        (self.root/"link").symlink_to(original)
        (self.root/"directory").mkdir()
        os.mkfifo(self.root/"fifo")
        for dest in self.root.iterdir():
            with self.subTest(path=dest.name):
                code, out, err, calls = self.invoke(CMDS[1]+["--output-new",str(dest)])
                self.assertEqual((code,out,err,calls), (1,"","Could not save new report. Destination already exists.\n",0))
        self.assertEqual(original.read_bytes(),b"old")
        self.assertEqual(original.stat().st_nlink,2)

    @unittest.skipUnless(sys.platform.startswith("linux"), "Linux directory rules")
    def test_supported_parent_and_no_follows_precheck(self):
        real = self.root/"real"
        real.mkdir()
        link = self.root/"private-marker"
        link.symlink_to(real,target_is_directory=True)
        for dest in (link/"new.json", self.root/"missing"/"new.json"):
            code, out, err, n = self.invoke(CMDS[1]+["--output-new",str(dest)])
            self.assertEqual((code,out,n), (1,"",0))
            self.assertNotIn(str(dest),err)
        with patch.object(pub,"_supported",return_value=False):
            code, out, err, n = self.invoke(CMDS[1]+["--output-new",str(real/"new.json")])
            self.assertEqual((code,out,n), (1,"",0))
            self.assertIn("unavailable",err)
        self.assertEqual(list(real.iterdir()),[])

    @unittest.skipUnless(pub._supported(), "requires Linux create-only publication")
    def test_collision_after_diagnostics_is_not_success_or_retried(self):
        target = self.root/"private-marker.json"
        def race(*args):
            target.write_bytes(b"winner")
            return DATA
        code, out, err, n = self.invoke(CMDS[1]+["--json","--output-new",str(target)],effect=race)
        self.assertEqual((code,n,err), (1,1,"Could not save new report. Destination already exists.\n"))
        self.assertEqual(json.loads(out),DATA)
        self.assertEqual(target.read_bytes(),b"winner")

    @unittest.skipUnless(pub._supported(), "requires Linux create-only publication")
    def test_committed_but_unsynced_reports_not_a_retryable_abort(self):
        target = self.root/"private-marker.json"
        real = os.fsync
        def fail_directory(fd):
            if stat.S_ISDIR(os.fstat(fd).st_mode):
                raise OSError(errno.EIO,"leak-private-marker")
            return real(fd)
        with patch.object(os,"fsync",side_effect=fail_directory):
            code, out, err, n = self.invoke(CMDS[1]+["--json","--output-new",str(target)])
        self.assertEqual((code,n), (1,1))
        self.assertEqual(json.loads(out),DATA)
        self.assertEqual(json.loads(target.read_bytes()),DATA)
        self.assertEqual(err, "New report was published. Final sync or close failed; inspect before retrying.\n")

    @unittest.skipUnless(pub._supported(), "requires Linux create-only publication")
    def test_human_and_status_only_confirmation(self):
        target = self.root/"private-marker.json"
        code, out, err, n = self.invoke(CMDS[1]+["--output-new="+str(target)])
        self.assertEqual((code,err,n),(0,"",1))
        self.assertTrue(out.endswith("Saved new report.\n"))
        self.assertNotIn("private-marker",out)
        status = self.root/"private-status.json"
        code, out, err, n = self.invoke(CMDS[-1]+["--status-only","--json","--output-new",str(status)])
        self.assertEqual((code,err,n),(0,"Saved status-only report.\n",1))
        self.assertEqual(json.loads(status.read_bytes()),json.loads(out))
        self.assertNotIn("detail",json.loads(out))
