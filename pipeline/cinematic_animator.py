import math
from typing import List, Optional, Tuple
from PIL import Image, ImageDraw


INK = (12, 14, 20, 255)
SHADOW_COL = (148, 163, 184, 255)
MID_COL = (226, 232, 240, 255)
LIT_COL = (255, 255, 255, 255)


def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else (hi if v > hi else v)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * clamp(t)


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


def _draw_shaded_capsule(
    draw: ImageDraw.ImageDraw,
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    width: int,
    light_dir: int = 1,
    outline_w: int = 4,
    back_tint: bool = False,
) -> None:
    x1, y1 = p1
    x2, y2 = p2

    # 1. Dark ink outline
    ow = width + outline_w * 2
    ro = ow / 2.0
    draw.line([(x1, y1), (x2, y2)], fill=INK, width=ow)
    draw.ellipse([(x1 - ro, y1 - ro), (x1 + ro, y1 + ro)], fill=INK)
    draw.ellipse([(x2 - ro, y2 - ro), (x2 + ro, y2 + ro)], fill=INK)

    # 2. Shaded base tone
    base_col = (176, 188, 204, 255) if back_tint else SHADOW_COL
    r_base = width / 2.0
    draw.line([(x1, y1), (x2, y2)], fill=base_col, width=width)
    draw.ellipse([(x1 - r_base, y1 - r_base), (x1 + r_base, y1 + r_base)], fill=base_col)
    draw.ellipse([(x2 - r_base, y2 - r_base), (x2 + r_base, y2 + r_base)], fill=base_col)

    # 3. Lit highlight shifted toward light source
    hi_col = (224, 232, 242, 255) if back_tint else LIT_COL
    hi_w = max(3, int(width * 0.65))
    r_hi = hi_w / 2.0
    dx = light_dir * max(1.5, width * 0.16)
    dy = -max(1.0, width * 0.10)
    draw.line([(x1 + dx, y1 + dy), (x2 + dx, y2 + dy)], fill=hi_col, width=hi_w)
    draw.ellipse([(x1 + dx - r_hi, y1 + dy - r_hi), (x1 + dx + r_hi, y1 + dy + r_hi)], fill=hi_col)
    draw.ellipse([(x2 + dx - r_hi, y2 + dy - r_hi), (x2 + dx + r_hi, y2 + dy + r_hi)], fill=hi_col)


def _draw_shaded_hand(
    draw: ImageDraw.ImageDraw,
    hx: float,
    hy: float,
    scale: float,
    facing: int,
    pose: str = "relaxed",
    back_tint: bool = False,
) -> None:
    s = scale
    ow = max(2, int(3 * s))
    fill_col = (203, 213, 225, 255) if back_tint else LIT_COL
    rx, ry = 10 * s, 13 * s
    if pose == "fist":
        rx, ry = 11 * s, 11 * s
    elif pose == "wave":
        rx, ry = 12 * s, 14 * s

    draw.ellipse([(hx - rx - ow, hy - ry - ow), (hx + rx + ow, hy + ry + ow)], fill=INK)
    draw.ellipse([(hx - rx, hy - ry), (hx + rx, hy + ry)], fill=fill_col)
    if pose == "relaxed":
        # Cute subtle finger notches
        for dy in (4 * s, 9 * s):
            draw.line([(hx + facing * 2 * s, hy + dy), (hx + facing * 9 * s, hy + dy + 2 * s)], fill=INK, width=max(1, int(2 * s)))
    elif pose == "thumb_up":
        tx, ty = hx, hy - 14 * s
        draw.line([(hx, hy - 4 * s), (tx, ty)], fill=INK, width=max(4, int(9 * s)))
        draw.line([(hx, hy - 4 * s), (tx, ty)], fill=fill_col, width=max(2, int(5 * s)))


