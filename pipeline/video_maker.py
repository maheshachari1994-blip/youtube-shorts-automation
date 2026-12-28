import subprocess
from pathlib import Path
from typing import Optional
from PIL import Image, ImageDraw

import config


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


def _create_gradient_bg(bg_path: Path, width: int, height: int) -> None:
    img = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(img)
    top_color = (15, 23, 42)      # Slate 900
    mid_color = (30, 27, 75)      # Indigo 950
    bot_color = (17, 24, 39)      # Gray 900

    for y in range(height):
        ratio = y / height
        if ratio < 0.5:
            t = ratio * 2
            c = tuple(int(top_color[i] * (1 - t) + mid_color[i] * t) for i in range(3))
        else:
            t = (ratio - 0.5) * 2
            c = tuple(int(mid_color[i] * (1 - t) + bot_color[i] * t) for i in range(3))
        draw.line([(0, y), (width, y)], fill=c)

    img.save(bg_path)


def _draw_stickman_scene(bg_path: Path, width: int, height: int) -> None:
    _create_gradient_bg(bg_path, width, height)
    img = Image.open(bg_path).convert("RGB")
    draw = ImageDraw.Draw(img)

    # Glowing sun/goal orb at top-right
    orb_cx, orb_cy = int(width * 0.78), int(height * 0.18)
    for r, col in [(140, (45, 55, 105)), (98, (90, 75, 140)), (60, (250, 204, 21))]:
        draw.ellipse([(orb_cx - r, orb_cy - r), (orb_cx + r, orb_cy + r)], fill=col)

    # Ascending steps (positioned cleanly in upper-middle half)
    steps = [
        (80, 1080, 320, 1140),
        (300, 940, 560, 1000),
        (520, 800, 800, 860),
        (740, 660, 1020, 720),
    ]
    for x1, y1, x2, y2 in steps:
        draw.rounded_rectangle([(x1, y1), (x2, y2)], radius=12, fill=(56, 189, 248))

    # Stickman standing triumphantly on the 3rd step reaching up
    cx, foot_y = 640, 800
    hip_y = foot_y - 110
    shoulder_y = hip_y - 130
    head_cy = shoulder_y - 55

    # Legs
    draw.line([(cx, hip_y), (cx - 48, foot_y)], fill=(255, 255, 255), width=16)
    draw.line([(cx, hip_y), (cx + 48, foot_y)], fill=(255, 255, 255), width=16)
    # Torso
    draw.line([(cx, hip_y), (cx, shoulder_y)], fill=(255, 255, 255), width=18)
    # Arms raised in victory
    draw.line([(cx, shoulder_y + 15), (cx - 85, shoulder_y - 75)], fill=(255, 255, 255), width=15)
    draw.line([(cx, shoulder_y + 15), (cx + 95, shoulder_y - 95)], fill=(255, 255, 255), width=15)
    # Head
    draw.ellipse([(cx - 44, head_cy - 44), (cx + 44, head_cy + 44)], fill=(255, 255, 255))

    img.save(bg_path)


def _escape_ffmpeg_path(path: Path) -> str:
    return str(path).replace("\\", "/").replace(":", "\\:")


def create_video(
    audio_path: Path,
    srt_path: Path,
    output_dir: Path,
    bg_video: Optional[Path] = None,
    stickman: bool = False,
    font_name: str = "DejaVu Sans",
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    video_path = output_dir / "short.mp4"
    duration = _get_audio_duration(audio_path) + 0.4

    w, h = config.VIDEO_WIDTH, config.VIDEO_HEIGHT
    escaped_srt = _escape_ffmpeg_path(srt_path.resolve())

    subtitle_style = (
        f"FontName={font_name},FontSize=14,PrimaryColour=&H00FFFFFF,"
        "OutlineColour=&H00000000,BorderStyle=1,Outline=2,Shadow=1,"
        "Alignment=2,MarginV=35,Bold=1"
    )

    if bg_video and bg_video.exists():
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
            "-shortest",
            str(video_path),
        ]
    else:
        bg_img = output_dir / "_bg_gradient.png"
        if stickman:
            _draw_stickman_scene(bg_img, w, h)
        else:
            _create_gradient_bg(bg_img, w, h)
        vf = (
            f"subtitles='{escaped_srt}':force_style='{subtitle_style}',"
            f"drawbox=x=0:y={h - 14}:w='iw*(t/{duration:.2f})':h=14:color=0x38bdf8@0.95:t=fill"
        )
        cmd = [
            "ffmpeg", "-y",
            "-loop", "1",
            "-i", str(bg_img),
            "-i", str(audio_path),
            "-t", f"{duration:.2f}",
            "-vf", vf,
            "-c:v", "libx264",
            "-preset", "fast",
            "-pix_fmt", "yuv420p",
            "-r", str(config.VIDEO_FPS),
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            str(video_path),
        ]

    subprocess.run(cmd, check=True, capture_output=True, text=True)

    temp_bg = output_dir / "_bg_gradient.png"
    if temp_bg.exists():
        temp_bg.unlink()

    return video_path
