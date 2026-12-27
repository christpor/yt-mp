<p align="center">
  <img src="assets/banner.webp" width="760" alt="yt-mp banner">
</p>

# yt-mp

Paste a YouTube link. Get a clean, tagged music file on your computer.

No ads, no fake download buttons, and no bloated MP3 re-encoding. Runs locally with `yt-dlp` and `ffmpeg`.

## Setup (30 seconds)

<details>
<summary>Add to your AI agent (Linux / macOS / Windows)</summary>

```bash
# Linux / macOS
git clone https://github.com/christpor/yt-mp.git ~/.agents/skills/yt-mp

# Windows (PowerShell)
git clone https://github.com/christpor/yt-mp.git "$env:USERPROFILE\.agents\skills\yt-mp"
```

</details>

<details>
<summary>Install local requirements (Linux / macOS / Windows)</summary>

```bash
# Ubuntu / Debian
sudo apt install ffmpeg python3 && python3 -m pip install -U yt-dlp

# macOS
brew install ffmpeg yt-dlp python3

# Windows (PowerShell) — reopen terminal after install so PATH updates
winget install --id Python.Python.3.12 -e
winget install --id yt-dlp.yt-dlp -e; winget install --id Gyan.FFmpeg -e
```

</details>

<details>
<summary>Optional: Telegram delivery (.env)</summary>

```bash
cp .env.example .env
# Add TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID (never commit .env)
```

</details>

**Run:** Paste a link and say *"Download this song as m4a"*, *"Save this playlist (max 25 songs)"*, or *"Send this track to my Telegram bot"*.

## Why This Exists

1. **Free converter sites run ads and trackers** -> `scripts/yt_mp.py` runs `yt-dlp` + `ffmpeg` directly on your laptop with zero cloud upload.
2. **Fake "MP3 320 kbps" lowers sound quality** -> Keeps YouTube's untouched `m4a` or `opus` stream by default (`--format native`), with embedded title, artist, and cover art.
3. **One playlist link can fill your disk** -> Uses `--no-playlist` by default; `--playlist` is opt-in and capped at 25 tracks (hard max 100).
4. **Hard to move songs to your phone** -> Optional `--telegram` sends playable audio (`sendAudio`, 50 MB Bot API limit) with token redaction in errors.

## Reference

- [SKILL.md](./SKILL.md) — Compact agent router
- [scripts/yt_mp.py](./scripts/yt_mp.py) — Local downloader (`--format`, `--playlist`, `--max-items`, `--telegram`, `--env-file`, `--dry-run`, `--check-deps`)
- [references/01-mental-model.md](./references/01-mental-model.md) — Why native M4A/Opus beats fake MP3 320
- [references/02-execution-runbook.md](./references/02-execution-runbook.md) — Step-by-step usage
- [references/03-security-and-edge.md](./references/03-security-and-edge.md) — Rights and failure handling
- [evals/test_functional.py](./evals/test_functional.py) — Offline unit test suite

<details>
<summary>For developers (manual CLI and checks)</summary>

On Windows, use `python` (or `py -3`) instead of `python3`.

```bash
python3 scripts/yt_mp.py --check-deps
python3 scripts/yt_mp.py "https://music.youtube.com/watch?v=dQw4w9WgXcQ" --dry-run
python3 scripts/yt_mp.py "https://youtu.be/<VIDEO_ID>" --format m4a
python3 scripts/yt_mp.py "https://www.youtube.com/playlist?list=<PLAYLIST_ID>" --playlist --max-items 25
python3 scripts/yt_mp.py "https://youtu.be/<VIDEO_ID>" --format m4a --telegram --env-file .env
python3 scripts/validate.py --target . && python3 scripts/run_evals.py --target .
python3 -m unittest evals/test_functional.py -v
```

</details>

## Rights notice

Use `yt-mp` only for content you own, Creative Commons tracks, or links you have permission to save for offline personal listening. It does not bypass DRM, paywalls, members-only streams, or anti-bot checks.

## License

[MIT](./LICENSE)
