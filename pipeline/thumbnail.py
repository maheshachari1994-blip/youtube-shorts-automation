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
    animation_mode: str = "cinematic",
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    thumb_path = output_dir / "thumbnail.png"

    if animation_mode == "cosmic":
        from .cosmic_animator import (
            _draw_armchair_and_seated_hero,
            _draw_spinning_earth,
            build_deep_space_base,
        )

        img = build_deep_space_base(width, height)
        landscape = width > height
        if landscape:
            earth_cx, earth_cy, earth_r = int(width * 0.72), int(height * 0.56), 240
            _draw_spinning_earth(img, earth_cx, earth_cy, earth_r, 1.2, spin_speed=1.0)
            rgba_draw = ImageDraw.Draw(img, "RGBA")
            _draw_armchair_and_seated_hero(
                rgba_draw, earth_cx, earth_cy - earth_r + 14, 1.2,
                mood="surprised", lean_forward=0.25, scale=0.62, shadow=False,
            )

            draw = ImageDraw.Draw(img)
            draw.rectangle([(24, 24), (width - 24, height - 24)], outline=(56, 189, 248), width=5)

            badge_font = _load_font(38)
            badge_text = badge.upper().strip() or "COSMIC TRUTH"
            bbox = draw.textbbox((0, 0), badge_text, font=badge_font)
            bw = bbox[2] - bbox[0] + 68
            bh = bbox[3] - bbox[1] + 32
            bx, by = 110, 170
            draw.rounded_rectangle([(bx, by), (bx + bw, by + bh)], radius=20, fill=(56, 189, 248))
            draw.text((bx + 34, by + 12), badge_text, font=badge_font, fill=(15, 23, 42))

            title_font = _load_font(94)
            lines = textwrap.wrap(headline.upper(), width=15)[:3]
            curr_y = 295
            for line in lines:
                lb = draw.textbbox((0, 0), line, font=title_font)
                lh = lb[3] - lb[1]
                draw.text((116, curr_y + 6), line, font=title_font, fill=(0, 0, 0))
                draw.text((110, curr_y), line, font=title_font, fill=(250, 204, 21) if "KM/H" in line else (255, 255, 255))
                curr_y += lh + 26

            cta_font = _load_font(38)
            cta_text = "WATCH FULL VIDEO"
            cb = draw.textbbox((0, 0), cta_text, font=cta_font)
            cw = cb[2] - cb[0] + 68
            ch = cb[3] - cb[1] + 32
            cx, cy = 110, height - 220
            draw.rounded_rectangle([(cx, cy), (cx + cw, cy + ch)], radius=20, fill=(250, 204, 21))
            draw.text((cx + 34, cy + 12), cta_text, font=cta_font, fill=(15, 23, 42))
        else:
            _draw_spinning_earth(img, width // 2, 1080, 260, 1.2, spin_speed=1.0)
            rgba_draw = ImageDraw.Draw(img, "RGBA")
            _draw_armchair_and_seated_hero(
                rgba_draw, width // 2, 1080 - 260 + 16, 1.2,
                mood="surprised", lean_forward=0.25, scale=0.68, shadow=False,
            )

            draw = ImageDraw.Draw(img)
            draw.rectangle([(24, 24), (width - 24, height - 24)], outline=(56, 189, 248), width=5)

            badge_font = _load_font(40)
            badge_text = badge.upper().strip() or "COSMIC TRUTH"
            bbox = draw.textbbox((0, 0), badge_text, font=badge_font)
            bw = bbox[2] - bbox[0] + 76
            bh = bbox[3] - bbox[1] + 34
            bx = (width - bw) // 2
            by = 155
            draw.rounded_rectangle([(bx, by), (bx + bw, by + bh)], radius=22, fill=(56, 189, 248))
            draw.text((bx + 38, by + 13), badge_text, font=badge_font, fill=(15, 23, 42))

            title_font = _load_font(86)
            lines = textwrap.wrap(headline.upper(), width=15)[:3]
            curr_y = 285
            for line in lines:
                lb = draw.textbbox((0, 0), line, font=title_font)
                lw = lb[2] - lb[0]
                lh = lb[3] - lb[1]
                tx = (width - lw) // 2
                draw.text((tx + 6, curr_y + 6), line, font=title_font, fill=(0, 0, 0))
                draw.text((tx, curr_y), line, font=title_font, fill=(250, 204, 21) if "KM/H" in line else (255, 255, 255))
                curr_y += lh + 24

            cta_font = _load_font(40)
            cta_text = "WATCH FULL SHORT"
            cb = draw.textbbox((0, 0), cta_text, font=cta_font)
            cw = cb[2] - cb[0] + 70
            ch = cb[3] - cb[1] + 36
            cx = (width - cw) // 2
            cy = height - 220
            draw.rounded_rectangle([(cx, cy), (cx + cw, cy + ch)], radius=20, fill=(250, 204, 21))
            draw.text((cx + 35, cy + 14), cta_text, font=cta_font, fill=(15, 23, 42))

        img.save(thumb_path)
        return thumb_path

    if animation_mode == "cinematic" and not stickman:
        from .cinematic_animator import (
            _draw_ornate_mirror_with_reflection,
            build_moody_room_base,
            draw_shaded_stickman,
        )

        img = build_moody_room_base(width, height)
        draw = ImageDraw.Draw(img)
        draw.rectangle([(24, 24), (width - 24, height - 24)], outline=(251, 191, 36), width=5)

        badge_font = _load_font(42)
        badge_text = badge.upper().strip() or "SHORTS"
        bbox = draw.textbbox((0, 0), badge_text, font=badge_font)
        bw = bbox[2] - bbox[0] + 76
        bh = bbox[3] - bbox[1] + 36
        bx = (width - bw) // 2
        by = 190
        draw.rounded_rectangle([(bx, by), (bx + bw, by + bh)], radius=22, fill=(250, 204, 21))
        draw.text((bx + 38, by + 14), badge_text, font=badge_font, fill=(15, 23, 42))

        title_font = _load_font(90)
        lines = textwrap.wrap(headline.upper(), width=14)[:3]
        curr_y = 330
        for line in lines:
            lb = draw.textbbox((0, 0), line, font=title_font)
            lw = lb[2] - lb[0]
            lh = lb[3] - lb[1]
            tx = (width - lw) // 2
            draw.text((tx + 6, curr_y + 6), line, font=title_font, fill=(0, 0, 0))
            draw.text((tx, curr_y), line, font=title_font, fill=(255, 255, 255))
            curr_y += lh + 26

        mx, my, mw, mh = 560, 620, 360, 505
        _draw_ornate_mirror_with_reflection(
            img, mx, my, mw, mh, 1.0,
            refl_hip_x=mw * 0.48,
            refl_hip_y=mh - 110,
            refl_mood="determined",
            refl_spine=-2,
            refl_head_tilt=-6,
            refl_l_sh=-28, refl_l_el=82,
            refl_r_sh=90, refl_r_el=14,
            refl_l_hip=-14, refl_l_knee=10,
            refl_r_hip=14, refl_r_knee=10,
            refl_aura=175,
        )
        rgba_draw = ImageDraw.Draw(img, "RGBA")
        draw_shaded_stickman(
            rgba_draw,
            hip_x=375,
            hip_y=1140 - 110,
            t=1.0,
            spine_deg=14,
            head_tilt_deg=10,
            l_hip_deg=-14, l_knee_deg=12,
            r_hip_deg=14, r_knee_deg=12,
            l_sh_deg=10, l_el_deg=20,
            r_sh_deg=22, r_el_deg=22,
            mood="sad",
            hand_pose="relaxed",
            scale=1.1,
            facing=1,
            light_dir=1,
            ground_y=1140,
        )

        cta_font = _load_font(40)
        cta_text = "WATCH FULL SHORT"
        cb = draw.textbbox((0, 0), cta_text, font=cta_font)
        cw = cb[2] - cb[0] + 70
        ch = cb[3] - cb[1] + 36
        cx = (width - cw) // 2
        cy = height - 240
        draw.rounded_rectangle([(cx, cy), (cx + cw, cy + ch)], radius=20, fill=(250, 204, 21))
        draw.text((cx + 35, cy + 14), cta_text, font=cta_font, fill=(15, 23, 42))

        img.save(thumb_path)
        return thumb_path

    img = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(img)

    # Rich vibrant cartoon sky gradient
    c1 = (14, 116, 144) if animation_mode == "cartoon" else (15, 23, 42)
    c2 = (88, 28, 135)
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

    show_hero = stickman or animation_mode == "cartoon"

    # Main bold wrapped headline
    title_font = _load_font(96)
    lines = textwrap.wrap(headline.upper(), width=14)[:4]
    line_heights = []
    for line in lines:
        lb = draw.textbbox((0, 0), line, font=title_font)
        line_heights.append(lb[3] - lb[1])

    total_text_h = sum(line_heights) + max(0, len(lines) - 1) * 32
    curr_y = 540 if show_hero else (height - total_text_h) // 2 + 20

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

    if show_hero:
        rgba_draw = ImageDraw.Draw(img, "RGBA")
        # Draw glowing sun/goal orb and steps
        orb_cx, orb_cy = width - 220, div_y + 140
        for r, col in [(92, (253, 224, 71, 60)), (62, (250, 204, 21, 255))]:
            rgba_draw.ellipse([(orb_cx - r, orb_cy - r), (orb_cx + r, orb_cy + r)], fill=col, outline=(15, 23, 42, 255) if r == 62 else None, width=5)

        steps = [
            (180, div_y + 470, 400, div_y + 520),
            (380, div_y + 380, 620, div_y + 430),
            (580, div_y + 290, 840, div_y + 340),
        ]
        if animation_mode == "cartoon":
            for idx, (x1, y1, x2, y2) in enumerate(steps):
                rgba_draw.rounded_rectangle([(x1, y1 + 12), (x2, y2)], radius=12, fill=(100, 116, 139, 255), outline=(15, 23, 42, 255), width=5)
                cap_col = (250, 204, 21, 255) if idx == 2 else (34, 197, 94, 255)
                rgba_draw.rounded_rectangle([(x1 - 3, y1), (x2 + 3, y1 + 20)], radius=10, fill=cap_col, outline=(15, 23, 42, 255), width=4)

            from .cartoon_animator import draw_cartoon_hero
            draw_cartoon_hero(
                rgba_draw,
                hip_x=500,
                hip_y=div_y + 280,
                t=1.2,
                spine_deg=0,
                head_tilt_deg=-8,
                l_hip_deg=-22,
                l_knee_deg=8,
                r_hip_deg=22,
                r_knee_deg=8,
                l_sh_deg=-102,
                l_el_deg=-38,
                r_sh_deg=102,
                r_el_deg=38,
                mood="happy",
                scale=0.95,
                ground_y=div_y + 382,
                cape_speed=2.4,
            )
        else:
            for idx, (x1, y1, x2, y2) in enumerate(steps):
                col = (250, 204, 21, 255) if idx == 2 else (56, 189, 248, 255)
                rgba_draw.rounded_rectangle([(x1, y1), (x2, y2)], radius=10, fill=col)

            from .stickman_animator import draw_articulated_stickman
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
