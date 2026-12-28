import math
from typing import List, Tuple
from PIL import Image, ImageDraw


INK = (15, 23, 42, 255)


def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else (hi if v > hi else v)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * clamp(t)


def lerp_color(c1: Tuple[int, ...], c2: Tuple[int, ...], t: float) -> Tuple[int, ...]:
    t = clamp(t)
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(len(c1)))


def smoothstep(t: float) -> float:
    t = clamp(t)
    return t * t * (3.0 - 2.0 * t)


def _limb_endpoint(x: float, y: float, angle_deg: float, length: float) -> Tuple[float, float]:
    """0 deg = straight down (+y), +deg = forward (+x), -deg = backward (-x)."""
    rad = math.radians(angle_deg)
    return x + math.sin(rad) * length, y + math.cos(rad) * length


def _up_endpoint(x: float, y: float, angle_deg: float, length: float) -> Tuple[float, float]:
    """0 deg = straight up (-y), +deg = forward (+x), -deg = backward (-x)."""
    rad = math.radians(angle_deg)
    return x + math.sin(rad) * length, y - math.cos(rad) * length


def _draw_outlined_capsule(
    draw: ImageDraw.ImageDraw,
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    width: int,
    fill_color: Tuple[int, int, int, int],
    outline_w: int = 5,
) -> None:
    x1, y1 = p1
    x2, y2 = p2
    ow = width + outline_w * 2
    draw.line([(x1, y1), (x2, y2)], fill=INK, width=ow)
    ro = ow / 2.0
    draw.ellipse([(x1 - ro, y1 - ro), (x1 + ro, y1 + ro)], fill=INK)
    draw.ellipse([(x2 - ro, y2 - ro), (x2 + ro, y2 + ro)], fill=INK)

    draw.line([(x1, y1), (x2, y2)], fill=fill_color, width=width)
    ri = width / 2.0
    draw.ellipse([(x1 - ri, y1 - ri), (x1 + ri, y1 + ri)], fill=fill_color)
    draw.ellipse([(x2 - ri, y2 - ri), (x2 + ri, y2 + ri)], fill=fill_color)


def _draw_cartoon_sneaker(
    draw: ImageDraw.ImageDraw,
    ankle: Tuple[float, float],
    angle_deg: float,
    scale: float,
    facing: int,
    shoe_color: Tuple[int, int, int, int],
) -> None:
    ax, ay = ankle
    rad = math.radians(angle_deg * facing)
    fx, fy = ax + math.cos(rad) * (28 * scale) * facing, ay + math.sin(rad) * (10 * scale)
    # Outlined sneaker body + white sole
    rx = 22 * scale
    ry = 13 * scale
    cx = (ax + fx) * 0.5
    cy = max(ay, fy) + 4 * scale
    draw.rounded_rectangle(
        [(cx - rx - 4, cy - ry - 4), (cx + rx + 4, cy + ry + 4)],
        radius=int(12 * scale),
        fill=INK,
    )
    draw.rounded_rectangle(
        [(cx - rx, cy - ry), (cx + rx, cy + ry)],
        radius=int(10 * scale),
        fill=shoe_color,
    )
    # White rubber sole at bottom
    draw.rounded_rectangle(
        [(cx - rx, cy + ry * 0.25), (cx + rx, cy + ry)],
        radius=int(4 * scale),
        fill=(248, 250, 252, 255),
    )