def _draw_shaded_foot(
    draw: ImageDraw.ImageDraw,
    ax: float,
    ay: float,
    scale: float,
    facing: int,
    lift_deg: float = 0.0,
    back_tint: bool = False,
) -> None:
    s = scale
    ow = max(2, int(3.5 * s))
    fill_col = (195, 206, 220, 255) if back_tint else LIT_COL
    rad = math.radians(lift_deg * facing)
    fx = ax + math.cos(rad) * (24 * s) * facing
    fy = ay + math.sin(rad) * (10 * s)
    cx = (ax + fx) * 0.5
    cy = max(ay, fy) + 3 * s
    rx, ry = 18 * s, 9 * s
    draw.rounded_rectangle([(cx - rx - ow, cy - ry - ow), (cx + rx + ow, cy + ry + ow)], radius=int(8 * s), fill=INK)
    draw.rounded_rectangle([(cx - rx, cy - ry), (cx + rx, cy + ry)], radius=int(7 * s), fill=fill_col)


def draw_shaded_stickman(
    draw: ImageDraw.ImageDraw,
    hip_x: float,
    hip_y: float,
    t: float,
    spine_deg: float = 0.0,
    head_tilt_deg: float = 0.0,
    l_hip_deg: float = -15.0,
    l_knee_deg: float = 12.0,
    r_hip_deg: float = 15.0,
    r_knee_deg: float = 12.0,
    l_sh_deg: float = -22.0,
    l_el_deg: float = 28.0,
    r_sh_deg: float = 22.0,
    r_el_deg: float = 28.0,
    mood: str = "sad",
    hand_pose: str = "relaxed",
    scale: float = 1.0,
    facing: int = 1,
    light_dir: int = 1,
    ground_y: Optional[float] = None,
    aura_alpha: int = 0,
) -> Tuple[float, float]:
    """Draws the 3D-shaded white cartoon stickman matching the reference look."""
    s = scale
    torso_len = 104 * s
    neck_len = 14 * s
    head_r = 52 * s
    thigh_len = 56 * s
    shin_len = 54 * s
    uarm_len = 48 * s
    farm_len = 46 * s

    ow = max(2, int(4 * s))
    w_torso = max(8, int(15 * s))
    w_limb = max(7, int(12 * s))

    def f_ang(deg: float) -> float:
        return deg * facing

    # Warm contact shadow on floor
    if ground_y is not None:
        dist = max(0.0, ground_y - (hip_y + 112 * s))
        sh_scale = clamp(1.0 - dist / 240.0, 0.35, 1.0)
        rx, ry = 54 * s * sh_scale, 13 * s * sh_scale
        draw.ellipse(
            [(hip_x - rx, ground_y - ry), (hip_x + rx, ground_y + ry)],
            fill=(10, 6, 4, int(150 * sh_scale)),
        )

    sh_x, sh_y = _up_endpoint(hip_x, hip_y, f_ang(spine_deg), torso_len)
    nk_x, nk_y = _up_endpoint(sh_x, sh_y, f_ang(spine_deg + head_tilt_deg * 0.4), neck_len)
    hd_x, hd_y = _up_endpoint(nk_x, nk_y, f_ang(spine_deg + head_tilt_deg), head_r * 0.88)

    lk_x, lk_y = _limb_endpoint(hip_x, hip_y, f_ang(l_hip_deg), thigh_len)
    la_x, la_y = _limb_endpoint(lk_x, lk_y, f_ang(l_hip_deg - l_knee_deg), shin_len)
    rk_x, rk_y = _limb_endpoint(hip_x, hip_y, f_ang(r_hip_deg), thigh_len)
    ra_x, ra_y = _limb_endpoint(rk_x, rk_y, f_ang(r_hip_deg - r_knee_deg), shin_len)

    le_x, le_y = _limb_endpoint(sh_x, sh_y, f_ang(l_sh_deg), uarm_len)
    lh_x, lh_y = _limb_endpoint(le_x, le_y, f_ang(l_sh_deg + l_el_deg), farm_len)
    re_x, re_y = _limb_endpoint(sh_x, sh_y, f_ang(r_sh_deg), uarm_len)
    rh_x, rh_y = _limb_endpoint(re_x, re_y, f_ang(r_sh_deg + r_el_deg), farm_len)

    # Optional golden inspiration aura
    if aura_alpha > 0:
        for r_a, mult in [(125 * s, 0.35), (85 * s, 0.65)]:
            draw.ellipse(
                [(hip_x - r_a, (hip_y + hd_y) * 0.5 - r_a), (hip_x + r_a, (hip_y + hd_y) * 0.5 + r_a)],
                fill=(251, 191, 36, int(aura_alpha * mult)),
            )

    # Back arm & back leg
    _draw_shaded_capsule(draw, (sh_x, sh_y), (le_x, le_y), w_limb, light_dir, ow, back_tint=True)
    _draw_shaded_capsule(draw, (le_x, le_y), (lh_x, lh_y), w_limb, light_dir, ow, back_tint=True)
    _draw_shaded_hand(draw, lh_x, lh_y, s, facing, hand_pose, back_tint=True)

    _draw_shaded_capsule(draw, (hip_x, hip_y), (lk_x, lk_y), w_limb, light_dir, ow, back_tint=True)
    _draw_shaded_capsule(draw, (lk_x, lk_y), (la_x, la_y), w_limb, light_dir, ow, back_tint=True)
    _draw_shaded_foot(draw, la_x, la_y, s, facing, lift_deg=l_hip_deg * 0.2, back_tint=True)

    # Torso
    _draw_shaded_capsule(draw, (hip_x, hip_y), (sh_x, sh_y), w_torso, light_dir, ow)

    # Front leg
    _draw_shaded_capsule(draw, (hip_x, hip_y), (rk_x, rk_y), w_limb, light_dir, ow)
    _draw_shaded_capsule(draw, (rk_x, rk_y), (ra_x, ra_y), w_limb, light_dir, ow)
    _draw_shaded_foot(draw, ra_x, ra_y, s, facing, lift_deg=r_hip_deg * 0.2)

    # Volumetric 3D-shaded Round Head
    draw.ellipse([(hd_x - head_r - ow, hd_y - head_r - ow), (hd_x + head_r + ow, hd_y + head_r + ow)], fill=INK)
    # Shadow sphere base
    draw.ellipse([(hd_x - head_r, hd_y - head_r), (hd_x + head_r, hd_y + head_r)], fill=SHADOW_COL)
    # Midtone sphere shifted toward light
    r_mid = head_r * 0.93
    draw.ellipse(
        [(hd_x + light_dir * 4 * s - r_mid, hd_y - 4 * s - r_mid),
         (hd_x + light_dir * 4 * s + r_mid, hd_y - 4 * s + r_mid)],
        fill=MID_COL,
    )
    # Bright lit sphere core
    r_lit = head_r * 0.78
    draw.ellipse(
        [(hd_x + light_dir * 8 * s - r_lit, hd_y - 7 * s - r_lit),
         (hd_x + light_dir * 8 * s + r_lit, hd_y - 7 * s + r_lit)],
        fill=LIT_COL,
    )

    # Two expressive 3/4-profile cartoon eyes (matching reference!)
    blink = (t % 3.4) > 3.26
    eye_y = hd_y - 4 * s + math.sin(math.radians(head_tilt_deg)) * 6 * s
    eye_far_x = hd_x + facing * 28 * s
    eye_near_x = hd_x + facing * 6 * s

    for ex, ew, eh in [(eye_far_x, 9.5 * s, 12.5 * s), (eye_near_x, 11.5 * s, 13.5 * s)]:
        if blink:
            draw.line([(ex - ew, eye_y), (ex + ew, eye_y)], fill=INK, width=max(2, int(3.5 * s)))
        else:
            if mood == "surprised":
                ew *= 1.15
                eh *= 1.18
            draw.ellipse([(ex - ew, eye_y - eh), (ex + ew, eye_y + eh)], fill=LIT_COL, outline=INK, width=max(2, int(3 * s)))
            px = ex + facing * 2.8 * s
            py = eye_y + (2 * s if mood == "sad" else 0)
            pr = 4.5 * s
            draw.ellipse([(px - pr, py - pr), (px + pr, py + pr)], fill=INK)
            draw.ellipse([(px - 1.5 * s, py - 2.5 * s), (px + 1.5 * s, py + 0.5 * s)], fill=LIT_COL)

        # Eyebrow / eyelid expression
        by = eye_y - eh - 5 * s
        if mood == "sad":
            # Worried / sad tilted brow
            slope = 4 * s * (-1 if ex == eye_near_x else 1) * facing
            draw.line([(ex - ew, by - slope), (ex + ew, by + slope)], fill=INK, width=max(2, int(3 * s)))
        elif mood == "determined":
            draw.line([(ex - ew, by - 2 * s * facing), (ex + ew, by + 3 * s * facing)], fill=INK, width=max(2, int(3.5 * s)))
        elif mood == "surprised":
            draw.arc([(ex - ew, by - 7 * s), (ex + ew, by + 3 * s)], 190, 350, fill=INK, width=max(2, int(3 * s)))

    # Expressive mouth
    mx = hd_x + facing * 17 * s
    my = hd_y + 23 * s
    if mood == "sad":
        draw.arc([(mx - 11 * s, my), (mx + 11 * s, my + 12 * s)], 195, 345, fill=INK, width=max(2, int(3.2 * s)))
    elif mood == "surprised":
        draw.ellipse([(mx - 6 * s, my - 4 * s), (mx + 6 * s, my + 8 * s)], fill=(30, 41, 59, 255), outline=INK, width=max(2, int(2.5 * s)))
    elif mood == "happy":
        draw.chord([(mx - 13 * s, my - 7 * s), (mx + 13 * s, my + 13 * s)], 0, 180, fill=(225, 29, 72, 255), outline=INK, width=max(2, int(2.8 * s)))
        draw.line([(mx - 11 * s, my + 2 * s), (mx + 11 * s, my + 2 * s)], fill=LIT_COL, width=max(2, int(3.5 * s)))
    else:
        draw.arc([(mx - 11 * s, my - 5 * s), (mx + 11 * s, my + 7 * s)], 15, 165, fill=INK, width=max(2, int(3.2 * s)))

    # Front arm
    _draw_shaded_capsule(draw, (sh_x, sh_y), (re_x, re_y), w_limb, light_dir, ow)
    _draw_shaded_capsule(draw, (re_x, re_y), (rh_x, rh_y), w_limb, light_dir, ow)
    _draw_shaded_hand(draw, rh_x, rh_y, s, facing, hand_pose)

    return hd_x, hd_y


