"""An installed copy can say what landed and whether it is behind, without changing itself."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

from scripts import update_check, upgrade_alerts

ROOT = Path(__file__).resolve().parent.parent
HUMAN = "2026-12-23-motivated-humanization-anti-self-validation"


def git(folder: Path, *args: str, day: str = "2026-12-20") -> str:
    env = {**os.environ, "GIT_AUTHOR_DATE": f"{day}T00:30:00", "GIT_COMMITTER_DATE": f"{day}T00:30:00"}
    return subprocess.run(
        ["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@example.com",
         "-c", "commit.gpgsign=false", *args],
        env=env, capture_output=True, text=True, encoding="utf-8", check=True,
    ).stdout.strip()


def snapshot(folder: Path) -> dict[str, bytes]:
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


class TempCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def cli(self, expected: int, *argv: str, root: Path) -> subprocess.CompletedProcess[str]:
        proc = subprocess.run(
            [sys.executable, "-B", str(ROOT / "scripts" / "verify_proof_loop.py"), "--root", str(root), *argv],
            capture_output=True, text=True, encoding="utf-8", check=False,
            env={**os.environ, "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1", "PYTHONIOENCODING": "utf-8"},
        )
        self.assertEqual(proc.returncode, expected, proc.stdout + proc.stderr)
        return proc


class CheckUpstreamTests(TempCase):
    def setUp(self):
        super().setUp()
        self.upstream, self.copy = self.tmp / "upstream", self.tmp / "copy"
        self.upstream.mkdir()
        git(self.upstream, "init", "-q")
        git(self.upstream, "commit", "-q", "--allow-empty", "-m", "first")
        git(self.tmp, "clone", "-q", str(self.upstream), str(self.copy))

    def check(self, expected: int, root: Path | None = None) -> tuple[dict, str]:
        """Every check must leave the copy, including its .git folder, byte for byte the same."""
        root = root or self.copy
        before = snapshot(root)
        proc = self.cli(expected, "check-upstream", root=root)
        self.assertEqual(snapshot(root), before)
        return json.loads(proc.stdout), proc.stderr

    def test_current_behind_and_ahead(self):
        self.assertEqual(self.check(0)[0]["status"], "UP_TO_DATE")

        git(self.upstream, "commit", "-q", "--allow-empty", "-m", "second")
        report, banner = self.check(1)
        self.assertEqual((report["status"], report["behind"]), ("BEHIND", True))
        self.assertNotEqual(report["local"], report["upstream"])
        for text in ("behind origin", "Nothing was changed", "git pull --ff-only", "whats-new --since 2026-12-20",
                     "check-upgrades --project"):
            self.assertIn(text, banner)

        git(self.copy, "pull", "-q", "--ff-only")
        git(self.copy, "commit", "-q", "--allow-empty", "-m", "local work")
        self.assertEqual(self.check(0)[0]["status"], "UP_TO_DATE")

        git(self.upstream, "commit", "-q", "--allow-empty", "-m", "third")
        git(self.copy, "fetch", "-q")
        self.assertEqual(self.check(1)[0]["status"], "BEHIND")  # diverged, and already fetched

    def test_unreachable_origin_never_claims_the_copy_is_current(self):
        git(self.copy, "remote", "set-url", "origin", str(self.tmp / "gone"))
        report, banner = self.check(0)
        self.assertEqual((report["status"], report["behind"]), ("COULD_NOT_CHECK", None))
        self.assertIn("may or may not be current", banner)
        git(self.copy, "remote", "remove", "origin")
        self.assertEqual(self.check(0)[0]["status"], "COULD_NOT_CHECK")

    def test_a_server_that_never_answers_is_dropped_quickly(self):
        with socket.create_server(("127.0.0.1", 0)) as silent:
            git(self.copy, "remote", "set-url", "origin", f"http://127.0.0.1:{silent.getsockname()[1]}/x.git")
            start = time.monotonic()
            with mock.patch.object(update_check, "NETWORK_TIMEOUT", 0.5):  # the same cut-off, without the full wait
                report = update_check.check_upstream(self.copy)
            elapsed = time.monotonic() - start
        self.assertEqual(report["status"], "COULD_NOT_CHECK")
        self.assertGreaterEqual(elapsed, 0.5)
        self.assertLess(elapsed, 15)  # generous for a busy machine, far below git's own wait
        self.assertLessEqual(update_check.NETWORK_TIMEOUT, 5)

    def test_copied_folder_is_not_confused_with_the_repo_around_it(self):
        plain = self.tmp / "plain"
        plain.mkdir()
        inside = self.copy / "skills" / "proof-loop"
        inside.mkdir(parents=True)
        for root in (plain, inside):
            with self.subTest(root=root.name):
                report, banner = self.check(0, root)
                self.assertEqual((report["status"], report["behind"]), ("NOT_A_GIT_CHECKOUT", None))
                self.assertIn(update_check.PUBLIC_URL, banner)

    def test_a_fork_is_told_it_only_compares_with_itself(self):
        self.assertIn("only compares with your own remote", self.check(0)[1])
        public = update_check.PUBLIC_URL.rstrip("/")
        host, path = public.split("//")[1].split("/", 1)
        for url in (public, public + "/", public + ".git", f"git@{host}:{path}.git", f"ssh://git@{host}/{path}"):
            self.assertTrue(update_check._is_public(url), url)
        for url in ("", public + "-copy", public.replace(path, "someone/proof-loop"),
                    public.replace("github.com", "notgithub.com"), str(self.upstream)):
            self.assertFalse(update_check._is_public(url), url)

    def test_missing_git_is_handled(self):
        with mock.patch.object(update_check.subprocess, "Popen", side_effect=FileNotFoundError):
            self.assertEqual(update_check.check_upstream(self.copy)["status"], "NOT_A_GIT_CHECKOUT")

    def test_only_read_only_git_commands_are_used(self):
        git(self.upstream, "commit", "-q", "--allow-empty", "-m", "second")
        with mock.patch.object(update_check, "_git", wraps=update_check._git) as spy:
            update_check.check_upstream(self.copy)
        self.assertLessEqual({call.args[1] for call in spy.call_args_list},
                             {"rev-parse", "ls-remote", "remote", "merge-base", "log"})


class WhatsNewTests(TempCase):
    def setUp(self):
        super().setUp()
        self.alerts = upgrade_alerts.load_alerts(ROOT)
        for rel in {str(upgrade_alerts.REGISTRY), *(doc for alert in self.alerts for doc in alert["docs"])}:
            (self.tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / rel, self.tmp / rel)

    def test_digest_leads_with_the_newest_and_works_without_git_history(self):
        out = self.cli(0, "whats-new", root=self.tmp).stdout
        self.assertLess(out.index(self.alerts[-1]["headline"]), out.index(self.alerts[-2]["headline"]))
        human = next(alert for alert in self.alerts if alert["id"] == HUMAN)
        for text in (human["headline"], human["why_high_value"], "references/motivated-humanization.md",
                     "no git history of its own", "check-upgrades --project", "check-upstream"):
            self.assertIn(text, out)

    def test_since_filters_alerts_and_commits_and_includes_that_whole_day(self):
        git(self.tmp, "init", "-q")
        git(self.tmp, "commit", "-q", "--allow-empty", "-m", "older work", day="2026-12-21")
        git(self.tmp, "commit", "-q", "--allow-empty", "-m", "caf\u00e9 \u2192 newer work", day="2026-12-23")
        everything = self.cli(0, "whats-new", root=self.tmp).stdout
        self.assertIn("older work", everything)
        recent = self.cli(0, "whats-new", "--since", "2026-12-23", root=self.tmp).stdout
        self.assertIn("newer work", recent)
        self.assertNotIn("older work", recent)
        for alert in self.alerts:
            (self.assertIn if alert["date"] >= "2026-12-23" else self.assertNotIn)(alert["headline"], recent)
        self.assertEqual(self.cli(0, "whats-new", "--since", "2999-01-01", root=self.tmp).stdout.count("  none"), 2)

    def test_a_long_history_stays_short_and_says_what_it_left_out(self):
        many = [{**self.alerts[0], "id": f"2026-12-22-n{i}", "headline": f"Upgrade {i}."} for i in range(9)]
        (self.tmp / upgrade_alerts.REGISTRY).write_text(json.dumps({"alerts": many}), encoding="utf-8")
        out = self.cli(0, "whats-new", root=self.tmp).stdout
        self.assertEqual(out.count("Upgrade "), update_check.RECENT_ALERTS)
        self.assertIn("3 older", out)

    def test_it_never_asks_for_anything_over_the_network(self):
        with mock.patch.object(update_check, "_git", wraps=update_check._git) as spy:
            update_check.whats_new(self.tmp)
        self.assertLessEqual({call.args[1] for call in spy.call_args_list}, {"rev-parse", "log"})

    def test_bad_date_and_bad_registry_exit_two(self):
        for bad in ("yesterday", "2026-13-01", "20261223"):
            self.cli(2, "whats-new", "--since", bad, root=self.tmp)
        (self.tmp / upgrade_alerts.REGISTRY).write_text("{", encoding="utf-8")
        self.assertIn("INVALID_INPUT", self.cli(2, "whats-new", root=self.tmp).stderr)


if __name__ == "__main__":
    unittest.main()