def draw_cartoon_hero(
    draw: ImageDraw.ImageDraw,
    hip_x: float,
    hip_y: float,
    t: float,
    spine_deg: float = 0.0,
    head_tilt_deg: float = 0.0,
    l_hip_deg: float = -16.0,
    l_knee_deg: float = 14.0,
    r_hip_deg: float = 16.0,
    r_knee_deg: float = 14.0,
    l_sh_deg: float = -25.0,
    l_el_deg: float = 30.0,
    r_sh_deg: float = 25.0,
    r_el_deg: float = 30.0,
    mood: str = "determined",
    scale: float = 1.0,
    facing: int = 1,
    ground_y: float = None,
    sweat: bool = False,
    cape_speed: float = 1.0,
) -> Tuple[float, float]:
    """Draws a bold-outlined, cel-shaded 2D Cartoon Hero character."""
    s = scale
    torso_len = 88 * s
    neck_len = 14 * s
    head_r = 52 * s
    thigh_len = 48 * s
    shin_len = 46 * s
    uarm_len = 42 * s
    farm_len = 38 * s

    ow = max(3, int(5 * s))
    w_arm = max(12, int(20 * s))
    w_leg = max(14, int(24 * s))

    skin = (253, 186, 116, 255)
    skin_back = (234, 154, 92, 255)
    hoodie = (37, 99, 235, 255)
    hoodie_dark = (29, 78, 216, 255)
    hoodie_hi = (96, 165, 250, 255)
    pants = (30, 41, 59, 255)
    pants_back = (15, 23, 42, 255)
    shoe_front = (249, 115, 22, 255)
    shoe_back = (194, 65, 12, 255)
    cape_col = (239, 68, 68, 255)
    cape_dark = (185, 28, 28, 255)
    hair_col = (30, 41, 59, 255)

    def f_ang(deg: float) -> float:
        return deg * facing

    # Ground contact shadow
    if ground_y is not None:
        dist = max(0.0, ground_y - (hip_y + 92 * s))
        sh_scale = clamp(1.0 - dist / 260.0, 0.35, 1.0)
        sh_rx = 58 * s * sh_scale
        sh_ry = 14 * s * sh_scale
        draw.ellipse(
            [(hip_x - sh_rx, ground_y - sh_ry), (hip_x + sh_rx, ground_y + sh_ry)],
            fill=(15, 23, 42, int(130 * sh_scale)),
        )

    # Spine -> shoulder -> neck -> head
    sh_x, sh_y = _up_endpoint(hip_x, hip_y, f_ang(spine_deg), torso_len)
    nk_x, nk_y = _up_endpoint(sh_x, sh_y, f_ang(spine_deg + head_tilt_deg * 0.4), neck_len)
    hd_x, hd_y = _up_endpoint(nk_x, nk_y, f_ang(spine_deg + head_tilt_deg), head_r * 0.85)

    # Legs
    lk_x, lk_y = _limb_endpoint(hip_x, hip_y, f_ang(l_hip_deg), thigh_len)
    la_x, la_y = _limb_endpoint(lk_x, lk_y, f_ang(l_hip_deg - l_knee_deg), shin_len)
    rk_x, rk_y = _limb_endpoint(hip_x, hip_y, f_ang(r_hip_deg), thigh_len)
    ra_x, ra_y = _limb_endpoint(rk_x, rk_y, f_ang(r_hip_deg - r_knee_deg), shin_len)

    # Arms
    le_x, le_y = _limb_endpoint(sh_x, sh_y, f_ang(l_sh_deg), uarm_len)
    lh_x, lh_y = _limb_endpoint(le_x, le_y, f_ang(l_sh_deg + l_el_deg), farm_len)
    re_x, re_y = _limb_endpoint(sh_x, sh_y, f_ang(r_sh_deg), uarm_len)
    rh_x, rh_y = _limb_endpoint(re_x, re_y, f_ang(r_sh_deg + r_el_deg), farm_len)

    # 1. Flowing 2D Cartoon Hero Scarf/Cape behind torso
    tail_dir = -facing
    top_pts: List[Tuple[float, float]] = [(sh_x + tail_dir * 12 * s, sh_y - 4 * s)]
    bot_pts: List[Tuple[float, float]] = [(sh_x + tail_dir * 8 * s, sh_y + 22 * s)]
    for k in range(1, 5):
        wave = math.sin(t * (6.5 + cape_speed * 4.5) - k * 1.1) * (8.0 + k * 5.0) * s
        tx = top_pts[0][0] + tail_dir * k * (24.0 + cape_speed * 8.0) * s
        ty = top_pts[0][1] + k * 6.0 * s + wave
        top_pts.append((tx, ty))
        bot_pts.append((tx - tail_dir * 4 * s, ty + (24 + k * 5) * s))
    cape_poly = top_pts + list(reversed(bot_pts))
    draw.polygon(cape_poly, fill=cape_col, outline=INK, width=ow)
    # Scarf shading stripe
    draw.line(bot_pts, fill=cape_dark, width=max(3, int(6 * s)))

    # 2. Back arm & back leg
    _draw_outlined_capsule(draw, (sh_x, sh_y), (le_x, le_y), w_arm, hoodie_dark, ow)
    _draw_outlined_capsule(draw, (le_x, le_y), (lh_x, lh_y), w_arm - 2, hoodie_dark, ow)
    hr = 13 * s
    draw.ellipse([(lh_x - hr - ow, lh_y - hr - ow), (lh_x + hr + ow, lh_y + hr + ow)], fill=INK)
    draw.ellipse([(lh_x - hr, lh_y - hr), (lh_x + hr, lh_y + hr)], fill=skin_back)

    _draw_outlined_capsule(draw, (hip_x, hip_y), (lk_x, lk_y), w_leg, pants_back, ow)
    _draw_outlined_capsule(draw, (lk_x, lk_y), (la_x, la_y), w_leg - 2, pants_back, ow)
    _draw_cartoon_sneaker(draw, (la_x, la_y), l_hip_deg - l_knee_deg, s, facing, shoe_back)

    # 3. Torso (chunky cel-shaded cartoon hoodie)
    _draw_outlined_capsule(draw, (hip_x, hip_y), (sh_x, sh_y), max(24, int(44 * s)), hoodie, ow)
    # Highlight stripe on torso
    hx1, hy1 = _up_endpoint(hip_x + facing * 10 * s, hip_y - 10 * s, f_ang(spine_deg), torso_len * 0.78)
    draw.line([(hip_x + facing * 10 * s, hip_y - 10 * s), (hx1, hy1)], fill=hoodie_hi, width=max(4, int(7 * s)))
    # Waist belt/hem
    draw.ellipse([(hip_x - 24 * s, hip_y - 10 * s), (hip_x + 24 * s, hip_y + 12 * s)], fill=pants, outline=INK, width=ow)

    # 4. Neck & Head (cel-shaded)
    _draw_outlined_capsule(draw, (sh_x, sh_y), (nk_x, nk_y), max(10, int(18 * s)), skin_back, max(2, ow - 1))
    draw.ellipse([(hd_x - head_r - ow, hd_y - head_r - ow), (hd_x + head_r + ow, hd_y + head_r + ow)], fill=INK)
    draw.ellipse([(hd_x - head_r, hd_y - head_r), (hd_x + head_r, hd_y + head_r)], fill=skin)

    # Soft cheek blush
    blush_x = hd_x + facing * 16 * s
    blush_y = hd_y + 12 * s
    draw.ellipse([(blush_x - 10 * s, blush_y - 6 * s), (blush_x + 10 * s, blush_y + 6 * s)], fill=(251, 113, 133, 115))

    # Spiky 2D Cartoon Hair + Red Hero Headband
    hair_pts = [
        (hd_x - facing * head_r * 0.98, hd_y - head_r * 0.15),
        (hd_x - facing * head_r * 1.15, hd_y - head_r * 0.65),
        (hd_x - facing * head_r * 0.65, hd_y - head_r * 0.85),
        (hd_x - facing * head_r * 0.40, hd_y - head_r * 1.25),
        (hd_x + facing * head_r * 0.05, hd_y - head_r * 0.95),
        (hd_x + facing * head_r * 0.42, hd_y - head_r * 1.22),
        (hd_x + facing * head_r * 0.68, hd_y - head_r * 0.82),
        (hd_x + facing * head_r * 1.02, hd_y - head_r * 0.65),
        (hd_x + facing * head_r * 0.72, hd_y - head_r * 0.35),
        (hd_x - facing * head_r * 0.45, hd_y - head_r * 0.25),
    ]
    draw.polygon(hair_pts, fill=hair_col, outline=INK, width=ow)

    # Red cartoon headband across forehead
    band_y = hd_y - head_r * 0.35
    draw.rounded_rectangle(
        [(hd_x - head_r * 0.96, band_y - 7 * s), (hd_x + head_r * 0.96, band_y + 7 * s)],
        radius=int(6 * s),
        fill=cape_col,
        outline=INK,
        width=max(2, ow - 1),
    )

    # Expressive Cartoon Eyes + Blinking
    blink = (t % 3.2) > 3.07
    eye_x = hd_x + facing * 19 * s
    eye_y = hd_y - 2 * s + math.sin(math.radians(head_tilt_deg)) * 6 * s

    if mood == "strain":
        # Squinted effort ">" eye
        draw.line([(eye_x - 10 * s * facing, eye_y - 7 * s), (eye_x + 8 * s * facing, eye_y)], fill=INK, width=max(4, int(5 * s)))
        draw.line([(eye_x + 8 * s * facing, eye_y), (eye_x - 10 * s * facing, eye_y + 7 * s)], fill=INK, width=max(4, int(5 * s)))
    elif blink:
        draw.line([(eye_x - 10 * s, eye_y), (eye_x + 10 * s, eye_y)], fill=INK, width=max(3, int(4 * s)))
    else:
        ew, eh = 12 * s, 15 * s
        draw.ellipse([(eye_x - ew, eye_y - eh), (eye_x + ew, eye_y + eh)], fill=(255, 255, 255, 255), outline=INK, width=max(2, int(3 * s)))
        px = eye_x + facing * 3 * s
        draw.ellipse([(px - 6 * s, eye_y - 8 * s), (px + 6 * s, eye_y + 8 * s)], fill=INK)
        draw.ellipse([(px - 1 * s, eye_y - 5 * s), (px + 4 * s, eye_y)], fill=(255, 255, 255, 255))

    # Eyebrow expression
    brow_y = eye_y - 19 * s
    if mood == "tired":
        draw.line([(eye_x - 13 * s, brow_y + 4 * s), (eye_x + 11 * s, brow_y - 4 * s)], fill=INK, width=max(3, int(5 * s)))
    elif mood in ("determined", "strain"):
        draw.line([(eye_x - 13 * s * facing, brow_y - 5 * s), (eye_x + 12 * s * facing, brow_y + 5 * s)], fill=INK, width=max(4, int(5 * s)))
    else:
        draw.arc([(eye_x - 13 * s, brow_y - 8 * s), (eye_x + 13 * s, brow_y + 8 * s)], 190, 350, fill=INK, width=max(3, int(5 * s)))

    # Mouth expression
    mx = hd_x + facing * 17 * s
    my = hd_y + 24 * s
    if mood == "happy":
        draw.chord([(mx - 15 * s, my - 10 * s), (mx + 15 * s, my + 16 * s)], 0, 180, fill=(225, 29, 72, 255), outline=INK, width=max(2, int(3 * s)))
        draw.line([(mx - 13 * s, my + 3 * s), (mx + 13 * s, my + 3 * s)], fill=(255, 255, 255, 255), width=max(3, int(5 * s)))
    elif mood == "strain":
        draw.rounded_rectangle([(mx - 12 * s, my - 5 * s), (mx + 12 * s, my + 7 * s)], radius=int(4 * s), fill=(255, 255, 255, 255), outline=INK, width=max(2, int(3 * s)))
    elif mood == "tired":
        draw.arc([(mx - 12 * s, my), (mx + 12 * s, my + 14 * s)], 190, 350, fill=INK, width=max(3, int(4 * s)))
    else:
        draw.arc([(mx - 12 * s, my - 6 * s), (mx + 12 * s, my + 8 * s)], 15, 165, fill=INK, width=max(3, int(4 * s)))

    # 5. Front leg & front arm
    _draw_outlined_capsule(draw, (hip_x, hip_y), (rk_x, rk_y), w_leg, pants, ow)
    _draw_outlined_capsule(draw, (rk_x, rk_y), (ra_x, ra_y), w_leg - 2, pants, ow)
    _draw_cartoon_sneaker(draw, (ra_x, ra_y), r_hip_deg - r_knee_deg, s, facing, shoe_front)

    _draw_outlined_capsule(draw, (sh_x, sh_y), (re_x, re_y), w_arm, hoodie, ow)
    _draw_outlined_capsule(draw, (re_x, re_y), (rh_x, rh_y), w_arm - 2, hoodie, ow)
    draw.ellipse([(rh_x - hr - ow, rh_y - hr - ow), (rh_x + hr + ow, rh_y + hr + ow)], fill=INK)
    draw.ellipse([(rh_x - hr, rh_y - hr), (rh_x + hr, rh_y + hr)], fill=skin)

    # Animated cartoon sweat drops
    if sweat:
        for i in range(2):
            drop_t = (t * 2.0 + i * 0.5) % 1.0
            dx = hd_x - facing * (28 + i * 16) * s - drop_t * 24 * facing * s
            dy = hd_y - 12 * s + drop_t * 58 * s
            alpha = int((1.0 - drop_t) * 235)
            draw.ellipse([(dx - 6 * s, dy - 9 * s), (dx + 6 * s, dy + 9 * s)], fill=(56, 189, 248, alpha), outline=(15, 23, 42, alpha), width=2)

    return hd_x, hd_y