def build_moody_room_base(w: int, h: int) -> Image.Image:
    """Pre-renders the warm dark atmospheric room & wooden plank floor spotlight."""
    img = Image.new("RGB", (w, h), (10, 8, 7))
    draw = ImageDraw.Draw(img, "RGBA")

    floor_y = 1140
    # Moody warm vignette walls (subtle vertical gradient + warm wall glow around mirror)
    for y in range(0, floor_y, 12):
        ratio = y / float(floor_y)
        r = int(12 + 26 * (ratio ** 1.6))
        g = int(10 + 16 * (ratio ** 1.6))
        b = int(10 + 10 * (ratio ** 1.6))
        draw.rectangle([(0, y), (w, y + 12)], fill=(r, g, b, 255))

    # Warm ambient glow on wall behind spotlight center
    spot_cx, spot_cy = int(w * 0.54), floor_y - 120
    for rad, a in [(460, 22), (320, 35), (200, 48)]:
        draw.ellipse([(spot_cx - rad, spot_cy - rad), (spot_cx + rad, spot_cy + rad)], fill=(180, 95, 25, a))

    # Wooden floor base
    for y in range(floor_y, h, 8):
        ratio = (y - floor_y) / float(h - floor_y)
        r = int(68 - 46 * (ratio ** 0.85))
        g = int(34 - 24 * (ratio ** 0.85))
        b = int(14 - 10 * (ratio ** 0.85))
        draw.rectangle([(0, y), (w, y + 8)], fill=(r, g, b, 255))

    # Warm amber spotlight pool on wooden floor
    for rx, ry, a in [(420, 145, 28), (300, 105, 42), (190, 68, 55)]:
        draw.ellipse(
            [(spot_cx - rx, floor_y + 45 - ry), (spot_cx + rx, floor_y + 45 + ry)],
            fill=(217, 119, 32, a),
        )

    # Perspective wooden floorboard lines
    vp_x, vp_y = int(w * 0.50), floor_y - 420
    for i in range(-8, 9):
        bx = int(w * 0.5 + i * 165)
        tx = int(vp_x + (bx - vp_x) * 0.38)
        draw.line([(tx, floor_y), (bx, h)], fill=(28, 12, 5, 130), width=4)

    # Horizontal plank seams
    for y_off in (42, 105, 190, 305, 455):
        py = floor_y + y_off
        if py < h:
            draw.line([(0, py), (w, py)], fill=(24, 10, 4, 110), width=3)

    # Wall baseboard molding
    draw.rectangle([(0, floor_y - 16), (w, floor_y + 4)], fill=(38, 22, 14, 255))
    draw.line([(0, floor_y - 16), (w, floor_y - 16)], fill=(78, 45, 24, 180), width=3)

    return img


