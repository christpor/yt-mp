#!/usr/bin/env python3
"""Deterministic local YouTube-to-music CLI for the yt-mp skill.

Uses local yt-dlp and ffmpeg (zero shell=True, zero cookie handling,
structured JSON output, optional playlist and Telegram delivery).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
PLAYLIST_ID_RE = re.compile(r"^[A-Za-z0-9_-]{10,64}$")
ALLOWED_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "music.youtube.com",
    "youtu.be",
}
DEFAULT_OUTPUT_DIR = Path.home() / "Music" / "yt-mp"
VALID_FORMATS = ("native", "m4a", "opus", "mp3")
TELEGRAM_MAX_BYTES = 50 * 1024 * 1024  # Telegram Bot API 50 MB limit


def _validate_raw_input(raw: str) -> str:
    value = raw.strip()
    if not value:
        raise ValueError("Empty YouTube URL or video ID.")
    if any(ch in value for ch in ("\n", "\r", "\x00")):
        raise ValueError("Input contains illegal control characters.")
    if value.startswith("-"):
        raise ValueError("Input must not start with '-'.")
    return value


def parse_target(raw: str, playlist: bool = False) -> tuple[str, str]:
    """Validate input and return (target_id, canonical_url)."""
    value = _validate_raw_input(raw)

    if not playlist and VIDEO_ID_RE.fullmatch(value):
        return value, f"https://www.youtube.com/watch?v={value}"

    parsed = urlparse(value)
    if parsed.scheme not in ("http", "https"):
        raise ValueError(f"Unsupported URL scheme: {parsed.scheme or 'none'}")

    host = (parsed.hostname or "").lower()
    if host not in ALLOWED_HOSTS:
        raise ValueError(f"Unsupported host: {host}. Only YouTube URLs are allowed.")

    query = parse_qs(parsed.query)

    if playlist:
        pl_id = query.get("list", [""])[0]
        if not PLAYLIST_ID_RE.fullmatch(pl_id):
            raise ValueError("Could not extract a valid YouTube playlist ID (?list=...).")
        return pl_id, f"https://www.youtube.com/playlist?list={pl_id}"

    candidate = ""
    if host == "youtu.be":
        candidate = parsed.path.lstrip("/").split("/", 1)[0]
    elif parsed.path == "/watch":
        candidate = query.get("v", [""])[0]
    elif parsed.path.startswith("/shorts/") or parsed.path.startswith("/embed/"):
        parts = [p for p in parsed.path.split("/") if p]
        if len(parts) >= 2:
            candidate = parts[1]

    if not VIDEO_ID_RE.fullmatch(candidate):
        raise ValueError("Could not extract a valid 11-character YouTube video ID.")
    return candidate, f"https://www.youtube.com/watch?v={candidate}"


def extract_video_id(raw: str) -> str:
    """Validate and extract a canonical 11-character YouTube video ID."""
    target_id, _ = parse_target(raw, playlist=False)
    return target_id


def check_dependencies() -> dict[str, Any]:
    """Inspect local yt-dlp and ffmpeg availability and versions."""
    deps: dict[str, Any] = {}
    for binary in ("yt-dlp", "ffmpeg"):
        path = shutil.which(binary)
        if not path:
            deps[binary] = {"available": False, "path": None, "version": None}
            continue
        version_flag = "--version" if binary == "yt-dlp" else "-version"
        try:
            proc = subprocess.run(
                [path, version_flag],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=10,
                check=False,
            )
            first_line = (proc.stdout or proc.stderr).splitlines()[0].strip()
        except Exception as exc:  # pragma: no cover - defensive
            first_line = f"error: {exc}"
        deps[binary] = {"available": True, "path": path, "version": first_line}

    all_ok = all(item["available"] for item in deps.values())
    return {
        "status": "pass" if all_ok else "fail",
        "dependencies": deps,
    }


def build_command(
    target_url: str,
    fmt: str,
    output_dir: Path,
    max_duration_min: int,
    playlist: bool = False,
    max_items: int = 25,
    ytdlp_bin: str = "yt-dlp",
) -> list[str]:
    """Build a safe, deterministic yt-dlp argument list."""
    if fmt not in VALID_FORMATS:
        raise ValueError(f"Unsupported format '{fmt}'. Choose from {VALID_FORMATS}.")
    if max_duration_min <= 0:
        raise ValueError("max_duration_min must be a positive integer.")
    if max_items <= 0 or max_items > 100:
        raise ValueError("max_items must be between 1 and 100.")

    if playlist:
        output_template = str(
            output_dir
            / "%(playlist_title,playlist_id)s"
            / "%(playlist_index)02d - %(artist,uploader)s - %(title)s [%(id)s].%(ext)s"
        )
    else:
        output_template = str(output_dir / "%(artist,uploader)s - %(title)s [%(id)s].%(ext)s")

    cmd = [
        ytdlp_bin,
        "--restrict-filenames",
        "--no-progress",
        "--match-filter",
        f"duration <= {max_duration_min * 60}",
        "--embed-metadata",
        "--embed-thumbnail",
        "--print",
        "after_move:filepath",
        "-o",
        output_template,
    ]

    if playlist:
        cmd.extend(["--yes-playlist", "--playlist-end", str(max_items), "--ignore-errors"])
    else:
        cmd.append("--no-playlist")

    if fmt == "native":
        cmd.extend(["-f", "bestaudio[ext=m4a]/bestaudio[ext=webm]/bestaudio"])
    else:
        cmd.extend(["-x", "--audio-format", fmt, "--audio-quality", "0"])

    cmd.extend(["--", target_url])
    return cmd


def load_telegram_creds(env_file: Path | None = None) -> tuple[str, str]:
    """Load Telegram credentials from environment or an explicit .env file."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

    if (not token or not chat_id) and env_file is not None:
        resolved = env_file.expanduser()
        if not resolved.exists():
            raise FileNotFoundError(f"Telegram env file not found: {resolved}")
        parsed: dict[str, str] = {}
        for line in resolved.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                continue
            key, val = stripped.split("=", 1)
            parsed[key.strip()] = val.strip().strip("\"'")
        token = token or parsed.get("TELEGRAM_BOT_TOKEN", "")
        chat_id = chat_id or parsed.get("TELEGRAM_CHAT_ID", "")

    if not token or not chat_id:
        raise ValueError(
            "TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID are required for --telegram "
            "(set them in env or pass --env-file)."
        )
    return token, chat_id


