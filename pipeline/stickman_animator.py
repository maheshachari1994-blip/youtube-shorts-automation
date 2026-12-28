import math
from typing import List, Tuple
from PIL import Image, ImageDraw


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


def ease_out_back(t: float) -> float:
    t = clamp(t)
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


def _limb_endpoint(x: float, y: float, angle_deg: float, length: float) -> Tuple[float, float]:
    """0 deg = straight down (+y), positive = forward (+x), negative = backward (-x)."""
    rad = math.radians(angle_deg)
    return x + math.sin(rad) * length, y + math.cos(rad) * length


def _up_endpoint(x: float, y: float, angle_deg: float, length: float) -> Tuple[float, float]:
    """0 deg = straight up (-y), positive = forward (+x), negative = backward (-x)."""
    rad = math.radians(angle_deg)
    return x + math.sin(rad) * length, y - math.cos(rad) * length


def _draw_capsule(
    draw: ImageDraw.ImageDraw,
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    width: int,
    color: Tuple[int, int, int, int],
) -> None:
    x1, y1 = p1
    x2, y2 = p2
    draw.line([(x1, y1), (x2, y2)], fill=color, width=width)
    r = width / 2.0
    draw.ellipse([(x1 - r, y1 - r), (x1 + r, y1 + r)], fill=color)
    draw.ellipse([(x2 - r, y2 - r), (x2 + r, y2 + r)], fill=color)