def _draw_ornate_mirror_with_reflection(
    frame: Image.Image,
    mx: int,
    my: int,
    mw: int,
    mh: int,
    t: float,
    refl_hip_x: float,
    refl_hip_y: float,
    refl_mood: str,
    refl_spine: float,
    refl_head_tilt: float,
    refl_l_sh: float,
    refl_l_el: float,
    refl_r_sh: float,
    refl_r_el: float,
    refl_l_hip: float,
    refl_l_knee: float,
    refl_r_hip: float,
    refl_r_knee: float,
    refl_aura: int = 0,
    shimmer: float = 0.0,
) -> None:
    draw = ImageDraw.Draw(frame, "RGBA")

    # Floor shadow under mirror
    draw.ellipse([(mx - 20, my + mh - 14), (mx + mw + 20, my + mh + 22)], fill=(8, 4, 2, 175))

    # Ornate dark wood frame + inner gold bevel
    fw = 28
    draw.rounded_rectangle([(mx - fw, my - fw), (mx + mw + fw, my + mh + fw)], radius=14, fill=(42, 23, 12, 255), outline=(18, 9, 4, 255), width=5)
    # Carved corner ornaments
    for cx, cy in [(mx - fw + 10, my - fw + 10), (mx + mw + fw - 10, my - fw + 10), (mx - fw + 10, my + mh + fw - 10), (mx + mw + fw - 10, my + mh + fw - 10)]:
        draw.ellipse([(cx - 14, cy - 14), (cx + 14, cy + 14)], fill=(69, 39, 18, 255), outline=(22, 12, 6, 255), width=3)
    draw.rounded_rectangle([(mx - 8, my - 8), (mx + mw + 8, my + mh + 8)], radius=6, fill=(92, 56, 28, 255), outline=(120, 75, 38, 255), width=3)

    # Render live reflection clipped cleanly inside mirror glass!
    glass = Image.new("RGB", (mw, mh), (26, 28, 36))
    g_draw = ImageDraw.Draw(glass, "RGBA")

    # Subtle glass gradient inside mirror
    for y in range(0, mh, 16):
        c = int(26 + 24 * (y / float(mh)))
        g_draw.rectangle([(0, y), (mw, y + 16)], fill=(c, c + 3, c + 8, 255))

    if refl_aura > 0:
        g_draw.ellipse(
            [(mw * 0.5 - 160, mh * 0.4 - 160), (mw * 0.5 + 160, mh * 0.4 + 160)],
            fill=(251, 191, 36, min(140, refl_aura)),
        )

    draw_shaded_stickman(
        g_draw,
        hip_x=refl_hip_x,
        hip_y=refl_hip_y,
        t=t,
        spine_deg=refl_spine,
        head_tilt_deg=refl_head_tilt,
        l_hip_deg=refl_l_hip,
        l_knee_deg=refl_l_knee,
        r_hip_deg=refl_r_hip,
        r_knee_deg=refl_r_knee,
        l_sh_deg=refl_l_sh,
        l_el_deg=refl_l_el,
        r_sh_deg=refl_r_sh,
        r_el_deg=refl_r_el,
        mood=refl_mood,
        hand_pose="fist" if refl_aura > 0 else "relaxed",
        scale=1.02,
        facing=-1,
        light_dir=-1,
        aura_alpha=refl_aura,
    )

    # Subtle glass diagonal sheen & golden magic shimmer
    g_draw.polygon([(0, 0), (mw * 0.35, 0), (0, mh * 0.42)], fill=(255, 255, 255, 16))
    g_draw.polygon([(mw * 0.48, 0), (mw * 0.60, 0), (0, mh * 0.72), (0, mh * 0.58)], fill=(255, 255, 255, 12))
    if shimmer > 0.02:
        g_draw.rectangle([(0, 0), (mw, mh)], fill=(253, 224, 71, int(shimmer * 180)))

    frame.paste(glass, (mx, my))


