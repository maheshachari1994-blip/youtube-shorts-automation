import asyncio
import json
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import List, Tuple
import edge_tts

import config


@dataclass
class TimedBeat:
    tag: str
    text: str
    start: float
    end: float
    pause_after: float


def _probe_duration(media_path: Path) -> float:
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(media_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return float(res.stdout.strip())


def _format_srt_ts(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    h = ms_total // 3_600_000
    m = (ms_total % 3_600_000) // 60_000
    s = (ms_total % 60_000) // 1000
    ms = ms_total % 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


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


async def _synthesize_audio_only(text: str, audio_path: Path, voice: str, rate: str) -> None:
    communicate = edge_tts.Communicate(text, voice=voice, rate=rate)
    await communicate.save(str(audio_path))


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


def generate_segmented_voiceover(
    segments: List[Tuple[str, str, str, float]],
    output_dir: Path,
    voice: str = config.DEFAULT_VOICE,
) -> Tuple[Path, Path, List[TimedBeat]]:
    """
    Synthesizes multiple (tag, text, rate, pause_after_sec) segments with exact pauses,
    builds voiceover.mp3, subtitles.srt, and returns exact TimedBeat metadata.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    seg_dir = output_dir / "_segments"
    seg_dir.mkdir(parents=True, exist_ok=True)

    async def _run_all() -> None:
        for idx, (_tag, text, rate, _pause) in enumerate(segments):
            mp3_p = seg_dir / f"seg_{idx:02d}.mp3"
            await _synthesize_audio_only(text, mp3_p, voice, rate)

    asyncio.run(_run_all())

    concat_list: List[Path] = []
    beats: List[TimedBeat] = []
    cursor = 0.0

    for idx, (tag, text, _rate, pause_after) in enumerate(segments):
        mp3_p = seg_dir / f"seg_{idx:02d}.mp3"
        wav_p = seg_dir / f"seg_{idx:02d}.wav"
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-i", str(mp3_p),
                "-ar", "24000", "-ac", "1",
                str(wav_p),
            ],
            check=True,
        )
        speech_dur = _probe_duration(wav_p)
        start_t = cursor
        end_t = start_t + speech_dur
        beats.append(TimedBeat(tag=tag, text=text, start=start_t, end=end_t, pause_after=pause_after))
        concat_list.append(wav_p)
        cursor = end_t

        if pause_after > 0.02:
            sil_p = seg_dir / f"sil_{idx:02d}.wav"
            subprocess.run(
                [
                    "ffmpeg", "-y", "-loglevel", "error",
                    "-f", "lavfi",
                    "-i", "anullsrc=r=24000:cl=mono",
                    "-t", f"{pause_after:.3f}",
                    str(sil_p),
                ],
                check=True,
            )
            concat_list.append(sil_p)
            cursor += pause_after

    list_file = seg_dir / "concat.txt"
    list_file.write_text(
        "\n".join(f"file '{p.resolve()}'" for p in concat_list),
        encoding="utf-8",
    )

    audio_path = output_dir / "voiceover.mp3"
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-f", "concat", "-safe", "0",
            "-i", str(list_file),
            "-c:a", "libmp3lame", "-b:a", "192k",
            str(audio_path),
        ],
        check=True,
    )

    # Write synced SRT
    srt_lines: List[str] = []
    for idx, b in enumerate(beats, start=1):
        srt_lines.append(f"{idx}")
        srt_lines.append(f"{_format_srt_ts(b.start)} --> {_format_srt_ts(b.end)}")
        srt_lines.append(b.text)
        srt_lines.append("")
    srt_path = output_dir / "subtitles.srt"
    srt_path.write_text("\n".join(srt_lines), encoding="utf-8")

    # Save beat timeline JSON
    timeline_path = output_dir / "timeline.json"
    timeline_path.write_text(
        json.dumps([asdict(b) for b in beats], indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    # Cleanup temp segment files
    for p in seg_dir.glob("*"):
        p.unlink(missing_ok=True)
    seg_dir.rmdir()

    return audio_path, srt_path, beats
