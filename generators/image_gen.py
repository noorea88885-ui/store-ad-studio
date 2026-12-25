import io
import os
import textwrap
import time
import urllib.parse
import arabic_reshaper
import requests
from bidi.algorithm import get_display
from PIL import Image, ImageDraw, ImageFilter, ImageFont

def _has_raqm() -> bool:
    try:
        from PIL import features
        return bool(features.check("raqm"))
    except Exception:
        return False


_FONTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts")

# Bundled Google Cairo TTFs work flawlessly with HarfBuzz/libraqm (Render Linux Docker).
# On Windows without libraqm, arabic_reshaper emits legacy Presentation Forms absent in Cairo,
# so we use Tahoma/DejaVu which carry full Presentation Forms-B glyphs.
if _has_raqm():
    FONT_BOLD_CANDIDATES = [
        os.path.join(_FONTS_DIR, "Cairo-900.ttf"),
        os.path.join(_FONTS_DIR, "Cairo-700.ttf"),
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
    ]
    FONT_REG_CANDIDATES = [
        os.path.join(_FONTS_DIR, "Cairo-400.ttf"),
        os.path.join(_FONTS_DIR, "Cairo-700.ttf"),
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
    ]
else:
    FONT_BOLD_CANDIDATES = [
        r"C:\Windows\Fonts\tahomabd.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    ]
    FONT_REG_CANDIDATES = [
        r"C:\Windows\Fonts\tahoma.ttf",
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\segoeui.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
    ]

THEMES = {
    "luxury_gold": {
        "bg_top": (18, 18, 24),
        "bg_bottom": (38, 32, 22),
        "accent": (229, 184, 75),
        "accent_text": (18, 18, 24),
        "text": (250, 248, 242),
        "muted": (195, 188, 170),
        "card_bg": (30, 30, 38, 225),
        "badge_bg": (220, 53, 69),
    },
    "luxury_noir_gold": {
        "bg_top": (10, 11, 16),
        "bg_bottom": (30, 24, 14),
        "accent": (232, 185, 84),
        "accent_text": (18, 15, 9),
        "text": (248, 245, 238),
        "muted": (184, 176, 160),
        "card_bg": (24, 22, 19, 230),
        "badge_bg": (220, 53, 69),
    },
    "modern_cobalt": {
        "bg_top": (6, 10, 26),
        "bg_bottom": (20, 34, 82),
        "accent": (56, 189, 248),
        "accent_text": (4, 16, 29),
        "text": (248, 250, 252),
        "muted": (165, 180, 207),
        "card_bg": (15, 25, 58, 230),
        "badge_bg": (99, 102, 241),
    },
    "royal_emerald": {
        "bg_top": (4, 18, 16),
        "bg_bottom": (14, 61, 53),
        "accent": (52, 211, 153),
        "accent_text": (4, 27, 22),
        "text": (243, 252, 248),
        "muted": (168, 206, 192),
        "card_bg": (9, 40, 34, 230),
        "badge_bg": (245, 158, 11),
    },
    "vibrant_retail": {
        "bg_top": (21, 7, 12),
        "bg_bottom": (64, 18, 34),
        "accent": (251, 146, 60),
        "accent_text": (31, 8, 2),
        "text": (255, 247, 242),
        "muted": (229, 184, 194),
        "card_bg": (46, 15, 28, 230),
        "badge_bg": (244, 63, 94),
    },
    "modern_purple": {
        "bg_top": (25, 14, 54),
        "bg_bottom": (66, 24, 110),
        "accent": (168, 85, 247),
        "accent_text": (255, 255, 255),
        "text": (255, 255, 255),
        "muted": (216, 198, 240),
        "card_bg": (36, 20, 72, 220),
        "badge_bg": (236, 72, 153),
    },
    "fresh_emerald": {
        "bg_top": (8, 38, 34),
        "bg_bottom": (16, 82, 68),
        "accent": (52, 211, 153),
        "accent_text": (8, 38, 34),
        "text": (245, 255, 252),
        "muted": (180, 228, 214),
        "card_bg": (12, 54, 46, 220),
        "badge_bg": (245, 158, 11),
    },
    "bold_red": {
        "bg_top": (32, 10, 14),
        "bg_bottom": (95, 16, 28),
        "accent": (251, 191, 36),
        "accent_text": (32, 10, 14),
        "text": (255, 255, 255),
        "muted": (235, 200, 205),
        "card_bg": (48, 14, 20, 225),
        "badge_bg": (239, 68, 68),
    },
    "minimal_light": {
        "bg_top": (244, 246, 250),
        "bg_bottom": (222, 229, 240),
        "accent": (37, 99, 235),
        "accent_text": (255, 255, 255),
        "text": (17, 24, 39),
        "muted": (85, 95, 115),
        "card_bg": (255, 255, 255, 235),
        "badge_bg": (220, 38, 38),
    },
}

ASPECT_SIZES = {
    "1:1": (1080, 1080),
    "9:16": (1080, 1920),
    "16:9": (1280, 720),
}


def _pick_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont:
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def shape_ar(text: str) -> str:
    """Clean unsupported emojis/symbols, then reshape/BiDi Arabic (skip if Pillow has native libraqm)."""
    import re
    if not text:
        return ""
    replacements = {
        "•": " - ", "·": " - ", "|": " - ",
        "—": "-", "–": "-", "…": "...",
        "«": '"', "»": '"', "“": '"', "”": '"',
        "‘": "'", "’": "'", "×": "x", "٬": ",",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    # Remove emoji / variation selectors that render as empty tofu boxes in Pillow TTF fonts
    text = re.sub(r"[\U00010000-\U0010FFFF\u2600-\u27BF\uFE00-\uFE0F\u200D]", "", text)
    text = re.sub(r"\s{2,}", " ", text).strip()
    try:
        from PIL import features
        if features.check("raqm"):
            return text
    except Exception:
        pass
    reshaped = arabic_reshaper.reshape(text)
    return get_display(reshaped)


def wrap_ar(text: str, max_chars: int) -> list[str]:
    """Wrap logical text first, then reshape each line for RTL display."""
    lines = []
    for paragraph in text.splitlines():
        wrapped = textwrap.wrap(paragraph, width=max_chars) or [""]
        for line in wrapped:
            lines.append(shape_ar(line))
    return lines


def _draw_gradient(size: tuple[int, int], top_rgb: tuple, bottom_rgb: tuple) -> Image.Image:
    w, h = size
    base = Image.new("RGBA", (w, h))
    draw = ImageDraw.Draw(base)
    for y in range(h):
        ratio = y / max(h - 1, 1)
        r = int(top_rgb[0] + (bottom_rgb[0] - top_rgb[0]) * ratio)
        g = int(top_rgb[1] + (bottom_rgb[1] - top_rgb[1]) * ratio)
        b = int(top_rgb[2] + (bottom_rgb[2] - top_rgb[2]) * ratio)
        draw.line([(0, y), (w, y)], fill=(r, g, b, 255))
    return base


def _fetch_ai_image(prompt: str, width: int, height: int) -> Image.Image | None:
    """Fetch a free AI-generated image from Pollinations.ai without API keys."""
    if not prompt.strip():
        return None
    encoded = urllib.parse.quote(prompt.strip())
    url = f"https://image.pollinations.ai/prompt/{encoded}?width={width}&height={height}&nologo=true"
    try:
        resp = requests.get(url, timeout=25)
        if resp.status_code == 200 and resp.content:
            return Image.open(io.BytesIO(resp.content)).convert("RGBA")
    except Exception:
        return None
    return None


def _fit_image_cover(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    src_w, src_h = img.size
    scale = max(target_w / src_w, target_h / src_h)
    new_w, new_h = int(src_w * scale), int(src_h * scale)
    resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
    left = (new_w - target_w) // 2
    top = (new_h - target_h) // 2
    return resized.crop((left, top, left + target_w, top + target_h))


def _fit_image_contain(img: Image.Image, box_w: int, box_h: int) -> Image.Image:
    src_w, src_h = img.size
    scale = min(box_w / src_w, box_h / src_h)
    new_w, new_h = max(1, int(src_w * scale)), max(1, int(src_h * scale))
    return img.resize((new_w, new_h), Image.Resampling.LANCZOS)


def generate_ad_image(
    output_dir: str,
    store_name: str,
    product_name: str,
    subtitle: str = "",
    price: str = "",
    old_price: str = "",
    discount: str = "",
    cta: str = "اطلب الآن",
    contact: str = "",
    aspect: str = "1:1",
    theme_name: str = "luxury_gold",
    product_image_bytes: bytes | None = None,
    ai_prompt: str = "",
    use_ai_image: bool = False,
) -> dict:
    """Compose a commercial Arabic store ad image and save as PNG."""
    os.makedirs(output_dir, exist_ok=True)
    w, h = ASPECT_SIZES.get(aspect, (1080, 1080))
    theme = THEMES.get(theme_name, THEMES["luxury_gold"])

    # 1. Base gradient background
    canvas = _draw_gradient((w, h), theme["bg_top"], theme["bg_bottom"])

    # Decorative soft glow circles
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    ac = theme["accent"]
    odraw.ellipse((-w // 4, -h // 5, w // 2, h // 2), fill=(ac[0], ac[1], ac[2], 35))
    odraw.ellipse((w // 2, h // 2, w + w // 4, h + h // 5), fill=(ac[0], ac[1], ac[2], 28))
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=60))
    canvas = Image.alpha_composite(canvas, overlay)

    # 2. Resolve product visual (uploaded image OR free AI image)
    product_img = None
    ai_used = False
    if product_image_bytes:
        product_img = Image.open(io.BytesIO(product_image_bytes)).convert("RGBA")
    elif use_ai_image:
        prompt_text = ai_prompt.strip() or f"commercial product photography of {product_name}, studio lighting, clean luxury background"
        product_img = _fetch_ai_image(prompt_text, 768, 768)
        ai_used = product_img is not None

    # Layout geometry depending on aspect
    pad = int(w * 0.06)
    is_wide = aspect == "16:9"
    is_story = aspect == "9:16"

    if is_wide:
        # Left side: product showcase; Right side: Arabic text
        img_box = (pad, int(h * 0.14), int(w * 0.44), int(h * 0.86))
        text_area_x_center = int(w * 0.72)
        text_max_chars = 24
    elif is_story:
        img_box = (pad, int(h * 0.17), w - pad, int(h * 0.56))
        text_area_x_center = w // 2
        text_max_chars = 26
    else:
        img_box = (int(w * 0.14), int(h * 0.15), int(w * 0.86), int(h * 0.55))
        text_area_x_center = w // 2
        text_max_chars = 28

    draw = ImageDraw.Draw(canvas)

    # 3. Draw product showcase card if we have an image
    if product_img is not None:
        bx1, by1, bx2, by2 = img_box
        bw, bh = bx2 - bx1, by2 - by1
        card_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        cdraw = ImageDraw.Draw(card_layer)
        cdraw.rounded_rectangle(
            [bx1, by1, bx2, by2],
            radius=32,
            fill=theme["card_bg"],
            outline=(ac[0], ac[1], ac[2], 140),
            width=3,
        )
        canvas = Image.alpha_composite(canvas, card_layer)

        inner_pad = 18
        contained = _fit_image_contain(product_img, bw - inner_pad * 2, bh - inner_pad * 2)
        px = bx1 + (bw - contained.width) // 2
        py = by1 + (bh - contained.height) // 2
        canvas.paste(contained, (px, py), contained)
        draw = ImageDraw.Draw(canvas)
    else:
        # Subtle decorative frame if no image provided
        bx1, by1, bx2, by2 = img_box
        if not is_wide:
            # Shift text higher in square/story if no image
            pass

    # Fonts
    f_store = _pick_font(FONT_BOLD_CANDIDATES, int(h * 0.030) if not is_wide else int(h * 0.044))
    f_title = _pick_font(FONT_BOLD_CANDIDATES, int(h * 0.046) if not is_wide else int(h * 0.058))
    f_sub = _pick_font(FONT_REG_CANDIDATES, int(h * 0.027) if not is_wide else int(h * 0.036))
    f_price = _pick_font(FONT_BOLD_CANDIDATES, int(h * 0.048) if not is_wide else int(h * 0.062))
    f_old = _pick_font(FONT_REG_CANDIDATES, int(h * 0.028) if not is_wide else int(h * 0.038))
    f_badge = _pick_font(FONT_BOLD_CANDIDATES, int(h * 0.028) if not is_wide else int(h * 0.038))
    f_cta = _pick_font(FONT_BOLD_CANDIDATES, int(h * 0.032) if not is_wide else int(h * 0.044))
    f_contact = _pick_font(FONT_REG_CANDIDATES, int(h * 0.024) if not is_wide else int(h * 0.032))

    # 4. Top store pill
    store_txt = shape_ar(store_name.strip() or "متجرنا")
    pill_y = int(h * 0.05)
    sbbox = draw.textbbox((0, 0), store_txt, font=f_store)
    sw = sbbox[2] - sbbox[0]
    sh = sbbox[3] - sbbox[1]
    pill_pad_x, pill_pad_y = 32, 14
    pill_x_center = text_area_x_center if is_wide else w // 2
    draw.rounded_rectangle(
        [
            pill_x_center - sw // 2 - pill_pad_x,
            pill_y,
            pill_x_center + sw // 2 + pill_pad_x,
            pill_y + sh + pill_pad_y * 2,
        ],
        radius=30,
        fill=theme["accent"],
    )
    draw.text(
        (pill_x_center, pill_y + pill_pad_y + sh // 2),
        store_txt,
        font=f_store,
        fill=theme["accent_text"],
        anchor="mm",
    )

    # 5. Discount badge (top-left or near image)
    if discount.strip():
        disc_txt = shape_ar(discount.strip())
        dbbox = draw.textbbox((0, 0), disc_txt, font=f_badge)
        dw, dh = dbbox[2] - dbbox[0], dbbox[3] - dbbox[1]
        bx = pad + 10
        by = int(h * 0.05)
        draw.rounded_rectangle(
            [bx, by, bx + dw + 40, by + dh + 24],
            radius=18,
            fill=theme["badge_bg"],
        )
        draw.text((bx + (dw + 40) // 2, by + (dh + 24) // 2), disc_txt, font=f_badge, fill=(255, 255, 255), anchor="mm")

    # 6. Product title & subtitle
    if is_wide:
        cur_y = int(h * 0.22)
    elif product_img is not None:
        cur_y = img_box[3] + int(h * 0.045)
    else:
        cur_y = int(h * 0.24)

    title_lines = wrap_ar(product_name.strip() or "منتج مميز", text_max_chars)
    for line in title_lines[:2]:
        draw.text((text_area_x_center, cur_y), line, font=f_title, fill=theme["text"], anchor="ma")
        cur_y += int(f_title.size * 1.35)

    if subtitle.strip():
        cur_y += 6
        sub_lines = wrap_ar(subtitle.strip(), text_max_chars + 8)
        for line in sub_lines[:2]:
            draw.text((text_area_x_center, cur_y), line, font=f_sub, fill=theme["muted"], anchor="ma")
            cur_y += int(f_sub.size * 1.35)

    # 7. Price & old price
    if price.strip() or old_price.strip():
        cur_y += int(h * 0.025)
        if price.strip():
            p_txt = shape_ar(price.strip())
            draw.text((text_area_x_center, cur_y), p_txt, font=f_price, fill=theme["accent"], anchor="ma")
            cur_y += int(f_price.size * 1.3)
        if old_price.strip():
            op_txt = shape_ar(old_price.strip())
            obbox = draw.textbbox((text_area_x_center, cur_y), op_txt, font=f_old, anchor="ma")
            draw.text((text_area_x_center, cur_y), op_txt, font=f_old, fill=theme["muted"], anchor="ma")
            mid_y = (obbox[1] + obbox[3]) // 2
            draw.line([(obbox[0] - 6, mid_y), (obbox[2] + 6, mid_y)], fill=theme["badge_bg"], width=3)
            cur_y += int(f_old.size * 1.4)

    # 8. CTA Button & Contact
    cta_y = int(h * 0.85) if not is_story else int(h * 0.87)
    if cta.strip():
        cta_txt = shape_ar(cta.strip())
        cbbox = draw.textbbox((0, 0), cta_txt, font=f_cta)
        cw, ch = cbbox[2] - cbbox[0], cbbox[3] - cbbox[1]
        btn_w = max(cw + 84, int(w * 0.34))
        btn_h = ch + 34
        draw.rounded_rectangle(
            [text_area_x_center - btn_w // 2, cta_y - btn_h // 2, text_area_x_center + btn_w // 2, cta_y + btn_h // 2],
            radius=btn_h // 2,
            fill=theme["accent"],
        )
        draw.text((text_area_x_center, cta_y), cta_txt, font=f_cta, fill=theme["accent_text"], anchor="mm")

    if contact.strip():
        c_txt = shape_ar(contact.strip())
        draw.text((text_area_x_center, int(h * 0.94)), c_txt, font=f_contact, fill=theme["muted"], anchor="mm")

    filename = f"ad_image_{int(time.time() * 1000)}.png"
    out_path = os.path.join(output_dir, filename)
    canvas.convert("RGB").save(out_path, format="PNG", quality=95)

    return {
        "filename": filename,
        "path": out_path,
        "width": w,
        "height": h,
        "ai_used": ai_used,
    }
