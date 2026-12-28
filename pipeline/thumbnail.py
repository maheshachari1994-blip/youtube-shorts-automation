import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

import config


def _load_font(size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(config.DEFAULT_FONT, size)
    except OSError:
        return ImageFont.load_default()


def create_thumbnail(
    headline: str,
    badge: str,
    output_dir: Path,
    width: int = config.VIDEO_WIDTH,
    height: int = config.VIDEO_HEIGHT,
    stickman: bool = False,
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    thumb_path = output_dir / "thumbnail.png"

    img = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(img)

    # Rich diagonal-like vertical gradient
    c1 = (15, 23, 42)     # Deep navy
    c2 = (88, 28, 135)    # Deep purple
    c3 = (15, 23, 42)
    for y in range(height):
        r = y / height
        if r < 0.5:
            t = r * 2
            col = tuple(int(c1[i] * (1 - t) + c2[i] * t) for i in range(3))
        else:
            t = (r - 0.5) * 2
            col = tuple(int(c2[i] * (1 - t) + c3[i] * t) for i in range(3))
        draw.line([(0, y), (width, y)], fill=col)

    # Subtle accent border
    draw.rectangle([(24, 24), (width - 24, height - 24)], outline=(56, 189, 248), width=6)

    # Top category badge
    badge_font = _load_font(44)
    badge_text = badge.upper().strip() or "SHORTS"
    bbox = draw.textbbox((0, 0), badge_text, font=badge_font)
    bw = bbox[2] - bbox[0] + 80
    bh = bbox[3] - bbox[1] + 40
    bx = (width - bw) // 2
    by = 340
    draw.rounded_rectangle([(bx, by), (bx + bw, by + bh)], radius=24, fill=(250, 204, 21))
    draw.text((bx + 40, by + 16), badge_text, font=badge_font, fill=(15, 23, 42))

    # Main bold wrapped headline
    title_font = _load_font(96)
    lines = textwrap.wrap(headline.upper(), width=14)[:4]
    line_heights = []
    for line in lines:
        lb = draw.textbbox((0, 0), line, font=title_font)
        line_heights.append(lb[3] - lb[1])

    total_text_h = sum(line_heights) + max(0, len(lines) - 1) * 32
    curr_y = 540 if stickman else (height - total_text_h) // 2 + 20

    for line, lh in zip(lines, line_heights):
        lb = draw.textbbox((0, 0), line, font=title_font)
        lw = lb[2] - lb[0]
        tx = (width - lw) // 2
        # Drop shadow
        draw.text((tx + 6, curr_y + 6), line, font=title_font, fill=(0, 0, 0))
        # Main text
        draw.text((tx, curr_y), line, font=title_font, fill=(255, 255, 255))
        curr_y += lh + 32

    # Accent divider line
    div_y = curr_y + 30
    draw.rounded_rectangle([(width // 2 - 140, div_y), (width // 2 + 140, div_y + 10)], radius=5, fill=(56, 189, 248))

    if stickman:
        from .stickman_animator import draw_articulated_stickman

        # Draw glowing sun/goal orb and articulated victory stickman on steps
        orb_cx, orb_cy = width - 220, div_y + 140
        for r, col in [(90, (60, 50, 120)), (56, (250, 204, 21))]:
            draw.ellipse([(orb_cx - r, orb_cy - r), (orb_cx + r, orb_cy + r)], fill=col)

        steps = [
            (180, div_y + 470, 400, div_y + 510),
            (380, div_y + 380, 620, div_y + 420),
            (580, div_y + 290, 840, div_y + 330),
        ]
        for idx, (x1, y1, x2, y2) in enumerate(steps):
            col = (250, 204, 21) if idx == 2 else (56, 189, 248)
            draw.rounded_rectangle([(x1, y1), (x2, y2)], radius=10, fill=col)

        rgba_draw = ImageDraw.Draw(img, "RGBA")
        draw_articulated_stickman(
            rgba_draw,
            hip_x=500,
            hip_y=div_y + 262,
            t=1.2,
            spine_deg=0,
            head_tilt_deg=-15,
            l_hip_deg=-22,
            l_knee_deg=8,
            r_hip_deg=22,
            r_knee_deg=8,
            l_sh_deg=-126,
            l_el_deg=-22,
            r_sh_deg=126,
            r_el_deg=22,
            scale=0.95,
            outline_glow=(250, 204, 21, 90),
            scarf_speed=2.4,
        )

    # Bottom CTA pill
    cta_font = _load_font(40)
    cta_text = "WATCH FULL SHORT"
    cb = draw.textbbox((0, 0), cta_text, font=cta_font)
    cw = cb[2] - cb[0] + 70
    ch = cb[3] - cb[1] + 36
    cx = (width - cw) // 2
    cy = height - 300
    draw.rounded_rectangle([(cx, cy), (cx + cw, cy + ch)], radius=20, fill=(56, 189, 248))
    draw.text((cx + 35, cy + 14), cta_text, font=cta_font, fill=(15, 23, 42))

    img.save(thumb_path)
    return thumb_path
