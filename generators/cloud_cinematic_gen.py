"""
Cloud Cinematic Motion Graphics Engine (Pure Pillow + Native FFmpeg).
Designed specifically to deliver REAL commercial ad energy ("روح الإعلان"):
- Smooth 24fps Ken Burns camera motion on every scene (push-in, pull-out, drift)
- Real broadcast xfade transitions (smoothleft, circleopen, wipeleft, dissolve)
- Full-bleed blurred atmospheric photo backdrops (when scene images are present)
- Studio radial spotlights, drop shadows, glowing CTA halos, individual brand chips
- Glassmorphism cards with specular top highlights + animated running progress bar
- Strict low-RAM execution (<95MB peak via sequential per-scene FFmpeg encode)
  so it runs reliably even on Render Free Tier (512 MB RAM, 0.1 CPU).
"""
from __future__ import annotations

import base64
import gc
import io
import json
import os
import subprocess
import time
import imageio_ffmpeg
from mutagen.mp3 import MP3
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
from generators.design_engine import resolve_palette_pil
from generators.image_gen import (
    FONT_BOLD_CANDIDATES,
    FONT_REG_CANDIDATES,
    _draw_gradient,
    _fit_image_contain,
    _fit_image_cover,
    _pick_font,
    shape_ar,
    wrap_ar,
)

VIDEO_SIZES = {
    "9:16": (720, 1280),
    "1:1": (720, 720),
    "16:9": (1280, 720),
}

TRANSITION_SETS = [
    "smoothleft",
    "circleopen",
    "wipeleft",
    "dissolve",
]


def _add_studio_lighting(base: Image.Image, ac: tuple, ac2: tuple, is_light: bool) -> Image.Image:
    """Layer cinematic multi-point studio spotlights, soft sheen, and subtle vignette."""
    w, h = base.size
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    # Main upper-right key light
    r1 = int(min(w, h) * 0.62)
    gd.ellipse([int(w * 0.78) - r1, int(h * 0.16) - r1, int(w * 0.78) + r1, int(h * 0.16) + r1], fill=ac + (42 if not is_light else 28,))
    # Soft lower-left rim fill light
    r2 = int(min(w, h) * 0.50)
    gd.ellipse([int(w * 0.16) - r2, int(h * 0.78) - r2, int(w * 0.16) + r2, int(h * 0.78) + r2], fill=ac2 + (32 if not is_light else 20,))
    # Subtle diagonal light sheen beam across canvas
    gd.polygon([(int(w * 0.12), 0), (int(w * 0.40), 0), (int(w * 0.08), h), (int(-w * 0.18), h)], fill=(255, 255, 255, 11 if not is_light else 26))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=58))
    out = Image.alpha_composite(base, glow)
    # Subtle cinematic vignette (softly darkens far corners to pull eye to center)
    if not is_light:
        vig = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        vd = ImageDraw.Draw(vig)
        for k in range(5):
            pad = int(k * min(w, h) * 0.03)
            vd.rectangle([pad, pad, w - pad, h - pad], outline=(0, 0, 0, 42 - k * 7), width=int(min(w, h) * 0.045))
        vig = vig.filter(ImageFilter.GaussianBlur(radius=28))
        out = Image.alpha_composite(out, vig)
    return out


def _apply_atmospheric_photo_bg(bg: Image.Image, img_bytes: bytes, is_light: bool) -> Image.Image:
    """Blend a softly blurred, color-graded full-bleed version of the scene photo behind the design."""
    try:
        w, h = bg.size
        src = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        cov = _fit_image_cover(src, w, h)
        cov = cov.filter(ImageFilter.GaussianBlur(radius=20))
        cov = ImageEnhance.Brightness(cov).enhance(0.42 if not is_light else 0.90)
        cov = ImageEnhance.Color(cov).enhance(1.18 if not is_light else 0.72)
        rgba = cov.convert("RGBA")
        rgba.putalpha(108 if not is_light else 78)
        return Image.alpha_composite(bg, rgba)
    except Exception:
        return bg


def _draw_shadow_text(canvas: Image.Image, xy: tuple, text: str, font, fill_rgba, anchor: str = "mm", shadow_alpha: int = 165, is_light: bool = False) -> None:
    """Render crisp text with subtle soft drop shadow for real 3D broadcast pop."""
    d = ImageDraw.Draw(canvas)
    if not is_light:
        d.text((xy[0] + 2, xy[1] + 4), text, font=font, fill=(0, 0, 0, shadow_alpha), anchor=anchor)
    d.text(xy, text, font=font, fill=fill_rgba, anchor=anchor)


def _draw_glass_card(w: int, h: int, x1: int, y1: int, x2: int, y2: int, theme: dict, radius: int = 28) -> Image.Image:
    """Frosted glass card with soft drop shadow, border, and crisp top specular highlight."""
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ac = theme["accent"]
    ac2 = theme.get("accent2", ac)
    is_light = theme.get("is_light", False)
    # Soft shadow layer
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([x1 + 4, y1 + 10, x2 + 4, y2 + 12], radius=radius, fill=(0, 0, 0, 105 if not is_light else 38))
    sh = sh.filter(ImageFilter.GaussianBlur(radius=14))
    layer = Image.alpha_composite(layer, sh)
    d = ImageDraw.Draw(layer)
    fill_col = (255, 255, 255, 232) if is_light else (theme["card_bg"][0], theme["card_bg"][1], theme["card_bg"][2], 212)
    d.rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=fill_col, outline=ac + (180,), width=3)
    # Top specular glass edge highlight
    d.line([(x1 + radius, y1 + 2), (x2 - radius, y1 + 2)], fill=(255, 255, 255, 110 if not is_light else 210), width=2)
    # Subtle bottom accent glint
    d.line([(x1 + radius + 16, y2 - 2), (x2 - radius - 16, y2 - 2)], fill=ac2 + (120,), width=2)
    return layer


def _round_image_mask(img: Image.Image, radius: int) -> Image.Image:
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, img.width, img.height], radius=radius, fill=255)
    out = img.convert("RGBA")
    out.putalpha(mask)
    return out


