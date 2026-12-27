#!/usr/bin/env python3
"""Unit tests for sanitizer.py — verifies 100% blocking of secrets, PII, forbidden paths,
and oversized media, plus zero false positives on clean public files."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path

import sanitizer


class TestSecretAndPIIRegexes(unittest.TestCase):
    def _assert_blocked(self, content: str, expected_code: str, filename: str = "sample.py"):
        findings = sanitizer.scan_text_content(content, filename)
        codes = {f.code for f in findings if f.severity == "BLOCK"}
        self.assertIn(
            expected_code,
            codes,
            f"Expected {expected_code} to block sample content, got {codes}",
        )
        # Ensure raw secrets are NEVER echoed verbatim in previews
        for f in findings:
            if f.preview:
                self.assertIn("***REDACTED***", f.preview)

    def test_blocks_openai_sk_key(self):
        fake = "sk-" + "proj-" + "AbCdEfGhIjKlMnOpQrStUvWxYz123456"
        self._assert_blocked(f'API_KEY = "{fake}"\n', "secret_openai_anthropic_stripe_key")

    def test_blocks_github_ghp_and_gho_tokens(self):
        ghp = "ghp_" + "A1B2C3D4E5F6G7H8I9J0K1L2M3N4O5P6Q7R8"
        gho = "gho_" + "Z9Y8X7W6V5U4T3S2R1Q0P9O8N7M6L5K4J3I2"
        self._assert_blocked(f"GITHUB_TOKEN={ghp}\n", "secret_github_token")
        self._assert_blocked(f"OAUTH={gho}\n", "secret_github_token")

    def test_blocks_google_aiza_key(self):
        aiza = "AIza" + "SyD8K7L6M5N4O3P2Q1R0S9T8U7V6W5X4Y3Z2A1B"
        self._assert_blocked(f'const k = "{aiza}";\n', "secret_google_api_key")

    def test_blocks_aws_akia_key(self):
        akia = "AKIA" + "IOSFODNN7EXAMPLE"
        self._assert_blocked(f"aws_access_key_id = {akia}\n", "secret_aws_access_key")

    def test_blocks_slack_xoxb_token(self):
        slack = "xoxb-" + "123456789012-1234567890123-AbCdEfGhIjKlMnOpQrStUvWx"
        self._assert_blocked(f"SLACK={slack}\n", "secret_slack_token")

    def test_blocks_huggingface_hf_token(self):
        hf = "hf_" + "AbCdEfGhIjKlMnOpQrStUvWxYz01234567"
        self._assert_blocked(f"HF_TOKEN={hf}\n", "secret_huggingface_token")

    def test_blocks_bearer_token(self):
        tok = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.payload12345"
        self._assert_blocked(f"Authorization: Bearer {tok}\n", "secret_bearer_token")

    def test_blocks_pem_private_key(self):
        pem = "-----BEGIN RSA " + "PRIVATE KEY-----\nMIIEowIBAAKCAQEA...\n"
        self._assert_blocked(pem, "secret_private_key_block")

    def test_blocks_oauth_client_secret_and_sender_key(self):
        self._assert_blocked(
            '{"client_secret": "GOCSPX-AbCdEf1234567890XyZ"}\n',  # sanitizer:ignore-line
            "secret_oauth_or_api_assignment",
        )
        self._assert_blocked(
            '{"sender_key": "tl_live_99887766554433221100"}\n',  # sanitizer:ignore-line
            "secret_oauth_or_api_assignment",
        )

    def test_blocks_signed_sound_or_s3_url(self):
        url = "https://cdn.example.net/audio/track.wav?X-Amz-Signature=9f8e7d6c5b4a3210fedcba9876543210"  # sanitizer:ignore-line
        self._assert_blocked(f'AUDIO_URL = "{url}"\n', "secret_signed_url")

    def test_blocks_private_google_drive_url(self):
        url = "https://drive.google.com/drive/folders/1Wz4YcOsS5Ut0H5SiMO4Xa5iMZECBK1ok"  # sanitizer:ignore-line
        self._assert_blocked(f"Backup link: {url}\n", "pii_private_google_drive_link")

    def test_blocks_personal_email_and_dnc_sheets(self):
        self._assert_blocked("Contact: realperson.ops@gmail.com\n", "pii_personal_email")  # sanitizer:ignore-line
        self._assert_blocked(
            "company,phone,do_not_call\nAcme,555-0100,true\n",  # sanitizer:ignore-line
            "pii_dnc_or_prospect_header",
            filename="sheet.csv",
        )
        # Normal prose "Do not call external APIs" must NOT false-positive as prospecting sheet
        clean_prose = "Note: Do not call external network endpoints during offline replay.\n"
        self.assertEqual(sanitizer.scan_text_content(clean_prose, "notes.md"), [])

    def test_strict_local_paths_blocks_macos_home(self):
        findings = sanitizer.scan_text_content(
            "<string>/Users/taylor/projects/media-offload/offload.py</string>\n",
            "agent.plist",
            strict_local_paths=True,
        )
        self.assertTrue(any(f.code == "local_home_path" for f in findings))

    def test_allows_clean_code_and_safe_placeholders(self):
        clean = """# Clean public module
