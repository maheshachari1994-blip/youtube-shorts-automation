import math
import re
import subprocess
import textwrap
from pathlib import Path
from typing import List, Optional, Tuple
from PIL import Image, ImageDraw, ImageFont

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


def _parse_srt_time(ts: str) -> float:
    h, m, rest = ts.strip().split(":")
    s, ms = rest.split(",")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0


def _parse_srt(srt_path: Path) -> List[Tuple[float, float, str]]:
    content = srt_path.read_text(encoding="utf-8").strip()
    if not content:
        return []
    blocks = re.split(r"\n\s*\n", content)
    items: List[Tuple[float, float, str]] = []
    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if len(lines) >= 3 and "-->" in lines[1]:
            start_s, end_s = lines[1].split("-->")
            text = " ".join(lines[2:])
            items.append((_parse_srt_time(start_s), _parse_srt_time(end_s), text))
    return items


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


def _create_gradient_bg(width: int, height: int) -> Image.Image:
    img = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(img)
    top_color = (10, 15, 35)
    mid_color = (28, 22, 68)
    bot_color = (12, 16, 30)

    for y in range(height):
        ratio = y / height
        if ratio < 0.5:
            t = ratio * 2
            c = tuple(int(top_color[i] * (1 - t) + mid_color[i] * t) for i in range(3))
        else:
            t = (ratio - 0.5) * 2
            c = tuple(int(mid_color[i] * (1 - t) + bot_color[i] * t) for i in range(3))
        draw.line([(0, y), (width, y)], fill=c)
    return img


