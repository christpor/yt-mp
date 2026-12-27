#!/usr/bin/env python3
"""Functional and adversarial unit tests for the yt-mp skill."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = SKILL_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import yt_mp  # noqa: E402


class TestYtMpSkill(unittest.TestCase):
    def test_extract_video_id_supported_forms(self) -> None:
        expected = "dQw4w9WgXcQ"
        cases = [
            expected,
            f"https://www.youtube.com/watch?v={expected}",
            f"https://music.youtube.com/watch?v={expected}&list=PL1234567890",
            f"https://youtu.be/{expected}?si=abc",
            f"https://youtube.com/shorts/{expected}",
            f"https://www.youtube.com/embed/{expected}",
        ]
        for raw in cases:
            with self.subTest(raw=raw):
                self.assertEqual(yt_mp.extract_video_id(raw), expected)

    def test_parse_target_playlist_valid_and_invalid(self) -> None:
        pl_id, pl_url = yt_mp.parse_target(
            "https://www.youtube.com/playlist?list=PL1234567890abcd", playlist=True
        )
        self.assertEqual(pl_id, "PL1234567890abcd")
        self.assertEqual(pl_url, "https://www.youtube.com/playlist?list=PL1234567890abcd")

        with self.assertRaises(ValueError):
            yt_mp.parse_target("https://www.youtube.com/watch?v=dQw4w9WgXcQ", playlist=True)

    def test_extract_video_id_rejects_bad_or_adversarial_inputs(self) -> None:
        bad_cases = [
            "",
            "--exec=id",
            "https://evil.example/watch?v=dQw4w9WgXcQ",
            "ftp://youtube.com/watch?v=dQw4w9WgXcQ",
            "https://www.youtube.com/watch?v=short",
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ\nrm -rf /",
        ]
        for raw in bad_cases:
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    yt_mp.extract_video_id(raw)

    def test_build_command_native_avoids_mp3_transcode(self) -> None:
        url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        cmd = yt_mp.build_command(url, "native", Path("/tmp/music"), 15)
        self.assertIn("--embed-metadata", cmd)
        self.assertIn("--embed-thumbnail", cmd)
        self.assertIn("--no-playlist", cmd)
        self.assertNotIn("--yes-playlist", cmd)
        self.assertNotIn("mp3", cmd)
        self.assertEqual(cmd[-2], "--")
        self.assertEqual(cmd[-1], url)

    def test_build_command_playlist_caps_items(self) -> None:
        url = "https://www.youtube.com/playlist?list=PL1234567890abcd"
        cmd = yt_mp.build_command(url, "m4a", Path("/tmp/music"), 15, playlist=True, max_items=12)
        self.assertIn("--yes-playlist", cmd)
        self.assertIn("--playlist-end", cmd)
        self.assertEqual(cmd[cmd.index("--playlist-end") + 1], "12")
        self.assertIn("--ignore-errors", cmd)
        with self.assertRaises(ValueError):
            yt_mp.build_command(url, "m4a", Path("/tmp/music"), 15, playlist=True, max_items=200)

    def test_build_command_m4a_opus_mp3_conversion(self) -> None:
        url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        for fmt in ("m4a", "opus", "mp3"):
            cmd = yt_mp.build_command(url, fmt, Path("/tmp/music"), 15)
            self.assertIn("-x", cmd)
            self.assertIn("--audio-format", cmd)
            self.assertEqual(cmd[cmd.index("--audio-format") + 1], fmt)

    def test_dry_run_emits_valid_json(self) -> None:
        with mock.patch("builtins.print") as mock_print:
            rc = yt_mp.main(["https://youtu.be/dQw4w9WgXcQ", "--dry-run", "--format", "m4a"])
        self.assertEqual(rc, 0)
        payload = json.loads(mock_print.call_args[0][0])
        self.assertEqual(payload["status"], "dry_run")
        self.assertEqual(payload["target_id"], "dQw4w9WgXcQ")
        self.assertFalse(payload["playlist"])
        self.assertEqual(payload["format"], "m4a")
        self.assertIn("command", payload)

    def test_telegram_50mb_guard_and_token_redaction(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fake_audio = Path(tmp) / "big.m4a"
            fake_audio.write_bytes(b"0")
            big_stat = mock.Mock(st_size=yt_mp.TELEGRAM_MAX_BYTES + 1)
            with mock.patch.object(Path, "stat", return_value=big_stat):
                res = yt_mp.send_telegram_audio(fake_audio, "SECRET_TOK_123", "999")
            self.assertEqual(res["status"], "fail")
            self.assertIn("50 MB", res["error"])
            self.assertNotIn("SECRET_TOK_123", res["error"])

        self.assertEqual(
            yt_mp._redact("error calling bot SECRET_TOK_123", "SECRET_TOK_123"),
            "error calling bot [REDACTED]",
        )

    def test_missing_telegram_creds_fails_cleanly(self) -> None:
        with mock.patch.dict("os.environ", {}, clear=True):
            with self.assertRaises(ValueError):
                yt_mp.load_telegram_creds(None)

    def test_missing_binary_fails_gracefully(self) -> None:
        with mock.patch("yt_mp.shutil.which", return_value=None):
            with mock.patch("builtins.print") as mock_print:
                rc = yt_mp.main(["dQw4w9WgXcQ", "--format", "native"])
        self.assertEqual(rc, 1)
        payload = json.loads(mock_print.call_args[0][0])
        self.assertEqual(payload["status"], "fail")
        self.assertIn("Missing required local binaries", payload["error"])

    def test_windows_utf8_and_curl_exe_fallback(self) -> None:
        import io

        buf = io.BytesIO()
        cp1252_stdout = io.TextIOWrapper(buf, encoding="cp1252")
        with mock.patch("sys.stdout", cp1252_stdout):
            yt_mp._configure_utf8_stdio()
            rc = yt_mp.emit_json({"title": "បទចម្រៀងខ្មែរ • 音楽"})
            cp1252_stdout.flush()
        self.assertEqual(rc, 0)
        parsed = json.loads(buf.getvalue().decode("utf-8"))
        self.assertEqual(parsed["title"], "បទចម្រៀងខ្មែរ • 音楽")

        with tempfile.TemporaryDirectory() as tmp:
            audio = Path(tmp) / "song.m4a"
            audio.write_bytes(b"abc")
            fake_proc = mock.Mock(returncode=0, stdout='{"ok": true, "result": {"message_id": 7}}', stderr="")
            with mock.patch(
                "yt_mp.shutil.which",
                side_effect=lambda name: "C:/Windows/System32/curl.exe" if name == "curl.exe" else None,
            ):
                with mock.patch("yt_mp.subprocess.run", return_value=fake_proc) as mock_run:
                    res = yt_mp.send_telegram_audio(audio, "TOK", "CHAT")
            self.assertEqual(res["status"], "pass")
            self.assertEqual(mock_run.call_args[0][0][0], "C:/Windows/System32/curl.exe")
            self.assertEqual(mock_run.call_args[1].get("encoding"), "utf-8")

    def test_check_deps_reports_structured_json(self) -> None:
        with mock.patch("builtins.print") as mock_print:
            rc = yt_mp.main(["--check-deps"])
        self.assertIn(rc, (0, 1))
        payload = json.loads(mock_print.call_args[0][0])
        self.assertIn(payload["status"], ("pass", "fail"))
        self.assertIn("yt-dlp", payload["dependencies"])
        self.assertIn("ffmpeg", payload["dependencies"])


if __name__ == "__main__":
    unittest.main()
