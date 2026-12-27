![yt-mp banner](assets/banner.webp)

# yt-mp

Paste a YouTube link. Get a clean, tagged music file on your computer.

No ads. No fake download buttons. No bloated MP3 files that lose sound quality.

## Just ask your agent

Once `yt-mp` is installed in your AI coding agent, just talk to it naturally:

- *"Download this song as m4a: `https://youtu.be/<VIDEO_ID>`"*
- *"Save this YouTube playlist (max 25 songs) into my Music folder"*
- *"Download this track and send it to my Telegram bot"*

## What you get

- **Better sound:** Keeps YouTube's original `m4a` or `opus` audio by default (no re-encoding loss).
- **Real music tags:** Song title, artist, and album cover embedded in the file.
- **Safe defaults:** Single track unless you ask for a playlist; skips giant 10-hour videos.
- **100% local & private:** Runs on your own computer with `yt-dlp` and `ffmpeg`.

## Setup

You only need `python3`, `yt-dlp`, and `ffmpeg` installed.

```bash
# Ubuntu / Debian
sudo apt install ffmpeg python3 && python3 -m pip install -U yt-dlp

# macOS
brew install ffmpeg yt-dlp python3
```

<details>
<summary>For developers (manual CLI, Telegram .env, and tests)</summary>

```bash
# Check local tools
python3 scripts/yt_mp.py --check-deps

# Preview command without downloading
python3 scripts/yt_mp.py "https://music.youtube.com/watch?v=dQw4w9WgXcQ" --dry-run

# Single track (native / m4a / opus / mp3)
python3 scripts/yt_mp.py "https://youtu.be/<VIDEO_ID>" --format m4a

# Playlist mode (off by default, capped at 25 tracks, max 100)
python3 scripts/yt_mp.py "https://www.youtube.com/playlist?list=<PLAYLIST_ID>" --playlist --max-items 25

# Optional Telegram delivery (copy .env.example to .env first; 50 MB Bot API limit)
cp .env.example .env
python3 scripts/yt_mp.py "https://youtu.be/<VIDEO_ID>" --format m4a --telegram --env-file .env

# Run validator, evals, and unit tests
python3 scripts/validate.py --target .
python3 scripts/run_evals.py --target .
python3 -m unittest evals/test_functional.py -v
```

</details>

## Docs

- [SKILL.md](SKILL.md) — Compact agent router
- [references/01-mental-model.md](references/01-mental-model.md) — Why native M4A/Opus beats fake MP3 320
- [references/02-execution-runbook.md](references/02-execution-runbook.md) — Full runbook
- [references/03-security-and-edge.md](references/03-security-and-edge.md) — Safety limits and error handling

## Rights notice

Use `yt-mp` only for content you own, Creative Commons tracks, or links you have permission to save for offline personal listening. It does not bypass DRM, paywalls, members-only streams, or anti-bot checks.

## License

[MIT](LICENSE)