def render_cinematic_stickman_scene(
    frame: Image.Image,
    room_base: Image.Image,
    t: float,
    duration: float,
) -> ImageDraw.ImageDraw:
    """Renders 5-act moody 3D-shaded Cartoon Stickman Mirror Story at 30fps."""
    w, h = frame.size
    frame.paste(room_base, (0, 0))
    draw = ImageDraw.Draw(frame, "RGBA")

    p = clamp(t / max(duration, 0.1))
    floor_y = 1140

    # Floating atmospheric dust motes in the warm spotlight
    for i in range(18):
        dx = int((220 + i * 47 + math.sin(t * 0.9 + i) * 32) % w)
        dy = int(340 + ((i * 83 - t * (22 + (i % 4) * 8)) % 760))
        dr = 2 + (i % 3)
        alpha = int(75 + 55 * math.sin(t * 2.5 + i))
        draw.ellipse([(dx - dr, dy - dr), (dx + dr, dy + dr)], fill=(253, 224, 71, alpha))

    # ------------------------------------------------------------------
    # ACT 1 (0.00 - 0.24): Moody Mirror Scene (Matches Reference Screenshot!)
    # Stickman walks slowly up to the ornate mirror & looks at sad reflection
    # ------------------------------------------------------------------
    if p < 0.24:
        local = p / 0.24
        walk_p = smoothstep(min(1.0, local / 0.68))
        hero_x = lerp(190, 390, walk_p)
        cyc = t * 4.8 * (1.0 - smoothstep((local - 0.58) / 0.15))
        stride = math.sin(cyc)
        bob = abs(math.cos(cyc)) * 6 if local < 0.68 else math.sin(t * 2.6) * 2
        hero_y = floor_y - 108 - bob

        # Reflection inside ornate mirror tracks stickman approaching!
        mx, my, mw, mh = 560, 620, 360, 505
        refl_x = lerp(mw + 85, mw * 0.45, walk_p)
        _draw_ornate_mirror_with_reflection(
            frame, mx, my, mw, mh, t,
            refl_hip_x=refl_x,
            refl_hip_y=mh - 108 - bob,
            refl_mood="sad",
            refl_spine=16,
            refl_head_tilt=12,
            refl_l_sh=10 - stride * 12,
            refl_l_el=20,
            refl_r_sh=14 + stride * 12,
            refl_r_el=20,
            refl_l_hip=stride * 18,
            refl_l_knee=max(10, -stride * 18 + 14),
            refl_r_hip=-stride * 18,
            refl_r_knee=max(10, stride * 18 + 14),
        )

        draw_shaded_stickman(
            draw, hero_x, hero_y, t,
            spine_deg=16,
            head_tilt_deg=12,
            l_hip_deg=stride * 18,
            l_knee_deg=max(10, -stride * 18 + 14),
            r_hip_deg=-stride * 18,
            r_knee_deg=max(10, stride * 18 + 14),
            l_sh_deg=10 - stride * 12,
            l_el_deg=20,
            r_sh_deg=14 + stride * 12,
            r_el_deg=20,
            mood="sad",
            hand_pose="relaxed",
            scale=1.08,
            facing=1,
            light_dir=1,
            ground_y=floor_y,
        )

    # ------------------------------------------------------------------
    # ACT 2 (0.24 - 0.46): The Reflection Transforms Into Strong Hero!
    # ------------------------------------------------------------------
    elif p < 0.46:
        local = (p - 0.24) / 0.22
        mx, my, mw, mh = 560, 620, 360, 505
        shimmer = math.sin(clamp(local / 0.35) * math.pi) * 0.75 if local < 0.35 else 0.0
        trans_p = smoothstep((local - 0.12) / 0.35)

        refl_aura = int(lerp(0, 185, trans_p))
        refl_spine = lerp(16, -3, trans_p)
        refl_head_tilt = lerp(12, -8, trans_p)
        refl_r_sh = lerp(14, 92, trans_p)
        refl_r_el = lerp(20, 12, trans_p)
        refl_l_sh = lerp(10, -30, trans_p)
        refl_l_el = lerp(20, 82, trans_p)

        _draw_ornate_mirror_with_reflection(
            frame, mx, my, mw, mh, t,
            refl_hip_x=mw * 0.48,
            refl_hip_y=mh - 110 - math.sin(t * 3.5) * 3,
            refl_mood="determined" if trans_p > 0.4 else "sad",
            refl_spine=refl_spine,
            refl_head_tilt=refl_head_tilt,
            refl_l_sh=refl_l_sh,
            refl_l_el=refl_l_el,
            refl_r_sh=refl_r_sh,
            refl_r_el=refl_r_el,
            refl_l_hip=-15,
            refl_l_knee=10,
            refl_r_hip=15,
            refl_r_knee=10,
            refl_aura=refl_aura,
            shimmer=shimmer,
        )

        # Outside hero reacts in awe, then straightens up!
        react_p = smoothstep((local - 0.45) / 0.45)
        draw_shaded_stickman(
            draw, 390, floor_y - 108 - math.sin(t * 3.0) * 2, t,
            spine_deg=lerp(8, -2, react_p),
            head_tilt_deg=lerp(-8, -4, react_p),
            l_hip_deg=-15, l_knee_deg=12,
            r_hip_deg=15, r_knee_deg=12,
            l_sh_deg=lerp(-18, -32, react_p),
            l_el_deg=lerp(85, 92, react_p),
            r_sh_deg=lerp(45, 32, react_p),
            r_el_deg=lerp(80, 92, react_p),
            mood="determined" if react_p > 0.5 else "surprised",
            hand_pose="fist" if react_p > 0.5 else "relaxed",
            scale=1.08,
            facing=1,
            light_dir=1,
            ground_y=floor_y,
            aura_alpha=int(react_p * 110),
        )

    # ------------------------------------------------------------------
    # ACT 3 (0.46 - 0.72): Walking Boldly Toward Glowing Doorway / Climbing!
    # ------------------------------------------------------------------
    elif p < 0.72:
        local = (p - 0.46) / 0.26
        # Warm golden doorway opening on the right with dramatic light beam!
        door_x = int(lerp(860, 740, smoothstep(local)))
        door_top = 560
        draw.polygon(
            [(door_x, door_top), (door_x + 220, door_top), (door_x + 40, floor_y), (door_x - 420, floor_y)],
            fill=(251, 191, 36, int(lerp(55, 115, local))),
        )
        draw.rounded_rectangle(
            [(door_x, door_top), (door_x + 230, floor_y)],
            radius=12,
            fill=(253, 224, 71, 220),
            outline=(69, 39, 18, 255),
            width=12,
        )

        # Confident purposeful stride across the lit floorboards!
        cyc = t * 7.8
        stride = math.sin(cyc)
        bob = abs(math.cos(cyc)) * 10
        hero_x = lerp(280, 620, smoothstep(local))
        hero_y = floor_y - 110 - bob

        draw_shaded_stickman(
            draw, hero_x, hero_y, t,
            spine_deg=14,
            head_tilt_deg=-6,
            l_hip_deg=stride * 38,
            l_knee_deg=max(10, -stride * 42 + 24),
            r_hip_deg=-stride * 38,
            r_knee_deg=max(10, stride * 42 + 24),
            l_sh_deg=-stride * 34,
            l_el_deg=65,
            r_sh_deg=stride * 34,
            r_el_deg=65,
            mood="determined",
            hand_pose="fist",
            scale=1.10,
            facing=1,
            light_dir=1,
            ground_y=floor_y,
            aura_alpha=95,
        )

    # ------------------------------------------------------------------
    # ACT 4 (0.72 - 0.88): Stepping Up Spotlight Pedestal!
    # ------------------------------------------------------------------
    elif p < 0.88:
        local = (p - 0.72) / 0.16
        # Dramatic golden spotlight cone from above
        draw.polygon([(380, 0), (700, 0), (920, floor_y), (160, floor_y)], fill=(251, 191, 36, 52))

        steps = [(170, floor_y - 90, 410, floor_y), (400, floor_y - 190, 690, floor_y)]
        for x1, y1, x2, y2 in steps:
            draw.rounded_rectangle([(x1, y1), (x2, y2)], radius=10, fill=(68, 36, 16, 255), outline=(22, 12, 5, 255), width=5)
            draw.line([(x1 + 6, y1 + 4), (x2 - 6, y1 + 4)], fill=(251, 191, 36, 190), width=4)

        eased = smoothstep(local)
        hero_x = lerp(290, 540, eased)
        arc = math.sin(local * math.pi) * 85
        foot_y = lerp(floor_y - 90, floor_y - 190, eased) - arc
        hero_y = foot_y - 110

        in_air = 0.15 < local < 0.85
        draw_shaded_stickman(
            draw, hero_x, hero_y, t,
            spine_deg=12,
            head_tilt_deg=-8,
            l_hip_deg=-38 if in_air else -18,
            l_knee_deg=55 if in_air else 16,
            r_hip_deg=38 if in_air else 18,
            r_knee_deg=32 if in_air else 16,
            l_sh_deg=-45, l_el_deg=60,
            r_sh_deg=105 if in_air else 35,
            r_el_deg=25,
            mood="happy" if local > 0.7 else "determined",
            hand_pose="fist",
            scale=1.12,
            facing=1,
            light_dir=1,
            ground_y=lerp(floor_y - 90, floor_y - 190, eased),
            aura_alpha=125,
        )

    # ------------------------------------------------------------------
    # ACT 5 (0.88 - 1.00): Victory Spotlight Smile & Celebration!
    # ------------------------------------------------------------------
    else:
        draw.polygon([(360, 0), (720, 0), (960, floor_y), (120, floor_y)], fill=(251, 191, 36, 70))
        draw.rounded_rectangle([(350, floor_y - 190), (730, floor_y)], radius=12, fill=(68, 36, 16, 255), outline=(22, 12, 5, 255), width=5)
        draw.line([(358, floor_y - 186), (722, floor_y - 186)], fill=(253, 224, 71, 220), width=5)

        # Warm golden embers rising around him
        for i in range(20):
            ex = 540 + math.sin(i * 1.4 + t * 1.8) * (120 + (i % 4) * 55)
            ey = (floor_y - 180) - ((t * 150 + i * 35) % 420)
            er = 3 + (i % 4)
            draw.ellipse([(ex - er, ey - er), (ex + er, ey + er)], fill=(253, 224, 71, 210))

        jump_phase = abs(math.sin(t * 4.0))
        jump_h = (jump_phase ** 1.6) * 32
        hero_y = (floor_y - 190) - 112 - jump_h
        wave = math.sin(t * 8.0) * 12

        draw_shaded_stickman(
            draw, 540, hero_y, t,
            spine_deg=0,
            head_tilt_deg=-6,
            l_hip_deg=-20, l_knee_deg=10,
            r_hip_deg=20, r_knee_deg=10,
            l_sh_deg=-105 + wave, l_el_deg=-35,
            r_sh_deg=105 - wave, r_el_deg=35,
            mood="happy",
            hand_pose="wave",
            scale=1.18,
            facing=1,
            light_dir=1,
            ground_y=floor_y - 190,
            aura_alpha=155,
        )

    return draw
