# YouTube Shorts / Reels Automation

End-to-end automation pipeline that generates:
1. **Script & Metadata** (`script.json`): Hook, narration, title, description, tags (supports Gemini, OpenAI, or built-in offline templates).
2. **Neural Voiceover & Subtitles** (`voiceover.mp3`, `subtitles.srt`): High-quality TTS using `edge-tts`.
3. **Vertical 9:16 Video** (`short.mp4`): `1080x1920` video rendered with `ffmpeg`, burned-in subtitles, progress bar, and optional custom background video.
4. **Thumbnail** (`thumbnail.png`): Bold `1080x1920` Shorts cover image via `Pillow`.

## Quick Start

```bash
.venv/bin/python main.py --topic "3 AI Productivity Hacks"
```

### Optional Flags
- `--style`: `educational`, `facts`, `story`, etc.
- `--voice`: Any Edge TTS voice (default: `en-US-ChristopherNeural`)
- `--bg-video`: Path to a custom `.mp4` background clip
- `--script`: Provide your own custom narration text

### Optional AI Script Generation
Set either `GEMINI_API_KEY` or `OPENAI_API_KEY` in your environment (or GitHub Actions secrets) to generate AI-written scripts automatically. Without an API key, it uses the built-in template generator.
