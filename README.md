![yt-mp banner](assets/banner.webp)

# yt-mp

Turn YouTube links into clean, tagged music files right on your own computer.

## Why I built this

Most "free YouTube to MP3" websites are just `yt-dlp` and `ffmpeg` running on a server, wrapped in pop-up ads and fake download buttons. They also convert YouTube's audio into bloated MP3 files that sound worse, not better.

`yt-mp` runs the exact same engine directly on your laptop:
- **No ads or tracking.** Your links stay on your machine.
- **Better sound.** Keeps YouTube's original `m4a` or `opus` audio by default (no quality loss from re-encoding).
- **Real music tags.** Embeds the song title, artist, and cover art inside the file.
- **Agent-ready.** Small, clean skill layout with structured JSON output for AI coding agents.

## 30-second setup

You only need `python3`, `yt-dlp`, and `ffmpeg` installed.

<details>
<summary>Install requirements (Linux / macOS / Windows)</summary>

```bash
# Check what you already have
python3 scripts/yt_mp.py --check-deps

# Ubuntu / Debian
sudo apt install ffmpeg python3
python3 -m pip install -U yt-dlp

# macOS (Homebrew)
brew install ffmpeg yt-dlp python3
```

</details>

<details>
<summary>Optional: Telegram delivery setup</summary>

Copy `.env.example` to `.env` and add your bot token and chat ID. Never commit `.env`.

```bash
cp .env.example .env
# Edit .env with TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID
```

</details>

## Usage

```bash
# Preview the exact command without downloading
python3 scripts/yt_mp.py "https://music.youtube.com/watch?v=dQw4w9WgXcQ" --dry-run

# Single track (keeps original audio quality, saved to ~/Music/yt-mp)
python3 scripts/yt_mp.py "https://youtu.be/<VIDEO_ID>"

# Phone-friendly M4A with cover art
python3 scripts/yt_mp.py "https://youtu.be/<VIDEO_ID>" --format m4a

# Older car stereo / MP3 player
python3 scripts/yt_mp.py "https://youtu.be/<VIDEO_ID>" --format mp3

# Playlist mode (off by default, capped at 25 tracks for safety)
python3 scripts/yt_mp.py "https://www.youtube.com/playlist?list=<PLAYLIST_ID>" --playlist --max-items 25

# Send directly to your Telegram bot (50 MB Bot API limit)
python3 scripts/yt_mp.py "https://youtu.be/<VIDEO_ID>" --format m4a --telegram --env-file .env
```

## Safe defaults

- `--no-playlist` is on by default so one track link never downloads 100 videos.
- `--max-duration-min 20` skips giant 10-hour videos unless you raise it.
- `--max-items 25` caps playlist downloads (hard limit: 100).
- Zero shell interpolation (`shell=False`), strict YouTube host allowlist, and token redaction in Telegram errors.

## Docs

- [SKILL.md](SKILL.md) — Compact router for AI agents
- [references/01-mental-model.md](references/01-mental-model.md) — Format quality guide (why native M4A/Opus beats fake MP3 320)
- [references/02-execution-runbook.md](references/02-execution-runbook.md) — Step-by-step usage
- [references/03-security-and-edge.md](references/03-security-and-edge.md) — Safety limits and error handling

## Verify locally

```bash
python3 scripts/validate.py --target .
python3 scripts/run_evals.py --target .
python3 -m unittest evals/test_functional.py -v
```

## Rights notice

Use `yt-mp` only for content you own, Creative Commons tracks, or links you have permission to save for offline personal listening. This tool does not bypass DRM, paywalls, members-only streams, or anti-bot checks.

## License

[MIT](LICENSE)
