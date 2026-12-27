#!/usr/bin/env python3
"""Unit tests for backup_sync_agent.py, verify_backup_integrity.py, and the
com.teleion.github-backup-sync.plist.template LaunchAgent template.

Verifies:
- Deterministic SHA-256 tree manifest hashing (order-independent, change-sensitive)
- Incremental skip-when-unchanged state tracking outside synced repos
- Full sanitizer.py + final sanitizer.scan_tree() block abort (zero pushes on block)
- Natural +/-15% jitter pacing bounds and inter-push sleep cadence
- --max-repos-per-run safety cap (not consumed by skipped unchanged repos)
- Immediate halt on HTTP 403 / 429 / GitHub rate-limit errors
- --dry-run default safety (zero gh/git mutations, zero state mutations)
- Repo-local git http.postBuffer=104857600, http.version=HTTP/1.1, noreply identity,
  and osxkeychain-bypass credential.helper flags on git push
- Optional PRIVATE_BACKUP_MANIFEST.json support
- LaunchAgent plist XML validity & strict_local_paths sanitization
- Post-push verify_backup_integrity.py repo & raw graph/items.jsonl audit receipts
"""

from __future__ import annotations

import json
import os
import plistlib
import random
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Any

import backup_sync_agent
import sanitizer
import verify_backup_integrity

HERE = Path(__file__).resolve().parent