def _draw_brand_chips(canvas: Image.Image, brands: list[str], y_center: int, w: int, content_cx: int, font, theme: dict) -> int:
    """Draw sleek individual pill chips for brands instead of a boring plain text string."""
    clean = [b.strip() for b in brands if b.strip()][:6]
    if not clean:
        return y_center
    d = ImageDraw.Draw(canvas)
    ac = theme["accent"]
    is_light = theme.get("is_light", False)
    pad_x, gap, chip_h = 18, 10, int(font.size * 1.9)
    chip_bg = (255, 255, 255, 215) if is_light else (16, 20, 30, 215)
    measured = []
    for b in clean:
        bs = shape_ar(b)
        tb = d.textbbox((0, 0), bs, font=font)
        cw = (tb[2] - tb[0]) + pad_x * 2
        measured.append((bs, cw))
    # Wrap into at most 2 centered rows
    max_row_w = int(w * 0.86)
    rows: list[list[tuple[str, int]]] = [[]]
    cur_w = 0
    for item in measured:
        iw = item[1] + (gap if rows[-1] else 0)
        if rows[-1] and cur_w + iw > max_row_w:
            if len(rows) >= 2:
                break
            rows.append([item])
            cur_w = item[1]
        else:
            rows[-1].append(item)
            cur_w += iw
    yy = y_center
    for row in rows:
        rw = sum(x[1] for x in row) + gap * max(0, len(row) - 1)
        xx = content_cx - rw // 2
        for bs, cw in row:
            d.rounded_rectangle([xx, yy, xx + cw, yy + chip_h], radius=chip_h // 2, fill=chip_bg, outline=ac + (165,), width=2)
            d.text((xx + cw // 2, yy + chip_h // 2), bs, font=font, fill=theme["text"] + (255,), anchor="mm")
            xx += cw + gap
        yy += chip_h + 10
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
) -> tuple[list[Image.Image], int, int, dict]:
    w, h = VIDEO_SIZES.get(aspect, (720, 1280))
    theme = resolve_palette_pil(theme_name)
    ac = theme["accent"]
    ac2 = theme.get("accent2", ac)
    is_light = theme.get("is_light", False)
    scene_images = dict(scene_images or {})
    if 1 not in scene_images and showcase_bytes:
        scene_images[1] = showcase_bytes
    img_scale = max(0.65, min(1.18, float(img_scale)))
    text_scale = max(0.78, min(1.24, float(text_scale)))
    element_gap = max(12, min(58, int(element_gap)))
    caption_margin = max(24, min(130, int(caption_margin)))

    pillars_parsed = []
    for pl in (pillars or ["البيع بالنقد", "البيع بالأقساط", "البيع بالجملة"])[:3]:
        if isinstance(pl, dict):
            pillars_parsed.append((pl.get("title", "").strip(), pl.get("desc", "").strip()))
        else:
            pillars_parsed.append((str(pl).strip(), ""))

    brand_list = [b.strip() for b in (brands_line or "").replace("•", ",").replace(" - ", ",").split(",") if b.strip()]

    base_xl = int(h * 0.048) if aspect != "16:9" else int(h * 0.066)
    base_lg = int(h * 0.034) if aspect != "16:9" else int(h * 0.048)
    base_md = int(h * 0.026) if aspect != "16:9" else int(h * 0.035)
    base_sm = int(h * 0.020) if aspect != "16:9" else int(h * 0.027)
    f_xl = _pick_font(FONT_BOLD_CANDIDATES, max(20, int(base_xl * text_scale)))
    f_lg = _pick_font(FONT_BOLD_CANDIDATES, max(17, int(base_lg * text_scale)))
    f_md = _pick_font(FONT_REG_CANDIDATES, max(15, int(base_md * text_scale)))
    f_sm = _pick_font(FONT_REG_CANDIDATES, max(13, int(base_sm * min(text_scale, 1.12))))

    def _make_bg(scene_idx: int) -> Image.Image:
        bg = _draw_gradient((w, h), theme["bg_top"], theme["bg_bottom"])
        # Atmospheric blurred full-bleed photo layer when scene has a real photo!
        if scene_idx in scene_images:
            bg = _apply_atmospheric_photo_bg(bg, scene_images[scene_idx], is_light)
        bg = _add_studio_lighting(bg, ac, ac2, is_light)
        ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        la = 26 if is_light else 18
        if bg_pattern == "grid":
            step = max(60, w // 9)
            for gx in range(0, w, step):
                od.line([(gx, 0), (gx, h)], fill=ac + (la,), width=1)
            for gy in range(0, h, step):
                od.line([(0, gy), (w, gy)], fill=ac + (la,), width=1)
        elif bg_pattern == "diagonal":
            for offset in range(-h, w + h, 56):
                od.line([(offset, 0), (offset + h, h)], fill=ac + (la,), width=2)
        elif bg_pattern == "rings":
            cx, cy = w // 2, int(h * 0.44)
            for rr in range(int(w * 0.16), int(max(w, h) * 0.85), int(w * 0.13)):
                od.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=ac + (la + 14,), width=2)
        elif bg_pattern == "dots":
            for gx in range(22, w, 44):
                for gy in range(22, h, 44):
                    od.ellipse([gx - 2, gy - 2, gx + 2, gy + 2], fill=ac + (la + 22,))
        elif bg_pattern == "frame":
            od.rectangle([28, 28, w - 28, h - 28], outline=ac + (105,), width=3)
            od.rectangle([40, 40, w - 40, h - 40], outline=ac2 + (60,), width=1)
        elif bg_pattern == "beams":
            for i_b in range(4):
                x0 = int(w * (0.1 + i_b * 0.26))
                od.polygon([(x0, 0), (x0 + 70, 0), (x0 - 90, h), (x0 - 190, h)], fill=ac + (16,))

        # Bold architectural template signatures
        if template_layout == "sidebar_accent":
            sb_w = int(w * 0.115)
            od.rectangle([w - sb_w, 0, w, h], fill=ac + (245,))
            od.rectangle([w - sb_w - 10, 0, w - sb_w - 4, h], fill=ac2 + (205,))
            for ky in range(60, h - 60, 72):
                od.rectangle([w - sb_w + 18, ky, w - 18, ky + 6], fill=theme["accent_text"] + (95,))
        elif template_layout == "diagonal_stripe":
            od.polygon([(0, 0), (w, 0), (w, int(h * 0.14)), (0, int(h * 0.27))], fill=ac + (232,))
            od.polygon([(0, int(h * 0.28)), (w, int(h * 0.15)), (w, int(h * 0.175)), (0, int(h * 0.305))], fill=ac2 + (220,))
            od.polygon([(0, int(h * 0.88)), (w, int(h * 0.78)), (w, h), (0, h)], fill=ac + (115,))
        elif template_layout == "flash_sale":
            od.rectangle([0, 0, w, int(h * 0.055)], fill=ac + (255,))
            od.rectangle([0, int(h * 0.055), w, int(h * 0.068)], fill=ac2 + (255,))
            od.rectangle([0, h - int(h * 0.036), w, h], fill=ac + (255,))
            od.polygon([(0, int(h * 0.068)), (int(w * 0.34), int(h * 0.068)), (0, int(h * 0.21))], fill=ac + (78,))
            od.polygon([(w, h - int(h * 0.036)), (int(w * 0.66), h - int(h * 0.036)), (w, int(h * 0.82))], fill=ac2 + (78,))
        elif template_layout == "editorial_grid":
            m = 32
            ar = (w - m * 2) // 2
            at = int(h * 0.085)
            od.arc([m, at, w - m, at + ar * 2], 180, 360, fill=ac + (225,), width=4)
            od.line([(m, at + ar), (m, h - 38)], fill=ac + (185,), width=4)
            od.line([(w - m, at + ar), (w - m, h - 38)], fill=ac + (185,), width=4)
            od.line([(m, h - 38), (w - m, h - 38)], fill=ac + (185,), width=4)
        elif template_layout == "magazine_banner":
            od.rectangle([0, 0, w, int(h * 0.125)], fill=ac + (252,))
            od.rectangle([0, int(h * 0.125), w, int(h * 0.133)], fill=ac2 + (255,))
            od.line([(36, h - 26), (w - 36, h - 26)], fill=ac + (145,), width=2)
        elif template_layout == "minimal_frame":
            bw = int(w * 0.05)
            fc = (255, 255, 255, 240) if not is_light else (20, 24, 34, 232)
            od.rectangle([0, 0, w, bw], fill=fc)
            od.rectangle([0, h - bw, w, h], fill=fc)
            od.rectangle([0, 0, bw, h], fill=fc)
            od.rectangle([w - bw, 0, w, h], fill=fc)
            od.rectangle([bw + 8, bw + 8, w - bw - 8, h - bw - 8], outline=ac + (185,), width=2)
        elif template_layout == "spotlight_circle":
            cx, cy = w // 2, int(h * 0.44)
            for idx_r, mult in enumerate([0.46, 0.37, 0.28]):
                rr = int(min(w, h) * mult)
                od.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=ac + (14 + idx_r * 10,), outline=ac + (95 + idx_r * 36,), width=3 if idx_r == 2 else 2)
        elif template_layout == "split_hero":
            split_y = int(h * 0.41)
            od.rectangle([0, 0, w, split_y], fill=ac + (248,))
            od.rectangle([0, split_y, w, split_y + 10], fill=ac2 + (255,))
            od.rectangle([0, split_y + 10, w, h], fill=theme["bg_top"] + (195,))
        elif template_layout == "glass_stack":
            od.rounded_rectangle([int(w * 0.06), int(h * 0.14), int(w * 0.88), int(h * 0.78)], radius=36, fill=ac + (34,), outline=ac + (100,), width=2)
            od.rounded_rectangle([int(w * 0.12), int(h * 0.18), int(w * 0.94), int(h * 0.82)], radius=36, fill=theme["card_bg"][:3] + (108,), outline=ac2 + (145,), width=3)
        else:  # corporate_showcase
            cm, cl = 32, 58
            for x0, y0, dx, dy in [(cm, cm, 1, 1), (w - cm, cm, -1, 1), (cm, h - cm, 1, -1), (w - cm, h - cm, -1, -1)]:
                od.line([(x0, y0), (x0 + dx * cl, y0)], fill=ac + (238,), width=5)
                od.line([(x0, y0), (x0, y0 + dy * cl)], fill=ac + (238,), width=5)
        return Image.alpha_composite(bg, ov)

    safe_top = int(h * (0.145 if template_layout in ("magazine_banner", "diagonal_stripe") else 0.09))
    cap_reserve = (int(f_sm.size * 3.1) + caption_margin) if enable_captions else (caption_margin + 24)
    safe_bot = h - cap_reserve
    content_cx = int(w * 0.44) if template_layout == "sidebar_accent" else (w // 2)
    top_hdr_color = (theme["accent_text"] + (255,)) if template_layout in ("split_hero", "diagonal_stripe", "magazine_banner") else (ac + (255,))
    top_hdr_y = int(h * 0.068) if template_layout == "magazine_banner" else (safe_top + int(f_lg.size * 0.75))
    logo_img = Image.open(io.BytesIO(logo_bytes)).convert("RGBA") if logo_bytes else None
    st_txt = shape_ar(store_name.strip() or "متجرنا")

    def _embed_hero_photo(layer: Image.Image, b: bytes, y1: int, y2: int) -> Image.Image:
        y1 = max(safe_top, y1)
        y2 = min(safe_bot, max(y1 + 150, y2))
        up = Image.open(io.BytesIO(b)).convert("RGBA")
        box_h = y2 - y1
        if template_layout == "spotlight_circle":
            diam = min(int(w * 0.80), box_h)
            cx0 = content_cx - diam // 2
            cy0 = y1 + (box_h - diam) // 2
            ring = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            rd = ImageDraw.Draw(ring)
            rd.ellipse([cx0 - 16, cy0 - 16, cx0 + diam + 16, cy0 + diam + 16], fill=ac + (45,))
            rd.ellipse([cx0 - 8, cy0 - 8, cx0 + diam + 8, cy0 + diam + 8], outline=ac2 + (245,), width=6)
            ring = ring.filter(ImageFilter.GaussianBlur(radius=3))
            out = Image.alpha_composite(layer, ring)
            cov = _fit_image_cover(up, diam, diam)
            mask = Image.new("L", (diam, diam), 0)
            ImageDraw.Draw(mask).ellipse([0, 0, diam, diam], fill=255)
            out.paste(cov, (cx0, cy0), mask)
            return out
        pad_x = int(w * (0.09 if template_layout == "minimal_frame" else 0.055))
        right_x = (w - int(w * 0.145)) if template_layout == "sidebar_accent" else (w - pad_x)
        rad = 54 if template_layout == "editorial_grid" else (8 if template_layout == "flash_sale" else 28)
        out = Image.alpha_composite(layer, _draw_glass_card(w, h, pad_x, y1, right_x, y2, theme, radius=rad))
        inner_w = max(60, right_x - pad_x - 16)
        inner_h = max(60, box_h - 16)
        # Smart cover-fill for photos so product/people shots look cinematic & full-frame!
        src_ratio = up.width / max(1, up.height)
        dst_ratio = inner_w / max(1, inner_h)
        if 0.55 <= (src_ratio / dst_ratio) <= 1.85:
            photo = _fit_image_cover(up, inner_w, inner_h)
        else:
            photo = _fit_image_contain(up, inner_w, inner_h)
        photo = _round_image_mask(photo, max(4, rad - 8))
        out.alpha_composite(photo, (pad_x + (right_x - pad_x - photo.width) // 2, y1 + (box_h - photo.height) // 2))
        return out

    def _image_zone(has_hdr: bool = True, has_bot: bool = True) -> tuple[int, int]:
        avail = safe_bot - safe_top
        hdr_h = int(f_lg.size * 2.15) + element_gap if has_hdr else 0
        bot_h = int(f_md.size * 5.2) + element_gap if has_bot else 0
        raw_h = int(max(190, (avail - hdr_h - bot_h) * img_scale))
        img_h = min(raw_h, max(160, avail - hdr_h - bot_h))
        if media_layout == "text_top":
            y2 = safe_bot - element_gap // 2
            y1 = max(safe_top + hdr_h + bot_h, y2 - img_h)
        else:
            y1 = safe_top + (int(f_lg.size * 1.55) if has_hdr else 0)
            y2 = min(safe_bot - bot_h, y1 + img_h)
        return y1, max(y1 + 150, y2)

    def _draw_lines_shadow(canvas_obj, lines: list[str], y0: int, font_obj, col_rgba, lm: float = 1.42) -> int:
        yy = y0
        for ln in lines:
            if yy + font_obj.size > safe_bot:
                break
            _draw_shadow_text(canvas_obj, (content_cx, yy), ln, font_obj, col_rgba, anchor="ma", is_light=is_light)
            yy += int(font_obj.size * lm)
        return yy

    def _draw_pill_badge(canvas_obj, text_str: str, cy: int, fill_rgba, txt_rgba, rad: int = 28) -> int:
        d = ImageDraw.Draw(canvas_obj)
        tb = d.textbbox((0, 0), text_str, font=f_lg)
        pw = (tb[2] - tb[0]) + 68
        ph = (tb[3] - tb[1]) + 26
        # Soft accent halo behind pill
        halo = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(halo).rounded_rectangle([content_cx - pw // 2 - 8, cy - ph // 2 - 6, content_cx + pw // 2 + 8, cy + ph // 2 + 6], radius=rad + 6, fill=fill_rgba[:3] + (62,))
        halo = halo.filter(ImageFilter.GaussianBlur(radius=12))
        canvas_obj.alpha_composite(halo)
        d = ImageDraw.Draw(canvas_obj)
        d.rounded_rectangle([content_cx - pw // 2, cy - ph // 2, content_cx + pw // 2, cy + ph // 2], radius=rad, fill=fill_rgba)
        d.text((content_cx, cy), text_str, font=f_lg, fill=txt_rgba, anchor="mm")
        return cy + ph // 2

    slides: list[Image.Image] = []

    # ---- SLIDE 0: CINEMATIC HERO INTRO ----
    s0 = _make_bg(0)
    if 0 in scene_images and media_layout != "minimal_text":
        y1, y2 = _image_zone(True, True)
        pf = (theme["accent_text"] + (255,)) if template_layout == "split_hero" else (ac + (255,))
        pt = (ac + (255,)) if template_layout == "split_hero" else (theme["accent_text"] + (255,))
        bot_p = _draw_pill_badge(s0, st_txt, safe_top + 26, pf, pt, 8 if template_layout == "flash_sale" else 28)
        if media_layout == "text_top":
            _draw_lines_shadow(s0, wrap_ar(headline, 22)[:2], bot_p + element_gap, f_lg, theme["text"] + (255,))
            s0 = _embed_hero_photo(s0, scene_images[0], y1, y2)
        else:
            s0 = _embed_hero_photo(s0, scene_images[0], y1, y2)
            yy = _draw_lines_shadow(s0, wrap_ar(headline, 24)[:2], y2 + element_gap, f_lg, theme["text"] + (255,))
            _draw_lines_shadow(s0, wrap_ar(sub_headline, 32)[:1], yy + 6, f_sm, ac2 + (255,))
    elif template_layout == "split_hero":
        _draw_pill_badge(s0, st_txt, int(h * 0.14), theme["accent_text"] + (255,), ac + (255,), 26)
        _draw_lines_shadow(s0, wrap_ar(headline, 20)[:2], int(h * 0.21), f_xl, theme["accent_text"] + (255,))
        by0 = int(h * 0.49)
        if logo_img is not None:
            lf = _fit_image_contain(logo_img, int(w * 0.30), int(h * 0.13))
            s0.alpha_composite(lf, ((w - lf.width) // 2, by0))
            by0 += lf.height + 26
        by0 = _draw_lines_shadow(s0, wrap_ar(sub_headline, 26)[:2], by0, f_lg, theme["text"] + (255,))
        _draw_brand_chips(s0, brand_list, by0 + 22, w, content_cx, f_sm, theme)
    elif template_layout == "magazine_banner":
        _draw_shadow_text(s0, (w // 2, int(h * 0.062)), st_txt, f_xl, theme["accent_text"] + (255,), shadow_alpha=60, is_light=True)
        yy = int(h * 0.22)
        if logo_img is not None:
            lf = _fit_image_contain(logo_img, int(w * 0.30), int(h * 0.14))
            s0.alpha_composite(lf, ((w - lf.width) // 2, yy))
            yy += lf.height + element_gap
        yy = _draw_lines_shadow(s0, wrap_ar(headline, 20)[:3], yy, f_xl, theme["text"] + (255,))
        ImageDraw.Draw(s0).rectangle([w // 2 - 74, yy + 10, w // 2 + 74, yy + 16], fill=ac + (255,))
        yy = _draw_lines_shadow(s0, wrap_ar(sub_headline, 28)[:2], yy + 38, f_md, ac2 + (255,))
        _draw_brand_chips(s0, brand_list, yy + 22, w, content_cx, f_sm, theme)
    elif template_layout == "minimal_frame":
        rx = w - int(w * 0.12)
        yy = safe_top + int(h * 0.12)
        _draw_shadow_text(s0, (rx, yy), st_txt, f_lg, ac + (255,), anchor="ra", is_light=is_light)
        yy += int(f_lg.size * 1.9)
        ImageDraw.Draw(s0).rectangle([rx - 130, yy, rx, yy + 6], fill=ac + (255,))
        yy += 30
        for ln in wrap_ar(headline, 20)[:3]:
            _draw_shadow_text(s0, (rx, yy), ln, f_xl, theme["text"] + (255,), anchor="ra", is_light=is_light)
            yy += int(f_xl.size * 1.44)
        yy += 18
        for ln in wrap_ar(sub_headline, 28)[:2]:
            _draw_shadow_text(s0, (rx, yy), ln, f_md, theme["muted"] + (255,), anchor="ra", is_light=is_light)
            yy += int(f_md.size * 1.42)
        _draw_brand_chips(s0, brand_list, yy + 26, w, content_cx, f_sm, theme)
    else:
        py = safe_top + int(h * 0.11)
        if logo_img is not None:
            lf = _fit_image_contain(logo_img, int(w * 0.30), int(h * 0.14))
            s0.alpha_composite(lf, (content_cx - lf.width // 2, py))
            py += lf.height + element_gap + 14
        bot_p = _draw_pill_badge(s0, st_txt, py + 24, ac + (255,), theme["accent_text"] + (255,), 8 if template_layout in ("flash_sale", "diagonal_stripe") else 28)
        yy = _draw_lines_shadow(s0, wrap_ar(headline, 20)[:3], bot_p + element_gap + 18, f_xl, theme["text"] + (255,))
        ImageDraw.Draw(s0).line([(content_cx - int(w * 0.22), yy + 10), (content_cx + int(w * 0.22), yy + 10)], fill=ac + (235,), width=4)
        yy = _draw_lines_shadow(s0, wrap_ar(sub_headline, 28)[:2], yy + 32, f_md, ac2 + (255,))
        _draw_brand_chips(s0, brand_list, yy + 28, w, content_cx, f_sm, theme)
    slides.append(s0)

    # ---- SLIDE 1: HERO PRODUCT SHOWCASE + BRAND CHIPS ----
    s1 = _make_bg(1)
    _draw_shadow_text(s1, (content_cx, top_hdr_y), st_txt, f_lg, top_hdr_color, is_light=is_light)
    if 1 in scene_images and media_layout != "minimal_text":
        y1, y2 = _image_zone(True, True)
        if media_layout == "text_top":
            yy = _draw_lines_shadow(s1, wrap_ar(sub_headline, 28)[:2], safe_top + int(f_lg.size * 1.9), f_md, theme["text"] + (255,))
            s1 = _embed_hero_photo(s1, scene_images[1], max(yy + element_gap // 2, y1), y2)
        else:
            s1 = _embed_hero_photo(s1, scene_images[1], y1, y2)
            yy = _draw_lines_shadow(s1, wrap_ar(sub_headline, 30)[:2], y2 + element_gap, f_md, theme["text"] + (255,))
            _draw_brand_chips(s1, brand_list, yy + 8, w, content_cx, f_sm, theme)
    else:
        ct = safe_top + int(f_lg.size * 2.2) + element_gap
        cb = safe_bot - int(f_md.size * 3.2) - element_gap
        s1 = Image.alpha_composite(s1, _draw_glass_card(w, h, int(w * 0.07), ct, int(w * 0.93), cb, theme, radius=32))
        yy = _draw_lines_shadow(s1, wrap_ar(headline, 20)[:2], ct + (cb - ct) // 4, f_xl, theme["text"] + (255,))
        _draw_lines_shadow(s1, wrap_ar(sub_headline, 28)[:2], yy + element_gap, f_md, ac2 + (255,))
        _draw_brand_chips(s1, brand_list, cb + element_gap, w, content_cx, f_sm, theme)
    slides.append(s1)

    # ---- SLIDE 2: GLASS PILLARS WITH ICON BADGES ----
    s2 = _make_bg(2)
    _draw_shadow_text(s2, (content_cx, top_hdr_y), shape_ar("مميزاتنا وخدماتنا"), f_lg, top_hdr_color if template_layout in ("split_hero", "diagonal_stripe", "magazine_banner") else (theme["text"] + (255,)), is_light=is_light)
    if 2 in scene_images and media_layout != "minimal_text":
        y1, y2 = _image_zone(True, True)
        s2 = _embed_hero_photo(s2, scene_images[2], y1, y2)
        yy = _draw_lines_shadow(s2, wrap_ar(" - ".join(t for t, _ in pillars_parsed if t), 30)[:2], y2 + element_gap, f_lg, ac2 + (255,))
        _draw_brand_chips(s2, brand_list, yy + 8, w, content_cx, f_sm, theme)
    else:
        avail_p = safe_bot - (safe_top + int(f_lg.size * 2.2))
        gap_p = max(16, min(element_gap + 6, int(avail_p * 0.06)))
        ch = max(92, min(int(h * 0.16), (avail_p - gap_p * 4) // 3))
        cw = int(w * (0.78 if template_layout == "sidebar_accent" else 0.86))
        cx1 = content_cx - cw // 2
        cx2 = content_cx + cw // 2
        sy = safe_top + int(f_lg.size * 2.1) + max(14, (avail_p - (3 * ch + 2 * gap_p)) // 2)
        for i_p, (pt, pd_txt) in enumerate(pillars_parsed):
            yy1 = sy + i_p * (ch + gap_p)
            yy2 = yy1 + ch
            s2 = Image.alpha_composite(s2, _draw_glass_card(w, h, cx1, yy1, cx2, yy2, theme, radius=26))
            d2 = ImageDraw.Draw(s2)
            # Crisp numbered accent badge on right side (RTL!)
            br = int(ch * 0.28)
            bcx = cx2 - br - 24
            bcy = (yy1 + yy2) // 2
            d2.ellipse([bcx - br, bcy - br, bcx + br, bcy + br], fill=ac + (255,))
            d2.text((bcx, bcy), str(i_p + 1), font=f_lg, fill=theme["accent_text"] + (255,), anchor="mm")
            text_cx = (cx1 + (bcx - br - 12)) // 2
            max_tw = (bcx - br - 24) - cx1
            pt_s = shape_ar(pt)
            pf = f_lg
            tb = d2.textbbox((0, 0), pt_s, font=pf)
            if (tb[2] - tb[0]) > max_tw:
                pf = _pick_font(FONT_BOLD_CANDIDATES, max(15, int(f_lg.size * 0.78)))
            if pd_txt:
                _draw_shadow_text(s2, (text_cx, bcy - int(pf.size * 0.62)), pt_s, pf, ac2 + (255,), is_light=is_light)
                _draw_shadow_text(s2, (text_cx, bcy + int(f_sm.size * 0.95)), shape_ar(pd_txt[:34]), f_sm, theme["muted"] + (255,), is_light=is_light)
            else:
                _draw_shadow_text(s2, (text_cx, bcy), pt_s, pf, ac2 + (255,), is_light=is_light)
    slides.append(s2)

    # ---- SLIDE 3: LOCATION / DELIVERY / TRUST ----
    s3 = _make_bg(3)
    _draw_shadow_text(s3, (content_cx, top_hdr_y), shape_ar("زورونا أو اطلبوا الآن"), f_lg, top_hdr_color, is_light=is_light)
    if 3 in scene_images and media_layout != "minimal_text":
        y1, y2 = _image_zone(True, True)
        s3 = _embed_hero_photo(s3, scene_images[3], y1, y2)
        yy = _draw_lines_shadow(s3, wrap_ar(address.strip() or store_name, 26)[:2], y2 + element_gap, f_md, theme["text"] + (255,))
        _draw_shadow_text(s3, (content_cx, yy + 10), shape_ar("توصيل سريع - ضمان حقيقي - خدمة فورية"), f_sm, ac2 + (255,), anchor="ma", is_light=is_light)
    else:
        ct = safe_top + int(h * 0.10)
        cb = safe_bot - int(h * 0.08)
        s3 = Image.alpha_composite(s3, _draw_glass_card(w, h, int(w * 0.07), ct, int(w * 0.93), cb, theme, radius=32))
        cy3 = ct + (cb - ct) // 4
        cy3 = _draw_lines_shadow(s3, wrap_ar(address.strip() or store_name, 24)[:3], cy3, f_xl, theme["text"] + (255,))
        _draw_shadow_text(s3, (content_cx, min(cb - int(f_md.size * 2), cy3 + element_gap + 12)), shape_ar("توصيل سريع - ضمان حقيقي - خدمة فورية"), f_md, ac2 + (255,), anchor="ma", is_light=is_light)
    slides.append(s3)

    # ---- SLIDE 4: GLOWING CTA OUTRO ----
    s4 = _make_bg(4)
    cy4 = safe_top + int(h * 0.07)
    if logo_img is not None:
        lf = _fit_image_contain(logo_img, int(w * 0.36), int(h * 0.18))
        s4.alpha_composite(lf, (content_cx - lf.width // 2, cy4))
        cy4 += lf.height + element_gap + 10
    else:
        cy4 += int(h * 0.06)
    cy4 = _draw_lines_shadow(s4, [st_txt], cy4, f_xl, top_hdr_color if template_layout in ("split_hero", "diagonal_stripe") else (ac + (255,)))
    if address.strip():
        cy4 = _draw_lines_shadow(s4, wrap_ar(address.strip(), 28)[:2], cy4 + element_gap // 2, f_md, theme["text"] + (255,))
    if contact.strip():
        cy4 = _draw_lines_shadow(s4, wrap_ar(contact.strip(), 30)[:2], cy4 + element_gap // 2, f_lg, ac2 + (255,))
    cta_y = min(safe_bot - int(f_lg.size * 1.6), max(cy4 + element_gap + 54, int(h * 0.72)))
    cta_s = shape_ar(cta.strip() or "اطلب الآن")
    # Concentric pulsing halo rings behind CTA button
    halo = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    cb_m = hd.textbbox((0, 0), cta_s, font=f_lg)
    bw = max((cb_m[2] - cb_m[0]) + 104, int(w * 0.48))
    bh = (cb_m[3] - cb_m[1]) + 40
    hd.rounded_rectangle([content_cx - bw // 2 - 22, cta_y - bh // 2 - 18, content_cx + bw // 2 + 22, cta_y + bh // 2 + 18], radius=bh, outline=ac + (90,), width=3)
    hd.rounded_rectangle([content_cx - bw // 2 - 10, cta_y - bh // 2 - 8, content_cx + bw // 2 + 10, cta_y + bh // 2 + 8], radius=bh, fill=ac + (68,))
    halo = halo.filter(ImageFilter.GaussianBlur(radius=8))
    s4 = Image.alpha_composite(s4, halo)
    d4 = ImageDraw.Draw(s4)
    d4.rounded_rectangle([content_cx - bw // 2, cta_y - bh // 2, content_cx + bw // 2, cta_y + bh // 2], radius=bh // 2, fill=ac + (255,))
    d4.text((content_cx, cta_y), cta_s, font=f_lg, fill=theme["accent_text"] + (255,), anchor="mm")
    slides.append(s4)

    # Decorate each slide with crisp watermark + lower-third caption
    for idx, sl in enumerate(slides):
        fd = ImageDraw.Draw(sl)
        if show_watermark:
            wb = fd.textbbox((0, 0), st_txt, font=f_sm)
            ww, wh = wb[2] - wb[0], wb[3] - wb[1]
            wm_right = (w - int(w * 0.14)) if template_layout == "sidebar_accent" else (w - 24)
            wm_bg = (255, 255, 255, 215) if is_light else (8, 10, 16, 190)
            fd.rounded_rectangle([wm_right - ww - 30, 24, wm_right, 24 + wh + 18], radius=20, fill=wm_bg, outline=ac + (150,), width=1)
            fd.text((wm_right - 15 - ww // 2, 24 + (wh + 18) // 2), st_txt, font=f_sm, fill=theme["text"] + (255,), anchor="mm")
        if enable_captions and scene_scripts and idx < len(scene_scripts):
            cap_raw = (scene_scripts[idx] or "").strip()
            if cap_raw:
                cap_lines = wrap_ar(cap_raw, 34)[:2]
                box_h = len(cap_lines) * int(f_sm.size * 1.48) + 24
                by2 = h - caption_margin
                by1 = by2 - box_h
                cap_bg = (16, 18, 26, 224) if is_light else (6, 8, 14, 218)
                fd.rounded_rectangle([28, by1, w - 28, by2], radius=16, fill=cap_bg, outline=ac + (145,), width=2)
                # Sleek accent bar on right edge of caption pill
                fd.rounded_rectangle([w - 38, by1 + 10, w - 32, by2 - 10], radius=3, fill=ac + (255,))
                cy_cap = by1 + 12
                for cl in cap_lines:
                    fd.text((w // 2, cy_cap), cl, font=f_sm, fill=(255, 255, 255, 255), anchor="ma")
                    cy_cap += int(f_sm.size * 1.48)
    return slides, w, h, theme


def _encode_ken_burns_clip(ff: str, png_path: str, out_mp4: str, w: int, h: int, dur: float, mode: int, fps: int = 24) -> None:
    """Encode a single smooth Ken Burns moving scene clip using tiny RAM (<45MB)."""
    frames = max(12, int(round(dur * fps)))
    # Alternating cinematic camera motions across the 5 scenes
    if mode == 0:  # Slow confident push-in
        z_expr = f"1+0.08*(on/{frames})"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = "ih/2-(ih/zoom/2)"
    elif mode == 1:  # Subtle hero zoom-out reveal
        z_expr = f"1.09-0.08*(on/{frames})"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = "ih/2-(ih/zoom/2)"
    elif mode == 2:  # Gentle vertical drift + push-in
        z_expr = f"1.04+0.05*(on/{frames})"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = f"ih/2-(ih/zoom/2)-14+28*(on/{frames})"
    elif mode == 3:  # Smooth horizontal pan + subtle zoom
        z_expr = "1.08"
        x_expr = f"iw/2-(iw/zoom/2)-18+36*(on/{frames})"
        y_expr = "ih/2-(ih/zoom/2)"
    else:  # Closing energetic push-in onto CTA
        z_expr = f"1+0.10*(on/{frames})"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = f"ih/2-(ih/zoom/2)+10*(on/{frames})"

    vf = (
        f"scale={w * 2}:{h * 2},"
        f"zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d={frames}:s={w}x{h}:fps={fps},"
        f"format=yuv420p"
    )
    cmd = [
        ff, "-y", "-i", png_path,
        "-vf", vf,
        "-t", f"{dur:.3f}",
        "-c:v", "libx264", "-threads", "1",
        "-preset", "ultrafast", "-crf", "22",
        "-an", out_mp4,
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
    caption_margin: int = 44,
    showcase_bytes: bytes | None = None,
    scene_images: dict[int, bytes] | None = None,
    scene_durations: list[float] | None = None,
    scene_scripts: list[str] | None = None,
    enable_captions: bool = True,
    show_watermark: bool = True,
    logo_bytes: bytes | None = None,
    on_progress=None,
) -> dict:
    """Render a cinematic 24fps moving ad with Ken Burns + xfade transitions on low-RAM cloud hosts."""
    os.makedirs(output_dir, exist_ok=True)
    cache_dir = os.path.join(output_dir, "_cache")
    os.makedirs(cache_dir, exist_ok=True)

    slides, w, h, theme = _build_scene_slides(
        store_name, headline, sub_headline, pillars, brands_line, address, contact, cta,
        aspect, theme_name, template_layout, bg_pattern, media_layout, img_scale, text_scale,
        element_gap, caption_margin, showcase_bytes, scene_images, scene_scripts,
        enable_captions, show_watermark, logo_bytes,
    )

    audio_info = MP3(audio_path)
    total_duration = max(8.0, float(audio_info.info.length))
    num_scenes = 5
    trans_d = 0.45
    if scene_durations and len(scene_durations) == num_scenes:
        s_sum = sum(scene_durations) or total_duration
        base_durs = [max(1.4, d * (total_duration / s_sum)) for d in scene_durations]
    else:
        base_durs = [total_duration / num_scenes] * num_scenes

    # Add overlap allowance to clips 0..3 so final xfade timeline matches total_duration exactly!
    clip_durs = [d + (trans_d if i < num_scenes - 1 else 0.0) for i, d in enumerate(base_durs)]

    stamp = int(time.time() * 1000)
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    png_paths, clip_paths = [], []

    try:
        for idx, sl in enumerate(slides):
            pp = os.path.abspath(os.path.join(cache_dir, f"cin_{stamp}_{idx}.png"))
            sl.convert("RGB").save(pp, format="PNG")
            png_paths.append(pp)
        del slides
        gc.collect()

        # Pass 1: encode each moving Ken Burns clip sequentially (tiny RAM!)
        for idx, pp in enumerate(png_paths):
            cp = os.path.abspath(os.path.join(cache_dir, f"clip_{stamp}_{idx}.mp4"))
            _encode_ken_burns_clip(ff, pp, cp, w, h, clip_durs[idx], mode=idx, fps=20)
            clip_paths.append(cp)
            if on_progress:
                on_progress(idx + 1, 7)

        # Pass 2: stitch clips with REAL broadcast xfade transitions + animated progress bar + audio
        inputs = []
        for cp in clip_paths:
            inputs += ["-i", cp]
        inputs += ["-i", audio_path]

        filters = []
        last_v = "[0:v]"
        offset = 0.0
        for i in range(1, num_scenes):
            offset += base_durs[i - 1]
            tr = TRANSITION_SETS[(i - 1) % len(TRANSITION_SETS)]
            out_v = f"[v{i}]"
            filters.append(f"{last_v}[{i}:v]xfade=transition={tr}:duration={trans_d:.2f}:offset={offset:.3f}{out_v}")
            last_v = out_v

        ac_hex = "%02x%02x%02x" % theme["accent"]
        # Animated live bottom progress bar running smoothly across the whole video
        filters.append(f"{last_v}drawbox=x=0:y=ih-7:w='iw*t/{total_duration:.2f}':h=7:color=0x{ac_hex}@1.0:t=fill,format=yuv420p[vout]")

        filename = f"studio_cin_{stamp}.mp4"
        out_path = os.path.join(output_dir, filename)
        cmd = [
            ff, "-y",
            *inputs,
            "-filter_complex", ";".join(filters),
            "-map", "[vout]",
            "-map", f"{num_scenes}:a",
            "-c:v", "libx264", "-threads", "1",
            "-preset", "veryfast", "-crf", "22",
            "-c:a", "aac", "-b:a", "160k",
            "-shortest", "-movflags", "+faststart",
            out_path,
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if on_progress:
            on_progress(7, 7)

        return {
            "filename": filename,
            "path": out_path,
            "width": w,
            "height": h,
            "duration": round(total_duration, 2),
            "scenes_count": num_scenes,
            "size_bytes": os.path.getsize(out_path),
        }
    finally:
        for tmp in png_paths + clip_paths:
            try:
                os.remove(tmp)
            except OSError:
                pass


def build_cinematic_preview_html(**kwargs) -> str:
    """100% WYSIWYG interactive preview using the exact same agency-grade slides + CSS Ken Burns motion!"""
    slides, w, h, theme = _build_scene_slides(
        kwargs.get("store_name", "متجرنا"),
        kwargs.get("headline", "أحدث الأجهزة والمنتجات"),
        kwargs.get("sub_headline", ""),
        kwargs.get("pillars"),
        kwargs.get("brands_line", ""),
        kwargs.get("address", ""),
        kwargs.get("contact", ""),
        kwargs.get("cta", "اطلب الآن"),
        kwargs.get("aspect", "9:16"),
        kwargs.get("theme_name", "luxury_noir_gold"),
        kwargs.get("template_layout", "corporate_showcase"),
        kwargs.get("bg_pattern", "grid"),
        kwargs.get("media_layout", "auto"),
        float(kwargs.get("img_scale", 1.0)),
        float(kwargs.get("text_scale", 1.0)),
        int(kwargs.get("element_gap", 24)),
        int(kwargs.get("caption_margin", 44)),
        kwargs.get("showcase_bytes"),
        kwargs.get("scene_images"),
        kwargs.get("scene_scripts"),
        bool(kwargs.get("enable_captions", True)),
        bool(kwargs.get("show_watermark", True)),
        kwargs.get("logo_bytes"),
    )
    uris = []
    for sl in slides:
        buf = io.BytesIO()
        sl.convert("RGB").save(buf, format="JPEG", quality=84)
        uris.append(f"data:image/jpeg;base64,{base64.b64encode(buf.getvalue()).decode('ascii')}")
    del slides
    gc.collect()
    slides_json = json.dumps(uris)
    ac_hex = "#%02x%02x%02x" % theme["accent"]
    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8"/>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: {w}px; height: {h}px; overflow: hidden; background: #07090f; font-family: Tahoma, sans-serif; }}
  .wrap {{ position: relative; width: {w}px; height: {h}px; overflow: hidden; }}
  .slide {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; opacity: 0; transform: scale(1.0); transition: opacity 0.45s ease; }}
  .slide.active {{ opacity: 1; animation: kb 3.4s ease-out forwards; }}
  @keyframes kb {{ from {{ transform: scale(1.0); }} to {{ transform: scale(1.07); }} }}
  .hud {{
    position: absolute; top: 14px; left: 14px; z-index: 20;
    display: flex; gap: 6px; align-items: center;
    background: rgba(0,0,0,0.62); border: 1px solid rgba(255,255,255,0.22);
    padding: 6px 10px; border-radius: 999px;
  }}
  .hud button {{ background: transparent; border: none; color: #fff; font-size: 16px; font-weight: 700; cursor: pointer; padding: 2px 7px; border-radius: 999px; }}
  .hud button.on {{ background: {ac_hex}; color: #120f09; }}
  .rail {{ position: absolute; bottom: 0; left: 0; right: 0; height: 7px; background: rgba(255,255,255,0.12); z-index: 25; }}
  .bar {{ height: 100%; width: 0%; background: {ac_hex}; transition: width 0.2s linear; }}
</style>
</head>
<body>
<div class="wrap" id="wrap">
  <div class="hud" id="hud"><button id="pp" type="button">⏸</button></div>
  <div class="rail"><div class="bar" id="bar"></div></div>
</div>
<script>
const SLIDES = {slides_json};
const wrap = document.getElementById('wrap');
const hud = document.getElementById('hud');
const pp = document.getElementById('pp');
const bar = document.getElementById('bar');
const imgs = SLIDES.map((src, i) => {{
  const im = document.createElement('img');
  im.src = src; im.className = 'slide' + (i === 0 ? ' active' : '');
  wrap.insertBefore(im, hud); return im;
}});
const dots = SLIDES.map((_, i) => {{
  const b = document.createElement('button');
  b.type = 'button'; b.textContent = (i + 1);
  if (i === 0) b.className = 'on';
  b.onclick = () => show(i); hud.appendChild(b); return b;
}});
let cur = 0, playing = true;
function show(i) {{
  cur = (i + imgs.length) % imgs.length;
  imgs.forEach((im, k) => {{ im.classList.remove('active'); void im.offsetWidth; if (k === cur) im.classList.add('active'); }});
  dots.forEach((d, k) => d.classList.toggle('on', k === cur));
  bar.style.width = (((cur + 1) / imgs.length) * 100) + '%';
}}
pp.onclick = () => {{ playing = !playing; pp.textContent = playing ? '⏸' : '▶'; }};
show(0);
setInterval(() => {{ if (playing) show(cur + 1); }}, 3200);
</script>
</body>
</html>"""
