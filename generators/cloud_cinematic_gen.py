"""
Prestigious Luxury Motion Graphics Engine (Real Google Cairo TTF + Native FFmpeg).
Restores the refined, high-prestige ("هيبة") look of the original HTML5 engine:
- Bundled static Google Cairo fonts (Cairo-900 / Cairo-700 / Cairo-400) — identical on Windows & Linux
- Velvety noir radial studio glow + delicate masked architectural grid + golden stardust particles
- Glowing rounded emblem frame with geometric diamond monogram (or uploaded logo)
- Refined dark translucent eyebrow pill with glowing accent dot
- Delicate 1px frosted glass cards, tapering gold hairlines, sleek minimalist brand chips
- Restrained 3% camera drift + soft fade transitions + stream-copy concat (<45MB RAM on Render Free Tier)
- 100% WYSIWYG interactive preview via build_cinematic_preview_html()
"""
from __future__ import annotations

import base64
import gc
import io
import json
import math
import os
import subprocess
import time
import imageio_ffmpeg
from mutagen.mp3 import MP3
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
from generators.cinematic_models import MODEL_CONFIGS
from generators.design_engine import resolve_palette_pil
from generators.image_gen import (
    FONT_BOLD_CANDIDATES,
    FONT_REG_CANDIDATES,
    _fit_image_contain,
    _fit_image_cover,
    _pick_font,
    shape_ar,
    wrap_ar,
)


def _hex_to_rgb(hx: str, fallback: tuple[int, int, int] = (10, 12, 18)) -> tuple[int, int, int]:
    try:
        s = (hx or "").strip().lstrip("#")
        if len(s) == 3:
            s = "".join(c * 2 for c in s)
        return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
    except Exception:
        return fallback


def _resolve_model_theme(theme_name: str, cinematic_model: str = "") -> dict:
    """Resolve exact colors from MODEL_CONFIGS when a cinematic model is selected."""
    if cinematic_model and cinematic_model in MODEL_CONFIGS:
        mc = MODEL_CONFIGS[cinematic_model]
        bg = _hex_to_rgb(mc["bg"], (6, 8, 14))
        ac = _hex_to_rgb(mc["ac"], (232, 185, 84))
        ac2 = _hex_to_rgb(mc["ac2"], ac)
        fg = _hex_to_rgb(mc["fg"], (255, 255, 255))
        mut = _hex_to_rgb(mc["mut"], (200, 200, 210))
        btn_fg = _hex_to_rgb(mc["btn_fg"], (14, 12, 8))
        is_light = bool(mc.get("light", False))
        # Derive harmonious secondary shade for radial wash & card
        bg_bot = tuple(min(255, max(0, int(c * (0.94 if is_light else 1.25) + ac[i] * 0.14))) for i, c in enumerate(bg))
        card_bg = (255, 255, 255) if is_light else tuple(min(255, int(c * 1.15 + 12)) for c in bg)
        return {
            "bg_top": bg,
            "bg_bottom": bg_bot,
            "card_bg": card_bg,
            "accent": ac,
            "accent2": ac2,
            "accent_text": btn_fg,
            "text": fg,
            "muted": mut,
            "is_light": is_light,
            "motion": mc.get("motion", "spotlight"),
            "split_bot": _hex_to_rgb(mc.get("split_bot", "#f7f2e8"), (247, 242, 232)) if mc.get("split_bot") else None,
        }
    th = dict(resolve_palette_pil(theme_name))
    th["motion"] = ""
    th["split_bot"] = None
    return th