def draw_articulated_stickman(
    draw: ImageDraw.ImageDraw,
    hip_x: float,
    hip_y: float,
    t: float,
    spine_deg: float = 0.0,
    head_tilt_deg: float = 0.0,
    l_hip_deg: float = -18.0,
    l_knee_deg: float = 15.0,
    r_hip_deg: float = 18.0,
    r_knee_deg: float = 15.0,
    l_sh_deg: float = -25.0,
    l_el_deg: float = 35.0,
    r_sh_deg: float = 25.0,
    r_el_deg: float = 35.0,
    scale: float = 1.0,
    facing: int = 1,
    headband_color: Tuple[int, int, int, int] = (239, 68, 68, 255),
    body_color: Tuple[int, int, int, int] = (255, 255, 255, 255),
    outline_glow: Tuple[int, int, int, int] = (56, 189, 248, 70),
    sweat: bool = False,
    scarf_speed: float = 1.0,
) -> Tuple[float, float]:
    """Draws a smooth jointed stickman and returns (head_x, head_y)."""
    s = scale
    torso_len = 112 * s
    neck_len = 18 * s
    head_r = 38 * s
    thigh_len = 66 * s
    shin_len = 64 * s
    uarm_len = 54 * s
    farm_len = 50 * s
    foot_len = 22 * s

    w_torso = max(8, int(17 * s))
    w_limb = max(6, int(14 * s))

    def f_ang(deg: float) -> float:
        return deg * facing

    # Spine -> shoulder -> neck -> head (0 deg = straight up, +deg = lean forward)
    sh_x, sh_y = _up_endpoint(hip_x, hip_y, f_ang(spine_deg), torso_len)
    nk_x, nk_y = _up_endpoint(sh_x, sh_y, f_ang(spine_deg + head_tilt_deg * 0.5), neck_len)
    hd_x, hd_y = _up_endpoint(nk_x, nk_y, f_ang(spine_deg + head_tilt_deg), head_r * 0.85)

    # Legs (hip -> knee -> ankle -> toe)
    lk_x, lk_y = _limb_endpoint(hip_x, hip_y, f_ang(l_hip_deg), thigh_len)
    la_x, la_y = _limb_endpoint(lk_x, lk_y, f_ang(l_hip_deg - l_knee_deg), shin_len)
    lt_x, lt_y = _limb_endpoint(la_x, la_y, f_ang(90.0 + (l_hip_deg - l_knee_deg) * 0.2), foot_len)

    rk_x, rk_y = _limb_endpoint(hip_x, hip_y, f_ang(r_hip_deg), thigh_len)
    ra_x, ra_y = _limb_endpoint(rk_x, rk_y, f_ang(r_hip_deg - r_knee_deg), shin_len)
    rt_x, rt_y = _limb_endpoint(ra_x, ra_y, f_ang(90.0 + (r_hip_deg - r_knee_deg) * 0.2), foot_len)

    # Arms (shoulder -> elbow -> hand)
    le_x, le_y = _limb_endpoint(sh_x, sh_y, f_ang(l_sh_deg), uarm_len)
    lh_x, lh_y = _limb_endpoint(le_x, le_y, f_ang(l_sh_deg + l_el_deg), farm_len)

    re_x, re_y = _limb_endpoint(sh_x, sh_y, f_ang(r_sh_deg), uarm_len)
    rh_x, rh_y = _limb_endpoint(re_x, re_y, f_ang(r_sh_deg + r_el_deg), farm_len)

    # Subtle outer glow behind stickman for crisp contrast
    if outline_glow[3] > 0:
        gw = w_limb + int(10 * s)
        _draw_capsule(draw, (hip_x, hip_y), (sh_x, sh_y), w_torso + int(10 * s), outline_glow)
        for seg_a, seg_b in [
            ((hip_x, hip_y), (lk_x, lk_y)), ((lk_x, lk_y), (la_x, la_y)),
            ((hip_x, hip_y), (rk_x, rk_y)), ((rk_x, rk_y), (ra_x, ra_y)),
            ((sh_x, sh_y), (le_x, le_y)), ((le_x, le_y), (lh_x, lh_y)),
            ((sh_x, sh_y), (re_x, re_y)), ((re_x, re_y), (rh_x, rh_y)),
        ]:
            _draw_capsule(draw, seg_a, seg_b, gw, outline_glow)
        gr = head_r + 6 * s
        draw.ellipse([(hd_x - gr, hd_y - gr), (hd_x + gr, hd_y + gr)], fill=outline_glow)

    # Back arm & back leg slightly tinted for 2.5D depth
    back_col = (210, 224, 240, 255)
    _draw_capsule(draw, (sh_x, sh_y), (le_x, le_y), w_limb, back_col)
    _draw_capsule(draw, (le_x, le_y), (lh_x, lh_y), w_limb, back_col)
    _draw_capsule(draw, (hip_x, hip_y), (lk_x, lk_y), w_limb, back_col)
    _draw_capsule(draw, (lk_x, lk_y), (la_x, la_y), w_limb, back_col)
    _draw_capsule(draw, (la_x, la_y), (lt_x, lt_y), max(5, w_limb - 2), back_col)

    # Torso & head
    _draw_capsule(draw, (hip_x, hip_y), (sh_x, sh_y), w_torso, body_color)
    draw.ellipse([(hd_x - head_r, hd_y - head_r), (hd_x + head_r, hd_y + head_r)], fill=body_color)

    # Front leg
    _draw_capsule(draw, (hip_x, hip_y), (rk_x, rk_y), w_limb, body_color)
    _draw_capsule(draw, (rk_x, rk_y), (ra_x, ra_y), w_limb, body_color)
    _draw_capsule(draw, (ra_x, ra_y), (rt_x, rt_y), max(5, w_limb - 2), body_color)

    # Front arm
    _draw_capsule(draw, (sh_x, sh_y), (re_x, re_y), w_limb, body_color)
    _draw_capsule(draw, (re_x, re_y), (rh_x, rh_y), w_limb, body_color)

    # Motivational headband + fluttering tails
    band_y = hd_y - head_r * 0.25
    draw.line(
        [(hd_x - head_r * 0.96, band_y), (hd_x + head_r * 0.96, band_y)],
        fill=headband_color,
        width=max(6, int(11 * s)),
    )
    tail_dir = -facing
    tail_pts: List[Tuple[float, float]] = [(hd_x + tail_dir * head_r * 0.9, band_y)]
    for k in range(1, 5):
        wave = math.sin(t * (7.0 + scarf_speed * 5.0) - k * 1.1) * (6.0 + k * 4.0) * s
        tx = tail_pts[0][0] + tail_dir * k * (18.0 + scarf_speed * 6.0) * s
        ty = band_y + k * 3.0 * s + wave
        tail_pts.append((tx, ty))
    for k in range(len(tail_pts) - 1):
        _draw_capsule(draw, tail_pts[k], tail_pts[k + 1], max(4, int((9 - k) * s)), headband_color)

    # Expressive glowing eyes
    eye_x = hd_x + facing * head_r * 0.38
    eye_y = hd_y - head_r * 0.02 + math.sin(math.radians(head_tilt_deg)) * 6
    draw.ellipse(
        [(eye_x - 5 * s, eye_y - 5 * s), (eye_x + 5 * s, eye_y + 5 * s)],
        fill=(15, 23, 42, 255),
    )

    # Animated sweat drops during struggle/pushing
    if sweat:
        for i in range(2):
            drop_t = (t * 1.9 + i * 0.5) % 1.0
            dx = hd_x - facing * (22 + i * 14) * s - drop_t * 25 * facing * s
            dy = hd_y - 10 * s + drop_t * 55 * s
            alpha = int((1.0 - drop_t) * 230)
            draw.ellipse([(dx - 4 * s, dy - 6 * s), (dx + 4 * s, dy + 6 * s)], fill=(125, 211, 252, alpha))

    return hd_x, hd_y


