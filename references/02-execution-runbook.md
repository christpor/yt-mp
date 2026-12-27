# yt-mp Execution Runbook

## Preconditions

- Local `yt-dlp` and `ffmpeg` are installed (`python3 scripts/yt_mp.py --check-deps`).
- The target URL is a valid YouTube / YouTube Music link or 11-char video ID.
- The content is authorized for offline personal use.

## Procedure

1. **Verify dependencies** (if first run on a machine):
   ```bash
   python3 scripts/yt_mp.py --check-deps
   ```
2. **Dry-run preview** (inspects exact `yt-dlp` args without network traffic):
   ```bash
   python3 scripts/yt_mp.py "<YOUTUBE_URL_OR_ID>" --format m4a --dry-run
   ```
3. **Download tagged music file:**
   ```bash
   python3 scripts/yt_mp.py "<YOUTUBE_URL_OR_ID>" --format native --output-dir ~/Music/yt-mp
   ```
4. **Verify output JSON:**
   - Expect `"status": "pass"`, non-empty `"output_file"`, and `"size_bytes" > 0`.
   - Confirm file exists on disk if delivering or reporting to the user.

## Stop conditions

- Non-YouTube host, invalid video ID, or flag-like input starting with `-`.
- Missing `yt-dlp` or `ffmpeg` binary.
- YouTube returns HTTP 403, DRM error, members-only gate, or bot-check/CAPTCHA.
- Track exceeds `--max-duration-min` (default 20 minutes).
