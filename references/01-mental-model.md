# yt-mp Mental Model: Formats & Trade-offs

YouTube does not store MP3 files. It stores adaptive audio-only streams:

| Format | Native on YouTube? | Typical Bitrate | Transcoding Loss | Best For |
|---|---|---|---|---|
| `native` (Opus 251 / M4A 140) | Yes | ~128–160 kbps VBR / ~130 kbps CBR | None | Highest fidelity from YouTube source |
| `m4a` (AAC) | Often (format 140) | ~130 kbps CBR | None if source is M4A | iPhone, Android, desktop music players |
| `opus` | Often (format 251) | ~128–160 kbps VBR | None if source is Opus | Modern players, smallest size |
| `mp3` | No | VBR (`--audio-quality 0`) | Yes (generation loss) | Older car stereos / hardware MP3 players |

## Anti-patterns to avoid

- **Fake "MP3 320 kbps" upscaling:** Re-encoding a ~130–160 kbps YouTube stream into 320 kbps MP3 cannot restore lost frequencies; it only inflates file size and degrades quality slightly.
- **Ad-heavy web converters:** Free websites run `yt-dlp` + `ffmpeg` on datacenter servers behind pop-up ads and proxies. Running the same tools locally is faster, private, and ad-free.
- **Blind playlist downloads:** Default to `--no-playlist` and a `--max-duration-min` cap so one link never fills disk or stalls low-RAM laptops.
