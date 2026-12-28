import asyncio
from pathlib import Path
from typing import Tuple
import edge_tts

import config


async def _synthesize(
    text: str,
    audio_path: Path,
    srt_path: Path,
    voice: str,
    rate: str,
) -> None:
    communicate = edge_tts.Communicate(text, voice=voice, rate=rate)
    submaker = edge_tts.SubMaker()

    with open(audio_path, "wb") as audio_file:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_file.write(chunk["data"])
            elif chunk["type"] in ("WordBoundary", "SentenceBoundary"):
                submaker.feed(chunk)

    srt_content = submaker.get_srt()
    srt_path.write_text(srt_content, encoding="utf-8")


def generate_voiceover(
    text: str,
    output_dir: Path,
    voice: str = config.DEFAULT_VOICE,
    rate: str = config.TTS_RATE,
) -> Tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    audio_path = output_dir / "voiceover.mp3"
    srt_path = output_dir / "subtitles.srt"

    asyncio.run(_synthesize(text, audio_path, srt_path, voice, rate))
    return audio_path, srt_path