def _paint_model_signature_stage(
    bg: Image.Image,
    motion: str,
    theme: dict,
    store_name: str,
    badge_text: str,
    offer_badge: str,
    brand_list: list[str],
    f_sm,
) -> Image.Image:
    """Paint the unmistakable visual identity of each of the 20 cinematic models."""
    if not motion:
        return bg
    w, h = bg.size
    ac = theme["accent"]
    ac2 = theme.get("accent2", ac)
    is_light = theme.get("is_light", False)
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    if motion == "spotlight":
        # Golden conical overhead spotlight beam + diagonal flare
        beam = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        bd = ImageDraw.Draw(beam)
        bd.polygon([(w // 2 - 48, -20), (w // 2 + 48, -20), (w + 90, int(h * 0.88)), (-90, int(h * 0.88))], fill=ac + (38,))
        bd.polygon([(int(w * 0.16), 0), (int(w * 0.34), 0), (int(w * 0.08), h), (int(-w * 0.08), h)], fill=ac2 + (18,))
        beam = beam.filter(ImageFilter.GaussianBlur(radius=38))
        bg = Image.alpha_composite(bg, beam)
    elif motion == "slam":
        cx, cy = w // 2, h // 2
        for rad, alpha in ((int(w * 0.28), 75), (int(w * 0.44), 52), (int(w * 0.62), 34)):
            od.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=ac + (alpha,), width=3)
        # Sharp HUD corner brackets
        bl, bm = 42, 26
        for (x0, y0, dx, dy) in ((bm, bm, 1, 1), (w - bm, bm, -1, 1), (bm, h - bm, 1, -1), (w - bm, h - bm, -1, -1)):
            od.line([(x0, y0), (x0 + bl * dx, y0)], fill=ac + (185,), width=4)
            od.line([(x0, y0), (x0, y0 + bl * dy)], fill=ac + (185,), width=4)
    elif motion == "curtain":
        split_y = int(h * 0.50)
        sb = theme.get("split_bot") or (247, 242, 232)
        od.rectangle([0, split_y, w, h], fill=sb + (235,))
        od.rectangle([0, split_y - 4, w, split_y + 4], fill=ac + (245,))
    elif motion in ("cards3d", "synthwave"):
        hz_y = int(h * 0.62)
        glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(glow).ellipse([-80, hz_y - 55, w + 80, hz_y + 65], fill=ac + (75,))
        glow = glow.filter(ImageFilter.GaussianBlur(radius=42))
        bg = Image.alpha_composite(bg, glow)
        # Perspective floor grid
        for i_v in range(-6, 7):
            x_bot = w // 2 + i_v * int(w * 0.21)
            x_top = w // 2 + i_v * int(w * 0.045)
            od.line([(x_top, hz_y), (x_bot, h)], fill=ac + (58,), width=2)
        for j_h in range(1, 8):
            t = (j_h / 7.0) ** 1.65
            yy = hz_y + int((h - hz_y) * t)
            od.line([(0, yy), (w, yy)], fill=ac + (int(32 + t * 54),), width=2)
    elif motion in ("ribbons", "urgency"):
        rib_raw_top = f"{offer_badge or badge_text}  *  {store_name}" if (offer_badge or badge_text) else store_name
        rib_txt_top = shape_ar(rib_raw_top)
        # Angled bold top & bottom promo ribbons (no clipped Arabic text!)
        rib = Image.new("RGBA", (w + 180, 52), ac + (245,))
        rd = ImageDraw.Draw(rib)
        rd.text((rib.width // 2, rib.height // 2), rib_txt_top, font=f_sm, fill=theme["accent_text"] + (255,), anchor="mm")
        r_rot = rib.rotate(2.8, expand=True, resample=Image.Resampling.BICUBIC)
        bg.alpha_composite(r_rot, ((w - r_rot.width) // 2, int(h * 0.068) - 8))
        rib2_raw = f"{store_name}  *  {badge_text or 'عرض خاص'}"
        rib2 = Image.new("RGBA", (w + 180, 44), ac + (232,))
        rd2 = ImageDraw.Draw(rib2)
        rd2.text((rib2.width // 2, rib2.height // 2), shape_ar(rib2_raw), font=f_sm, fill=theme["accent_text"] + (255,), anchor="mm")
        r_rot2 = rib2.rotate(2.8, expand=True, resample=Image.Resampling.BICUBIC)
        bg.alpha_composite(r_rot2, ((w - r_rot2.width) // 2, h - int(h * 0.138)))
    elif motion in ("aurora_light", "aurora_dark"):
        blobs = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        bd = ImageDraw.Draw(blobs)
        al = 62 if motion == "aurora_light" else 88
        bd.ellipse([-100, int(h * 0.04), int(w * 0.68), int(h * 0.44)], fill=ac + (al,))
        bd.ellipse([int(w * 0.36), int(h * 0.34), w + 120, int(h * 0.78)], fill=ac2 + (al,))
        bd.ellipse([-60, int(h * 0.62), int(w * 0.72), h + 80], fill=(56, 189, 248, int(al * 0.68)))
        blobs = blobs.filter(ImageFilter.GaussianBlur(radius=76))
        bg = Image.alpha_composite(bg, blobs)
    elif motion == "arch_draw":
        m = 44
        ar = (w - m * 2) // 2
        at = int(h * 0.085)
        od.arc([m, at, w - m, at + ar * 2], 180, 360, fill=ac + (215,), width=4)
        od.line([(m, at + ar), (m, h - 56)], fill=ac + (195,), width=4)
        od.line([(w - m, at + ar), (w - m, h - 56)], fill=ac + (195,), width=4)
        od.line([(m, h - 56), (w - m, h - 56)], fill=ac + (195,), width=4)
        # Inner hairline arch
        m2 = m + 22
        ar2 = (w - m2 * 2) // 2
        od.arc([m2, at + 22, w - m2, at + 22 + ar2 * 2], 180, 360, fill=ac2 + (115,), width=2)
        od.line([(m2, at + 22 + ar2), (m2, h - 78)], fill=ac2 + (100,), width=2)
        od.line([(w - m2, at + 22 + ar2), (w - m2, h - 78)], fill=ac2 + (100,), width=2)
    elif motion == "broadcast":
        # Live red badge top-left + sleek TV lower ticker strip
        od.rounded_rectangle([34, 38, 152, 78], radius=8, fill=ac + (248,))
        od.ellipse([48, 52, 60, 64], fill=(255, 255, 255, 255))
        od.text((104, 58), shape_ar("مباشر"), font=f_sm, fill=(255, 255, 255, 255), anchor="mm")
        od.rectangle([0, h - 54, w, h - 8], fill=(8, 12, 22, 228))
        od.line([(0, h - 54), (w, h - 54)], fill=ac2 + (245,), width=3)
        tk = "  ★  ".join(brand_list[:5]) if brand_list else store_name
        od.text((w // 2, h - 31), shape_ar(f"★ {tk} ★")[:58], font=f_sm, fill=ac2 + (255,), anchor="mm")
    elif motion in ("iris", "aperture"):
        cx, cy = w // 2, h // 2
        r1, r2 = int(w * 0.39), int(w * 0.46)
        for deg in range(0, 360, 24):
            od.arc([cx - r1, cy - r1, cx + r1, cy + r1], deg, deg + 13, fill=ac + (125,), width=3)
        od.ellipse([cx - r2, cy - r2, cx + r2, cy + r2], outline=ac2 + (88,), width=2)
        r3 = int(w * 0.28)
        od.ellipse([cx - r3, cy - r3, cx + r3, cy + r3], outline=ac + (54,), width=2)
    elif motion in ("wipe", "diag_slice"):
        od.polygon([(0, 0), (w, 0), (w, int(h * 0.14)), (0, int(h * 0.26))], fill=ac + (46,))
        od.line([(0, int(h * 0.26)), (w, int(h * 0.14))], fill=ac + (175,), width=3)
        for k_s in range(6):
            yy = int(h * (0.18 + k_s * 0.13))
            x0 = (k_s * 110) % int(w * 0.55)
            od.line([(x0, yy), (x0 + 185, yy)], fill=ac + (62,), width=2)
    elif motion == "vault":
        vw = int(w * 0.085)
        od.rectangle([0, 0, vw, h], fill=ac + (38,))
        od.rectangle([w - vw, 0, w, h], fill=ac + (38,))
        od.line([(vw, 0), (vw, h)], fill=ac2 + (210,), width=3)
        od.line([(w - vw, 0), (w - vw, h)], fill=ac2 + (210,), width=3)
    elif motion == "atelier":
        od.rectangle([26, 26, w - 26, h - 26], outline=ac + (165,), width=3)
        od.rectangle([38, 38, w - 38, h - 38], outline=ac + (80,), width=1)
    elif motion == "velvet":
        silk = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        sd = ImageDraw.Draw(silk)
        sd.ellipse([-120, int(h * 0.10), w + 120, int(h * 0.30)], fill=ac + (60,))
        sd.ellipse([-120, int(h * 0.70), w + 120, int(h * 0.90)], fill=ac2 + (54,))
        silk = silk.filter(ImageFilter.GaussianBlur(radius=46))
        bg = Image.alpha_composite(bg, silk)
    elif motion == "prism":
        for pts in (
            [(w - 40, int(h * 0.06)), (w + 60, int(h * 0.22)), (w - 90, int(h * 0.30)), (w - 170, int(h * 0.15))],
            [(-40, int(h * 0.62)), (140, int(h * 0.72)), (40, int(h * 0.88)), (-110, int(h * 0.78))],
            [(95, int(h * 0.42)), (165, int(h * 0.47)), (115, int(h * 0.54)), (55, int(h * 0.48))],
        ):
            od.polygon(pts, fill=(255, 255, 255, 24), outline=ac + (120,), width=2)
    elif motion == "swiss":
        od.rectangle([w - 28, 0, w, h], fill=ac + (255,))
        od.line([(0, 96), (w - 28, 96)], fill=(17, 17, 17, 230), width=3)

    return Image.alpha_composite(bg, ov)

_FONTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts")
VIDEO_SIZES = {
    "9:16": (720, 1280),
    "1:1": (720, 720),
    "16:9": (1280, 720),
}


def _font_bold(size: int):
    return _pick_font(FONT_BOLD_CANDIDATES, size)


def _font_semi(size: int):
    from generators.image_gen import _has_raqm
    cands = ([os.path.join(_FONTS_DIR, "Cairo-700.ttf")] if _has_raqm() else []) + FONT_BOLD_CANDIDATES
    return _pick_font(cands, size)


def _font_reg(size: int):
    return _pick_font(FONT_REG_CANDIDATES, size)


def _radial_noir_bg(w: int, h: int, theme: dict) -> Image.Image:
    """Create a velvety radial gradient matching the original luxury HTML5 stage."""
    bg1 = theme["bg_top"]
    bg3 = theme["bg_bottom"]
    ac = theme["accent"]
    is_light = theme.get("is_light", False)

    base = Image.new("RGBA", (w, h), bg1 + (255,))
    # Soft off-center upper-right radial wash (matches HTML5 radial-gradient at 75% 18%)
    wash = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    wd = ImageDraw.Draw(wash)
    r_big = int(max(w, h) * 0.72)
    cx1, cy1 = int(w * 0.74), int(h * 0.16)
    wd.ellipse([cx1 - r_big, cy1 - r_big, cx1 + r_big, cy1 + r_big], fill=bg3 + (210,))
    r_acc = int(min(w, h) * 0.44)
    wd.ellipse([int(w * 0.25) - r_acc, int(h * 0.12) - r_acc, int(w * 0.25) + r_acc, int(h * 0.12) + r_acc], fill=ac + (46 if not is_light else 24,))
    r_bot = int(min(w, h) * 0.36)
    wd.ellipse([int(w * 0.80) - r_bot, int(h * 0.82) - r_bot, int(w * 0.80) + r_bot, int(h * 0.82) + r_bot], fill=ac + (24 if not is_light else 16,))
    wash = wash.filter(ImageFilter.GaussianBlur(radius=90))
    return Image.alpha_composite(base, wash)


def _add_luxury_grid_and_particles(bg: Image.Image, theme: dict, bg_pattern: str = "grid") -> Image.Image:
    """Add delicate softly masked architectural grid and glowing golden stardust particles."""
    w, h = bg.size
    ac = theme["accent"]
    is_light = theme.get("is_light", False)
    la = 22 if is_light else 15

    # Subtle pattern layer masked softly toward the edges
    pat = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pat)
    if bg_pattern == "rings":
        cx, cy = w // 2, int(h * 0.44)
        for rr in range(int(w * 0.18), int(max(w, h) * 0.75), int(w * 0.13)):
            pd.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=ac + (la + 8,), width=1)
    elif bg_pattern == "diagonal":
        for off in range(-h, w + h, 58):
            pd.line([(off, 0), (off + h, h)], fill=ac + (la,), width=1)
    elif bg_pattern == "dots":
        for gx in range(32, w, 46):
            for gy in range(32, h, 46):
                pd.ellipse([gx - 1, gy - 1, gx + 1, gy + 1], fill=ac + (la + 14,))
    elif bg_pattern == "beams":
        for i_b in range(3):
            x0 = int(w * (0.12 + i_b * 0.30))
            pd.polygon([(x0, 0), (x0 + 54, 0), (x0 - 110, h), (x0 - 190, h)], fill=ac + (11,))
    elif bg_pattern == "clean":
        pass
    else:  # delicate architectural grid (signature original look!)
        step = max(56, w // 11)
        for gx in range(0, w, step):
            pd.line([(gx, 0), (gx, h)], fill=ac + (la,), width=1)
        for gy in range(0, h, step):
            pd.line([(0, gy), (w, gy)], fill=ac + (la,), width=1)

    # Radial mask so grid softly fades out toward outer corners (matches CSS mask-image)
    if bg_pattern != "clean":
        mask = Image.new("L", (w, h), 0)
        md = ImageDraw.Draw(mask)
        rx, ry = int(w * 0.48), int(h * 0.46)
        md.ellipse([w // 2 - rx, h // 2 - ry, w // 2 + rx, h // 2 + ry], fill=235)
        mask = mask.filter(ImageFilter.GaussianBlur(radius=95))
        r_ch, g_ch, b_ch, a_ch = pat.split()
        from PIL import ImageChops
        pat.putalpha(ImageChops.multiply(a_ch, mask))
        bg = Image.alpha_composite(bg, pat)

    # Deterministic floating stardust bokeh particles (signature original prestige!)
    stardust = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(stardust)
    for i in range(26):
        px = int(((i * 73 + 17) % 100) / 100.0 * w)
        py = int(((i * 41 + 29) % 100) / 100.0 * h)
        pr = 1.6 + (i % 4) * 1.15
        op = 45 + (i % 5) * 28
        if i % 6 == 0:
            # Tiny warm glowing bokeh speck
            gr = pr * 3.0
            sd.ellipse([px - gr, py - gr, px + gr, py + gr], fill=ac + (28,))
        sd.ellipse([px - pr, py - pr, px + pr, py + pr], fill=ac + (min(220, op),))
    return Image.alpha_composite(bg, stardust)


def _add_atmospheric_photo(bg: Image.Image, img_bytes: bytes, is_light: bool) -> Image.Image:
    try:
        w, h = bg.size
        src = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        cov = _fit_image_cover(src, w, h).filter(ImageFilter.GaussianBlur(radius=22))
        cov = ImageEnhance.Brightness(cov).enhance(0.32 if not is_light else 0.90)
        rgba = cov.convert("RGBA")
        rgba.putalpha(105 if not is_light else 65)
        return Image.alpha_composite(bg, rgba)
    except Exception:
        return bg


def _draw_emblem_box(canvas: Image.Image, cx: int, cy: int, size: int, theme: dict, logo_img: Image.Image | None = None) -> None:
    """Signature luxury rounded dark emblem box with glowing geometric diamond monogram (or uploaded logo)."""
    w, h = canvas.size
    ac = theme["accent"]
    is_light = theme.get("is_light", False)
    half = size // 2
    rad = int(size * 0.24)
    # Soft ambient halo behind emblem
    halo = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(halo).rounded_rectangle([cx - half - 14, cy - half - 14, cx + half + 14, cy + half + 14], radius=rad + 12, fill=ac + (38,))
    halo = halo.filter(ImageFilter.GaussianBlur(radius=22))
    canvas.alpha_composite(halo)

    box_bg = (255, 255, 255, 232) if is_light else (20, 20, 24, 210)
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([cx - half, cy - half, cx + half, cy + half], radius=rad, fill=box_bg, outline=ac + (120,), width=2)
    if logo_img is not None:
        lf = _fit_image_contain(logo_img, size - 26, size - 26)
        canvas.alpha_composite(lf, (cx - lf.width // 2, cy - lf.height // 2))
    else:
        # Elegant hollow hexagonal crest + glowing diamond core (exact original prestige monogram!)
        crest = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        cd = ImageDraw.Draw(crest)
        hr = int(size * 0.31)
        pts = [(cx + int(hr * math.cos(math.radians(a))), cy + int(hr * math.sin(math.radians(a)))) for a in range(-90, 270, 60)]
        cd.polygon(pts, fill=ac + (28,), outline=ac + (235,), width=4)
        dr = int(size * 0.16)
        dpts = [(cx, cy - dr), (cx + int(dr * 0.72), cy), (cx, cy + dr), (cx - int(dr * 0.72), cy)]
        cd.polygon(dpts, fill=ac + (248,))
        canvas.alpha_composite(crest)


def _draw_translucent_pill(canvas: Image.Image, cx: int, cy: int, text: str, font, theme: dict) -> int:
    """Signature dark translucent eyebrow pill with delicate 1px border & tiny glowing dot."""
    w, h = canvas.size
    ac = theme["accent"]
    is_light = theme.get("is_light", False)
    d = ImageDraw.Draw(canvas)
    ts = shape_ar(text)
    tb = d.textbbox((0, 0), ts, font=font)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    dot_r = 5
    pw = tw + 68
    ph = max(48, th + 24)
    # Soft outer rim glow
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle([cx - pw // 2 - 4, cy - ph // 2 - 4, cx + pw // 2 + 4, cy + ph // 2 + 4], radius=ph // 2 + 4, fill=ac + (30,))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=10))
    canvas.alpha_composite(glow)
    d = ImageDraw.Draw(canvas)
    p_bg = (255, 255, 255, 220) if is_light else (24, 22, 18, 195)
    d.rounded_rectangle([cx - pw // 2, cy - ph // 2, cx + pw // 2, cy + ph // 2], radius=ph // 2, fill=p_bg, outline=ac + (115,), width=2)
    # Glowing accent dot on the right side (RTL)
    dx = cx + pw // 2 - 26
    d.ellipse([dx - dot_r - 3, cy - dot_r - 3, dx + dot_r + 3, cy + dot_r + 3], fill=ac + (70,))
    d.ellipse([dx - dot_r, cy - dot_r, dx + dot_r, cy + dot_r], fill=ac + (255,))
    d.text((cx - 10, cy), ts, font=font, fill=theme["accent2"] + (255,), anchor="mm")
    return cy + ph // 2


def _draw_tapering_divider(canvas: Image.Image, cx: int, y: int, half_w: int, ac: tuple) -> None:
    """Delicate luxury golden horizontal divider fading smoothly toward both ends."""
    line = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(line)
    for dx in range(-half_w, half_w + 1):
        ratio = 1.0 - (abs(dx) / max(1, half_w)) ** 1.7
        a = int(215 * ratio)
        ld.line([(cx + dx, y), (cx + dx, y + 3)], fill=ac + (a,))
    canvas.alpha_composite(line)


def _draw_delicate_glass(canvas: Image.Image, x1: int, y1: int, x2: int, y2: int, theme: dict, radius: int = 24) -> None:
    """Refined translucent frosted card matching original HTML5 glassmorphism (thin 1px glowing border)."""
    w, h = canvas.size
    ac = theme["accent"]
    is_light = theme.get("is_light", False)
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([x1, y1 + 8, x2, y2 + 10], radius=radius, fill=(0, 0, 0, 88 if not is_light else 28))
    sh = sh.filter(ImageFilter.GaussianBlur(radius=14))
    canvas.alpha_composite(sh)
    fill_col = (255, 255, 255, 224) if is_light else (theme["card_bg"][0], theme["card_bg"][1], theme["card_bg"][2], 188)
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=fill_col, outline=ac + (92,), width=2)
    # Razor-thin top glass highlight
    d.line([(x1 + radius, y1 + 1), (x2 - radius, y1 + 1)], fill=(255, 255, 255, 58 if not is_light else 180), width=1)


def _round_mask(img: Image.Image, radius: int) -> Image.Image:
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, img.width, img.height], radius=radius, fill=255)
    out = img.convert("RGBA")
    out.putalpha(mask)
    return out


def _draw_text(canvas: Image.Image, xy: tuple, text: str, font, fill_rgba, anchor: str = "mm", is_light: bool = False) -> None:
    d = ImageDraw.Draw(canvas)
    if not is_light:
        d.text((xy[0], xy[1] + 3), text, font=font, fill=(0, 0, 0, 125), anchor=anchor)
    d.text(xy, text, font=font, fill=fill_rgba, anchor=anchor)


def _draw_sleek_brand_chips(canvas: Image.Image, brands: list[str], y0: int, w: int, cx: int, font, theme: dict, max_y: int | None = None) -> int:
    clean = [b.strip() for b in brands if b.strip()][:6]
    if not clean:
        return y0
    ac = theme["accent"]
    is_light = theme.get("is_light", False)
    d = ImageDraw.Draw(canvas)
    pad_x, gap, ch = 16, 10, int(font.size * 1.85)
    if max_y is not None and y0 + ch > max_y:
        return y0
    bg_c = (255, 255, 255, 210) if is_light else (20, 20, 24, 175)
    items = []
    for b in clean:
        bs = shape_ar(b)
        tb = d.textbbox((0, 0), bs, font=font)
        items.append((bs, (tb[2] - tb[0]) + pad_x * 2))
    max_w = int(w * 0.88)
    rows: list[list[tuple[str, int]]] = [[]]
    cw = 0
    for it in items:
        add = it[1] + (gap if rows[-1] else 0)
        if rows[-1] and cw + add > max_w:
            if len(rows) >= 2:
                break
            rows.append([it])
            cw = it[1]
        else:
            rows[-1].append(it)
            cw += add
    yy = y0
    for row in rows:
        if max_y is not None and yy + ch > max_y:
            break
        rw = sum(x[1] for x in row) + gap * max(0, len(row) - 1)
        xx = cx - rw // 2
        for bs, bw in row:
            d.rounded_rectangle([xx, yy, xx + bw, yy + ch], radius=ch // 2, fill=bg_c, outline=ac + (85,), width=1)
            d.text((xx + bw // 2, yy + ch // 2), bs, font=font, fill=theme["muted"] + (255,), anchor="mm")
            xx += bw + gap
        yy += ch + 10
    return yy


def _build_scene_slides(
    store_name: str,
    headline: str,
    sub_headline: str,
    pillars: list | None,
    brands_line: str,
    address: str,
    contact: str,
    cta: str,
    aspect: str,
    theme_name: str,
    template_layout: str,
    bg_pattern: str,
    media_layout: str,
    img_scale: float,
    text_scale: float,
    element_gap: int,
    caption_margin: int,
    showcase_bytes: bytes | None,
    scene_images: dict[int, bytes] | None,
    scene_scripts: list[str] | None,
    enable_captions: bool,
    show_watermark: bool,
    logo_bytes: bytes | None,
    cinematic_model: str = "",
    offer_badge: str = "",
    beat_mode: str = "full",
) -> tuple[list[Image.Image], int, int, dict]:
    w, h = VIDEO_SIZES.get(aspect, (720, 1280))
    theme = _resolve_model_theme(theme_name, cinematic_model)
    ac = theme["accent"]
    ac2 = theme.get("accent2", ac)
    is_light = theme.get("is_light", False)
    motion = theme.get("motion", "")
    is_intro_beat = (beat_mode == "intro")
    off_txt = (offer_badge or "").strip()
    scene_images = dict(scene_images or {})
    if 1 not in scene_images and showcase_bytes:
        scene_images[1] = showcase_bytes
    img_scale = max(0.65, min(1.18, float(img_scale)))
    text_scale = max(0.78, min(1.22, float(text_scale)))
    element_gap = max(12, min(52, int(element_gap)))
    caption_margin = max(48, min(130, int(caption_margin)))

    pillars_parsed = []
    for pl in (pillars or ["البيع بالنقد", "البيع بالأقساط", "البيع بالجملة"])[:3]:
        if isinstance(pl, dict):
            pillars_parsed.append((pl.get("title", "").strip(), pl.get("desc", "").strip()))
        else:
            pillars_parsed.append((str(pl).strip(), ""))
    brand_list = [b.strip() for b in (brands_line or "").replace("•", ",").replace(" - ", ",").split(",") if b.strip()]

    f_hero = _font_bold(max(24, int((h * 0.046 if aspect != "16:9" else h * 0.064) * text_scale)))
    f_title = _font_semi(max(20, int((h * 0.032 if aspect != "16:9" else h * 0.046) * text_scale)))
    f_body = _font_reg(max(16, int((h * 0.023 if aspect != "16:9" else h * 0.033) * text_scale)))
    f_sm = _font_semi(max(14, int((h * 0.0185 if aspect != "16:9" else h * 0.025) * min(text_scale, 1.12))))
    f_cap = _font_semi(max(14, int((h * 0.0175 if aspect != "16:9" else h * 0.0235))))

    logo_img = Image.open(io.BytesIO(logo_bytes)).convert("RGBA") if logo_bytes else None
    st_txt = shape_ar(store_name.strip() or "متجرنا")

    def _make_stage(idx: int) -> Image.Image:
        bg = _radial_noir_bg(w, h, theme)
        if idx in scene_images:
            bg = _add_atmospheric_photo(bg, scene_images[idx], is_light)
        bg = _add_luxury_grid_and_particles(bg, theme, "clean" if motion in ("swiss", "atelier", "curtain") else bg_pattern)
        if motion:
            bg = _paint_model_signature_stage(
                bg, motion, theme, store_name.strip() or "متجرنا",
                "عرض خاص", off_txt, brand_list, f_sm,
            )
        else:
            d = ImageDraw.Draw(bg)
            if template_layout == "editorial_grid":
                m = 36
                ar = (w - m * 2) // 2
                at = int(h * 0.095)
                d.arc([m, at, w - m, at + ar * 2], 180, 360, fill=ac + (92,), width=2)
                d.line([(m, at + ar), (m, h - 46)], fill=ac + (68,), width=2)
                d.line([(w - m, at + ar), (w - m, h - 46)], fill=ac + (68,), width=2)
            elif template_layout == "flash_sale":
                d.line([(0, 0), (w, 0)], fill=ac + (235,), width=8)
                d.line([(0, h - 4), (w, h - 4)], fill=ac + (235,), width=4)
        return bg

    def _draw_offer_seal(canvas_obj: Image.Image, x: int, y: int, text_str: str) -> None:
        if not text_str.strip():
            return
        ts = shape_ar(text_str.strip())
        ov = Image.new("RGBA", canvas_obj.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        tb = od.textbbox((0, 0), ts, font=f_sm)
        pw = (tb[2] - tb[0]) + 44
        ph = max(44, (tb[3] - tb[1]) + 22)
        # Glow shadow
        sh = Image.new("RGBA", canvas_obj.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([x - 4, y - 2, x + pw + 4, y + ph + 6], radius=ph // 2 + 4, fill=ac + (88,))
        sh = sh.filter(ImageFilter.GaussianBlur(radius=10))
        canvas_obj.alpha_composite(sh)
        od.rounded_rectangle([x, y, x + pw, y + ph], radius=ph // 2, fill=ac + (252,), outline=(255, 255, 255, 210), width=2)
        od.text((x + pw // 2, y + ph // 2), ts, font=f_sm, fill=theme["accent_text"] + (255,), anchor="mm")
        canvas_obj.alpha_composite(ov)

    safe_top = int(h * (0.145 if motion in ("ribbons", "urgency") else 0.095))
    cap_res = (int(f_cap.size * 3.8) + caption_margin + (42 if motion == "broadcast" else 0)) if enable_captions else (caption_margin + 24)
    safe_bot = h - cap_res
    cx = w // 2

    def _embed_photo(layer: Image.Image, b: bytes, y1: int, y2: int, show_offer: bool = False) -> Image.Image:
        y1 = max(safe_top, y1)
        y2 = min(safe_bot, max(y1 + 150, y2))
        pad_x = int(w * 0.070)
        rad = 42 if (template_layout == "editorial_grid" or motion == "arch_draw") else 26
        _draw_delicate_glass(layer, pad_x, y1, w - pad_x, y2, theme, radius=rad)
        up = Image.open(io.BytesIO(b)).convert("RGBA")
        iw, ih = max(60, w - pad_x * 2 - 14), max(60, (y2 - y1) - 14)
        # Uncropped dual-layer studio product framing (blurred cover backdrop + crisp contain hero!)
        bg_cov = _fit_image_cover(up.convert("RGB"), iw, ih).filter(ImageFilter.GaussianBlur(radius=18))
        bg_cov = ImageEnhance.Brightness(bg_cov).enhance(0.42 if not is_light else 0.85)
        layer.alpha_composite(_round_mask(bg_cov, max(6, rad - 8)), (pad_x + 7, y1 + 7))
        fg = _fit_image_contain(up, max(40, iw - 12), max(40, ih - 12))
        layer.alpha_composite(fg, ((w - fg.width) // 2, y1 + ((y2 - y1) - fg.height) // 2))
        if show_offer and off_txt:
            _draw_offer_seal(layer, pad_x + 18, y1 + 18, off_txt)
        return layer

    def _img_zone() -> tuple[int, int]:
        avail = safe_bot - safe_top
        hdr_h = int(f_title.size * 2.0) + element_gap
        bot_h = int(f_body.size * 5.0) + element_gap
        ih = min(int(max(190, (avail - hdr_h - bot_h) * img_scale)), max(160, avail - hdr_h - bot_h))
        if media_layout == "text_top":
            y2 = safe_bot - 10
            return max(safe_top + hdr_h + bot_h, y2 - ih), y2
        y1 = safe_top + int(f_title.size * 1.45)
        return y1, min(safe_bot - bot_h, y1 + ih)

    def _draw_lines(canvas_obj, lines: list[str], y0: int, font_obj, col_rgba, lm: float = 1.38) -> int:
        yy = y0
        for ln in lines:
            if yy + font_obj.size > safe_bot:
                break
            _draw_text(canvas_obj, (cx, yy), ln, font_obj, col_rgba, anchor="ma", is_light=is_light)
            yy += int(font_obj.size * lm)
        return yy

    slides: list[Image.Image] = []

    # ---- SLIDE 0: PRESTIGIOUS SIGNATURE HOOK ----
    s0 = _make_stage(0)
    if 0 in scene_images and media_layout != "minimal_text":
        y1, y2 = _img_zone()
        _draw_translucent_pill(s0, cx, safe_top + 28, store_name.strip() or "متجرنا", f_sm, theme)
        if not is_intro_beat:
            s0 = _embed_photo(s0, scene_images[0], y1, y2, show_offer=False)
            yy = _draw_lines(s0, wrap_ar(headline, 22)[:2], y2 + element_gap, f_title, theme["text"] + (255,))
            _draw_lines(s0, wrap_ar(sub_headline, 34)[:1], yy + 6, f_body, ac2 + (255,))
        else:
            _draw_lines(s0, [st_txt], int(h * 0.46), f_hero, ac + (255,))
    else:
        _draw_emblem_box(s0, cx, int(h * 0.33), 148, theme, logo_img)
        bot_p = _draw_translucent_pill(s0, cx, int(h * 0.46), "وجهتكم الأولى للتسوق", f_body, theme)
        yy = _draw_lines(s0, [st_txt], bot_p + 24, f_hero, ac + (255,))
        if not is_intro_beat:
            yy = _draw_lines(s0, wrap_ar(headline, 22)[:2], yy + 10, f_title, theme["text"] + (255,))
            _draw_tapering_divider(s0, cx, yy + 16, int(w * 0.20), ac)
            yy = _draw_lines(s0, wrap_ar(sub_headline, 32)[:2], yy + 36, f_body, theme["muted"] + (255,))
            _draw_sleek_brand_chips(s0, brand_list, yy + 22, w, cx, f_sm, theme)
    slides.append(s0)

    # ---- SLIDE 1: REFINED SHOWCASE + OFFER SEAL ----
    s1 = _make_stage(1)
    _draw_text(s1, (cx, safe_top + 26), st_txt, f_title, ac + (255,), is_light=is_light)
    if 1 in scene_images and media_layout != "minimal_text":
        y1, y2 = _img_zone()
        if not is_intro_beat:
            s1 = _embed_photo(s1, scene_images[1], y1, y2, show_offer=True)
            yy = _draw_lines(s1, wrap_ar(sub_headline, 38)[:2], y2 + element_gap, f_body, theme["text"] + (255,))
            _draw_sleek_brand_chips(s1, brand_list, yy + 10, w, cx, f_sm, theme, max_y=safe_bot - 6)
        else:
            _draw_tapering_divider(s1, cx, safe_top + 66, int(w * 0.18), ac)
            _draw_lines(s1, wrap_ar(headline, 20)[:2], int(h * 0.42), f_hero, theme["text"] + (255,))
    else:
        ct, cb = safe_top + 96, safe_bot - 140
        _draw_delicate_glass(s1, int(w * 0.08), ct, int(w * 0.92), cb, theme, radius=32)
        if not is_intro_beat and off_txt:
            _draw_offer_seal(s1, int(w * 0.08) + 20, ct + 20, off_txt)
        yy = _draw_lines(s1, wrap_ar(headline, 20)[:2], ct + (cb - ct) // 4, f_hero, theme["text"] + (255,))
        if not is_intro_beat:
            _draw_tapering_divider(s1, cx, yy + 18, int(w * 0.18), ac)
            _draw_lines(s1, wrap_ar(sub_headline, 30)[:2], yy + 42, f_body, ac2 + (255,))
            _draw_sleek_brand_chips(s1, brand_list, cb + 24, w, cx, f_sm, theme, max_y=safe_bot - 6)
    slides.append(s1)

    # ---- SLIDE 2: DELICATE GLASS PILLARS ----
    s2 = _make_stage(2)
    _draw_text(s2, (cx, safe_top + 28), shape_ar("مميزاتنا وخدماتنا"), f_title, theme["text"] + (255,), is_light=is_light)
    _draw_tapering_divider(s2, cx, safe_top + 66, int(w * 0.16), ac)
    if 2 in scene_images and media_layout != "minimal_text":
        y1, y2 = _img_zone()
        s2 = _embed_photo(s2, scene_images[2], y1, y2)
        yy = _draw_lines(s2, wrap_ar(" - ".join(t for t, _ in pillars_parsed if t), 32)[:2], y2 + element_gap, f_title, ac2 + (255,))
        _draw_sleek_brand_chips(s2, brand_list, yy + 10, w, cx, f_sm, theme)
    else:
        avail_p = safe_bot - (safe_top + 96)
        gap_p = max(18, min(30, int(avail_p * 0.05)))
        ch = max(108, min(int(h * 0.155), (avail_p - gap_p * 4) // 3))
        cw = int(w * 0.84)
        x1, x2 = cx - cw // 2, cx + cw // 2
        sy = safe_top + 96 + (avail_p - (3 * ch + 2 * gap_p)) // 2
        for i_p, (pt, pd_txt) in enumerate(pillars_parsed):
            if is_intro_beat and i_p > 0:
                continue
            y1, y2 = sy + i_p * (ch + gap_p), sy + i_p * (ch + gap_p) + ch
            _draw_delicate_glass(s2, x1, y1, x2, y2, theme, radius=24)
            d2 = ImageDraw.Draw(s2)
            # Sleek translucent rounded icon square on right (RTL) matching original HTML5 pillar-icon
            ic_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            icd = ImageDraw.Draw(ic_layer)
            isize = int(ch * 0.50)
            ix2 = x2 - 26
            ix1 = ix2 - isize
            iy1 = (y1 + y2 - isize) // 2
            icd.rounded_rectangle([ix1, iy1, ix2, iy1 + isize], radius=16, fill=ac + (34,), outline=ac + (135,), width=2)
            icd.text(((ix1 + ix2) // 2, (iy1 + iy1 + isize) // 2), f"0{i_p + 1}", font=f_body, fill=ac2 + (255,), anchor="mm")
            s2.alpha_composite(ic_layer)
            rx = ix1 - 22
            max_tw = max(120, rx - x1 - 20)
            def _fit_font_for(text_s: str, base_font, semi: bool = True):
                d_tmp = ImageDraw.Draw(s2)
                sz = base_font.size
                ff = base_font
                while sz > 14 and (d_tmp.textbbox((0, 0), text_s, font=ff)[2] - d_tmp.textbbox((0, 0), text_s, font=ff)[0]) > max_tw:
                    sz -= 2
                    ff = _font_semi(sz) if semi else _font_reg(sz)
                return ff
            pt_sh = shape_ar(pt)
            ft_use = _fit_font_for(pt_sh, f_title, semi=True)
            if pd_txt:
                pd_sh = shape_ar(pd_txt[:42])
                fd_use = _fit_font_for(pd_sh, f_body, semi=False)
                _draw_text(s2, (rx, (y1 + y2) // 2 - int(ft_use.size * 0.56)), pt_sh, ft_use, theme["text"] + (255,), anchor="rm", is_light=is_light)
                _draw_text(s2, (rx, (y1 + y2) // 2 + int(fd_use.size * 0.84)), pd_sh, fd_use, theme["muted"] + (255,), anchor="rm", is_light=is_light)
            else:
                _draw_text(s2, (rx, (y1 + y2) // 2), pt_sh, ft_use, theme["text"] + (255,), anchor="rm", is_light=is_light)
    slides.append(s2)

    # ---- SLIDE 3: LOCATION & TRUST ----
    s3 = _make_stage(3)
    _draw_text(s3, (cx, safe_top + 28), shape_ar("زورونا أو اطلبوا الآن"), f_title, ac + (255,), is_light=is_light)
    if 3 in scene_images and media_layout != "minimal_text":
        y1, y2 = _img_zone()
        s3 = _embed_photo(s3, scene_images[3], y1, y2)
        yy = _draw_lines(s3, wrap_ar(address.strip() or store_name, 26)[:2], y2 + element_gap, f_body, theme["text"] + (255,))
        _draw_text(s3, (cx, yy + 10), shape_ar("توصيل سريع - ضمان حقيقي - خدمة فورية"), f_sm, ac2 + (255,), anchor="ma", is_light=is_light)
    else:
        ct, cb = safe_top + 130, safe_bot - 120
        _draw_delicate_glass(s3, int(w * 0.08), ct, int(w * 0.92), cb, theme, radius=32)
        yy = _draw_lines(s3, wrap_ar(address.strip() or store_name, 24)[:3], ct + (cb - ct) // 4, f_hero, theme["text"] + (255,))
        _draw_tapering_divider(s3, cx, yy + 20, int(w * 0.18), ac)
        _draw_text(s3, (cx, min(cb - 60, yy + 50)), shape_ar("توصيل سريع - ضمان حقيقي - خدمة فورية"), f_body, ac2 + (255,), anchor="ma", is_light=is_light)
    slides.append(s3)

    # ---- SLIDE 4: PRESTIGIOUS OUTRO & CTA ----
    s4 = _make_stage(4)
    _draw_emblem_box(s4, cx, int(h * 0.25), 140, theme, logo_img)
    yy = _draw_lines(s4, [st_txt], int(h * 0.35), f_hero, ac + (255,))
    if address.strip():
        yy = _draw_lines(s4, wrap_ar(address.strip(), 28)[:2], yy + 10, f_body, theme["muted"] + (255,))
    if contact.strip():
        phone_lines = [shape_ar(p.strip()) for p in contact.replace(" - ", "\n").replace("،", "\n").splitlines() if p.strip()][:3]
        yy = _draw_lines(s4, phone_lines, yy + 18, f_title, theme["text"] + (255,), lm=1.35)
    if off_txt and not is_intro_beat:
        _draw_translucent_pill(s4, cx, min(safe_bot - 145, yy + 42), off_txt, f_sm, theme)
    cta_y = min(safe_bot - 66, max(yy + 98, int(h * 0.75)))
    cta_s = shape_ar(cta.strip() or "اطلب الآن")
    if not is_intro_beat:
        # Refined soft ambient halo behind CTA
        halo = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        hd = ImageDraw.Draw(halo)
        cb_m = hd.textbbox((0, 0), cta_s, font=f_title)
        bw = max((cb_m[2] - cb_m[0]) + 110, int(w * 0.48))
        bh = (cb_m[3] - cb_m[1]) + 34
        hd.rounded_rectangle([cx - bw // 2 - 14, cta_y - bh // 2 - 12, cx + bw // 2 + 14, cta_y + bh // 2 + 12], radius=bh, fill=ac + (64,))
        halo = halo.filter(ImageFilter.GaussianBlur(radius=16))
        s4 = Image.alpha_composite(s4, halo)
        d4 = ImageDraw.Draw(s4)
        d4.rounded_rectangle([cx - bw // 2, cta_y - bh // 2, cx + bw // 2, cta_y + bh // 2], radius=bh // 2, fill=ac + (255,))
        d4.text((cx, cta_y), cta_s, font=f_title, fill=theme["accent_text"] + (255,), anchor="mm")
    slides.append(s4)

    # Decorate each slide with restrained watermark & sleek caption pill (safe margins!)
    for idx, sl in enumerate(slides):
        fd = ImageDraw.Draw(sl)
        if show_watermark:
            wb = fd.textbbox((0, 0), st_txt, font=f_sm)
            ww, wh = wb[2] - wb[0], wb[3] - wb[1]
            wm_bg = (255, 255, 255, 210) if is_light else (10, 12, 18, 148)
            fd.rounded_rectangle([w - 38 - ww - 32, 38, w - 38, 38 + wh + 16], radius=22, fill=wm_bg, outline=ac + (92,), width=1)
            fd.text((w - 38 - 16 - ww // 2, 38 + (wh + 16) // 2), st_txt, font=f_sm, fill=theme["text"] + (255,), anchor="mm")
        if enable_captions and scene_scripts and idx < len(scene_scripts):
            cap_raw = (scene_scripts[idx] or "").strip()
            if cap_raw:
                cap_lines = wrap_ar(cap_raw, 42)[:3]
                box_h = len(cap_lines) * int(f_cap.size * 1.46) + 22
                by2 = h - caption_margin - (42 if motion == "broadcast" else 0)
                by1 = by2 - box_h
                cap_bg = (16, 18, 26, 218) if is_light else (8, 10, 16, 198)
                fd.rounded_rectangle([32, by1, w - 32, by2], radius=16, fill=cap_bg, outline=ac + (92,), width=1)
                cy_cap = by1 + 11
                for cl in cap_lines:
                    fd.text((cx, cy_cap), cl, font=f_cap, fill=(255, 255, 255, 255), anchor="ma")
                    cy_cap += int(f_cap.size * 1.46)
    return slides, w, h, theme


def _encode_ken_burns_clip(
    ff: str,
    png_path: str,
    out_mp4: str,
    w: int,
    h: int,
    dur: float,
    mode: int,
    fps: int = 12,
    fade_in: bool = True,
    fade_out: bool = True,
    pan_start: float = 0.0,
    pan_end: float = 1.0,
) -> None:
    """Ultra-low-RAM (<45MB) smooth 3% camera drift + optional fade-in/out for seamless 2-beat reveals."""
    ow = (w + int(w * 0.03)) & ~1
    oh = (h + int(h * 0.03)) & ~1
    dx, dy = ow - w, oh - h
    d_safe = max(0.5, dur)
    fade_d = min(0.36, d_safe * 0.22)
    fade_out_st = max(0.15, d_safe - fade_d)
    p_expr = f"({pan_start:.3f}+({pan_end - pan_start:.3f})*t/{d_safe:.3f})"
    if mode == 0:
        x_e, y_e = f"{dx // 2}", f"{dy}*{p_expr}"
    elif mode == 1:
        x_e, y_e = f"{dx}*(1-{p_expr})", f"{dy // 2}"
    elif mode == 2:
        x_e, y_e = f"{dx // 2}", f"{dy}*(1-{p_expr})"
    elif mode == 3:
        x_e, y_e = f"{dx}*{p_expr}", f"{dy // 2}"
    else:
        x_e, y_e = f"{dx // 2}*{p_expr}", f"{dy // 2}*(1-{p_expr})"
    filters = [f"scale={ow}:{oh}:flags=fast_bilinear", f"crop={w}:{h}:x='{x_e}':y='{y_e}'"]
    if fade_in:
        filters.append(f"fade=t=in:st=0:d={fade_d:.2f}")
    if fade_out:
        filters.append(f"fade=t=out:st={fade_out_st:.2f}:d={fade_d:.2f}")
    filters.append("format=yuv420p")
    cmd = [
        ff, "-y", "-loop", "1", "-framerate", str(fps), "-i", png_path,
        "-vf", ",".join(filters), "-t", f"{d_safe:.3f}",
        "-c:v", "libx264", "-threads", "1", "-preset", "ultrafast",
        "-x264-params", "rc-lookahead=0:refs=1:bframes=0:sync-lookahead=0",
        "-crf", "24", "-an", out_mp4,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def render_cloud_cinematic_ad(
    output_dir: str,
    audio_path: str,
    store_name: str,
    headline: str,
    sub_headline: str,
    pillars: list | None = None,
    brands_line: str = "",
    address: str = "",
    contact: str = "",
    cta: str = "اطلب الآن",
    aspect: str = "9:16",
    theme_name: str = "luxury_noir_gold",
    template_layout: str = "corporate_showcase",
    bg_pattern: str = "grid",
    media_layout: str = "auto",
    img_scale: float = 1.0,
    text_scale: float = 1.0,
    element_gap: int = 24,
    caption_margin: int = 58,
    showcase_bytes: bytes | None = None,
    scene_images: dict[int, bytes] | None = None,
    scene_durations: list[float] | None = None,
    scene_scripts: list[str] | None = None,
    enable_captions: bool = True,
    show_watermark: bool = True,
    logo_bytes: bytes | None = None,
    cinematic_model: str = "",
    offer_badge: str = "",
    on_progress=None,
) -> dict:
    os.makedirs(output_dir, exist_ok=True)
    cache_dir = os.path.join(output_dir, "_cache")
    os.makedirs(cache_dir, exist_ok=True)
    slides_intro, w, h, theme = _build_scene_slides(
        store_name, headline, sub_headline, pillars, brands_line, address, contact, cta,
        aspect, theme_name, template_layout, bg_pattern, media_layout, img_scale, text_scale,
        element_gap, caption_margin, showcase_bytes, scene_images, scene_scripts,
        enable_captions, show_watermark, logo_bytes,
        cinematic_model=cinematic_model, offer_badge=offer_badge, beat_mode="intro",
    )
    slides_full, _, _, _ = _build_scene_slides(
        store_name, headline, sub_headline, pillars, brands_line, address, contact, cta,
        aspect, theme_name, template_layout, bg_pattern, media_layout, img_scale, text_scale,
        element_gap, caption_margin, showcase_bytes, scene_images, scene_scripts,
        enable_captions, show_watermark, logo_bytes,
        cinematic_model=cinematic_model, offer_badge=offer_badge, beat_mode="full",
    )
    audio_info = MP3(audio_path)
    total_duration = max(8.0, float(audio_info.info.length))
    num_scenes = 5
    if scene_durations and len(scene_durations) == num_scenes:
        s_sum = sum(scene_durations) or total_duration
        base_durs = [max(1.2, d * (total_duration / s_sum)) for d in scene_durations]
    else:
        base_durs = [total_duration / num_scenes] * num_scenes

    stamp = int(time.time() * 1000)
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    png_paths, clip_paths = [], []
    concat_path = os.path.abspath(os.path.join(cache_dir, f"cin_concat_{stamp}.txt"))
    try:
        # Build beat plan sequentially (saves memory — max 1 clip encoded at a time!)
        beats = []
        elapsed = 0.0
        for idx in range(num_scenes):
            sc_dur = base_durs[idx]
            prog_start = elapsed
            elapsed += sc_dur
            if sc_dur >= 2.1:
                dur_a = max(0.65, min(1.05, sc_dur * 0.27))
                dur_b = max(0.8, sc_dur - dur_a)
                ratio = dur_a / sc_dur
                # Beat A: intro reveal (no fade-out mid-scene!)
                pa = os.path.abspath(os.path.join(cache_dir, f"cin_{stamp}_{idx}a.png"))
                ImageDraw.Draw(slides_intro[idx]).rectangle([0, h - 6, int(w * min(1.0, (prog_start + dur_a) / total_duration)), h], fill=theme["accent"] + (255,))
                slides_intro[idx].convert("RGB").save(pa, format="PNG")
                png_paths.append(pa)
                beats.append((pa, dur_a, idx, True, False, 0.0, ratio))
                # Beat B: full hero reveal continuing exact pan drift!
                pb = os.path.abspath(os.path.join(cache_dir, f"cin_{stamp}_{idx}b.png"))
                ImageDraw.Draw(slides_full[idx]).rectangle([0, h - 6, int(w * min(1.0, elapsed / total_duration)), h], fill=theme["accent"] + (255,))
                slides_full[idx].convert("RGB").save(pb, format="PNG")
                png_paths.append(pb)
                beats.append((pb, dur_b, idx, False, True, ratio, 1.0))
            else:
                pb = os.path.abspath(os.path.join(cache_dir, f"cin_{stamp}_{idx}.png"))
                ImageDraw.Draw(slides_full[idx]).rectangle([0, h - 6, int(w * min(1.0, elapsed / total_duration)), h], fill=theme["accent"] + (255,))
                slides_full[idx].convert("RGB").save(pb, format="PNG")
                png_paths.append(pb)
                beats.append((pb, sc_dur, idx, True, True, 0.0, 1.0))

        del slides_intro, slides_full
        gc.collect()

        total_steps = len(beats) + 2
        for bi, (pp, bdur, mode_idx, f_in, f_out, p0, p1) in enumerate(beats):
            cp = os.path.abspath(os.path.join(cache_dir, f"clip_{stamp}_{bi}.mp4"))
            _encode_ken_burns_clip(ff, pp, cp, w, h, bdur, mode=mode_idx, fps=12, fade_in=f_in, fade_out=f_out, pan_start=p0, pan_end=p1)
            clip_paths.append(cp)
            if on_progress:
                on_progress(bi + 1, total_steps)
        with open(concat_path, "w", encoding="utf-8") as cf:
            for cp in clip_paths:
                cf.write(f"file '{os.path.abspath(cp).replace(chr(92), '/')}'\n")
        filename = f"studio_cin_{stamp}.mp4"
        out_path = os.path.join(output_dir, filename)
        cmd = [
            ff, "-y", "-f", "concat", "-safe", "0", "-i", concat_path,
            "-i", audio_path, "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
            "-shortest", "-movflags", "+faststart", out_path,
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if on_progress:
            on_progress(total_steps, total_steps)
        return {
            "filename": filename, "path": out_path, "width": w, "height": h,
            "duration": round(total_duration, 2), "scenes_count": num_scenes,
            "size_bytes": os.path.getsize(out_path),
            "model": cinematic_model or "classic",
        }
    finally:
        for tmp in png_paths + clip_paths + [concat_path]:
            try:
                os.remove(tmp)
            except OSError:
                pass


def build_cinematic_preview_html(**kwargs) -> str:
    slides, w, h, theme = _build_scene_slides(
        kwargs.get("store_name", "متجرنا"), kwargs.get("headline", "أحدث الأجهزة والمنتجات"),
        kwargs.get("sub_headline", ""), kwargs.get("pillars"), kwargs.get("brands_line", ""),
        kwargs.get("address", ""), kwargs.get("contact", ""), kwargs.get("cta", "اطلب الآن"),
        kwargs.get("aspect", "9:16"), kwargs.get("theme_name", "luxury_noir_gold"),
        kwargs.get("template_layout", "corporate_showcase"), kwargs.get("bg_pattern", "grid"),
        kwargs.get("media_layout", "auto"), float(kwargs.get("img_scale", 1.0)),
        float(kwargs.get("text_scale", 1.0)), int(kwargs.get("element_gap", 24)),
        int(kwargs.get("caption_margin", 58)), kwargs.get("showcase_bytes"),
        kwargs.get("scene_images"), kwargs.get("scene_scripts"),
        bool(kwargs.get("enable_captions", True)), bool(kwargs.get("show_watermark", True)),
        kwargs.get("logo_bytes"),
        cinematic_model=kwargs.get("cinematic_model", ""),
        offer_badge=kwargs.get("offer_badge", ""),
        beat_mode="full",
    )
    uris = []
    for sl in slides:
        buf = io.BytesIO()
        sl.convert("RGB").save(buf, format="JPEG", quality=86)
        uris.append(f"data:image/jpeg;base64,{base64.b64encode(buf.getvalue()).decode('ascii')}")
    del slides
    gc.collect()
    slides_json = json.dumps(uris)
    ac_hex = "#%02x%02x%02x" % theme["accent"]
    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl"><head><meta charset="UTF-8"/>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: {w}px; height: {h}px; overflow: hidden; background: #07090f; font-family: Cairo, Tahoma, sans-serif; }}
  .wrap {{ position: relative; width: {w}px; height: {h}px; overflow: hidden; }}
  .slide {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; opacity: 0; transition: opacity 0.45s ease; }}
  .slide.active {{ opacity: 1; animation: kb 3.4s ease-out forwards; }}
  @keyframes kb {{ from {{ transform: scale(1.0); }} to {{ transform: scale(1.03); }} }}
  .hud {{ position: absolute; top: 14px; left: 14px; z-index: 20; display: flex; gap: 6px; align-items: center; background: rgba(0,0,0,0.58); border: 1px solid rgba(255,255,255,0.2); padding: 6px 10px; border-radius: 999px; }}
  .hud button {{ background: transparent; border: none; color: #fff; font-size: 16px; font-weight: 700; cursor: pointer; padding: 2px 7px; border-radius: 999px; }}
  .hud button.on {{ background: {ac_hex}; color: #120f09; }}
  .rail {{ position: absolute; bottom: 0; left: 0; right: 0; height: 6px; background: rgba(255,255,255,0.1); z-index: 25; }}
  .bar {{ height: 100%; width: 0%; background: {ac_hex}; transition: width 0.25s linear; }}
</style></head><body>
<div class="wrap" id="wrap"><div class="hud" id="hud"><button id="pp" type="button">⏸</button></div><div class="rail"><div class="bar" id="bar"></div></div></div>
<script>
const SLIDES = {slides_json};
const wrap = document.getElementById('wrap'), hud = document.getElementById('hud'), pp = document.getElementById('pp'), bar = document.getElementById('bar');
const imgs = SLIDES.map((s,i)=>{{const im=document.createElement('img');im.src=s;im.className='slide'+(i===0?' active':'');wrap.insertBefore(im,hud);return im;}});
const dots = SLIDES.map((_,i)=>{{const b=document.createElement('button');b.type='button';b.textContent=i+1;if(i===0)b.className='on';b.onclick=()=>show(i);hud.appendChild(b);return b;}});
let cur=0,playing=true;
function show(i){{cur=(i+imgs.length)%imgs.length;imgs.forEach((im,k)=>{{im.classList.remove('active');void im.offsetWidth;if(k===cur)im.classList.add('active');}});dots.forEach((d,k)=>d.classList.toggle('on',k===cur));bar.style.width=(((cur+1)/imgs.length)*100)+'%';}}
pp.onclick=()=>{{playing=!playing;pp.textContent=playing?'⏸':'▶';}};show(0);setInterval(()=>{{if(playing)show(cur+1);}},3200);
</script></body></html>"""
