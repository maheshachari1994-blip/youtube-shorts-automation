import math
import re
import struct
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple
from PIL import Image, ImageDraw, ImageFont

import config
from .cartoon_animator import render_cartoon_scene
from .cinematic_animator import build_moody_room_base, render_cinematic_stickman_scene
from .cosmic_animator import build_cozy_room_base, build_deep_space_base, render_cosmic_scene
from .stickman_animator import clamp, ease_out_back, render_stickman_scene


@dataclass
class CaptionChunk:
    start: float
    end: float
    words: List[str]
    word_ranges: List[Tuple[float, float]]


def _get_audio_duration(audio_path: Path) -> float:
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(audio_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return float(res.stdout.strip())


def _parse_srt_time(ts: str) -> float:
    h, m, rest = ts.strip().split(":")
    s, ms = rest.split(",")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0


def _build_caption_chunks(srt_path: Path, max_words_per_chunk: int = 3) -> List[CaptionChunk]:
    """Splits SRT sentences into snappy 2-4 word chunks with per-word highlight timings."""
    content = srt_path.read_text(encoding="utf-8").strip()
    if not content:
        return []

    blocks = re.split(r"\n\s*\n", content)
    chunks: List[CaptionChunk] = []

    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if len(lines) < 3 or "-->" not in lines[1]:
            continue
        start_s, end_s = lines[1].split("-->")
        t0 = _parse_srt_time(start_s)
        t1 = max(t0 + 0.25, _parse_srt_time(end_s))
        text = " ".join(lines[2:]).strip()
        words = [w for w in text.split() if w]
        if not words:
            continue

        # Group words into phrases of up to max_words_per_chunk (preferring natural punctuation breaks)
        groups: List[List[str]] = []
        curr: List[str] = []
        for w in words:
            curr.append(w)
            ends_clause = w.endswith((",", ".", "!", "?", ";", ":"))
            if len(curr) >= max_words_per_chunk or (ends_clause and len(curr) >= 2):
                groups.append(curr)
                curr = []
        if curr:
            if len(curr) == 1 and groups and len(groups[-1]) < 4:
                groups[-1].extend(curr)
            else:
                groups.append(curr)

        total_chars = sum(max(2, len(w)) for grp in groups for w in grp)
        cursor_t = t0
        span = t1 - t0

        for grp in groups:
            grp_chars = sum(max(2, len(w)) for w in grp)
            grp_dur = span * (grp_chars / total_chars)
            grp_end = cursor_t + grp_dur

            word_ranges: List[Tuple[float, float]] = []
            w_cursor = cursor_t
            for w in grp:
                w_dur = grp_dur * (max(2, len(w)) / grp_chars)
                word_ranges.append((w_cursor, w_cursor + w_dur))
                w_cursor += w_dur

            chunks.append(
                CaptionChunk(
                    start=cursor_t,
                    end=grp_end,
                    words=grp,
                    word_ranges=word_ranges,
                )
            )
            cursor_t = grp_end

    return chunks


def _load_caption_font(font_name: str, size: int) -> ImageFont.FreeTypeFont:
    candidates = []
    if "kannada" in font_name.lower():
        candidates.extend([
            "/usr/share/fonts/truetype/noto/NotoSansKannada-Bold.ttf",
            "/usr/share/fonts/truetype/lohit-kannada/Lohit-Kannada.ttf",
        ])
    candidates.append(config.DEFAULT_FONT)
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


def _create_ambient_pad(wav_path: Path, duration: float) -> None:
    """Generates a warm, subtle motivational ambient chord pad (Am -> F -> C -> G)."""
    sr = 22050
    n_samples = int(duration * sr)
    # Warm low-register chord voicings (Hz)
    chords = [
        (110.00, 164.81, 220.00, 261.63),  # Am
        (87.31, 130.81, 174.61, 220.00),   # Fmaj7
        (130.81, 196.00, 261.63, 329.63),  # C
        (98.00, 146.83, 196.00, 246.94),   # G
    ]
    chord_len = 3.5

    frames = bytearray()
    two_pi = 2.0 * math.pi
    for i in range(n_samples):
        t = i / sr
        c_idx = int(t / chord_len) % len(chords)
        local_t = t % chord_len
        # Smooth crossfade envelope per chord
        env = math.sin(math.pi * clamp(local_t / chord_len)) ** 0.45
        # Global fade-in / fade-out
        g_env = clamp(t / 1.0) * clamp((duration - t) / 1.2)
        freqs = chords[c_idx]
        val = 0.0
        for f in freqs:
            val += math.sin(two_pi * f * t)
        # Soft pulse + warmth
        pulse = 0.85 + 0.15 * math.sin(two_pi * 0.5 * t)
        sample = int(max(-1.0, min(1.0, (val / len(freqs)) * env * g_env * pulse * 0.55)) * 32767)
        frames.extend(struct.pack("<h", sample))

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(frames))