import os
API_KEY = os.environ.get("API_KEY", "<YOUR_API_KEY>")
AUTH_HEADER = "Authorization: Bearer ${TELEION_TOKEN}"
CLIENT_SECRET = "PLACEHOLDER_SET_IN_ENV"
SAMPLE_EMAIL = "example@gmail.com"
PUBLIC_URL = "https://github.com/Amarel-Taylor-Scott/teleion-neural-scene-lab"
"""
        findings = sanitizer.scan_text_content(clean, "clean.py", strict_local_paths=True)
        self.assertEqual(findings, [])


class TestPathAndSizeRules(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _write(self, rel: str, content: bytes | str = "ok\n") -> Path:
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            p.write_bytes(content)
        else:
            p.write_text(content, encoding="utf-8")
        return p

    def test_blocks_forbidden_files_and_dirs(self):
        cases = [
            ("atlas/search/30.json", "forbidden_path"),
            ("Grokbot-Recovery-20261226/private/chat.md", "forbidden_directory"),
            (".env", "forbidden_filename"),
            (".env.local", "forbidden_filename"),
            ("auth.json", "forbidden_filename"),
            ("oauth_token.json", "forbidden_filename"),
            ("credentials.json", "forbidden_filename"),
            ("prospects_dnc.csv", "forbidden_filename"),
            ("catalog.sqlite", "forbidden_filename"),
            ("clip.mp4", "forbidden_filename"),
            ("raw_audio.wav", "forbidden_filename"),
            ("bundle.zip", "forbidden_filename"),
        ]
        for rel, expected_code in cases:
            p = self._write(rel, "placeholder")
            passed, findings, _ = sanitizer.scan_file(p, rel)
            self.assertFalse(passed, f"{rel} should have been blocked")
            codes = {f.code for f in findings}
            self.assertIn(expected_code, codes, f"{rel}: expected {expected_code}, got {codes}")

    def test_allows_env_example_without_secrets(self):
        p = self._write(".env.example", "TELEION_API_KEY=<YOUR_API_KEY>\n")
        passed, findings, _ = sanitizer.scan_file(p, ".env.example")
        self.assertTrue(passed, f".env.example should pass, got {findings}")

    def test_blocks_oversized_file(self):
        # Create a 16 KiB file and scan with a 10 KiB cap
        p = self._write("large.txt", b"A" * 16384)
        passed, findings, _ = sanitizer.scan_file(p, "large.txt", max_file_bytes=10240)
        self.assertFalse(passed)
        self.assertTrue(any(f.code == "oversized_file" for f in findings))

    def test_blocks_symlink(self):
        target = self._write("clean.txt", "hello")
        link = self.root / "sneaky_link.txt"
        os.symlink(target, link)
        passed, findings, _ = sanitizer.scan_file(link, "sneaky_link.txt")
        self.assertFalse(passed)
        self.assertTrue(any(f.code == "forbidden_symlink" for f in findings))

    def test_scan_tree_prunes_private_and_passes_clean(self):
        self._write("src/app.py", "print('hello world')\n")
        self._write("README.md", "# Clean Repo\n")
        self._write("private/secret.txt", "sk-proj-ShouldNeverBePublished1234567890\n")  # sanitizer:ignore-line
        self._write("node_modules/pkg/index.js", "module.exports = 1;\n")
        report = sanitizer.scan_tree(self.root, prune_forbidden_dirs=True)
        self.assertTrue(report.ok)
        self.assertEqual(report.files_scanned, 2)
        self.assertEqual(sorted(report.passed_files), ["README.md", "src/app.py"])

    def test_scan_json_payload_blocks_personal_email_and_drive(self):
        ok, findings = sanitizer.scan_json_payload(
            {"bits": [{"title": "Bad", "link": "https://drive.google.com/file/d/1AbCdEfGhIjKlMnOpQrStUv"}]}  # sanitizer:ignore-line
        )
        self.assertFalse(ok)
        self.assertTrue(any(f.code == "pii_private_google_drive_link" for f in findings))

    def test_real_atlas_search_30_json_blocked_if_present(self):
        real_30 = Path("/Users/taylor/projects/teleion-generation/atlas/search/30.json")
        if real_30.exists():
            passed, findings, _ = sanitizer.scan_file(real_30, "atlas/search/30.json")
            self.assertFalse(passed)
            self.assertTrue(any(f.code == "forbidden_path" for f in findings))
            # Also verify content scan catches the embedded Google AIza key
            content_findings = sanitizer.scan_text_content(
                real_30.read_text(errors="ignore"), "renamed_copy.json"
            )
            self.assertTrue(
                any(f.code == "secret_google_api_key" for f in content_findings)
            )


if __name__ == "__main__":
    unittest.main()