def _make_completed(cmd: list[str], returncode: int = 0, stdout: str = "", stderr: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(args=cmd, returncode=returncode, stdout=stdout, stderr=stderr)


class FakeCommandRunner:
    """In-memory subprocess.run replacement recording every git/gh invocation."""

    def __init__(
        self,
        *,
        existing_repos: set[str] | None = None,
        rate_limit_on_push_call: int | None = None,
        rate_limit_stderr: str = "fatal: unable to access 'https://github.com/': The requested URL returned error: 429 Too Many Requests",
        remote_has_diff: bool = True,
        head_sha: str = "abcdef1234567890abcdef1234567890abcdef12",
    ) -> None:
        self.existing_repos = set(existing_repos or set())
        self.rate_limit_on_push_call = rate_limit_on_push_call
        self.rate_limit_stderr = rate_limit_stderr
        self.remote_has_diff = remote_has_diff
        self.head_sha = head_sha
        self.commands: list[list[str]] = []
        self.push_calls = 0

    def __call__(self, cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        self.commands.append(list(cmd))
        exe = Path(cmd[0]).name

        if exe == "gh":
            if cmd[1:3] == ["auth", "status"]:
                return _make_completed(cmd, 0, "Logged in to github.com as ThatAITechGuy")
            if cmd[1:3] == ["api", "user"]:
                return _make_completed(cmd, 0, "ThatAITechGuy|98765432\n")
            if len(cmd) >= 3 and cmd[1] == "api" and cmd[2].startswith("users/"):
                login = cmd[2].split("/", 1)[1]
                return _make_completed(cmd, 0, f"{login}|98765432\n")
            if cmd[1:3] == ["repo", "view"]:
                repo_full = cmd[3]
                if repo_full in self.existing_repos:
                    return _make_completed(cmd, 0, f"name: {repo_full}\n")
                return _make_completed(cmd, 1, "", "Could not resolve to a Repository")
            if cmd[1:3] == ["repo", "create"]:
                return _make_completed(cmd, 0, "https://github.com/ThatAITechGuy/created\n")
            if cmd[1:3] == ["repo", "edit"]:
                return _make_completed(cmd, 0, "")
            return _make_completed(cmd, 0, "")

        if exe == "git":
            if "clone" in cmd:
                dest = Path(cmd[-1])
                (dest / ".git").mkdir(parents=True, exist_ok=True)
                return _make_completed(cmd, 0, "")
            if "status" in cmd and "--porcelain" in cmd:
                out = " M app.py\n" if self.remote_has_diff else ""
                return _make_completed(cmd, 0, out)
            if "rev-parse" in cmd and "HEAD" in cmd:
                return _make_completed(cmd, 0, self.head_sha + "\n")
            if "push" in cmd:
                self.push_calls += 1
                if self.rate_limit_on_push_call is not None and self.push_calls == self.rate_limit_on_push_call:
                    return _make_completed(cmd, 128, "", self.rate_limit_stderr)
                return _make_completed(cmd, 0, "")
            return _make_completed(cmd, 0, "")

        return _make_completed(cmd, 0, "")


class TestManifestHashingAndPacing(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _write(self, rel: str, content: str) -> Path:
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return p

    def test_tree_manifest_hash_is_deterministic_and_order_independent(self) -> None:
        f1 = self._write("src/a.py", "print('alpha')\n")
        f2 = self._write("docs/b.md", "# Beta\n")
        pair_a = [(f1, "src/a.py", f1.stat().st_size), (f2, "docs/b.md", f2.stat().st_size)]
        pair_b = list(reversed(pair_a))

        h1, map1 = backup_sync_agent.compute_tree_manifest_hash(pair_a, extra_virtual_files={"README.md": b"hi\n"})
        h2, map2 = backup_sync_agent.compute_tree_manifest_hash(pair_b, extra_virtual_files={"README.md": b"hi\n"})
        self.assertEqual(h1, h2)
        self.assertEqual(len(h1), 64)
        self.assertEqual(map1, map2)

        # Changing 1 byte changes the tree hash
        f1.write_text("print('alpha!')\n", encoding="utf-8")
        h3, _ = backup_sync_agent.compute_tree_manifest_hash(pair_a, extra_virtual_files={"README.md": b"hi\n"})
        self.assertNotEqual(h1, h3)

        # Changing archive path changes the tree hash
        h4, _ = backup_sync_agent.compute_tree_manifest_hash(
            [(f1, "src/renamed.py", f1.stat().st_size), (f2, "docs/b.md", f2.stat().st_size)],
            extra_virtual_files={"README.md": b"hi\n"},
        )
        self.assertNotEqual(h3, h4)

        # Changing virtual file content changes the tree hash
        h5, _ = backup_sync_agent.compute_tree_manifest_hash(pair_a, extra_virtual_files={"README.md": b"changed\n"})
        self.assertNotEqual(h3, h5)

    def test_jitter_pacing_bounds_strictly_within_plus_minus_15_percent(self) -> None:
        rng = random.Random(20261227)
        base = 45.0
        low = base * 0.85
        high = base * 1.15
        samples = [backup_sync_agent.compute_jittered_pace(base, rng=rng) for _ in range(500)]
        self.assertTrue(all(low <= s <= high for s in samples))
        # Natural spread: not a constant value
        self.assertGreater(max(samples) - min(samples), 5.0)
        # Zero base yields 0.0
        self.assertEqual(backup_sync_agent.compute_jittered_pace(0.0, rng=rng), 0.0)
        self.assertEqual(backup_sync_agent.compute_jittered_pace(-5.0, rng=rng), 0.0)

    def test_rate_limit_error_detector(self) -> None:
        self.assertEqual(
            backup_sync_agent.detect_rate_limit_error("HTTP 429 Too Many Requests", "", 1),
            "http_429",
        )
        self.assertEqual(
            backup_sync_agent.detect_rate_limit_error("You have exceeded a secondary rate limit", "", 1),
            "secondary_rate_limit",
        )
        self.assertEqual(
            backup_sync_agent.detect_rate_limit_error("The requested URL returned error: 403", "", 128),
            "http_403",
        )
        self.assertIsNone(backup_sync_agent.detect_rate_limit_error("HTTP 403", "", 0))
        self.assertIsNone(backup_sync_agent.detect_rate_limit_error("ordinary network blip", "", 1))


class TestIncrementalSyncEngine(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.state_path = self.root / "local-state" / "state.json"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _make_repo_spec(
        self,
        name: str,
        files: dict[str, str],
        *,
        visibility: str = "public",
    ) -> tuple[dict[str, Any], Path]:
        src_dir = self.root / "workspaces" / name
        for rel, content in files.items():
            p = src_dir / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
        spec = {
            "repo_name": name,
            "visibility": visibility,
            "title": f"Title {name}",
            "description": f"Clean test repo {name}",
            "topics": ["teleion", "backup"],
            "license": "MIT" if visibility == "public" else "PROPRIETARY",
            "source_mappings": [
                {
                    "src": str(src_dir),
                    "dest": ".",
                    "include_globs": ["**/*"],
                    "exclude_globs": [],
                    "curated_export_from_private": False,
                }
            ],
            "source_manifest": "PORTFOLIO_MANIFEST.json" if visibility == "public" else "PRIVATE_BACKUP_MANIFEST.json",
            "max_file_mb": None,
        }
        return spec, src_dir

    def test_dry_run_default_never_pushes_or_mutates_state(self) -> None:
        spec, _ = self._make_repo_spec("demo-repo", {"app.py": "print('clean')\n"})
        runner = FakeCommandRunner()
        sleeps: list[float] = []

        report = backup_sync_agent.run_backup_sync(
            [spec],
            owner="ThatAITechGuy",
            live=False,
            state_path=self.state_path,
            pace_seconds=45.0,
            runner=runner,
            sleep_fn=sleeps.append,
            viewer=("ThatAITechGuy", 98765432),
            gh_authed=True,
        )

        self.assertEqual(report["mode"], "DRY-RUN")
        self.assertEqual(report["exit_code"], 0)
        self.assertEqual(report["counts"]["would_sync"], 1)
        self.assertEqual(report["counts"]["pushed"], 0)
        self.assertEqual(sleeps, [])
        self.assertFalse(self.state_path.exists())
        # Ensure zero mutating commands were issued
        mutating = [
            c for c in runner.commands
            if ("push" in c) or (len(c) >= 3 and c[1:3] == ["repo", "create"])
        ]
        self.assertEqual(mutating, [])

    def test_cli_rejects_live_plus_dry_run_and_oversized_cap(self) -> None:
        self.assertEqual(backup_sync_agent.main(["--live", "--dry-run"]), 2)
        self.assertEqual(backup_sync_agent.main(["--max-file-mb", "16.0"]), 2)
        self.assertEqual(backup_sync_agent.main(["--public-only", "--private-only"]), 2)

    def test_skip_when_unchanged_and_resync_on_change(self) -> None:
        spec, src_dir = self._make_repo_spec("inc-repo", {"main.py": "x = 1\n"})
        runner1 = FakeCommandRunner()
        sleeps1: list[float] = []

        # First live sync pushes and writes state.json
        r1 = backup_sync_agent.run_backup_sync(
            [spec],
            owner="ThatAITechGuy",
            live=True,
            state_path=self.state_path,
            pace_seconds=45.0,
            runner=runner1,
            sleep_fn=sleeps1.append,
            viewer=("ThatAITechGuy", 98765432),
            gh_authed=True,
            step_pause_seconds=0.0,
        )
        self.assertEqual(r1["exit_code"], 0)
        self.assertEqual(r1["counts"]["pushed"], 1)
        self.assertEqual(runner1.push_calls, 1)
        self.assertTrue(self.state_path.exists())

        # Verify git HTTPS push config fix + noreply identity!
        config_cmds = [c for c in runner1.commands if "config" in c]
        self.assertTrue(any(c[-2:] == ["http.postBuffer", "104857600"] for c in config_cmds))
        self.assertTrue(any(c[-2:] == ["http.version", "HTTP/1.1"] for c in config_cmds))
        self.assertTrue(
            any(c[-2:] == ["user.email", "98765432+ThatAITechGuy@users.noreply.github.com"] for c in config_cmds)
        )
        push_cmds = [c for c in runner1.commands if "push" in c]
        self.assertEqual(len(push_cmds), 1)
        push_joined = " ".join(push_cmds[0])
        self.assertIn("-c credential.helper=", push_joined)
        self.assertIn("credential.https://github.com.helper=!", push_joined)
        self.assertIn("auth git-credential", push_joined)
        self.assertIn("http.postBuffer=104857600", push_joined)
        self.assertIn("http.version=HTTP/1.1", push_joined)

        # Second run with unchanged files skips cleanly with ZERO git/gh push commands
        runner2 = FakeCommandRunner(existing_repos={"ThatAITechGuy/inc-repo"})
        r2 = backup_sync_agent.run_backup_sync(
            [spec],
            owner="ThatAITechGuy",
            live=True,
            state_path=self.state_path,
            pace_seconds=45.0,
            runner=runner2,
            sleep_fn=lambda _: None,
            viewer=("ThatAITechGuy", 98765432),
            gh_authed=True,
            step_pause_seconds=0.0,
        )
        self.assertEqual(r2["exit_code"], 0)
        self.assertEqual(r2["counts"]["skipped_unchanged"], 1)
        self.assertEqual(r2["counts"]["pushed"], 0)
        self.assertEqual(runner2.push_calls, 0)
        self.assertEqual(runner2.commands, [])

        # Modify 1 file -> third run triggers incremental clone+commit+push and updates state
        (src_dir / "main.py").write_text("x = 2\n", encoding="utf-8")
        runner3 = FakeCommandRunner(existing_repos={"ThatAITechGuy/inc-repo"})
        r3 = backup_sync_agent.run_backup_sync(
            [spec],
            owner="ThatAITechGuy",
            live=True,
            state_path=self.state_path,
            pace_seconds=45.0,
            runner=runner3,
            sleep_fn=lambda _: None,
            viewer=("ThatAITechGuy", 98765432),
            gh_authed=True,
            step_pause_seconds=0.0,
        )
        self.assertEqual(r3["exit_code"], 0)
        self.assertEqual(r3["counts"]["pushed"], 1)
        self.assertEqual(runner3.push_calls, 1)
        self.assertNotEqual(r1["outcomes"][0]["tree_sha256"], r3["outcomes"][0]["tree_sha256"])

        saved_state = json.loads(self.state_path.read_text(encoding="utf-8"))
        self.assertEqual(saved_state["repos"]["ThatAITechGuy/inc-repo"]["push_count"], 2)

    def test_sanitizer_final_tree_gate_aborts_before_any_git_push(self) -> None:
        spec, _ = self._make_repo_spec("secret-leak-repo", {"clean.py": "print('ok')\n"})
        runner = FakeCommandRunner()

        # Simulate a secret appearing inside the staged tree right before final scan_tree()
        fake_secret = "sk-" + "proj-" + "AbCdEfGhIjKlMnOpQrStUvWxYz998877"

        def inject_secret(stage_root: Path) -> None:
            (stage_root / "leaked.py").write_text(f'KEY = "{fake_secret}"\n', encoding="utf-8")

        report = backup_sync_agent.run_backup_sync(
            [spec],
            owner="ThatAITechGuy",
            live=True,
            state_path=self.state_path,
            pace_seconds=45.0,
            runner=runner,
            sleep_fn=lambda _: None,
            viewer=("ThatAITechGuy", 98765432),
            gh_authed=True,
            final_tree_hook=inject_secret,
            step_pause_seconds=0.0,
        )

        self.assertEqual(report["exit_code"], 2)
        self.assertEqual(report["counts"]["blocked_sanitizer"], 1)
        self.assertEqual(report["counts"]["pushed"], 0)
        self.assertEqual(runner.push_calls, 0)
        self.assertEqual(runner.commands, [])
        self.assertFalse(self.state_path.exists())

    def test_strict_local_path_gate_blocks_unparameterized_plist_template(self) -> None:
        bad_home_path = "/" + "Users" + "/alice/projects/foo.py"
        spec, _ = self._make_repo_spec("plist-repo", {"app.py": "ok = True\n"})

        def inject_bad_plist(stage_root: Path) -> None:
            tpl = stage_root / "launchagents" / "bad.plist.template"
            tpl.parent.mkdir(parents=True, exist_ok=True)
            tpl.write_text(f"<string>{bad_home_path}</string>\n", encoding="utf-8")

        runner = FakeCommandRunner()
        report = backup_sync_agent.run_backup_sync(
            [spec],
            owner="ThatAITechGuy",
            live=True,
            state_path=self.state_path,
            runner=runner,
            sleep_fn=lambda _: None,
            viewer=("ThatAITechGuy", 98765432),
            gh_authed=True,
            final_tree_hook=inject_bad_plist,
            step_pause_seconds=0.0,
        )
        self.assertEqual(report["exit_code"], 2)
        self.assertEqual(report["counts"]["blocked_sanitizer"], 1)
        self.assertEqual(runner.push_calls, 0)

    def test_max_repos_cap_and_jittered_pacing_between_pushes(self) -> None:
        specs = [
            self._make_repo_spec(f"repo-{i}", {"f.py": f"v = {i}\n"})[0]
            for i in range(1, 7)
        ]
        # Pre-seed repo-1 as unchanged so we confirm unchanged skips do NOT eat the cap!
        coll1 = backup_sync_agent.collect_sanitized_candidates(specs[0])
        virt1 = backup_sync_agent.build_virtual_root_files(specs[0], coll1, "ThatAITechGuy")
        sha1, _ = backup_sync_agent.compute_tree_manifest_hash(coll1["passed_files"], extra_virtual_files=virt1)
        backup_sync_agent.save_state(
            self.state_path,
            {"schema_version": 1, "repos": {"ThatAITechGuy/repo-1": {"tree_sha256": sha1, "push_count": 1}}},
        )

        runner = FakeCommandRunner()
        sleeps: list[float] = []
        rng = random.Random(42)

        report = backup_sync_agent.run_backup_sync(
            specs,
            owner="ThatAITechGuy",
            live=True,
            state_path=self.state_path,
            pace_seconds=45.0,
            max_repos_per_run=4,
            runner=runner,
            sleep_fn=sleeps.append,
            rng=rng,
            viewer=("ThatAITechGuy", 98765432),
            gh_authed=True,
            step_pause_seconds=0.0,
        )

        self.assertEqual(report["exit_code"], 0)
        self.assertEqual(report["counts"]["skipped_unchanged"], 1)
        self.assertEqual(report["counts"]["pushed"], 4)
        self.assertEqual(report["counts"]["deferred_cap"], 1)
        # 4 pushes -> 3 inter-push jittered sleeps strictly in [38.25, 51.75]
        self.assertEqual(len(sleeps), 3)
        self.assertTrue(all(45.0 * 0.85 <= s <= 45.0 * 1.15 for s in sleeps))

    def test_immediate_stop_on_http_429_rate_limit(self) -> None:
        specs = [
            self._make_repo_spec(f"rl-repo-{i}", {"f.py": f"v = {i}\n"})[0]
            for i in range(1, 4)
        ]
        runner = FakeCommandRunner(rate_limit_on_push_call=2)
        report = backup_sync_agent.run_backup_sync(
            specs,
            owner="ThatAITechGuy",
            live=True,
            state_path=self.state_path,
            pace_seconds=0.0,
            max_repos_per_run=4,
            runner=runner,
            sleep_fn=lambda _: None,
            viewer=("ThatAITechGuy", 98765432),
            gh_authed=True,
            step_pause_seconds=0.0,
        )

        self.assertEqual(report["exit_code"], 3)
        self.assertIsNotNone(report["stopped_reason"])
        self.assertEqual(report["counts"]["pushed"], 1)
        self.assertEqual(report["counts"]["aborted_rate_limit"], 2)
        # Repo 1 state was preserved; repo 3 was never attempted
        saved = json.loads(self.state_path.read_text(encoding="utf-8"))
        self.assertIn("ThatAITechGuy/rl-repo-1", saved["repos"])
        self.assertNotIn("ThatAITechGuy/rl-repo-2", saved["repos"])
        self.assertNotIn("ThatAITechGuy/rl-repo-3", saved["repos"])

    def test_loads_both_public_and_private_manifests(self) -> None:
        pub_src = self.root / "pub_src"
        priv_src = self.root / "priv_src"
        pub_src.mkdir()
        priv_src.mkdir()
        (pub_src / "pub.py").write_text("print('public')\n", encoding="utf-8")
        (priv_src / "priv.py").write_text("print('private')\n", encoding="utf-8")

        pub_manifest = self.root / "PORTFOLIO_MANIFEST.json"
        priv_manifest = self.root / "PRIVATE_BACKUP_MANIFEST.json"
        pub_manifest.write_text(
            json.dumps({
                "curated_repos": [
                    {
                        "repo_name": "pub-one",
                        "visibility": "public",
                        "source_mappings": [{"src": str(pub_src), "dest": "."}],
                    }
                ]
            }),
            encoding="utf-8",
        )
        priv_manifest.write_text(
            json.dumps({
                "private_repos": [
                    {
                        "repo_name": "priv-vault",
                        "source_mappings": [{"src": str(priv_src), "dest": "."}],
                    }
                ]
            }),
            encoding="utf-8",
        )

        specs = backup_sync_agent.load_repo_specs(pub_manifest, priv_manifest)
        self.assertEqual([(s["repo_name"], s["visibility"]) for s in specs], [
            ("pub-one", "public"),
            ("priv-vault", "private"),
        ])

        runner = FakeCommandRunner()
        report = backup_sync_agent.run_backup_sync(
            specs,
            owner="ThatAITechGuy",
            live=True,
            state_path=self.state_path,
            pace_seconds=0.0,
            runner=runner,
            sleep_fn=lambda _: None,
            viewer=("ThatAITechGuy", 98765432),
            gh_authed=True,
            step_pause_seconds=0.0,
        )
        self.assertEqual(report["counts"]["pushed"], 2)
        create_cmds = [c for c in runner.commands if c[1:3] == ["repo", "create"]]
        self.assertTrue(any("pub-one" in c and "--public" in c for c in create_cmds))
        self.assertTrue(any("priv-vault" in c and "--private" in c for c in create_cmds))

    def test_state_inside_source_tree_is_rejected(self) -> None:
        spec, src_dir = self._make_repo_spec("guarded-repo", {"a.py": "a = 1\n"})
        bad_state = src_dir / "state.json"
        with self.assertRaises(ValueError):
            backup_sync_agent.ensure_state_outside_repos(bad_state, [spec])


class TestLaunchAgentAndVerificationAudit(unittest.TestCase):
    def test_launchagent_template_valid_plist_and_strict_sanitizer_pass(self) -> None:
        tpl_path = HERE / "templates" / "launchagents" / "com.teleion.github-backup-sync.plist.template"
        self.assertTrue(tpl_path.exists())

        passed, findings, _ = sanitizer.scan_file(
            tpl_path,
            "launchagents/com.teleion.github-backup-sync.plist.template",
            strict_local_paths=True,
            check_source_parent_path=False,
        )
        self.assertTrue(passed, f"LaunchAgent template failed strict sanitizer: {findings}")

        plist = plistlib.loads(tpl_path.read_bytes())
        self.assertEqual(plist["Label"], "com.teleion.github-backup-sync")
        self.assertFalse(plist["RunAtLoad"])
        prog_args = plist["ProgramArguments"]
        self.assertIn("__HOME__/projects/github-teleion-publisher/backup_sync_agent.py", prog_args)
        self.assertIn("--pace-seconds", prog_args)
        self.assertIn("60", prog_args)
        self.assertIn("--max-repos-per-run", prog_args)
        self.assertIn("3", prog_args)
        self.assertIn("ThatAITechGuy", prog_args)

    def test_verify_backup_integrity_pass_and_fail_receipts(self) -> None:
        specs = [
            {"repo_name": "teleion-neural-scene-lab", "visibility": "public"},
            {"repo_name": "teleion-private-vault", "visibility": "private"},
        ]

        def passing_runner(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
            endpoint = cmd[2]
            if endpoint == "repos/ThatAITechGuy/teleion-neural-scene-lab":
                return _make_completed(cmd, 0, json.dumps({
                    "default_branch": "main",
                    "visibility": "public",
                    "private": False,
                    "size": 7500,
                    "html_url": "https://github.com/ThatAITechGuy/teleion-neural-scene-lab",
                }))
            if endpoint == "repos/ThatAITechGuy/teleion-private-vault":
                return _make_completed(cmd, 0, json.dumps({
                    "default_branch": "main",
                    "visibility": "private",
                    "private": True,
                    "size": 420,
                    "html_url": "https://github.com/ThatAITechGuy/teleion-private-vault",
                }))
            if endpoint.endswith("/commits?per_page=5"):
                return _make_completed(cmd, 0, json.dumps([
                    {
                        "sha": "11223344556677889900aabbccddeeff00112233",
                        "commit": {"author": {"email": "98765432+ThatAITechGuy@users.noreply.github.com"}},
                    }
                ]))
            return _make_completed(cmd, 1, "", "not found")

        def passing_http_get(url: str, timeout: int) -> tuple[int, str]:
            row = {"id": "teleion-hub:repo:teleion-neural-scene-lab", "title": "Clean Item"}
            return 200, json.dumps(row) + "\n"

        pass_report = verify_backup_integrity.run_verification(
            specs,
            owner="ThatAITechGuy",
            check_raw_feed=True,
            runner=passing_runner,
            http_get=passing_http_get,
        )
        self.assertTrue(pass_report["all_passed"])
        self.assertEqual(pass_report["summary"]["repos_passed"], 2)
        self.assertTrue(pass_report["raw_feed"]["passed"])
        md = verify_backup_integrity.render_receipt_markdown(pass_report)
        self.assertIn("(PASS)", md)
        self.assertIn("teleion-neural-scene-lab", md)
        self.assertIn("teleion-private-vault", md)

        # Now verify mismatch + 404 detection
        def failing_runner(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
            endpoint = cmd[2]
            if endpoint == "repos/ThatAITechGuy/teleion-neural-scene-lab":
                return _make_completed(cmd, 0, json.dumps({
                    "default_branch": "master",
                    "visibility": "private",
                    "private": True,
                    "size": 0,
                }))
            if endpoint.endswith("/commits?per_page=5"):
                return _make_completed(cmd, 0, "[]")
            return _make_completed(cmd, 1, "", "HTTP 404 Not Found")

        fail_report = verify_backup_integrity.run_verification(
            specs,
            owner="ThatAITechGuy",
            check_raw_feed=True,
            runner=failing_runner,
            http_get=lambda url, timeout: (404, "404: Not Found"),
        )
        self.assertFalse(fail_report["all_passed"])
        self.assertEqual(fail_report["summary"]["repos_failed"], 2)
        self.assertFalse(fail_report["raw_feed"]["passed"])
        md_fail = verify_backup_integrity.render_receipt_markdown(fail_report)
        self.assertIn("(FAIL)", md_fail)
        self.assertIn("default_branch_mismatch", md_fail)
        self.assertIn("visibility_mismatch", md_fail)
        self.assertIn("expected_http_200_got_404", md_fail)

    def test_all_deliverable_scripts_pass_strict_sanitizer(self) -> None:
        targets = [
            HERE / "backup_sync_agent.py",
            HERE / "verify_backup_integrity.py",
            HERE / "test_backup_sync_agent.py",
            HERE / "templates" / "launchagents" / "com.teleion.github-backup-sync.plist.template",
        ]
        for path in targets:
            passed, findings, _ = sanitizer.scan_file(
                path,
                path.name,
                strict_local_paths=True,
                check_source_parent_path=False,
            )
            self.assertTrue(passed, f"{path.name} failed strict sanitizer: {findings}")


if __name__ == "__main__":
    unittest.main()