def _draw_caption_overlay(
    draw: ImageDraw.ImageDraw,
    w: int,
    h: int,
    t: float,
    duration: float,
    chunks: List[CaptionChunk],
    caption_font: ImageFont.FreeTypeFont,
    badge_font: ImageFont.FreeTypeFont,
    badge_label: str,
) -> None:
    p = clamp(t / max(duration, 0.1))
    landscape = w > h

    # Top motivational pill badge
    bb = draw.textbbox((0, 0), badge_label, font=badge_font)
    bw = bb[2] - bb[0] + 58
    bh = bb[3] - bb[1] + 24
    bx = (w - bw) // 2
    by = 34 if landscape else 82
    draw.rounded_rectangle([(bx, by), (bx + bw, by + bh)], radius=20, fill=(250, 204, 21, 235))
    draw.text((bx + 29, by + 9), badge_label, font=badge_font, fill=(15, 23, 42, 255))

    # Active animated karaoke caption
    active_chunk: Optional[CaptionChunk] = None
    for ch in chunks:
        if ch.start <= t <= ch.end:
            active_chunk = ch
            break

    if active_chunk:
        pop = ease_out_back(clamp((t - active_chunk.start) / 0.14))
        slide_y = int((1.0 - pop) * 20)
        alpha_scale = clamp((t - active_chunk.start) / 0.10)

        space_w = draw.textlength(" ", font=caption_font)
        word_widths = [draw.textlength(wd, font=caption_font) for wd in active_chunk.words]

        max_line_w = (w - 320) if landscape else (w - 150)
        lines: List[List[int]] = [[]]
        curr_w = 0.0
        for idx, ww in enumerate(word_widths):
            add_w = ww + (space_w if lines[-1] else 0.0)
            if lines[-1] and curr_w + add_w > max_line_w:
                lines.append([idx])
                curr_w = ww
            else:
                lines[-1].append(idx)
                curr_w += add_w

        line_heights: List[int] = []
        line_widths: List[float] = []
        for ln_idxs in lines:
            ln_txt = " ".join(active_chunk.words[i] for i in ln_idxs)
            lb = draw.textbbox((0, 0), ln_txt, font=caption_font)
            line_heights.append(max(40, lb[3] - lb[1]))
            ln_w = sum(word_widths[i] for i in ln_idxs) + space_w * max(0, len(ln_idxs) - 1)
            line_widths.append(ln_w)

        total_h = sum(line_heights) + max(0, len(lines) - 1) * 16
        box_w = min(w - 120, int(max(line_widths) + 84))
        box_h = total_h + 44
        box_x = (w - box_w) // 2
        box_y = (h - 115 - box_h // 2 + slide_y) if landscape else (h - 340 - box_h // 2 + slide_y)

        draw.rounded_rectangle(
            [(box_x, box_y), (box_x + box_w, box_y + box_h)],
            radius=24,
            fill=(15, 23, 42, int(222 * alpha_scale)),
            outline=(56, 189, 248, int(200 * alpha_scale)),
            width=3,
        )

        curr_y = box_y + 18
        for ln_idxs, ln_w, lh in zip(lines, line_widths, line_heights):
            curr_x = (w - ln_w) / 2.0
            for w_idx in ln_idxs:
                word_txt = active_chunk.words[w_idx]
                w_start, w_end = active_chunk.word_ranges[w_idx]
                is_active = w_start <= t <= w_end
                is_spoken = t > w_end

                if is_active:
                    fill_col = (250, 204, 21, int(255 * alpha_scale))
                    pad = 8
                    ww = word_widths[w_idx]
                    draw.rounded_rectangle(
                        [(curr_x - pad, curr_y - 4), (curr_x + ww + pad, curr_y + lh + 6)],
                        radius=10,
                        fill=(250, 204, 21, int(38 * alpha_scale)),
                    )
                elif is_spoken:
                    fill_col = (226, 232, 240, int(255 * alpha_scale))
                else:
                    fill_col = (255, 255, 255, int(255 * alpha_scale))

                draw.text((curr_x + 3, curr_y + 3), word_txt, font=caption_font, fill=(0, 0, 0, int(220 * alpha_scale)))
                draw.text((curr_x, curr_y), word_txt, font=caption_font, fill=fill_col)
                curr_x += word_widths[w_idx] + space_w
            curr_y += lh + 16

    # Bottom progress bar
    bar_w = int(w * p)
    draw.rectangle([(0, h - 12), (bar_w, h)], fill=(56, 189, 248, 255))


def _create_cosmic_pad(wav_path: Path, duration: float) -> None:
    """Generates a deep emotional cosmic space drone (Dm -> C -> Bb -> A)."""
    sr = 22050
    n_samples = int(duration * sr)
    chords = [
        (73.42, 110.00, 146.83, 174.61),  # Dm
        (65.41, 98.00, 130.81, 164.81),   # C
        (58.27, 116.54, 146.83, 174.61),  # Bbmaj7
        (55.00, 110.00, 138.59, 164.81),  # A
    ]
    chord_len = 6.0
    frames = bytearray()
    two_pi = 2.0 * math.pi
    for i in range(n_samples):
        t = i / sr
        c_idx = int(t / chord_len) % len(chords)
        local_t = t % chord_len
        env = math.sin(math.pi * clamp(local_t / chord_len)) ** 0.5
        g_env = clamp(t / 1.5) * clamp((duration - t) / 1.8)
        freqs = chords[c_idx]
        val = sum(math.sin(two_pi * f * t) for f in freqs) / len(freqs)
        shimmer = 0.88 + 0.12 * math.sin(two_pi * 0.25 * t)
        sample = int(max(-1.0, min(1.0, val * env * g_env * shimmer * 0.6)) * 32767)
        frames.extend(struct.pack("<h", sample))

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(frames))