def _configure_utf8_stdio() -> None:
    """Ensure UTF-8 JSON output on Windows terminals (default cp1252)."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except Exception:  # pragma: no cover - defensive
                pass


def _redact(text: str, secret: str) -> str:
    return text.replace(secret, "[REDACTED]") if secret else text


def send_telegram_audio(audio: Path, token: str, chat_id: str) -> dict[str, Any]:
    """Send a local audio file to Telegram via sendAudio with 50 MB guard."""
    size_bytes = audio.stat().st_size
    if size_bytes > TELEGRAM_MAX_BYTES:
        return {
            "status": "fail",
            "error": f"File exceeds Telegram 50 MB Bot API limit ({size_bytes} bytes).",
        }

    curl_bin = shutil.which("curl.exe") or shutil.which("curl")
    if not curl_bin:
        return {"status": "fail", "error": "curl is required for --telegram delivery."}

    duration = 0
    title = audio.stem
    performer = ""
    ffprobe_bin = shutil.which("ffprobe")
    if ffprobe_bin:
        probe = subprocess.run(
            [
                ffprobe_bin,
                "-v",
                "error",
                "-show_entries",
                "format=duration:format_tags=title,artist",
                "-of",
                "json",
                str(audio),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
            check=False,
        )
        try:
            meta = json.loads(probe.stdout or "{}")
            fmt = meta.get("format", {})
            tags = fmt.get("tags", {})
            duration = int(float(fmt.get("duration", 0)))
            title = tags.get("title") or title
            performer = tags.get("artist") or performer
        except (ValueError, TypeError):
            pass

    cmd = [
        curl_bin,
        "-sS",
        "-X",
        "POST",
        f"https://api.telegram.org/bot{token}/sendAudio",
        "-F",
        f"chat_id={chat_id}",
        "-F",
        f"audio=@{audio}",
        "-F",
        f"title={title}",
    ]
    if performer:
        cmd.extend(["-F", f"performer={performer}"])
    if duration > 0:
        cmd.extend(["-F", f"duration={duration}"])

    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120, check=False)
    except subprocess.TimeoutExpired:
        return {"status": "fail", "error": "Telegram upload timed out after 120s."}

    if proc.returncode != 0:
        return {"status": "fail", "error": _redact(proc.stderr.strip(), token)}

    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"status": "fail", "error": _redact("Invalid JSON from Telegram API.", token)}

    if not data.get("ok"):
        desc = str(data.get("description", "Telegram API error"))
        return {"status": "fail", "error": _redact(desc, token)}

    return {
        "status": "pass",
        "message_id": data.get("result", {}).get("message_id"),
    }


def emit_json(payload: dict[str, Any], exit_code: int = 0) -> int:
    print(json.dumps(payload, ensure_ascii=False))
    return exit_code


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="yt_mp.py",
        description="Download authorized YouTube links as tagged offline music files.",
    )
    parser.add_argument(
        "url_or_id",
        nargs="?",
        help="YouTube / YouTube Music URL or 11-character video ID.",
    )
    parser.add_argument(
        "--format",
        dest="fmt",
        choices=VALID_FORMATS,
        default="native",
        help="Audio format: native (default, no re-encode loss), m4a, opus, or mp3.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Destination folder for music files (default: ~/Music/yt-mp).",
    )
    parser.add_argument(
        "--playlist",
        action="store_true",
        help="Enable playlist mode (off by default for safety).",
    )
    parser.add_argument(
        "--max-items",
        type=int,
        default=25,
        help="Maximum tracks in --playlist mode (default: 25, max: 100).",
    )
    parser.add_argument(
        "--max-duration-min",
        type=int,
        default=20,
        help="Skip videos longer than this many minutes (default: 20).",
    )
    parser.add_argument(
        "--timeout-sec",
        type=int,
        default=180,
        help="Subprocess timeout in seconds (default: 180).",
    )
    parser.add_argument(
        "--telegram",
        action="store_true",
        help="Send downloaded track(s) to Telegram via sendAudio (50 MB limit).",
    )
    parser.add_argument(
        "--env-file",
        type=Path,
        default=None,
        help="Optional .env file containing TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the validated command as JSON without downloading.",
    )
    parser.add_argument(
        "--check-deps",
        action="store_true",
        help="Verify local yt-dlp and ffmpeg availability and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    _configure_utf8_stdio()
    args = parse_args(argv)

    if args.check_deps:
        report = check_dependencies()
        return emit_json(report, exit_code=0 if report["status"] == "pass" else 1)

    if not args.url_or_id:
        return emit_json(
            {"status": "fail", "error": "Missing required url_or_id argument."},
            exit_code=2,
        )

    try:
        target_id, target_url = parse_target(args.url_or_id, playlist=args.playlist)
        output_dir = args.output_dir.expanduser().resolve()
        cmd = build_command(
            target_url=target_url,
            fmt=args.fmt,
            output_dir=output_dir,
            max_duration_min=args.max_duration_min,
            playlist=args.playlist,
            max_items=args.max_items,
        )
    except ValueError as exc:
        return emit_json({"status": "fail", "error": str(exc)}, exit_code=2)

    if args.dry_run:
        return emit_json(
            {
                "status": "dry_run",
                "target_id": target_id,
                "url": target_url,
                "playlist": args.playlist,
                "format": args.fmt,
                "output_dir": str(output_dir),
                "command": cmd,
            },
            exit_code=0,
        )

    ytdlp_path = shutil.which("yt-dlp")
    ffmpeg_path = shutil.which("ffmpeg")
    if not ytdlp_path or not ffmpeg_path:
        missing = [
            name
            for name, path in (("yt-dlp", ytdlp_path), ("ffmpeg", ffmpeg_path))
            if not path
        ]
        return emit_json(
            {
                "status": "fail",
                "target_id": target_id,
                "error": f"Missing required local binaries: {', '.join(missing)}.",
            },
            exit_code=1,
        )

    tg_token = ""
    tg_chat_id = ""
    if args.telegram:
        try:
            tg_token, tg_chat_id = load_telegram_creds(args.env_file)
        except (ValueError, FileNotFoundError) as exc:
            return emit_json({"status": "fail", "target_id": target_id, "error": str(exc)}, 1)

    cmd[0] = ytdlp_path
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=args.timeout_sec,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return emit_json(
            {
                "status": "fail",
                "target_id": target_id,
                "error": f"yt-dlp timed out after {args.timeout_sec}s.",
            },
            exit_code=1,
        )

    reported_paths = [
        Path(line.strip())
        for line in proc.stdout.splitlines()
        if line.strip() and Path(line.strip()).exists() and Path(line.strip()).stat().st_size > 0
    ]

    if not reported_paths:
        err_tail = (proc.stderr or proc.stdout).strip()[-500:]
        return emit_json(
            {
                "status": "fail",
                "target_id": target_id,
                "exit_code": proc.returncode,
                "error": err_tail
                or (
                    "No output file was created (track may have exceeded "
                    f"--max-duration-min {args.max_duration_min} or was skipped)."
                ),
            },
            exit_code=1,
        )

    files_out: list[dict[str, Any]] = []
    any_tg_fail = False
    for path in reported_paths:
        entry: dict[str, Any] = {
            "output_file": str(path),
            "size_bytes": path.stat().st_size,
        }
        if args.telegram:
            tg_res = send_telegram_audio(path, tg_token, tg_chat_id)
            if tg_res["status"] == "pass":
                entry["telegram_message_id"] = tg_res["message_id"]
            else:
                entry["telegram_error"] = tg_res["error"]
                any_tg_fail = True
        files_out.append(entry)

    payload: dict[str, Any] = {
        "status": "pass" if not any_tg_fail and proc.returncode == 0 else "partial",
        "target_id": target_id,
        "playlist": args.playlist,
        "format": args.fmt,
        "count": len(files_out),
        "files": files_out,
    }
    if proc.returncode != 0:
        payload["yt_dlp_exit_code"] = proc.returncode
        payload["warning"] = (proc.stderr or "").strip()[-300:]

    return emit_json(payload, exit_code=0 if payload["status"] == "pass" else 1)


if __name__ == "__main__":
    sys.exit(main())