def _draw_cartoon_cloud(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    scale: float,
    color: Tuple[int, int, int, int],
    outline_col: Tuple[int, int, int, int] = (15, 23, 42, 160),
) -> None:
    s = scale
    # Outlined fluffy cloud silhouette
    blobs = [
        (cx - 55 * s, cy + 5 * s, 38 * s),
        (cx - 10 * s, cy - 22 * s, 48 * s),
        (cx + 42 * s, cy - 8 * s, 40 * s),
        (cx + 75 * s, cy + 12 * s, 28 * s),
    ]
    for bx, by, br in blobs:
        draw.ellipse([(bx - br - 4, by - br - 4), (bx + br + 4, by + br + 4)], fill=outline_col)
    draw.rounded_rectangle([(cx - 88 * s, cy - 4 * s), (cx + 102 * s, cy + 44 * s)], radius=int(24 * s), fill=outline_col)

    for bx, by, br in blobs:
        draw.ellipse([(bx - br, by - br), (bx + br, by + br)], fill=color)
    draw.rounded_rectangle([(cx - 84 * s, cy), (cx + 98 * s, cy + 40 * s)], radius=int(20 * s), fill=color)


def _draw_cartoon_sky(
    frame: Image.Image,
    t: float,
    p: float,
    scroll_x: float,
    sunrise_amt: float,
    storm_amt: float,
) -> ImageDraw.ImageDraw:
    w, h = frame.size
    draw = ImageDraw.Draw(frame, "RGBA")

    # Rich 2D Cartoon sky palettes
    storm_top, storm_bot = (30, 41, 72), (71, 85, 118)
    dawn_top, dawn_bot = (67, 56, 202), (249, 115, 22)
    day_top, day_bot = (14, 165, 233), (254, 240, 138)

    if sunrise_amt < 0.5:
        k = sunrise_amt * 2.0
        c_top = lerp_color(storm_top, dawn_top, k)
        c_bot = lerp_color(storm_bot, dawn_bot, k)
    else:
        k = (sunrise_amt - 0.5) * 2.0
        c_top = lerp_color(dawn_top, day_top, k)
        c_bot = lerp_color(dawn_bot, day_bot, k)

    band = 16
    for y in range(0, h, band):
        col = lerp_color(c_top, c_bot, y / float(h))
        draw.rectangle([(0, y), (w, y + band)], fill=col)

    # Bold Cel-Shaded Cartoon Sun
    sun_x = int(lerp(810, 540, sunrise_amt))
    sun_y = int(lerp(520, 430, sunrise_amt) - math.sin(p * math.pi) * 35)
    sun_scale = lerp(0.65, 1.35, sunrise_amt) + 0.04 * math.sin(t * 3.0)
    sun_alpha = int(lerp(130, 255, sunrise_amt))

    if sunrise_amt > 0.15:
        ray_alpha = int(125 * sunrise_amt)
        for i in range(12):
            ang = t * 0.4 + i * (2 * math.pi / 12)
            r1, r2 = int(102 * sun_scale), int(360 * sun_scale)
            draw.line(
                [(sun_x + int(math.cos(ang) * r1), sun_y + int(math.sin(ang) * r1)),
                 (sun_x + int(math.cos(ang) * r2), sun_y + int(math.sin(ang) * r2))],
                fill=(254, 240, 138, ray_alpha),
                width=16,
            )

    sr_outer = int(118 * sun_scale)
    sr_inner = int(84 * sun_scale)
    draw.ellipse([(sun_x - sr_outer, sun_y - sr_outer), (sun_x + sr_outer, sun_y + sr_outer)], fill=(253, 224, 71, int(sun_alpha * 0.35)))
    draw.ellipse([(sun_x - sr_inner - 5, sun_y - sr_inner - 5), (sun_x + sr_inner + 5, sun_y + sr_inner + 5)], fill=(15, 23, 42, sun_alpha))
    draw.ellipse([(sun_x - sr_inner, sun_y - sr_inner), (sun_x + sr_inner, sun_y + sr_inner)], fill=(250, 204, 21, sun_alpha))

    # Outlined fluffy 2D cartoon clouds
    cloud_col = lerp_color((100, 116, 139), (255, 255, 255), sunrise_amt)
    for i in range(4):
        cx = int((w + 260) - ((t * (42 + i * 12) + scroll_x * 0.12 + i * 330) % (w + 460)))
        cy = 240 + (i % 3) * 120
        _draw_cartoon_cloud(draw, cx, cy, 0.9 + (i % 2) * 0.25, (cloud_col[0], cloud_col[1], cloud_col[2], 235))

    # Distant cartoon rolling mountains (outlined!)
    far_col = lerp_color((51, 65, 95), (109, 40, 217), sunrise_amt * 0.6)
    far_pts: List[Tuple[float, float]] = [(0, h)]
    span = 270
    off = int(scroll_x * 0.22) % span
    for x in range(-span, w + span * 2, span):
        px = x - off
        peak_h = 840 + ((abs(x + int(scroll_x * 0.22)) // span) % 3) * 85
        far_pts.append((px, peak_h))
        far_pts.append((px + span // 2, peak_h + 125))
    far_pts.append((w + span, h))
    draw.polygon(far_pts, fill=(far_col[0], far_col[1], far_col[2], 255), outline=INK, width=5)

    # Midground green/teal cartoon rolling hills
    hill_col = lerp_color((30, 64, 58), (22, 163, 74), sunrise_amt)
    hill_pts: List[Tuple[float, float]] = [(0, h)]
    h_span = 340
    h_off = int(scroll_x * 0.45) % h_span
    for x in range(-h_span, w + h_span * 2, h_span):
        px = x - h_off
        hy = 1020 + ((abs(x + int(scroll_x * 0.45)) // h_span) % 2) * 65
        hill_pts.append((px, hy))
        hill_pts.append((px + h_span // 2, hy - 55))
    hill_pts.append((w + h_span, h))
    draw.polygon(hill_pts, fill=(hill_col[0], hill_col[1], hill_col[2], 255), outline=INK, width=5)

    # Cartoon rain & occasional lightning flash in Act 1
    if storm_amt > 0.05:
        rain_alpha = int(190 * storm_amt)
        for i in range(36):
            rx = int((i * 103 - t * 360) % (w + 100))
            ry = int((i * 181 + t * 1380) % 1200)
            draw.line([(rx, ry), (rx - 14, ry + 42)], fill=(186, 230, 253, rain_alpha), width=5)

    return draw


def _draw_cartoon_dust(
    draw: ImageDraw.ImageDraw,
    x: float,
    y: float,
    t: float,
    dir_x: float = -1.0,
) -> None:
    for i in range(4):
        phase = (t * 2.5 + i * 0.25) % 1.0
        px = x + dir_x * phase * 95
        py = y - phase * 42 - math.sin(phase * math.pi) * 20
        r = 12 + phase * 22
        alpha = int((1.0 - phase) * 210)
        draw.ellipse(
            [(px - r, py - r), (px + r, py + r)],
            fill=(241, 245, 249, alpha),
            outline=(15, 23, 42, int(alpha * 0.8)),
            width=3,
        )


def _draw_cartoon_boulder(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    radius: float,
    rot_rad: float,
) -> None:
    pts: List[Tuple[float, float]] = []
    num_v = 10
    for i in range(num_v):
        ang = rot_rad + i * (2 * math.pi / num_v)
        r = radius * (0.88 + 0.14 * math.sin(i * 2.4))
        pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
    draw.polygon(pts, fill=(100, 116, 139, 255), outline=INK, width=6)

    # Cel-shaded bright top-left highlight & cracks rotating
    hi_pts = [
        (cx + math.cos(rot_rad + a) * radius * 0.55, cy + math.sin(rot_rad + a) * radius * 0.55)
        for a in (3.4, 3.9, 4.5, 4.9)
    ]
    draw.line(hi_pts, fill=(148, 163, 184, 255), width=10)
    for k in range(3):
        ang = rot_rad + k * 2.1
        draw.line(
            [(cx + math.cos(ang) * radius * 0.2, cy + math.sin(ang) * radius * 0.2),
             (cx + math.cos(ang + 0.35) * radius * 0.65, cy + math.sin(ang + 0.35) * radius * 0.65)],
            fill=INK,
            width=5,
        )


def _draw_grass_ground(
    draw: ImageDraw.ImageDraw,
    w: int,
    h: int,
    ground_y: float,
    scroll_x: float,
    wet: bool = False,
) -> None:
    dirt_col = (87, 65, 48, 255) if not wet else (55, 65, 81, 255)
    grass_col = (34, 197, 94, 255) if not wet else (21, 128, 61, 255)

    draw.rectangle([(0, ground_y), (w, h)], fill=dirt_col)
    # Lush green grass top strip with bold comic outline
    draw.rectangle([(0, ground_y), (w, ground_y + 34)], fill=grass_col, outline=INK, width=6)
    # Grass tufts & pebbles scrolling
    for i in range(12):
        gx = int((i * 115 - scroll_x) % (w + 115)) - 50
        draw.polygon(
            [(gx, ground_y), (gx + 10, ground_y - 18), (gx + 20, ground_y)],
            fill=grass_col,
            outline=INK,
            width=3,
        )
        draw.ellipse([(gx + 40, ground_y + 62), (gx + 68, ground_y + 78)], fill=(120, 113, 108, 220), outline=INK, width=3)


def render_cartoon_scene(
    frame: Image.Image,
    t: float,
    duration: float,
) -> ImageDraw.ImageDraw:
    """Renders a full 30fps 5-act 2D Cartoon motivational scene."""
    w, h = frame.size
    p = clamp(t / max(duration, 0.1))

    if p < 0.19:
        local = p / 0.19
        scroll_x = t * 90.0
        sunrise_amt = 0.08 * smoothstep((local - 0.65) / 0.35)
        storm_amt = 1.0 - 0.6 * smoothstep((local - 0.65) / 0.35)
    elif p < 0.36:
        local = (p - 0.19) / 0.17
        scroll_x = 0.19 * duration * 90.0 + max(0.0, local - 0.45) * duration * 0.17 * 380.0
        sunrise_amt = lerp(0.08, 0.30, local)
        storm_amt = lerp(0.4, 0.0, local)
    elif p < 0.66:
        local = (p - 0.36) / 0.30
        scroll_x = 240.0 + local * 950.0
        sunrise_amt = lerp(0.30, 0.62, local)
        storm_amt = 0.0
    elif p < 0.85:
        local = (p - 0.66) / 0.19
        scroll_x = 1190.0 + local * 1100.0
        sunrise_amt = lerp(0.62, 0.92, local)
        storm_amt = 0.0
    else:
        local = (p - 0.85) / 0.15
        scroll_x = 2290.0 + local * 60.0
        sunrise_amt = lerp(0.92, 1.0, local)
        storm_amt = 0.0

    draw = _draw_cartoon_sky(frame, t, p, scroll_x, sunrise_amt, storm_amt)

    # ------------------------------------------------------------------
    # ACT 1 (0.00 - 0.19): Stormy walk -> Kneel -> Golden Light Beam
    # ------------------------------------------------------------------
    if p < 0.19:
        local = p / 0.19
        ground_y = 1165
        _draw_grass_ground(draw, w, h, ground_y, scroll_x, wet=True)

        if local < 0.50:
            walk_p = local / 0.50
            cyc = t * 5.4
            stride = math.sin(cyc)
            bob = abs(math.cos(cyc)) * 10
            hip_x = lerp(270, 480, walk_p)
            hip_y = ground_y - 98 - bob
            draw_cartoon_hero(
                draw, hip_x, hip_y, t,
                spine_deg=18 + math.sin(cyc * 2) * 3,
                head_tilt_deg=18,
                l_hip_deg=stride * 26,
                l_knee_deg=max(10, -stride * 26 + 16),
                r_hip_deg=-stride * 26,
                r_knee_deg=max(10, stride * 26 + 16),
                l_sh_deg=-stride * 20 + 10,
                l_el_deg=25,
                r_sh_deg=stride * 20 + 10,
                r_el_deg=25,
                mood="tired",
                ground_y=ground_y,
                sweat=True,
                cape_speed=0.7,
            )
        else:
            k_p = (local - 0.50) / 0.50
            drop = smoothstep(min(1.0, k_p * 2.5))
            look_up = smoothstep(max(0.0, (k_p - 0.45) / 0.55))

            if look_up > 0.05:
                beam_alpha = int(115 * look_up)
                draw.polygon([(680, 0), (920, 0), (640, ground_y), (360, ground_y)], fill=(254, 240, 138, beam_alpha))

            hip_x = 480
            hip_y = lerp(ground_y - 98, ground_y - 58, drop) + math.sin(t * 4.0) * 2
            draw_cartoon_hero(
                draw, hip_x, hip_y, t,
                spine_deg=lerp(24, 6, look_up),
                head_tilt_deg=lerp(26, -24, look_up),
                l_hip_deg=lerp(-16, -54, drop),
                l_knee_deg=lerp(16, 92, drop),
                r_hip_deg=lerp(16, 44, drop),
                r_knee_deg=lerp(16, 88, drop),
                l_sh_deg=lerp(18, 42, drop),
                l_el_deg=lerp(25, 20, drop),
                r_sh_deg=lerp(-10, -18, look_up),
                r_el_deg=lerp(30, 62, drop),
                mood="determined" if look_up > 0.5 else "tired",
                ground_y=ground_y,
                sweat=(look_up < 0.5),
                cape_speed=0.4,
            )

    # ------------------------------------------------------------------
    # ACT 2 (0.19 - 0.36): Stand Tall -> Comic Aura Burst -> Dash Sprint!
    # ------------------------------------------------------------------
    elif p < 0.36:
        local = (p - 0.19) / 0.17
        ground_y = 1165
        _draw_grass_ground(draw, w, h, ground_y, scroll_x, wet=False)

        if local < 0.45:
            up_p = smoothstep(local / 0.35)
            hip_y = lerp(ground_y - 58, ground_y - 104, up_p)
            if local > 0.18:
                ring_p = (local - 0.18) / 0.27
                rr = 45 + ring_p * 330
                ra = int((1.0 - ring_p) * 240)
                draw.ellipse([(480 - rr, hip_y - 50 - rr), (480 + rr, hip_y - 50 + rr)], outline=(250, 204, 21, ra), width=12)
                draw.ellipse([(480 - rr * 0.72, hip_y - 50 - rr * 0.72), (480 + rr * 0.72, hip_y - 50 + rr * 0.72)], outline=(56, 189, 248, ra), width=8)

            draw_cartoon_hero(
                draw, 480, hip_y, t,
                spine_deg=lerp(16, -2, up_p),
                head_tilt_deg=lerp(8, -8, up_p),
                l_hip_deg=lerp(-54, -16, up_p),
                l_knee_deg=lerp(92, 10, up_p),
                r_hip_deg=lerp(44, 18, up_p),
                r_knee_deg=lerp(88, 10, up_p),
                l_sh_deg=lerp(42, -58, up_p),
                l_el_deg=lerp(20, 88, up_p),
                r_sh_deg=lerp(-18, 58, up_p),
                r_el_deg=lerp(62, 88, up_p),
                mood="determined",
                ground_y=ground_y,
                cape_speed=1.7,
            )
        else:
            run_p = (local - 0.45) / 0.55
            cyc = t * 13.5
            stride = math.sin(cyc)
            bob = abs(math.cos(cyc)) * 16
            hip_x = lerp(480, 380, run_p)
            hip_y = ground_y - 98 - bob
            _draw_cartoon_dust(draw, hip_x - 36, ground_y, t, dir_x=-1.0)
            for i in range(6):
                ly = 740 + i * 75
                lx = int((w - ((t * 1400 + i * 210) % (w + 300))))
                draw.line([(lx, ly), (lx + 140, ly)], fill=(255, 255, 255, 160), width=6)

            draw_cartoon_hero(
                draw, hip_x, hip_y, t,
                spine_deg=24,
                head_tilt_deg=-10,
                l_hip_deg=stride * 50,
                l_knee_deg=max(12, -stride * 60 + 42),
                r_hip_deg=-stride * 50,
                r_knee_deg=max(12, stride * 60 + 42),
                l_sh_deg=-stride * 52,
                l_el_deg=80,
                r_sh_deg=stride * 52,
                r_el_deg=80,
                mood="determined",
                ground_y=ground_y,
                cape_speed=3.2,
            )

    # ------------------------------------------------------------------
    # ACT 3 (0.36 - 0.66): Pushing Giant Cartoon Boulder Uphill!
    # ------------------------------------------------------------------
    elif p < 0.66:
        local = (p - 0.36) / 0.30
        slope_tan = math.tan(math.radians(17.0))

        def slope_y(x_pos: float) -> float:
            return 1215 - (x_pos - 100) * slope_tan

        # Earthy cartoon cliff + green grassy slope edge
        poly = [(0, slope_y(0)), (w, slope_y(w)), (w, h), (0, h)]
        draw.polygon(poly, fill=(87, 65, 48, 255), outline=INK, width=6)
        grass_poly = [
            (0, slope_y(0)), (w, slope_y(w)),
            (w, slope_y(w) + 34), (0, slope_y(0) + 34),
        ]
        draw.polygon(grass_poly, fill=(34, 197, 94, 255), outline=INK, width=6)

        for i in range(9):
            rx = int((i * 155 - (scroll_x % 155)))
            ry = slope_y(rx) + 55
            draw.ellipse([(rx, ry), (rx + 42, ry + 20)], fill=(120, 113, 108, 230), outline=INK, width=3)

        push_x = lerp(310, 520, smoothstep(local))
        boulder_r = 128
        boulder_x = push_x + 255
        boulder_y = slope_y(boulder_x) - boulder_r * 0.90

        if local > 0.88:
            break_p = (local - 0.88) / 0.12
            boulder_x += break_p * 390
            boulder_y = slope_y(boulder_x) - boulder_r * 0.90 - math.sin(break_p * math.pi) * 65
        _draw_cartoon_boulder(draw, boulder_x, boulder_y, boulder_r, t * 2.2)

        if local <= 0.88:
            for i in range(4):
                sp_t = (t * 4.2 + i * 0.25) % 1.0
                sx = boulder_x - boulder_r * 0.88 - sp_t * 65
                sy = boulder_y + 10 + sp_t * 45 - math.sin(sp_t * math.pi) * 30
                draw.ellipse([(sx - 6, sy - 6), (sx + 6, sy + 6)], fill=(250, 204, 21, int((1 - sp_t) * 255)), outline=INK, width=2)

        cyc = t * 6.8
        stride = math.sin(cyc)
        bob = abs(math.cos(cyc)) * 7
        hip_y = slope_y(push_x) - 90 - bob
        _draw_cartoon_dust(draw, push_x - 36, slope_y(push_x), t, dir_x=-1.0)

        draw_cartoon_hero(
            draw, push_x, hip_y, t,
            spine_deg=38 + math.sin(cyc * 2) * 3,
            head_tilt_deg=6,
            l_hip_deg=stride * 26 - 8,
            l_knee_deg=max(14, 38 - stride * 20),
            r_hip_deg=-stride * 26 - 8,
            r_knee_deg=max(14, 38 + stride * 20),
            l_sh_deg=86 + math.sin(cyc) * 4,
            l_el_deg=18,
            r_sh_deg=74 - math.sin(cyc) * 4,
            r_el_deg=24,
            mood="strain",
            ground_y=slope_y(push_x),
            sweat=True,
            cape_speed=1.8,
        )

    # ------------------------------------------------------------------
    # ACT 4 (0.66 - 0.85): Leaping Across Grassy Cartoon Mountain Ledges!
    # ------------------------------------------------------------------
    elif p < 0.85:
        local = (p - 0.66) / 0.19
        platforms = [
            (60, 1140, 300, 1205),
            (280, 995, 520, 1060),
            (500, 850, 750, 915),
            (710, 705, 1030, 775),
        ]
        centers_x = [180, 400, 625, 865]
        tops_y = [1140, 995, 850, 705]

        seg = min(int(local * 3.0), 2)
        seg_p = (local * 3.0) - seg
        eased = smoothstep(seg_p)

        for idx, (x1, y1, x2, y2) in enumerate(platforms):
            lit = idx <= seg + (1 if seg_p > 0.4 else 0)
            # Cartoon stone block + lush grass cap
            draw.rounded_rectangle([(x1, y1 + 14), (x2, y2)], radius=16, fill=(100, 116, 139, 255), outline=INK, width=6)
            cap_col = (250, 204, 21, 255) if (idx == 3 and lit) else ((34, 197, 94, 255) if lit else (71, 85, 105, 255))
            draw.rounded_rectangle([(x1 - 4, y1), (x2 + 4, y1 + 24)], radius=12, fill=cap_col, outline=INK, width=5)

        for i in range(7):
            lx = int((w - ((t * 1250 + i * 190) % (w + 300))))
            ly = 520 + (i * 95) % 660
            draw.line([(lx, ly), (lx + 115, ly + 42)], fill=(255, 255, 255, 150), width=5)

        hip_x = lerp(centers_x[seg], centers_x[seg + 1], eased)
        arc = math.sin(seg_p * math.pi) * 105
        foot_y = lerp(tops_y[seg], tops_y[seg + 1], eased) - arc
        hip_y = foot_y - 96

        in_air = 0.14 < seg_p < 0.86
        if in_air:
            l_h, l_k, r_h, r_k = -46, 65, 44, 40
            l_s, l_e, r_s, r_e = -52, 42, 116, 22
        else:
            l_h, l_k, r_h, r_k = -20, 30, 20, 30
            l_s, l_e, r_s, r_e = -35, 55, 45, 55

        draw_cartoon_hero(
            draw, hip_x, hip_y, t,
            spine_deg=18,
            head_tilt_deg=-8,
            l_hip_deg=l_h, l_knee_deg=l_k,
            r_hip_deg=r_h, r_knee_deg=r_k,
            l_sh_deg=l_s, l_el_deg=l_e,
            r_sh_deg=r_s, r_el_deg=r_e,
            mood="determined",
            ground_y=lerp(tops_y[seg], tops_y[seg + 1], eased),
            cape_speed=3.6,
        )

    # ------------------------------------------------------------------
    # ACT 5 (0.85 - 1.00): Golden Mountain Summit Celebration!
    # ------------------------------------------------------------------
    else:
        summit_y = 875
        draw.polygon([(110, h), (390, summit_y), (690, summit_y), (970, h)], fill=(71, 85, 105, 255), outline=INK, width=6)
        draw.rounded_rectangle([(345, summit_y), (735, summit_y + 42)], radius=18, fill=(250, 204, 21, 255), outline=INK, width=6)

        confetti_cols = [(250, 204, 21), (56, 189, 248), (244, 114, 182), (34, 197, 94), (249, 115, 22)]
        for i in range(28):
            ang = i * 0.45
            dist = ((t * 215 + i * 37) % 450)
            px = 540 + math.cos(ang + t * 0.5) * dist
            py = 710 - math.sin(abs(ang)) * dist * 0.9 + (dist * dist) * 0.0012
            col = confetti_cols[i % len(confetti_cols)]
            alpha = int(max(0.0, 1.0 - dist / 450.0) * 245)
            draw.ellipse(
                [(px - 8, py - 8), (px + 8, py + 8)],
                fill=(col[0], col[1], col[2], alpha),
                outline=(15, 23, 42, alpha),
                width=2,
            )

        jump_phase = abs(math.sin(t * 4.5))
        jump_h = (jump_phase ** 1.6) * 62
        hip_x = 540
        hip_y = summit_y - 106 - jump_h

        arm_wave = math.sin(t * 9.0) * 14
        draw_cartoon_hero(
            draw, hip_x, hip_y, t,
            spine_deg=0,
            head_tilt_deg=-8,
            l_hip_deg=-24 - jump_phase * 8,
            l_knee_deg=10 + jump_phase * 12,
            r_hip_deg=24 + jump_phase * 8,
            r_knee_deg=10 + jump_phase * 12,
            l_sh_deg=-102 + arm_wave,
            l_el_deg=-38,
            r_sh_deg=102 - arm_wave,
            r_el_deg=38,
            mood="happy",
            scale=1.1,
            ground_y=summit_y + 4,
            cape_speed=2.8,
        )

    return draw
