---
name: yt-mp
description: "Turn authorized YouTube links into tagged offline music (native m4a/opus or mp3) with optional playlists and Telegram delivery."
---

# yt-mp

Local, ad-free CLI skill that turns authorized YouTube or YouTube Music links into tagged offline music files using `yt-dlp` and `ffmpeg`.

## Route

| Need | Read |
|---|---|
| Format / quality (`native` vs `m4a` vs `mp3`) | `references/01-mental-model.md` |
| Commands, playlists, and Telegram flags | `references/02-execution-runbook.md` |
| Rights, DRM, cookies, and failure handling | `references/03-security-and-edge.md` |

## Commands

```bash
python3 scripts/yt_mp.py --check-deps
python3 scripts/yt_mp.py "<URL_OR_ID>" --dry-run
python3 scripts/yt_mp.py "<URL_OR_ID>" --format m4a
python3 scripts/yt_mp.py "<PLAYLIST_URL>" --playlist --max-items 25
python3 scripts/yt_mp.py "<URL_OR_ID>" --format m4a --telegram --env-file .env
```

## Rules

1. Stop on DRM, paywalls, members-only, CAPTCHAs, or age/region blocks.
2. Never collect, store, or print browser cookies or Telegram tokens.
3. Verify JSON `status` is `"pass"` and output files exist before reporting success.
4. Run `python3 scripts/validate.py --target . && python3 scripts/run_evals.py --target .` after edits.
