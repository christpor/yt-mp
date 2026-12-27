# yt-mp Security, Rights, and Edge Handling

## Hard boundaries

- **No DRM / paywall / access bypass:** Stop and report if a video is DRM-protected, members-only, paid, age-gated, region-blocked, or gated by a CAPTCHA/anti-bot check.
- **No cookies or account secrets:** This skill never reads, stores, requests, or uploads browser cookies, session tokens, or Google credentials.
- **No shell injection:** `scripts/yt_mp.py` validates hosts against an explicit allowlist, rejects control characters and leading `-`, passes `--` before the URL, and executes `subprocess.run` with an argument list (`shell=False`).
- **Authorized use only:** Use strictly for content you own, Creative Commons tracks, or tracks you are authorized to save for offline personal listening.

## Operational failure modes

| Failure | Cause | Response |
|---|---|---|
| `HTTP 403` / `Sign in to confirm` | YouTube anti-bot update or outdated `yt-dlp` | Suggest updating locally (`yt-dlp -U`). Do not bypass CAPTCHAs. |
| No output file created | Track exceeded `--max-duration-min` or was unavailable | Surface the exact filter/error message; do not claim success. |
| Subprocess timeout | Slow network or very long video | Enforce `--timeout-sec` (default 180s) and fail with JSON error. |
| Thumbnail embed failure | Missing image conversion support in `ffmpeg` | Report the exact `yt-dlp` stderr tail for inspection. |