def _draw_animated_stickman_frame(
    base_bg: Image.Image,
    t: float,
    duration: float,
    caption: str,
    caption_font: ImageFont.FreeTypeFont,
    badge_font: ImageFont.FreeTypeFont,
) -> Image.Image:
    w, h = base_bg.size
    frame = base_bg.copy()
    draw = ImageDraw.Draw(frame, "RGBA")

    p = min(max(t / max(duration, 0.1), 0.0), 1.0)

    # Top motivational badge
    badge_text = "STICKMAN MOTIVATION"
    bb = draw.textbbox((0, 0), badge_text, font=badge_font)
    bw = bb[2] - bb[0] + 64
    bh = bb[3] - bb[1] + 28
    bx = (w - bw) // 2
    draw.rounded_rectangle([(bx, 85), (bx + bw, 85 + bh)], radius=20, fill=(250, 204, 21, 230))
    draw.text((bx + 32, 85 + 10), badge_text, font=badge_font, fill=(15, 23, 42, 255))

    # Glowing sun & rotating rays at top right
    orb_cx, orb_cy = int(w * 0.78), int(h * 0.22)
    sun_scale = 0.85 + 0.35 * max(0.0, (p - 0.6) / 0.4)
    pulse = 1.0 + 0.08 * math.sin(t * 3.0)
    for r, col in [
        (int(145 * sun_scale * pulse), (56, 189, 248, 35)),
        (int(105 * sun_scale * pulse), (250, 204, 21, 60)),
        (int(62 * sun_scale), (250, 204, 21, 240)),
    ]:
        draw.ellipse([(orb_cx - r, orb_cy - r), (orb_cx + r, orb_cy + r)], fill=col)

    # Rotating rays during climb/victory
    num_rays = 8
    for i in range(num_rays):
        angle = t * 0.6 + i * (2 * math.pi / num_rays)
        r1 = int(74 * sun_scale)
        r2 = int(125 * sun_scale * pulse)
        x1 = orb_cx + int(r1 * math.cos(angle))
        y1 = orb_cy + int(r1 * math.sin(angle))
        x2 = orb_cx + int(r2 * math.cos(angle))
        y2 = orb_cy + int(r2 * math.sin(angle))
        draw.line([(x1, y1), (x2, y2)], fill=(250, 204, 21, 140), width=5)

    # Floating golden particles
    for idx in range(14):
        px = int((w * ((idx * 73 + 19) % 100) / 100.0 + math.sin(t * 1.5 + idx) * 20) % w)
        py = int((1250 - ((t * (45 + (idx % 5) * 15) + idx * 90) % 950)))
        pr = 3 + (idx % 4)
        alpha = 110 if p < 0.7 else 190
        draw.ellipse([(px - pr, py - pr), (px + pr, py + pr)], fill=(250, 204, 21, alpha))

    # 4 ascending steps
    steps = [
        (80, 1080, 310, 1135),
        (300, 950, 540, 1005),
        (520, 820, 770, 875),
        (740, 690, 1000, 745),
    ]
    # Determine stickman position & pose across 3 acts
    # Act 1 (0.00 - 0.22): standing on step 0, head slightly bowed (struggle)
    # Act 2 (0.22 - 0.78): climbing smoothly from step 0 -> step 3
    # Act 3 (0.78 - 1.00): standing on step 3, arms raised in victory!
    if p < 0.22:
        cx = 195
        foot_y = 1080
        pose = "struggle"
        active_step = 0
    elif p < 0.78:
        climb_p = (p - 0.22) / 0.56
        seg = min(int(climb_p * 3), 2)
        local_p = (climb_p * 3) - seg
        x_centers = [195, 420, 645, 870]
        y_tops = [1080, 950, 820, 690]
        cx = int(x_centers[seg] + (x_centers[seg + 1] - x_centers[seg]) * local_p)
        # Arc jump/step between levels
        arc = math.sin(local_p * math.pi) * 45
        foot_y = int(y_tops[seg] + (y_tops[seg + 1] - y_tops[seg]) * local_p - arc)
        pose = "climb"
        active_step = seg + (1 if local_p > 0.5 else 0)
    else:
        cx = 870
        foot_y = 690
        pose = "victory"
        active_step = 3

    for idx, (x1, y1, x2, y2) in enumerate(steps):
        if idx <= active_step:
            fill_col = (250, 204, 21, 240) if idx == 3 and pose == "victory" else (56, 189, 248, 255)
        else:
            fill_col = (51, 65, 85, 220)
        draw.rounded_rectangle([(x1, y1), (x2, y2)], radius=12, fill=fill_col)

    # Draw Stickman
    hip_y = foot_y - 105
    shoulder_y = hip_y - 120
    head_cy = shoulder_y - 52

    if pose == "struggle":
        lean = 12
        stride = 26
        draw.line([(cx, hip_y), (cx - stride, foot_y)], fill=(255, 255, 255, 255), width=15)
        draw.line([(cx, hip_y), (cx + stride, foot_y)], fill=(255, 255, 255, 255), width=15)
        draw.line([(cx, hip_y), (cx + lean, shoulder_y)], fill=(255, 255, 255, 255), width=17)
        draw.line([(cx + lean, shoulder_y + 15), (cx + lean - 35, shoulder_y + 75)], fill=(255, 255, 255, 255), width=13)
        draw.line([(cx + lean, shoulder_y + 15), (cx + lean + 40, shoulder_y + 70)], fill=(255, 255, 255, 255), width=13)
        draw.ellipse([(cx + lean + 6 - 40, head_cy + 10 - 40), (cx + lean + 6 + 40, head_cy + 10 + 40)], fill=(255, 255, 255, 255))
    elif pose == "climb":
        swing = math.sin(t * 9.0) * 42
        arm_swing = math.cos(t * 9.0) * 52
        lean = 16
        draw.line([(cx, hip_y), (cx + int(swing), foot_y)], fill=(255, 255, 255, 255), width=15)
        draw.line([(cx, hip_y), (cx - int(swing), foot_y)], fill=(255, 255, 255, 255), width=15)
        draw.line([(cx, hip_y), (cx + lean, shoulder_y)], fill=(255, 255, 255, 255), width=17)
        draw.line([(cx + lean, shoulder_y + 15), (cx + lean + int(arm_swing), shoulder_y + 45)], fill=(255, 255, 255, 255), width=13)
        draw.line([(cx + lean, shoulder_y + 15), (cx + lean - int(arm_swing), shoulder_y + 45)], fill=(255, 255, 255, 255), width=13)
        draw.ellipse([(cx + lean - 40, head_cy - 40), (cx + lean + 40, head_cy + 40)], fill=(255, 255, 255, 255))
    else:
        bob = int(math.sin(t * 5.0) * 6)
        draw.line([(cx, hip_y), (cx - 42, foot_y)], fill=(255, 255, 255, 255), width=15)
        draw.line([(cx, hip_y), (cx + 42, foot_y)], fill=(255, 255, 255, 255), width=15)
        draw.line([(cx, hip_y), (cx, shoulder_y + bob)], fill=(255, 255, 255, 255), width=17)
        draw.line([(cx, shoulder_y + 15 + bob), (cx - 78, shoulder_y - 70 + bob)], fill=(255, 255, 255, 255), width=14)
        draw.line([(cx, shoulder_y + 15 + bob), (cx + 78, shoulder_y - 70 + bob)], fill=(255, 255, 255, 255), width=14)
        draw.ellipse([(cx - 42, head_cy + bob - 42), (cx + 42, head_cy + bob + 42)], fill=(255, 255, 255, 255))

    # Draw Kannada / English Captions via Pillow (perfect raqm shaping!)
    if caption:
        wrapped_lines = textwrap.wrap(caption, width=28)[:3]
        line_heights = []
        line_widths = []
        for ln in wrapped_lines:
            lb = draw.textbbox((0, 0), ln, font=caption_font)
            line_widths.append(lb[2] - lb[0])
            line_heights.append(lb[3] - lb[1])

        total_h = sum(line_heights) + max(0, len(wrapped_lines) - 1) * 18
        box_w = min(w - 80, max(line_widths) + 80)
        box_h = total_h + 56
        box_x = (w - box_w) // 2
        box_y = h - 380 - box_h // 2

        draw.rounded_rectangle(
            [(box_x, box_y), (box_x + box_w, box_y + box_h)],
            radius=24,
            fill=(15, 23, 42, 210),
            outline=(56, 189, 248, 180),
            width=3,
        )

        curr_y = box_y + 24
        for ln, lw, lh in zip(wrapped_lines, line_widths, line_heights):
            tx = (w - lw) // 2
            draw.text((tx + 3, curr_y + 3), ln, font=caption_font, fill=(0, 0, 0, 220))
            draw.text((tx, curr_y), ln, font=caption_font, fill=(255, 255, 255, 255))
            curr_y += lh + 18

    # Bottom progress bar
    bar_w = int(w * p)
    draw.rectangle([(0, h - 14), (bar_w, h)], fill=(56, 189, 248, 255))

    return frame.convert("RGB")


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
            "-shortest",
            str(video_path),
        ]
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        return video_path

    # Animated Python -> ffmpeg rawvideo pipe (supports smooth Stickman + perfect raqm Kannada captions)
    fps = 24
    total_frames = int(math.ceil(duration * fps))
    base_bg = _create_gradient_bg(w, h)
    subtitles = _parse_srt(srt_path)
    caption_font = _load_caption_font(font_name, 44)
    try:
        badge_font = ImageFont.truetype(config.DEFAULT_FONT, 32)
    except OSError:
        badge_font = ImageFont.load_default()

    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24",
        "-s", f"{w}x{h}",
        "-r", str(fps),
        "-i", "-",
        "-i", str(audio_path),
        "-c:v", "libx264",
        "-preset", "fast",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        str(video_path),
    ]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    for frame_idx in range(total_frames):
        t = frame_idx / fps
        active_caption = ""
        for start_s, end_s, txt in subtitles:
            if start_s <= t <= end_s:
                active_caption = txt
                break

        if stickman:
            img = _draw_animated_stickman_frame(
                base_bg, t, duration, active_caption, caption_font, badge_font
            )
        else:
            img = _draw_animated_stickman_frame(
                base_bg, t, duration, active_caption, caption_font, badge_font
            )
        proc.stdin.write(img.tobytes())

    proc.stdin.close()
    stderr_bytes = proc.stderr.read() if proc.stderr else b""
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"ffmpeg failed ({ret}): {stderr_bytes.decode(errors='ignore')}")

    return video_path