def _draw_sky_and_mountains(
    frame: Image.Image,
    t: float,
    p: float,
    scroll_x: float,
    sunrise_amt: float,
    storm_amt: float,
) -> ImageDraw.ImageDraw:
    w, h = frame.size
    draw = ImageDraw.Draw(frame, "RGBA")

    # Smooth sky gradient transitions from stormy dark blue -> dawn purple -> golden sunrise
    night_top = (8, 12, 28)
    night_bot = (24, 24, 58)
    dawn_top = (30, 27, 75)
    dawn_bot = (124, 45, 18)
    gold_top = (15, 23, 52)
    gold_bot = (217, 119, 6)

    if sunrise_amt < 0.5:
        k = sunrise_amt * 2.0
        c_top = lerp_color(night_top, dawn_top, k)
        c_bot = lerp_color(night_bot, dawn_bot, k)
    else:
        k = (sunrise_amt - 0.5) * 2.0
        c_top = lerp_color(dawn_top, gold_top, k)
        c_bot = lerp_color(dawn_bot, gold_bot, k)

    # Fast banded sky fill (steps of 16px = 120 draw calls, super fast)
    band = 16
    for y in range(0, h, band):
        col = lerp_color(c_top, c_bot, y / float(h))
        draw.rectangle([(0, y), (w, y + band)], fill=col)

    # Twinkling stars in upper sky (fade out as sunrise grows)
    star_alpha = int((1.0 - sunrise_amt * 0.8) * 180)
    if star_alpha > 15:
        for i in range(28):
            sx = int((i * 197 + 43 - scroll_x * 0.05) % w)
            sy = int(90 + (i * 131) % 720)
            twinkle = 0.5 + 0.5 * math.sin(t * 3.2 + i * 1.7)
            sr = 2 + (i % 3)
            draw.ellipse([(sx - sr, sy - sr), (sx + sr, sy + sr)], fill=(226, 232, 240, int(star_alpha * twinkle)))

    # Sun / Dawn orb
    sun_y = int(lerp(540, 420, sunrise_amt) - math.sin(p * math.pi) * 40)
    sun_x = int(lerp(780, 540, sunrise_amt))
    sun_alpha = int(lerp(50, 255, sunrise_amt))
    sun_scale = lerp(0.55, 1.35, sunrise_amt) + 0.05 * math.sin(t * 3.0)
    for r, a_mult, col in [
        (220, 0.14, (251, 146, 60)),
        (150, 0.25, (250, 204, 21)),
        (90, 0.85, (253, 224, 71)),
    ]:
        rr = int(r * sun_scale)
        draw.ellipse([(sun_x - rr, sun_y - rr), (sun_x + rr, sun_y + rr)], fill=(col[0], col[1], col[2], int(sun_alpha * a_mult)))

    # Rotating volumetric sunbeams during sunrise
    if sunrise_amt > 0.2:
        ray_alpha = int(110 * sunrise_amt)
        for i in range(10):
            ang = t * 0.45 + i * (2 * math.pi / 10)
            r1 = int(100 * sun_scale)
            r2 = int(340 * sun_scale)
            x1, y1 = sun_x + int(math.cos(ang) * r1), sun_y + int(math.sin(ang) * r1)
            x2, y2 = sun_x + int(math.cos(ang) * r2), sun_y + int(math.sin(ang) * r2)
            draw.line([(x1, y1), (x2, y2)], fill=(253, 224, 71, ray_alpha), width=12)

    # Parallax drifting clouds
    cloud_col = lerp_color((51, 65, 85), (254, 215, 170), sunrise_amt)
    for i in range(5):
        cx = int((w + 300) - ((t * (38 + i * 11) + scroll_x * 0.12 + i * 290) % (w + 450)))
        cy = 230 + (i % 3) * 115
        ca = int(lerp(85, 55, sunrise_amt))
        draw.rounded_rectangle([(cx, cy), (cx + 220, cy + 46)], radius=23, fill=(cloud_col[0], cloud_col[1], cloud_col[2], ca))
        draw.ellipse([(cx + 35, cy - 26), (cx + 125, cy + 36)], fill=(cloud_col[0], cloud_col[1], cloud_col[2], ca))
        draw.ellipse([(cx + 95, cy - 16), (cx + 185, cy + 36)], fill=(cloud_col[0], cloud_col[1], cloud_col[2], ca))

    # Distant parallax mountain silhouettes (extend cleanly to bottom of frame)
    far_col = lerp_color((18, 25, 48), (67, 40, 88), sunrise_amt)
    far_pts: List[Tuple[float, float]] = [(0, h)]
    span = 260
    offset_far = int(scroll_x * 0.25) % span
    for x in range(-span, w + span * 2, span):
        px = x - offset_far
        peak_h = 880 + ((abs(x + int(scroll_x * 0.25)) // span) % 3) * 90
        far_pts.append((px, peak_h))
        far_pts.append((px + span // 2, peak_h + 130))
    far_pts.append((w + span, h))
    draw.polygon(far_pts, fill=(far_col[0], far_col[1], far_col[2], 235))

    # Storm rain streaks when storm_amt > 0
    if storm_amt > 0.05:
        rain_alpha = int(150 * storm_amt)
        for i in range(42):
            rx = int((i * 97 - t * 380) % (w + 100))
            ry = int((i * 173 + t * 1450) % 1350)
            draw.line([(rx, ry), (rx - 18, ry + 54)], fill=(148, 163, 184, rain_alpha), width=3)

    return draw


def _draw_dust_puffs(
    draw: ImageDraw.ImageDraw,
    x: float,
    y: float,
    t: float,
    dir_x: float = -1.0,
    color: Tuple[int, int, int] = (148, 163, 184),
) -> None:
    for i in range(4):
        phase = (t * 2.4 + i * 0.25) % 1.0
        px = x + dir_x * phase * 95
        py = y - phase * 42 - math.sin(phase * math.pi) * 18
        r = 8 + phase * 18
        alpha = int((1.0 - phase) * 160)
        draw.ellipse([(px - r, py - r), (px + r, py + r)], fill=(color[0], color[1], color[2], alpha))


def _draw_jagged_boulder(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    radius: float,
    rot_rad: float,
) -> None:
    pts: List[Tuple[float, float]] = []
    num_v = 11
    for i in range(num_v):
        ang = rot_rad + i * (2 * math.pi / num_v)
        r = radius * (0.86 + 0.16 * math.sin(i * 2.7))
        pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
    draw.polygon(pts, fill=(71, 85, 105, 255), outline=(148, 163, 184, 255), width=5)

    # Inner rock facet lines rotating with boulder
    for k in range(3):
        ang = rot_rad + k * 2.1
        draw.line(
            [
                (cx + math.cos(ang) * radius * 0.25, cy + math.sin(ang) * radius * 0.25),
                (cx + math.cos(ang + 0.4) * radius * 0.65, cy + math.sin(ang + 0.4) * radius * 0.65),
            ],
            fill=(51, 65, 85, 255),
            width=6,
        )


def render_stickman_scene(
    frame: Image.Image,
    t: float,
    duration: float,
) -> ImageDraw.ImageDraw:
    """
    Renders a continuous 5-act animated Stickman motivational frame at time t.
    Returns the RGBA ImageDraw object so callers can overlay captions & HUD.
    """
    w, h = frame.size
    p = clamp(t / max(duration, 0.1))

    # Compute global parallax scroll, sunrise, and storm intensity across 5 acts
    if p < 0.19:
        local = p / 0.19
        scroll_x = t * 85.0
        sunrise_amt = 0.05 * smoothstep((local - 0.65) / 0.35)
        storm_amt = 1.0 - 0.5 * smoothstep((local - 0.65) / 0.35)
    elif p < 0.36:
        local = (p - 0.19) / 0.17
        scroll_x = 0.19 * duration * 85.0 + max(0.0, local - 0.45) * duration * 0.17 * 360.0
        sunrise_amt = lerp(0.05, 0.18, local)
        storm_amt = lerp(0.5, 0.1, local)
    elif p < 0.66:
        local = (p - 0.36) / 0.30
        scroll_x = 220.0 + local * 950.0
        sunrise_amt = lerp(0.18, 0.45, local)
        storm_amt = 0.0
    elif p < 0.85:
        local = (p - 0.66) / 0.19
        scroll_x = 1170.0 + local * 1100.0
        sunrise_amt = lerp(0.45, 0.90, local)
        storm_amt = 0.0
    else:
        local = (p - 0.85) / 0.15
        scroll_x = 2270.0 + local * 60.0
        sunrise_amt = lerp(0.90, 1.0, local)
        storm_amt = 0.0

    draw = _draw_sky_and_mountains(frame, t, p, scroll_x, sunrise_amt, storm_amt)

    # ------------------------------------------------------------------
    # ACT 1 (0.00 - 0.19): Walking in storm -> Kneeling -> Looking up at light beam
    # ------------------------------------------------------------------
    if p < 0.19:
        local = p / 0.19
        ground_y = 1160
        # Scrolling textured ground
        draw.rectangle([(0, ground_y), (w, h)], fill=(15, 23, 42, 245))
        draw.line([(0, ground_y), (w, ground_y)], fill=(56, 189, 248, 170), width=6)
        for i in range(12):
            gx = int((i * 120 - scroll_x) % (w + 120)) - 60
            draw.line([(gx, ground_y + 24), (gx + 40, ground_y + 24)], fill=(51, 65, 85, 200), width=5)

        if local < 0.50:
            # Exhausted heavy walk
            walk_p = local / 0.50
            cyc = t * 5.2
            stride = math.sin(cyc)
            bob = abs(math.cos(cyc)) * 10
            hip_x = lerp(280, 480, walk_p)
            hip_y = ground_y - 122 - bob
            draw_articulated_stickman(
                draw, hip_x, hip_y, t,
                spine_deg=20 + math.sin(cyc * 2) * 3,
                head_tilt_deg=22,
                l_hip_deg=stride * 28,
                l_knee_deg=max(10, -stride * 28 + 18),
                r_hip_deg=-stride * 28,
                r_knee_deg=max(10, stride * 28 + 18),
                l_sh_deg=-stride * 22 + 12,
                l_el_deg=25,
                r_sh_deg=stride * 22 + 12,
                r_el_deg=25,
                sweat=True,
                scarf_speed=0.7,
            )
        else:
            # Drops to one knee, then lifts head toward warm beam of light
            k_p = (local - 0.50) / 0.50
            drop = smoothstep(min(1.0, k_p * 2.5))
            look_up = smoothstep(max(0.0, (k_p - 0.45) / 0.55))

            if look_up > 0.05:
                beam_alpha = int(85 * look_up)
                draw.polygon([(680, 0), (880, 0), (620, ground_y), (380, ground_y)], fill=(250, 204, 21, beam_alpha))

            hip_x = 480 + math.sin(t * 6.0) * (2 * (1.0 - look_up))
            hip_y = lerp(ground_y - 122, ground_y - 72, drop) + math.sin(t * 4.0) * 3
            draw_articulated_stickman(
                draw, hip_x, hip_y, t,
                spine_deg=lerp(28, 8, look_up),
                head_tilt_deg=lerp(30, -28, look_up),
                l_hip_deg=lerp(-18, -58, drop),
                l_knee_deg=lerp(18, 95, drop),
                r_hip_deg=lerp(18, 45, drop),
                r_knee_deg=lerp(18, 92, drop),
                l_sh_deg=lerp(20, 48, drop),
                l_el_deg=lerp(25, 18, drop),
                r_sh_deg=lerp(-10, -20, look_up),
                r_el_deg=lerp(35, 70, drop),
                sweat=(look_up < 0.5),
                scarf_speed=0.4,
            )

    # ------------------------------------------------------------------
    # ACT 2 (0.19 - 0.36): Stand up tall -> Energy aura burst -> Sprint!
    # ------------------------------------------------------------------
    elif p < 0.36:
        local = (p - 0.19) / 0.17
        ground_y = 1160
        draw.rectangle([(0, ground_y), (w, h)], fill=(15, 23, 42, 245))
        draw.line([(0, ground_y), (w, ground_y)], fill=(56, 189, 248, 210), width=6)
        for i in range(12):
            gx = int((i * 120 - scroll_x) % (w + 120)) - 60
            draw.line([(gx, ground_y + 24), (gx + 55, ground_y + 24)], fill=(56, 189, 248, 120), width=5)

        if local < 0.45:
            # Power up! Rising from knee + expanding cyan/gold shockwave
            up_p = smoothstep(local / 0.35)
            hip_y = lerp(ground_y - 72, ground_y - 128, up_p)
            if local > 0.20:
                ring_p = (local - 0.20) / 0.25
                rr = 40 + ring_p * 340
                ra = int((1.0 - ring_p) * 230)
                draw.ellipse([(480 - rr, hip_y - 60 - rr), (480 + rr, hip_y - 60 + rr)], outline=(56, 189, 248, ra), width=10)
                draw.ellipse([(480 - rr * 0.7, hip_y - 60 - rr * 0.7), (480 + rr * 0.7, hip_y - 60 + rr * 0.7)], outline=(250, 204, 21, ra), width=6)

            draw_articulated_stickman(
                draw, 480, hip_y, t,
                spine_deg=lerp(18, -4, up_p),
                head_tilt_deg=lerp(10, -10, up_p),
                l_hip_deg=lerp(-58, -18, up_p),
                l_knee_deg=lerp(95, 10, up_p),
                r_hip_deg=lerp(45, 20, up_p),
                r_knee_deg=lerp(92, 10, up_p),
                l_sh_deg=lerp(48, -65, up_p),
                l_el_deg=lerp(18, 95, up_p),
                r_sh_deg=lerp(-20, 65, up_p),
                r_el_deg=lerp(70, 95, up_p),
                scarf_speed=1.6,
            )
        else:
            # Break into full sprint with dust puffs & speed lines!
            run_p = (local - 0.45) / 0.55
            cyc = t * 13.5
            stride = math.sin(cyc)
            bob = abs(math.cos(cyc)) * 16
            hip_x = lerp(480, 380, run_p)
            hip_y = ground_y - 120 - bob
            _draw_dust_puffs(draw, hip_x - 30, ground_y, t, dir_x=-1.0)
            for i in range(6):
                ly = 740 + i * 75
                lx = int((w - ((t * 1400 + i * 210) % (w + 300))))
                draw.line([(lx, ly), (lx + 140, ly)], fill=(56, 189, 248, 120), width=4)
            draw_articulated_stickman(
                draw, hip_x, hip_y, t,
                spine_deg=26,
                head_tilt_deg=-12,
                l_hip_deg=stride * 52,
                l_knee_deg=max(12, -stride * 65 + 45),
                r_hip_deg=-stride * 52,
                r_knee_deg=max(12, stride * 65 + 45),
                l_sh_deg=-stride * 55,
                l_el_deg=85,
                r_sh_deg=stride * 55,
                r_el_deg=85,
                scarf_speed=3.0,
            )

    # ------------------------------------------------------------------
    # ACT 3 (0.36 - 0.66): Pushing massive rolling boulder uphill!
    # ------------------------------------------------------------------
    elif p < 0.66:
        local = (p - 0.36) / 0.30
        slope_deg = 17.0
        slope_tan = math.tan(math.radians(slope_deg))

        def slope_y(x_pos: float) -> float:
            return 1210 - (x_pos - 100) * slope_tan

        # Draw diagonal uphill mountain slope
        poly = [(0, slope_y(0)), (w, slope_y(w)), (w, h), (0, h)]
        draw.polygon(poly, fill=(17, 24, 39, 250))
        draw.line([(0, slope_y(0)), (w, slope_y(w))], fill=(56, 189, 248, 220), width=8)

        # Scrolling rocks/markers along slope so ground motion is unmistakable
        for i in range(10):
            rx = int((i * 150 - (scroll_x % 150)))
            ry = slope_y(rx) + 28
            draw.rounded_rectangle([(rx, ry), (rx + 46, ry + 14)], radius=6, fill=(51, 65, 85, 220))

        # Stickman leans forward into the boulder; hands touch the boulder edge!
        push_x = lerp(310, 530, smoothstep(local))
        boulder_r = 128
        boulder_x = push_x + 250
        boulder_y = slope_y(boulder_x) - boulder_r * 0.92

        # Draw rolling boulder (launches ahead in last 10%!)
        if local > 0.88:
            break_p = (local - 0.88) / 0.12
            boulder_x += break_p * 380
            boulder_y = slope_y(boulder_x) - boulder_r * 0.92 - math.sin(break_p * math.pi) * 60
        _draw_jagged_boulder(draw, boulder_x, boulder_y, boulder_r, t * 2.2)

        # Sparks at hand-boulder contact point
        if local <= 0.88:
            for i in range(5):
                sp_t = (t * 4.5 + i * 0.2) % 1.0
                sx = boulder_x - boulder_r * 0.85 - sp_t * 65
                sy = boulder_y + 10 + sp_t * 45 - math.sin(sp_t * math.pi) * 30
                draw.ellipse([(sx - 4, sy - 4), (sx + 4, sy + 4)], fill=(250, 204, 21, int((1 - sp_t) * 255)))

        cyc = t * 6.8
        stride = math.sin(cyc)
        bob = abs(math.cos(cyc)) * 7
        hip_y = slope_y(push_x) - 104 - bob
        _draw_dust_puffs(draw, push_x - 35, slope_y(push_x), t, dir_x=-1.0, color=(250, 204, 21))

        draw_articulated_stickman(
            draw, push_x, hip_y, t,
            spine_deg=38 + math.sin(cyc * 2) * 3,
            head_tilt_deg=8,
            l_hip_deg=stride * 28 - 8,
            l_knee_deg=max(16, 40 - stride * 22),
            r_hip_deg=-stride * 28 - 8,
            r_knee_deg=max(16, 40 + stride * 22),
            l_sh_deg=88 + math.sin(cyc) * 4,
            l_el_deg=18,
            r_sh_deg=74 - math.sin(cyc) * 4,
            r_el_deg=24,
            sweat=True,
            scarf_speed=1.8,
        )

    # ------------------------------------------------------------------
    # ACT 4 (0.66 - 0.85): Rapid Step-Climbing Sprint & Epic Leap to Summit!
    # ------------------------------------------------------------------
    elif p < 0.85:
        local = (p - 0.66) / 0.19
        platforms = [
            (60, 1140, 290, 1190),
            (280, 995, 510, 1045),
            (500, 850, 740, 900),
            (710, 705, 1030, 760),
        ]
        centers_x = [175, 395, 620, 860]
        tops_y = [1140, 995, 850, 705]

        seg = min(int(local * 3.0), 2)
        seg_p = (local * 3.0) - seg
        eased = smoothstep(seg_p)

        for idx, (x1, y1, x2, y2) in enumerate(platforms):
            lit = idx <= seg + (1 if seg_p > 0.4 else 0)
            col = (250, 204, 21, 240) if idx == 3 and lit else ((56, 189, 248, 245) if lit else (51, 65, 85, 220))
            draw.rounded_rectangle([(x1, y1), (x2, y2)], radius=14, fill=col)

        for i in range(8):
            lx = int((w - ((t * 1200 + i * 180) % (w + 300))))
            ly = 520 + (i * 95) % 680
            draw.line([(lx, ly), (lx + 110, ly + 40)], fill=(253, 224, 71, 105), width=4)

        hip_x = lerp(centers_x[seg], centers_x[seg + 1], eased)
        arc = math.sin(seg_p * math.pi) * 95
        foot_y = lerp(tops_y[seg], tops_y[seg + 1], eased) - arc
        hip_y = foot_y - 115

        for trail in range(1, 4):
            tx = hip_x - trail * 28
            ty = hip_y + trail * 18
            draw.ellipse([(tx - 16, ty - 16), (tx + 16, ty + 16)], fill=(56, 189, 248, 90 - trail * 25))

        in_air = 0.15 < seg_p < 0.85
        if in_air:
            l_h, l_k, r_h, r_k = -48, 68, 45, 42
            l_s, l_e, r_s, r_e = -55, 45, 118, 22
        else:
            l_h, l_k, r_h, r_k = -22, 32, 22, 32
            l_s, l_e, r_s, r_e = -35, 55, 45, 55

        draw_articulated_stickman(
            draw, hip_x, hip_y, t,
            spine_deg=20,
            head_tilt_deg=-10,
            l_hip_deg=l_h, l_knee_deg=l_k,
            r_hip_deg=r_h, r_knee_deg=r_k,
            l_sh_deg=l_s, l_el_deg=l_e,
            r_sh_deg=r_s, r_el_deg=r_e,
            scarf_speed=3.5,
        )

    # ------------------------------------------------------------------
    # ACT 5 (0.85 - 1.00): Summit Peak Victory Jump & Fireworks!
    # ------------------------------------------------------------------
    else:
        local = (p - 0.85) / 0.15
        summit_y = 860
        draw.polygon([(120, h), (420, summit_y), (660, summit_y), (960, h)], fill=(22, 30, 48, 250))
        draw.rounded_rectangle([(350, summit_y), (730, summit_y + 42)], radius=16, fill=(250, 204, 21, 255))

        confetti_cols = [(250, 204, 21), (56, 189, 248), (244, 114, 182), (74, 222, 128)]
        for i in range(28):
            ang = i * 0.45
            dist = ((t * 210 + i * 37) % 440)
            px = 540 + math.cos(ang + t * 0.5) * dist
            py = 720 - math.sin(abs(ang)) * dist * 0.9 + (dist * dist) * 0.0012
            col = confetti_cols[i % len(confetti_cols)]
            alpha = int(max(0.0, 1.0 - dist / 440.0) * 235)
            draw.ellipse([(px - 6, py - 6), (px + 6, py + 6)], fill=(col[0], col[1], col[2], alpha))

        jump_phase = abs(math.sin(t * 4.5))
        jump_h = (jump_phase ** 1.6) * 58
        hip_x = 540
        hip_y = summit_y - 125 - jump_h

        arm_wave = math.sin(t * 9.0) * 14
        draw_articulated_stickman(
            draw, hip_x, hip_y, t,
            spine_deg=0,
            head_tilt_deg=-10,
            l_hip_deg=-24 - jump_phase * 10,
            l_knee_deg=6 + jump_phase * 10,
            r_hip_deg=24 + jump_phase * 10,
            r_knee_deg=6 + jump_phase * 10,
            l_sh_deg=-126 + arm_wave,
            l_el_deg=-22,
            r_sh_deg=126 - arm_wave,
            r_el_deg=22,
            scale=1.12,
            outline_glow=(250, 204, 21, 95),
            scarf_speed=2.6,
        )

    return draw