def create_video(
    audio_path: Path,
    srt_path: Path,
    output_dir: Path,
    bg_video: Optional[Path] = None,
    stickman: bool = False,
    font_name: str = "DejaVu Sans",
    animation_mode: str = "cinematic",
    beats: Optional[List[dict]] = None,
    width: int = config.VIDEO_WIDTH,
    height: int = config.VIDEO_HEIGHT,
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    video_path = output_dir / "short.mp4"
    duration = _get_audio_duration(audio_path) + 0.5
    w, h = width, height
    landscape = w > h

    if bg_video and bg_video.exists():
        escaped_srt = str(srt_path.resolve()).replace("\\", "/").replace(":", "\\:")
        subtitle_style = (
            f"FontName={font_name},FontSize=14,PrimaryColour=&H00FFFFFF,"
            "OutlineColour=&H00000000,BorderStyle=1,Outline=2,Shadow=1,"
            "Alignment=2,MarginV=35,Bold=1"
        )
        vf = (
            f"scale={w}:{h}:force_original_aspect_ratio=increase,"
            f"crop={w}:{h},"
            f"eq=brightness=-0.12,"
            f"subtitles='{escaped_srt}':force_style='{subtitle_style}'"
        )
        cmd = [
            "ffmpeg", "-y",
            "-stream_loop", "-1",
            "-i", str(bg_video),
            "-i", str(audio_path),
            "-t", f"{duration:.2f}",
            "-vf", vf,
            "-c:v", "libx264",
            "-preset", "fast",
            "-pix_fmt", "yuv420p",
            "-r", str(config.VIDEO_FPS),
            "-c:a", "aac",
            "-b:a", "192k",
            "-movflags", "+faststart",
            "-shortest",
            str(video_path),
        ]
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        return video_path

    fps = 24 if duration > 60.0 else config.VIDEO_FPS
    total_frames = int(math.ceil(duration * fps))
    chunks = _build_caption_chunks(srt_path, max_words_per_chunk=5 if landscape else 3)
    caption_font = _load_caption_font(font_name, 42 if landscape else 48)
    hud_font_sm = _load_caption_font(font_name, 28 if landscape else 26)
    try:
        badge_font = ImageFont.truetype(config.DEFAULT_FONT, 26 if landscape else 30)
        hud_font_big = ImageFont.truetype(config.DEFAULT_FONT, 62 if landscape else 54)
    except OSError:
        badge_font = ImageFont.load_default()
        hud_font_big = ImageFont.load_default()

    mode = "stickman" if (stickman and animation_mode == "stickman") else animation_mode
    if mode == "cosmic":
        badge_label = "COSMIC TRUTH"
    elif "kannada" in font_name.lower():
        badge_label = "KANNADA MOTIVATION"
    elif mode == "cartoon":
        badge_label = "2D CARTOON MOTIVATION"
    else:
        badge_label = "STICKMAN STORY"

    room_base = None
    space_base = None
    if mode == "cosmic":
        room_base = build_cozy_room_base(w, h)
        space_base = build_deep_space_base(w, h)
    elif mode == "cinematic":
        room_base = build_moody_room_base(w, h)

    # Synthesize subtle ambient pad behind crisp voiceover
    pad_wav = output_dir / "_ambient_pad.wav"
    if mode == "cosmic":
        _create_cosmic_pad(pad_wav, duration)
    else:
        _create_ambient_pad(pad_wav, duration)

    cmd = [
        "ffmpeg", "-y",
        "-loglevel", "error",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24",
        "-s", f"{w}x{h}",
        "-r", str(fps),
        "-i", "-",
        "-i", str(audio_path),
        "-i", str(pad_wav),
        "-filter_complex",
        "[1:a]aresample=44100,volume=1.35,apad=pad_dur=0.6[vo];"
        "[2:a]aresample=44100,lowpass=f=600,volume=0.14[bgm];"
        "[vo][bgm]amix=inputs=2:duration=shortest:dropout_transition=2,alimiter=limit=0.95[aout]",
        "-map", "0:v",
        "-map", "[aout]",
        "-t", f"{duration:.3f}",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "22",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-movflags", "+faststart",
        str(video_path),
    ]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    canvas = Image.new("RGB", (w, h))
    try:
        for frame_idx in range(total_frames):
            t = frame_idx / fps
            if mode == "cosmic" and room_base is not None and space_base is not None:
                draw = render_cosmic_scene(
                    canvas, room_base, space_base, t, duration, beats or [], hud_font_big, hud_font_sm
                )
            elif mode == "cinematic" and room_base is not None:
                draw = render_cinematic_stickman_scene(canvas, room_base, t, duration)
            elif mode == "stickman":
                draw = render_stickman_scene(canvas, t, duration)
            else:
                draw = render_cartoon_scene(canvas, t, duration)
            _draw_caption_overlay(
                draw, w, h, t, duration, chunks, caption_font, badge_font, badge_label
            )
            proc.stdin.write(canvas.tobytes())
    except BrokenPipeError:
        pass
    finally:
        try:
            proc.stdin.close()
        except BrokenPipeError:
            pass

    stderr_bytes = proc.stderr.read() if proc.stderr else b""
    ret = proc.wait()

    if pad_wav.exists():
        pad_wav.unlink()

    if ret != 0:
        raise RuntimeError(f"ffmpeg failed ({ret}): {stderr_bytes.decode(errors='ignore')}")

    return video_path
