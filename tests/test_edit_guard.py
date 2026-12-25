"""Exercise the guard at the CLI boundary. No supplied command is executed."""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

from scripts import edit_guard


class GuardTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.root = self.base / "allowed space"
        self.other = self.base / "other"
        self.root.mkdir()
        self.other.mkdir()

    def check(self, ok, *argv):
        out = io.StringIO()
        with redirect_stdout(out):
            try:
                status = edit_guard.main(list(map(str, argv)))
            except SystemExit as exc:
                status = exc.code
        self.assertEqual(status, 0 if ok else 2, argv)
        data = json.loads(out.getvalue())
        self.assertIs(data["ok"], ok, argv)
        self.assertTrue(data["reason"])

    def edit(self, ok, target, *extra):
        self.check(ok, "check-edit", "--allow-root", self.root, "--target", target, *extra)

    def cmd(self, ok, text, *extra):
        self.check(ok, "check-cmd", "--cmd", text, *extra)

    def test_existing_and_new_paths(self):
        existing = self.root / "note"
        existing.touch()
        self.edit(True, existing)
        self.edit(True, self.root / "new" / "note")
        self.edit(True, self.other / "new", "--allow-root", self.other)
        self.edit(False, self.other / "new")
        self.edit(False, self.root / ".." / "other" / "note")
        self.edit(False, self.base / "allowed space too" / "note")
        self.edit(False, existing, "--allow-root", existing)
        self.edit(False, existing, "--allow-root", self.base / "missing")

    def test_drive_and_path_ambiguity(self):
        for value in ("", " ", "bad\0path", "Q:relative", r"\\host\share\file",
                      r"\\?\device", r"..\other\note"):
            self.edit(False, value)
        if os.name == "nt":
            self.edit(True, str(self.root).swapcase() + "/new")
            self.edit(False, str(self.root).swapcase() + "/../other/file")
            self.edit(False, self.root / "name:stream")
            drive = "X" if self.root.drive.lower() != "x:" else "Y"
            self.edit(False, drive + str(self.root)[1:] + "/new")

    def test_escape_through_link_and_dangling_link(self):
        link = self.root / "link"
        try:
            link.symlink_to(self.other, target_is_directory=True)
        except OSError:
            if os.name != "nt":
                raise
            # A junction exercises real reparse-point resolution without symlink rights.
            import _winapi
            _winapi.CreateJunction(str(self.other), str(link))
            self.addCleanup(link.rmdir)
        self.edit(False, link / "new")
        self.cmd(False, f'rm -rf "{link}/new"', "--allow-scratch", self.root)
        self.other.rmdir()
        self.edit(False, link / "new")

    def test_safe_commands_and_chains(self):
        for command in ("git status", "git branch -d merged", "git clean -ndx",
                        "git push origin topic", "git diff --stat | more",
                        'echo "a;b" && git log -1', "python -m unittest", "SELECT 1"):
            self.cmd(True, command)

    def test_destructive_commands(self):
        for command in (
            "rm -rf .", "rm -fr data", "rm --recursive --force data", "sudo rm -r -f data",
            "Remove-Item -Recurse -Force data", "remove-item data -FORCE -RECURSE",
            "git reset --hard HEAD", "git -C repo clean -fdx", "git clean -x -df",
            "git push origin +topic", "git branch -d -f topic", "sh -c 'rm -rf data'",
            "git push --force origin main", "git push origin -f", "git branch -D topic",
            'db -c "DROP TABLE logs"', "Drop DATABASE data", "TRUNCATE  TABLE data",
            "echo ok && (rm -rf data)", "DROP\nTABLE data",
            "DROP /* old */ TABLE data", "format volume", "Format-Volume -DriveLetter Q",
            "mkfs.ext4 /dev/disk", "diskpart /s ops", "diskutil eraseDisk data",
        ):
            with self.subTest(command=command):
                self.cmd(False, command)

    def test_shell_options_cannot_hide_the_wrapped_command(self):
        for command in (
            "bash -l -c 'rm -rf data'", "bash --norc -c 'rm -rf data'", "bash -euo pipefail -c 'rm -rf data'",
            "bash -ce 'rm -rf data'", "sudo /bin/zsh -f -c 'rm -rf data'", "bash.exe -lc 'rm -rf data'",
            "bash --rcfile my.rc -c 'rm -rf data'", 'cmd /d /c "rd /s /q data"', 'cmd.exe /d/s/c "rd /s /q data"',
            'powershell -NoProfile -ExecutionPolicy Bypass -Command "Remove-Item data"', "pwsh -nop -enc AAAA",
        ):
            with self.subTest(blocked=command):
                self.assertEqual(edit_guard.check_cmd(command), "nested_shell")
        for command in ("bash run.sh", "bash -l run.sh", "bash -x run.sh -c config", "bash --version",
                        "go build ./cmd/cli", "pwsh -NoProfile -File build.ps1 -Config Release"):
            with self.subTest(allowed=command):
                self.assertIsNone(edit_guard.check_cmd(command))

    def test_windows_recursive_delete_however_the_switches_are_written(self):
        for command in ("rmdir /s /q data", "rmdir /s/q data", "rd /Q/S data", "rd/s/q data", "del /f/s/q data",
                        "del /a:h/s data", "erase data /s/q", "echo ok && rmdir /s/q data"):
            with self.subTest(blocked=command):
                self.assertEqual(edit_guard.check_cmd(command), "recursive_delete")
        for command in ("rmdir empty", "rd /q empty", "del /f/q old.txt", "ls docs/s/q"):
            with self.subTest(allowed=command):
                self.assertIsNone(edit_guard.check_cmd(command))

    def test_code_formatters_are_not_disk_formats(self):
        for command in ("ruff format .", "uv run ruff format src", "python -m ruff format --check .", "dotnet format",
                        r"ruff format Q:\repo\app.py", "npm run format", "cargo fmt --all", "npx prettier --write .",
                        "gofmt -w main.go", 'git commit -m "fix date format bug"'):
            with self.subTest(allowed=command):
                self.assertIsNone(edit_guard.check_cmd(command))
        for command in ("format Q:", "format /fs:ntfs Q:", "format volume", "sudo format volume", "start /wait format Q:",
                        r"C:\Windows\System32\format Q: /q", "format.com Q:", "Format-Volume -DriveLetter Q",
                        "ruff format . && format Q:", "runas /user:admin format Q:"):
            with self.subTest(blocked=command):
                self.assertEqual(edit_guard.check_cmd(command), "disk_operation")

    def test_each_segment_checked(self):
        for sep in (";", "&&", "||", "|", "\n", "&"):
            self.cmd(False, f"echo ok{sep}git reset --hard{sep}echo done")
            self.cmd(False, f"git status{sep}rm -rf other", "--allow-scratch", self.root)
        self.cmd(False, f'rm -rf "{self.root}/ok" && git clean -fdx', "--allow-scratch", self.root)

    def test_scratch_must_cover_every_literal_child(self):
        opts = ("--allow-scratch", self.root)
        child = self.root / "child"
        self.cmd(True, f'rm -rf "{child}" "{child} 2"', *opts)
        self.cmd(True, f'Remove-Item -LiteralPath "{child}" -Recurse -Force', *opts)
        for arg in (self.root, self.other, child / "..", child / "*", child / "$var"):
            self.cmd(False, f'rm -rf "{child}" "{arg}"', *opts)
        self.cmd(False, f'rm -rf "{child}"', "--allow-scratch", self.root.anchor)
        self.cmd(False, "rm -rf", *opts)
        self.cmd(False, f'Remove-Item -Force -Recurse "{self.other}"', *opts)
        self.cmd(False, "git reset --hard", *opts)

    def test_invalid_input(self):
        for value in ("", " ", '"unclosed', "git status &&", ";", "echo ok || | git status",
                      "echo $(pwd)", "bad\0command"):
            self.cmd(False, value)
        self.check(False, "check-edit", "--target", ".")
        self.check(False, "check-cmd", "--unknown")
        self.cmd(False, "git push -f", "--cmd", "git status")
        self.edit(False, self.other, "--target", self.root)
        self.cmd(False, "git status", "--allow-scratch", self.root / "missing")

    def test_both_entry_points(self):
        scripts = Path(edit_guard.__file__).parent
        for name in ("edit_guard.py", "verify_proof_loop.py"):
            for ok, args in (
                (True, ["check-edit", "--allow-root", str(self.root), "--target", str(self.root / "new")]),
                (False, ["check-cmd", "--cmd", "git push -f"]),
                (False, ["check-cmd"]),
            ):
                result = subprocess.run([sys.executable, "-B", str(scripts / name), *args],
                                        capture_output=True, text=True, check=False)
                self.assertEqual(result.returncode, 0 if ok else 2, result.stderr)
                self.assertIs(json.loads(result.stdout)["ok"], ok)
                self.assertEqual(result.stderr, "")
