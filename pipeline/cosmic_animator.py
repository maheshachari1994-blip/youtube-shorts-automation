import math
from typing import Dict, List, Optional, Tuple
from PIL import Image, ImageDraw, ImageFont

import config
from .cinematic_animator import INK, clamp, draw_shaded_stickman, lerp, smoothstep


def build_cozy_room_base(w: int, h: int) -> Image.Image:
    """Pre-renders the warm dimly-lit room with starry night window & floor lamp glow."""
    img = Image.new("RGB", (w, h), (10, 10, 16))
    draw = ImageDraw.Draw(img, "RGBA")

    floor_y = 1140
    # Warm dark wall gradient
    for y in range(0, floor_y, 12):
        ratio = y / float(floor_y)
        r = int(12 + 24 * (ratio ** 1.5))
        g = int(12 + 16 * (ratio ** 1.5))
        b = int(20 + 10 * (ratio ** 1.5))
        draw.rectangle([(0, y), (w, y + 12)], fill=(r, g, b, 255))

    # Night window on left wall showing deep starry sky
    wx, wy, ww, wh = 120, 420, 290, 400
    draw.rounded_rectangle([(wx - 16, wy - 16), (wx + ww + 16, wy + wh + 16)], radius=10, fill=(45, 26, 14, 255), outline=(18, 10, 6, 255), width=4)
    draw.rectangle([(wx, wy), (wx + ww, wy + wh)], fill=(12, 18, 42, 255))
    for i in range(22):
        sx = wx + 18 + (i * 53) % (ww - 36)
        sy = wy + 18 + (i * 79) % (wh - 36)
        sr = 1 + (i % 3)
        draw.ellipse([(sx - sr, sy - sr), (sx + sr, sy + sr)], fill=(226, 232, 240, 210))
    # Crescent moon inside window
    draw.ellipse([(wx + 185, wy + 55), (wx + 245, wy + 115)], fill=(254, 240, 138, 230))
    draw.ellipse([(wx + 202, wy + 48), (wx + 262, wy + 108)], fill=(12, 18, 42, 255))
    # Window crossbars
    draw.line([(wx + ww // 2, wy), (wx + ww // 2, wy + wh)], fill=(45, 26, 14, 255), width=10)
    draw.line([(wx, wy + wh // 2), (wx + ww, wy + wh // 2)], fill=(45, 26, 14, 255), width=10)

    # Warm floor lamp on right casting amber pool
    lx, ly_top = 805, 595
    draw.line([(lx, ly_top + 60), (lx, floor_y + 10)], fill=(42, 28, 18, 255), width=12)
    draw.ellipse([(lx - 55, floor_y), (lx + 55, floor_y + 22)], fill=(42, 28, 18, 255))
    # Warm light cone from lamp
    draw.polygon(
        [(lx - 55, ly_top + 70), (lx + 55, ly_top + 70), (lx + 240, floor_y + 40), (lx - 420, floor_y + 40)],
        fill=(251, 191, 36, 42),
    )
    draw.polygon(
        [(lx - 50, ly_top), (lx + 50, ly_top), (lx + 85, ly_top + 75), (lx - 85, ly_top + 75)],
        fill=(253, 224, 71, 235),
        outline=(120, 53, 15, 255),
        width=4,
    )

    # Wooden floor
    for y in range(floor_y, h, 8):
        ratio = (y - floor_y) / float(h - floor_y)
        r = int(64 - 44 * (ratio ** 0.85))
        g = int(32 - 22 * (ratio ** 0.85))
        b = int(14 - 10 * (ratio ** 0.85))
        draw.rectangle([(0, y), (w, y + 8)], fill=(r, g, b, 255))

    spot_cx = 560
    for rx, ry, a in [(390, 125, 28), (260, 88, 40)]:
        draw.ellipse([(spot_cx - rx, floor_y + 35 - ry), (spot_cx + rx, floor_y + 35 + ry)], fill=(217, 119, 32, a))

    vp_x = int(w * 0.50)
    for i in range(-8, 9):
        bx = int(w * 0.5 + i * 165)
        tx = int(vp_x + (bx - vp_x) * 0.38)
        draw.line([(tx, floor_y), (bx, h)], fill=(28, 12, 5, 130), width=4)

    draw.rectangle([(0, floor_y - 14), (w, floor_y + 4)], fill=(38, 22, 14, 255))
    return img


def build_deep_space_base(w: int, h: int) -> Image.Image:
    """Pre-renders deep space indigo/violet nebula backdrop + static distant stars."""
    img = Image.new("RGB", (w, h), (4, 7, 18))
    draw = ImageDraw.Draw(img, "RGBA")

    for y in range(0, h, 16):
        ratio = y / float(h)
        r = int(4 + 14 * math.sin(ratio * math.pi))
        g = int(7 + 12 * math.sin(ratio * math.pi))
        b = int(18 + 32 * math.sin(ratio * math.pi))
        draw.rectangle([(0, y), (w, y + 16)], fill=(r, g, b, 255))

    # Soft cosmic nebula clouds
    for nx, ny, nr, col in [
        (260, 520, 380, (59, 130, 246, 22)),
        (780, 880, 420, (139, 92, 246, 24)),
        (460, 1280, 340, (14, 165, 233, 18)),
    ]:
        for mult, a_m in [(1.0, 0.45), (0.65, 0.8), (0.35, 1.0)]:
            rr = int(nr * mult)
            draw.ellipse([(nx - rr, ny - rr), (nx + rr, ny + rr)], fill=(col[0], col[1], col[2], int(col[3] * a_m)))

    # Crisp static background starfield
    for i in range(95):
        sx = (i * 197 + 41) % w
        sy = (i * 313 + 73) % h
        sr = 1 + (i % 3)
        alpha = 110 + (i * 29) % 135
        draw.ellipse([(sx - sr, sy - sr), (sx + sr, sy + sr)], fill=(226, 232, 240, alpha))

    return img


def _draw_armchair_and_seated_hero(
    draw: ImageDraw.ImageDraw,
    cx: float,
    floor_y: float,
    t: float,
    mood: str = "calm",
    lean_forward: float = 0.0,
    scale: float = 1.0,
    shadow: bool = True,
) -> None:
    """Draws a cozy shaded armchair with our 3D-shaded stickman seated inside."""
    s = scale
    if shadow:
        draw.ellipse([(cx - 125 * s, floor_y - 16 * s), (cx + 125 * s, floor_y + 18 * s)], fill=(8, 4, 2, 165))

    chair_dark = (92, 34, 16, 255)
    chair_mid = (146, 54, 24, 255)
    chair_hi = (194, 78, 34, 255)

    # Chair legs
    draw.rectangle([(cx - 88 * s, floor_y - 36 * s), (cx - 70 * s, floor_y)], fill=(42, 22, 12, 255), outline=INK, width=3)
    draw.rectangle([(cx + 68 * s, floor_y - 36 * s), (cx + 86 * s, floor_y)], fill=(42, 22, 12, 255), outline=INK, width=3)

    # Chair backrest (behind stickman)
    draw.rounded_rectangle(
        [(cx - 102 * s, floor_y - 235 * s), (cx + 22 * s, floor_y - 72 * s)],
        radius=int(26 * s),
        fill=chair_dark,
        outline=INK,
        width=max(2, int(4 * s)),
    )
    draw.rounded_rectangle(
        [(cx - 90 * s, floor_y - 222 * s), (cx + 10 * s, floor_y - 84 * s)],
        radius=int(20 * s),
        fill=chair_mid,
    )

    # Seated shaded stickman inside chair
    breath = math.sin(t * 2.3) * 2.5 * s
    hip_x = cx - 22 * s + lean_forward * 14 * s
    hip_y = floor_y - 96 * s + breath * 0.4
    draw_shaded_stickman(
        draw,
        hip_x=hip_x,
        hip_y=hip_y,
        t=t,
        spine_deg=-8 + lean_forward * 22,
        head_tilt_deg=-4 + lean_forward * 8,
        l_hip_deg=82,
        l_knee_deg=86,
        r_hip_deg=88,
        r_knee_deg=88,
        l_sh_deg=18 + lean_forward * 20,
        l_el_deg=55,
        r_sh_deg=26 + lean_forward * 25,
        r_el_deg=58,
        mood=mood,
        hand_pose="relaxed",
        scale=1.05 * s,
        facing=1,
        light_dir=1,
        ground_y=None,
    )

    # Seat cushion & front armrest overlapping hips cleanly
    draw.rounded_rectangle(
        [(cx - 92 * s, floor_y - 98 * s), (cx + 96 * s, floor_y - 32 * s)],
        radius=int(18 * s),
        fill=chair_mid,
        outline=INK,
        width=max(2, int(4 * s)),
    )
    draw.rounded_rectangle(
        [(cx - 102 * s, floor_y - 135 * s), (cx + 38 * s, floor_y - 68 * s)],
        radius=int(22 * s),
        fill=chair_hi,
        outline=INK,
        width=max(2, int(4 * s)),
    )


def _draw_telemetry_badge(
    draw: ImageDraw.ImageDraw,
    w: int,
    y: int,
    speed_text: str,
    label_text: str,
    font_big: ImageFont.FreeTypeFont,
    font_sm: ImageFont.FreeTypeFont,
    accent: Tuple[int, int, int] = (56, 189, 248),
) -> None:
    tb1 = draw.textbbox((0, 0), speed_text, font=font_big)
    tb2 = draw.textbbox((0, 0), label_text, font=font_sm)
    bw = max(tb1[2] - tb1[0], tb2[2] - tb2[0]) + 84
    bh = (tb1[3] - tb1[1]) + (tb2[3] - tb2[1]) + 44
    bx = (w - bw) // 2
    draw.rounded_rectangle(
        [(bx, y), (bx + bw, y + bh)],
        radius=22,
        fill=(10, 15, 32, 205),
        outline=(accent[0], accent[1], accent[2], 220),
        width=3,
    )
    s_w = tb1[2] - tb1[0]
    l_w = tb2[2] - tb2[0]
    draw.text(((w - s_w) // 2, y + 14), speed_text, font=font_big, fill=(accent[0], accent[1], accent[2], 255))
    draw.text(((w - l_w) // 2, y + (tb1[3] - tb1[1]) + 24), label_text, font=font_sm, fill=(226, 232, 240, 235))


def _draw_spinning_earth(frame: Image.Image, cx: int, cy: int, r: int, t: float, spin_speed: float = 1.0) -> None:
    """Draws a crisp 3D-shaded rotating Earth using an RGB sphere buffer."""
    draw = ImageDraw.Draw(frame, "RGBA")
    # Atmospheric glow halo
    for gr, a in [(r + 42, 32), (r + 22, 65)]:
        draw.ellipse([(cx - gr, cy - gr), (cx + gr, cy + gr)], fill=(56, 189, 248, a))

    size = r * 2
    globe = Image.new("RGB", (size, size), (14, 116, 204))
    gd = ImageDraw.Draw(globe, "RGBA")

    # Scrolling stylized continents across globe surface
    scroll = (t * 75 * spin_speed) % (size * 2)
    continents = [
        (0.18, 0.34, 0.16, 0.13),
        (0.45, 0.25, 0.22, 0.15),
        (0.60, 0.56, 0.18, 0.18),
        (0.90, 0.38, 0.20, 0.16),
        (1.25, 0.62, 0.24, 0.14),
    ]
    for ox, oy, rx_f, ry_f in continents:
        for shift in (0, -size * 2, size * 2):
            px = ox * size * 2 - scroll + shift
            py = oy * size
            rx, ry = rx_f * size, ry_f * size
            gd.ellipse([(px - rx, py - ry), (px + rx, py + ry)], fill=(34, 197, 94, 240))
            gd.ellipse([(px - rx * 0.5, py - ry * 0.5), (px + rx * 0.5, py + ry * 0.5)], fill=(74, 222, 128, 190))

    # Drifting white cloud streaks
    c_scroll = (t * 98 * spin_speed) % (size * 2)
    for idx in range(5):
        for shift in (0, -size * 2):
            px = ((idx * 185) - c_scroll + shift)
            py = 45 + idx * (size // 6)
            gd.rounded_rectangle([(px, py), (px + 135, py + 24)], radius=12, fill=(255, 255, 255, 165))

    # 3D night-side shadow crescent on bottom-right
    gd.ellipse([(r * 0.55, r * 0.35), (size + r * 0.9, size + r * 0.9)], fill=(5, 12, 32, 145))

    # Circular mask to clip cleanly
    mask = Image.new("L", (size, size), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse([(0, 0), (size - 1, size - 1)], fill=255)

    frame.paste(globe, (cx - r, cy - r), mask)
    draw.ellipse([(cx - r, cy - r), (cx + r, cy + r)], outline=(125, 211, 252, 220), width=5)


def _draw_blazing_sun(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, t: float) -> None:
    pulse = 1.0 + 0.05 * math.sin(t * 3.5)
    for mult, a, col in [
        (2.1 * pulse, 28, (249, 115, 22)),
        (1.55 * pulse, 58, (251, 191, 36)),
        (1.22, 140, (253, 224, 71)),
    ]:
        rr = int(r * mult)
        draw.ellipse([(cx - rr, cy - rr), (cx + rr, cy + rr)], fill=(col[0], col[1], col[2], a))
    # Rotating sun rays
    for i in range(12):
        ang = t * 0.55 + i * (2 * math.pi / 12)
        r1, r2 = r * 1.08, r * (1.75 + 0.15 * math.sin(t * 4 + i))
        draw.line(
            [(cx + math.cos(ang) * r1, cy + math.sin(ang) * r1),
             (cx + math.cos(ang) * r2, cy + math.sin(ang) * r2)],
            fill=(253, 224, 71, 150),
            width=7,
        )
    draw.ellipse([(cx - r, cy - r), (cx + r, cy + r)], fill=(254, 240, 138, 255), outline=(249, 115, 22, 255), width=5)


def render_cosmic_scene(
    frame: Image.Image,
    room_base: Image.Image,
    space_base: Image.Image,
    t: float,
    duration: float,
    beats: List[dict],
    hud_font_big: ImageFont.FreeTypeFont,
    hud_font_sm: ImageFont.FreeTypeFont,
) -> ImageDraw.ImageDraw:
    """Renders 100% narration-synced scenes for the Cosmic Time & Space story."""
    w, h = frame.size

    # Determine active beat & normalized local progress
    active_tag = beats[-1]["tag"] if beats else "closing_final"
    local_p = 1.0
    for idx, b in enumerate(beats):
        seg_end = beats[idx + 1]["start"] if idx + 1 < len(beats) else duration
        if b["start"] <= t < seg_end:
            active_tag = b["tag"]
            local_p = clamp((t - b["start"]) / max(0.2, seg_end - b["start"]))
            break

    # ------------------------------------------------------------------
    # SCENE 1 & 2: Cozy Room Sitting in Chair (room_relax / room_twist)
    # ------------------------------------------------------------------
    if active_tag in ("room_relax", "room_twist"):
        frame.paste(room_base, (0, 0))
        draw = ImageDraw.Draw(frame, "RGBA")
        # Gentle dust motes in lamp beam
        for i in range(12):
            dx = 420 + (i * 43 + math.sin(t * 0.8 + i) * 24) % 440
            dy = 640 + ((i * 61 - t * 18) % 480)
            draw.ellipse([(dx - 2, dy - 2), (dx + 2, dy + 2)], fill=(253, 224, 71, 120))

        if active_tag == "room_relax":
            _draw_armchair_and_seated_hero(draw, 500, 1140, t, mood="calm", lean_forward=0.0, scale=1.08)
        else:
            lean = smoothstep(min(1.0, local_p * 1.8))
            _draw_armchair_and_seated_hero(draw, 500, 1140, t, mood="surprised", lean_forward=lean, scale=1.08)
        return draw

    # All remaining scenes live in the vast animated cosmos / twilight world!
    frame.paste(space_base, (0, 0))
    draw = ImageDraw.Draw(frame, "RGBA")

    # Twinkling ambient star pulses
    for i in range(28):
        sx = (i * 173 + 29) % w
        sy = (i * 251 + 47) % (h - 320)
        tw = 0.5 + 0.5 * math.sin(t * 3.5 + i * 1.3)
        sr = 2 + (i % 3)
        draw.ellipse([(sx - sr, sy - sr), (sx + sr, sy + sr)], fill=(255, 255, 255, int(190 * tw)))

    # ------------------------------------------------------------------
    # SCENE 3: Wind, Rivers & Moving Planets (nature_motion)
    # ------------------------------------------------------------------
    if active_tag == "nature_motion":
        # Drifting ringed planet & glowing moon
        px = int(lerp(240, 310, local_p))
        draw.ellipse([(px - 54, 380 - 54), (px + 54, 380 + 54)], fill=(168, 85, 247, 235), outline=INK, width=4)
        draw.arc([(px - 98, 380 - 22), (px + 98, 380 + 22)], -15, 195, fill=(253, 224, 71, 210), width=6)

        # Rolling twilight silhouettes
        draw.polygon([(0, 1150), (0, 880), (320, 790), (680, 910), (1080, 770), (1080, 1150)], fill=(17, 24, 52, 245))

        # Flowing wind ribbons
        for row in range(3):
            y_base = 490 + row * 120
            pts = []
            for x in range(-40, w + 80, 60):
                wy = y_base + math.sin((x - t * 380) * 0.012 + row) * 26
                pts.append((x, wy))
            draw.line(pts, fill=(186, 230, 253, 130), width=6)

        # Shimmering river waves
        draw.rectangle([(0, 1020), (w, h)], fill=(12, 74, 110, 230))
        for row in range(5):
            ry = 1055 + row * 68
            pts = []
            for x in range(0, w + 60, 45):
                wy = ry + math.sin((x - t * 240) * 0.02 + row * 1.4) * 14
                pts.append((x, wy))
            draw.line(pts, fill=(56, 189, 248, 175), width=5)

    # ------------------------------------------------------------------
    # SCENE 4: Spinning Earth 1,600 km/h + Hero Riding on Top (earth_spin)
    # ------------------------------------------------------------------
    elif active_tag == "earth_spin":
        cx, cy, r = w // 2, 850, 265
        _draw_spinning_earth(frame, cx, cy, r, t, spin_speed=1.3)

        # Curved rotation arrows around equator
        draw.arc([(cx - r - 48, cy - 95), (cx + r + 48, cy + 95)], 15, 165, fill=(250, 204, 21, 215), width=6)

        # Tiny cozy hero in chair riding on top of spinning Earth!
        _draw_armchair_and_seated_hero(draw, cx, cy - r + 14, t, mood="surprised", lean_forward=0.3, scale=0.45, shadow=False)

        _draw_telemetry_badge(draw, w, 175, "1,600 km/h", "ಭೂಮಿಯ ತಿರುಗುವಿಕೆ", hud_font_big, hud_font_sm, accent=(56, 189, 248))

    # ------------------------------------------------------------------
    # SCENE 5: Earth Orbiting the Blazing Sun 1,07,000 km/h (earth_orbit)
    # ------------------------------------------------------------------
    elif active_tag == "earth_orbit":
        cx, cy = w // 2, 810
        rx, ry = 415, 215

        # Tilted elliptical orbit path
        draw.ellipse([(cx - rx, cy - ry), (cx + rx, cy + ry)], outline=(56, 189, 248, 110), width=4)

        _draw_blazing_sun(draw, cx, cy, 115, t)

        # Orbiting Earth + glowing trail
        ang = t * 1.45
        for k in range(12, 0, -1):
            ta = ang - k * 0.08
            tx = cx + math.cos(ta) * rx
            ty = cy + math.sin(ta) * ry
            tr = max(4, 26 - k * 2)
            draw.ellipse([(tx - tr, ty - tr), (tx + tr, ty + tr)], fill=(56, 189, 248, max(20, 170 - k * 13)))

        ex = int(cx + math.cos(ang) * rx)
        ey = int(cy + math.sin(ang) * ry)
        _draw_spinning_earth(frame, ex, ey, 46, t, spin_speed=1.8)

        _draw_telemetry_badge(draw, w, 175, "1,07,000 km/h", "ಸೂರ್ಯನ ಸುತ್ತ ಪರಿಭ್ರಮಣೆ", hud_font_big, hud_font_sm, accent=(250, 204, 21))

    # ------------------------------------------------------------------
    # SCENE 6: Solar System Flying Through Spiral Milky Way (galaxy_flight)
    # ------------------------------------------------------------------
    elif active_tag == "galaxy_flight":
        cx, cy = w // 2, 810
        # Glowing galactic core
        for gr, a, col in [(260, 22, (139, 92, 246)), (155, 52, (250, 204, 21)), (70, 205, (255, 255, 255))]:
            draw.ellipse([(cx - gr, cy - gr * 0.62), (cx + gr, cy + gr * 0.62)], fill=(col[0], col[1], col[2], a))

        # 4 rich rotating logarithmic spiral arms
        rot = t * 0.55
        for arm in range(4):
            base_a = rot + arm * (math.pi / 2.0)
            for step in range(1, 52):
                dist = step * 8.4
                ang = base_a + step * 0.14
                px = cx + math.cos(ang) * dist * 1.18
                py = cy + math.sin(ang) * dist * 0.60
                pr = max(2, int(9 - step * 0.13))
                col = (56, 189, 248) if (arm % 2 == 0) else (250, 204, 21)
                alpha = max(35, 240 - step * 3)
                draw.ellipse([(px - pr, py - pr), (px + pr, py + pr)], fill=(col[0], col[1], col[2], alpha))

        # Solar system dot + glow traveling fast along outer arm
        sol_a = rot + 1.2 + local_p * 0.8
        sx = cx + math.cos(sol_a) * 330
        sy = cy + math.sin(sol_a) * 170
        draw.ellipse([(sx - 24, sy - 24), (sx + 24, sy + 24)], fill=(253, 224, 71, 90))
        draw.ellipse([(sx - 10, sy - 10), (sx + 10, sy + 10)], fill=(253, 224, 71, 255))

        _draw_telemetry_badge(draw, w, 175, "8,00,000 km/h", "ಗ್ಯಾಲಕ್ಸಿ ಪಯಣ", hud_font_big, hud_font_sm, accent=(192, 132, 252))

    # ------------------------------------------------------------------
    # SCENE 7: Sitting Still in Chair While Cosmos Flies Past! (chair_cosmos)
    # ------------------------------------------------------------------
    elif active_tag == "chair_cosmos":
        # Warp-speed star streaks flying past behind stationary chair!
        for i in range(44):
            ang = (i * 0.37) % (2 * math.pi)
            speed = 550 + (i % 5) * 180
            dist = (t * speed + i * 95) % 880
            x1 = w // 2 + math.cos(ang) * dist
            y1 = 760 + math.sin(ang) * dist * 1.25
            x2 = w // 2 + math.cos(ang) * (dist + 65)
            y2 = 760 + math.sin(ang) * (dist + 65) * 1.25
            alpha = int(min(240, dist * 0.45))
            col = (56, 189, 248) if (i % 3 == 0) else (255, 255, 255)
            draw.line([(x1, y1), (x2, y2)], fill=(col[0], col[1], col[2], alpha), width=3 + (i % 2))

        # Soft warm bubble around chair in space
        for br, a in [(225, 34), (165, 52)]:
            draw.ellipse([(540 - br, 790 - br), (540 + br, 790 + br)], fill=(251, 191, 36, a))

        _draw_armchair_and_seated_hero(draw, 540, 960, t, mood="surprised", lean_forward=0.15, scale=1.02, shadow=False)

    # ------------------------------------------------------------------
    # SCENE 8: Looking Up at Star in Night Sky (star_look)
    # ------------------------------------------------------------------
    elif active_tag == "star_look":
        # Radiant distant star high in sky
        sx, sy = 770, 340
        pulse = 1.0 + 0.15 * math.sin(t * 4.0)
        for rr, a in [(75 * pulse, 45), (38 * pulse, 110), (14, 255)]:
            draw.ellipse([(sx - rr, sy - rr), (sx + rr, sy + rr)], fill=(254, 240, 138, a))
        draw.line([(sx - 44 * pulse, sy), (sx + 44 * pulse, sy)], fill=(255, 255, 255, 220), width=4)
        draw.line([(sx, sy - 44 * pulse), (sx, sy + 44 * pulse)], fill=(255, 255, 255, 220), width=4)

        # Quiet moonlit hill
        ground_y = 1140
        draw.polygon([(0, h), (0, ground_y + 20), (380, ground_y - 30), (760, ground_y + 10), (w, ground_y - 20), (w, h)], fill=(15, 23, 42, 250))

        draw_shaded_stickman(
            draw, 350, ground_y - 115, t,
            spine_deg=-6,
            head_tilt_deg=-34,
            l_hip_deg=-12, l_knee_deg=10,
            r_hip_deg=12, r_knee_deg=10,
            l_sh_deg=-16, l_el_deg=24,
            r_sh_deg=18, r_el_deg=24,
            mood="calm",
            scale=1.1,
            facing=1,
            light_dir=1,
            ground_y=ground_y - 8,
        )

    # ------------------------------------------------------------------
    # SCENE 9: Starlight Photon Beam Traveling Across Deep Space (starlight_travel)
    # ------------------------------------------------------------------
    elif active_tag == "starlight_travel":
        star_x, star_y = 850, 360
        earth_x, earth_y = 210, 1080

        # Tiny Earth waiting on bottom-left
        _draw_spinning_earth(frame, earth_x, earth_y, 72, t, spin_speed=1.0)

        # Radiant distant star on top-right
        pulse = 1.0 + 0.12 * math.sin(t * 4.5)
        for rr, a in [(90 * pulse, 45), (45 * pulse, 120), (18, 255)]:
            draw.ellipse([(star_x - rr, star_y - rr), (star_x + rr, star_y + rr)], fill=(253, 224, 71, a))

        # Luminous light beam & traveling golden photon pulse!
        beam_p = smoothstep(local_p)
        cur_x = lerp(star_x, earth_x, beam_p)
        cur_y = lerp(star_y, earth_y, beam_p)

        draw.line([(star_x, star_y), (cur_x, cur_y)], fill=(253, 224, 71, 145), width=8)
        draw.line([(star_x, star_y), (cur_x, cur_y)], fill=(255, 255, 255, 220), width=3)

        # Glowing photon head + ripple rings along the journey
        for rr, a in [(44, 75), (24, 180), (12, 255)]:
            draw.ellipse([(cur_x - rr, cur_y - rr), (cur_x + rr, cur_y + rr)], fill=(254, 240, 138, a))

    # ------------------------------------------------------------------
    # SCENE 10: Ghostly Memory of Vanished Star (star_memory)
    # ------------------------------------------------------------------
    elif active_tag == "star_memory":
        sx, sy = 760, 350
        fade = 1.0 - smoothstep(local_p)
        # Star dissolves into hollow ghostly memory rings
        for k in range(3):
            rr = 26 + k * 24 + local_p * 35
            draw.ellipse([(sx - rr, sy - rr), (sx + rr, sy + rr)], outline=(253, 224, 71, int(190 * (1.0 - k * 0.25) * (0.35 + 0.65 * fade))), width=3)
        if fade > 0.08:
            rr = 16 * fade
            draw.ellipse([(sx - rr, sy - rr), (sx + rr, sy + rr)], fill=(254, 240, 138, int(255 * fade)))

        # Faint lingering ray reaching viewer
        draw.line([(sx, sy), (360, 920)], fill=(253, 224, 71, 45), width=18)

        ground_y = 1140
        draw.polygon([(0, h), (0, ground_y + 20), (380, ground_y - 30), (760, ground_y + 10), (w, ground_y - 20), (w, h)], fill=(15, 23, 42, 250))

        draw_shaded_stickman(
            draw, 350, ground_y - 115, t,
            spine_deg=-2,
            head_tilt_deg=-28,
            l_hip_deg=-12, l_knee_deg=10,
            r_hip_deg=12, r_knee_deg=10,
            l_sh_deg=-14, l_el_deg=24,
            r_sh_deg=16, r_el_deg=24,
            mood="sad",
            scale=1.1,
            facing=1,
            light_dir=1,
            ground_y=ground_y - 8,
        )

    # ------------------------------------------------------------------
    # SCENE 11: Holding Old Memory Orbs (life_memories)
    # ------------------------------------------------------------------
    elif active_tag == "life_memories":
        ground_y = 1140
        draw.rectangle([(0, ground_y), (w, h)], fill=(15, 23, 42, 245))
        draw.line([(0, ground_y), (w, ground_y)], fill=(139, 92, 246, 150), width=4)

        bob = math.sin(t * 2.5) * 3
        draw_shaded_stickman(
            draw, 490, ground_y - 82 + bob, t,
            spine_deg=18,
            head_tilt_deg=20,
            l_hip_deg=-42, l_knee_deg=85,
            r_hip_deg=44, r_knee_deg=80,
            l_sh_deg=34, l_el_deg=48,
            r_sh_deg=44, r_el_deg=48,
            mood="sad",
            hand_pose="relaxed",
            scale=1.1,
            facing=1,
            light_dir=1,
            ground_y=ground_y,
        )

        # Floating fragile memory orbs pulsing gently around hands
        orb_cols = [(244, 114, 182), (56, 189, 248), (251, 191, 36), (167, 139, 250)]
        for i, col in enumerate(orb_cols):
            ox = 575 + math.sin(t * 1.4 + i * 1.6) * 75
            oy = 945 - i * 42 + math.cos(t * 1.8 + i * 1.3) * 20
            orad = 18 + (i % 2) * 6
            draw.ellipse([(ox - orad * 1.7, oy - orad * 1.7), (ox + orad * 1.7, oy + orad * 1.7)], fill=(col[0], col[1], col[2], 50))
            draw.ellipse([(ox - orad, oy - orad), (ox + orad, oy + orad)], fill=(col[0], col[1], col[2], 195), outline=(255, 255, 255, 180), width=2)

    # ------------------------------------------------------------------
    # SCENE 12: Luminous River of Time Carrying Us Forward (cosmic_river)
    # ------------------------------------------------------------------
    elif active_tag == "cosmic_river":
        # Flowing golden-cyan starry river across the screen
        for lane in range(7):
            y_base = 920 + lane * 48
            pts = []
            for x in range(-40, w + 80, 50):
                wy = y_base + math.sin((x - t * 290) * 0.011 + lane * 0.8) * 32 - (x / float(w)) * 120
                pts.append((x, wy))
            col = (250, 204, 21) if (lane % 2 == 0) else (56, 189, 248)
            draw.line(pts, fill=(col[0], col[1], col[2], 165), width=8 if lane == 3 else 5)

        # Glowing stream particles drifting forward
        for i in range(26):
            px = int((t * 360 + i * 75) % (w + 80)) - 40
            py = 900 + ((i * 53) % 260) + math.sin((px - t * 290) * 0.011) * 28 - (px / float(w)) * 120
            draw.ellipse([(px - 5, py - 5), (px + 5, py + 5)], fill=(254, 240, 138, 220))

        # Hero smoothly lifted & walking forward along the cosmic current
        hero_x = lerp(340, 620, smoothstep(local_p))
        wave_y = math.sin((hero_x - t * 290) * 0.011) * 22 - (hero_x / float(w)) * 120
        ground_cur = 1040 + wave_y
        cyc = t * 6.0
        stride = math.sin(cyc)
        draw_shaded_stickman(
            draw, hero_x, ground_cur - 110, t,
            spine_deg=10,
            head_tilt_deg=-6,
            l_hip_deg=stride * 26, l_knee_deg=max(10, -stride * 28 + 18),
            r_hip_deg=-stride * 26, r_knee_deg=max(10, stride * 28 + 18),
            l_sh_deg=-stride * 22, l_el_deg=35,
            r_sh_deg=stride * 22, r_el_deg=35,
            mood="determined",
            scale=1.1,
            facing=1,
            light_dir=1,
            ground_y=ground_cur,
            aura_alpha=95,
        )

    # ------------------------------------------------------------------
    # SCENE 13 & 14: Cosmic Dawn & Running Forward Into the Stream!
    # ------------------------------------------------------------------
    else:
        dawn_p = 0.45 if active_tag == "closing_punch" else lerp(0.45, 1.0, smoothstep(local_p))
        # Warm golden cosmic horizon rising
        sun_cx, sun_cy = w // 2, int(lerp(960, 740, dawn_p))
        for rr, a in [(460, int(45 * dawn_p)), (300, int(75 * dawn_p)), (160, int(145 * dawn_p))]:
            draw.ellipse([(sun_cx - rr, sun_cy - rr), (sun_cx + rr, sun_cy + rr)], fill=(251, 191, 36, a))

        # Luminous cosmic current road
        floor_y = 1120
        draw.rectangle([(0, floor_y), (w, h)], fill=(12, 18, 38, 245))
        for lane in range(4):
            y_b = floor_y + lane * 26
            pts = [(x, y_b + math.sin((x - t * 440) * 0.015 + lane) * 12) for x in range(0, w + 60, 50)]
            col = (250, 204, 21) if lane % 2 == 0 else (56, 189, 248)
            draw.line(pts, fill=(col[0], col[1], col[2], 175), width=5)

        if active_tag == "closing_punch":
            # Standing tall facing light, clenching fist with quiet resolve
            draw_shaded_stickman(
                draw, 540, floor_y - 114 - math.sin(t * 2.8) * 2, t,
                spine_deg=-2,
                head_tilt_deg=-10,
                l_hip_deg=-14, l_knee_deg=10,
                r_hip_deg=14, r_knee_deg=10,
                l_sh_deg=-22, l_el_deg=60,
                r_sh_deg=35, r_el_deg=72,
                mood="determined",
                hand_pose="fist",
                scale=1.15,
                facing=1,
                light_dir=1,
                ground_y=floor_y,
                aura_alpha=125,
            )
        else:
            # Powerful forward run into the radiant stream of cosmos!
            cyc = t * 11.5
            stride = math.sin(cyc)
            bob = abs(math.cos(cyc)) * 14
            hero_x = lerp(420, 680, smoothstep(local_p))
            for k in range(8):
                lx = int((w - ((t * 1100 + k * 190) % (w + 260))))
                ly = 620 + k * 65
                draw.line([(lx, ly), (lx + 110, ly)], fill=(253, 224, 71, 130), width=4)

            draw_shaded_stickman(
                draw, hero_x, floor_y - 112 - bob, t,
                spine_deg=22,
                head_tilt_deg=-8,
                l_hip_deg=stride * 48, l_knee_deg=max(12, -stride * 58 + 38),
                r_hip_deg=-stride * 48, r_knee_deg=max(12, stride * 58 + 38),
                l_sh_deg=-stride * 46, l_el_deg=80,
                r_sh_deg=stride * 46, r_el_deg=80,
                mood="happy",
                hand_pose="fist",
                scale=1.15,
                facing=1,
                light_dir=1,
                ground_y=floor_y,
                aura_alpha=165,
            )

    return draw
