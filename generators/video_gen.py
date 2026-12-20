import math
import os
import subprocess
import time
import imageio_ffmpeg
from mutagen.mp3 import MP3
from PIL import Image, ImageDraw, ImageFilter
from generators.image_gen import (
    FONT_BOLD_CANDIDATES,
    FONT_REG_CANDIDATES,
    THEMES,
    _draw_gradient,
    _fetch_ai_image,
    _fit_image_contain,
    _pick_font,
    shape_ar,
    wrap_ar,
)

VIDEO_SIZES = {
    "9:16": (720, 1280),
    "1:1": (720, 720),
    "16:9": (1280, 720),
}


def _ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def _make_text_layer(size: tuple[int, int], draw_fn) -> Image.Image:
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    draw_fn(draw)
    return layer


def _apply_opacity(img: Image.Image, alpha: float) -> Image.Image:
    if alpha >= 0.999:
        return img
    if alpha <= 0.001:
        return Image.new("RGBA", img.size, (0, 0, 0, 0))
    r, g, b, a = img.split()
    a = a.point(lambda p: int(p * alpha))
    return Image.merge("RGBA", (r, g, b, a))


def generate_ad_video(
    output_dir: str,
    audio_path: str,
    store_name: str,
    product_name: str,
    subtitle: str = "",
    price: str = "",
    old_price: str = "",
    discount: str = "",
    cta: str = "اطلب الآن",
    contact: str = "",
    aspect: str = "9:16",
    theme_name: str = "luxury_gold",
    product_image_bytes: bytes | None = None,
    ai_prompt: str = "",
    use_ai_image: bool = False,
    fps: int = 20,
) -> dict:
    """Render an animated MP4 video ad synchronized with the Arabic voiceover."""
    os.makedirs(output_dir, exist_ok=True)
    w, h = VIDEO_SIZES.get(aspect, (720, 1280))
    theme = THEMES.get(theme_name, THEMES["luxury_gold"])
    ac = theme["accent"]

    # Determine video duration from audio
    audio_info = MP3(audio_path)
    duration = max(4.0, float(audio_info.info.length) + 0.8)
    total_frames = int(duration * fps)

    # 1. Base gradient background
    base_bg = _draw_gradient((w, h), theme["bg_top"], theme["bg_bottom"])

    # Resolve product image
    product_img = None
    if product_image_bytes:
        import io
        product_img = Image.open(io.BytesIO(product_image_bytes)).convert("RGBA")
    elif use_ai_image:
        prompt_text = ai_prompt.strip() or f"commercial product photography of {product_name}, studio lighting, luxury background"
        product_img = _fetch_ai_image(prompt_text, 720, 720)

    is_wide = aspect == "16:9"
    is_story = aspect == "9:16"
    pad = int(w * 0.06)

    if is_wide:
        img_box = (pad, int(h * 0.14), int(w * 0.44), int(h * 0.86))
        tx_center = int(w * 0.72)
        max_chars = 24
    elif is_story:
        img_box = (pad, int(h * 0.16), w - pad, int(h * 0.52))
        tx_center = w // 2
        max_chars = 24
    else:
        img_box = (int(w * 0.14), int(h * 0.14), int(w * 0.86), int(h * 0.53))
        tx_center = w // 2
        max_chars = 26

    # Fonts
    f_store = _pick_font(FONT_BOLD_CANDIDATES, int(h * 0.028) if not is_wide else int(h * 0.042))
    f_title = _pick_font(FONT_BOLD_CANDIDATES, int(h * 0.042) if not is_wide else int(h * 0.056))
    f_sub = _pick_font(FONT_REG_CANDIDATES, int(h * 0.025) if not is_wide else int(h * 0.035))
    f_price = _pick_font(FONT_BOLD_CANDIDATES, int(h * 0.046) if not is_wide else int(h * 0.060))
    f_old = _pick_font(FONT_REG_CANDIDATES, int(h * 0.026) if not is_wide else int(h * 0.036))
    f_badge = _pick_font(FONT_BOLD_CANDIDATES, int(h * 0.026) if not is_wide else int(h * 0.036))
    f_cta = _pick_font(FONT_BOLD_CANDIDATES, int(h * 0.030) if not is_wide else int(h * 0.042))
    f_contact = _pick_font(FONT_REG_CANDIDATES, int(h * 0.022) if not is_wide else int(h * 0.030))

    # Pre-render Layer A: Store pill + Discount badge
    def draw_header(d: ImageDraw.ImageDraw):
        store_txt = shape_ar(store_name.strip() or "متجرنا")
        pill_y = int(h * 0.045)
        sb = d.textbbox((0, 0), store_txt, font=f_store)
        sw, sh = sb[2] - sb[0], sb[3] - sb[1]
        px_c = tx_center if is_wide else w // 2
        d.rounded_rectangle(
            [px_c - sw // 2 - 26, pill_y, px_c + sw // 2 + 26, pill_y + sh + 22],
            radius=26,
            fill=theme["accent"],
        )
        d.text((px_c, pill_y + 11 + sh // 2), store_txt, font=f_store, fill=theme["accent_text"], anchor="mm")

        if discount.strip():
            disc_txt = shape_ar(discount.strip())
            db = d.textbbox((0, 0), disc_txt, font=f_badge)
            dw, dh = db[2] - db[0], db[3] - db[1]
            bx, by = pad, int(h * 0.045)
            d.rounded_rectangle([bx, by, bx + dw + 32, by + dh + 20], radius=16, fill=theme["badge_bg"])
            d.text((bx + (dw + 32) // 2, by + (dh + 20) // 2), disc_txt, font=f_badge, fill=(255, 255, 255), anchor="mm")

    header_layer = _make_text_layer((w, h), draw_header)

    # Pre-render Layer B: Title + Subtitle + Prices
    def draw_offer(d: ImageDraw.ImageDraw):
        if is_wide:
            cur_y = int(h * 0.22)
        elif product_img is not None:
            cur_y = img_box[3] + int(h * 0.04)
        else:
            cur_y = int(h * 0.24)

        for line in wrap_ar(product_name.strip() or "منتج مميز", max_chars)[:2]:
            d.text((tx_center, cur_y), line, font=f_title, fill=theme["text"], anchor="ma")
            cur_y += int(f_title.size * 1.35)

        if subtitle.strip():
            cur_y += 6
            for line in wrap_ar(subtitle.strip(), max_chars + 8)[:2]:
                d.text((tx_center, cur_y), line, font=f_sub, fill=theme["muted"], anchor="ma")
                cur_y += int(f_sub.size * 1.35)

        if price.strip() or old_price.strip():
            cur_y += int(h * 0.025)
            if price.strip():
                d.text((tx_center, cur_y), shape_ar(price.strip()), font=f_price, fill=theme["accent"], anchor="ma")
                cur_y += int(f_price.size * 1.3)
            if old_price.strip():
                op_txt = shape_ar(old_price.strip())
                ob = d.textbbox((tx_center, cur_y), op_txt, font=f_old, anchor="ma")
                d.text((tx_center, cur_y), op_txt, font=f_old, fill=theme["muted"], anchor="ma")
                mid_y = (ob[1] + ob[3]) // 2
                d.line([(ob[0] - 6, mid_y), (ob[2] + 6, mid_y)], fill=theme["badge_bg"], width=3)

    offer_layer = _make_text_layer((w, h), draw_offer)

    # Pre-render Layer C: CTA Button + Contact
    cta_y = int(h * 0.85) if not is_story else int(h * 0.86)

    def draw_cta(d: ImageDraw.ImageDraw):
        if cta.strip():
            cta_txt = shape_ar(cta.strip())
            cb = d.textbbox((0, 0), cta_txt, font=f_cta)
            cw, ch = cb[2] - cb[0], cb[3] - cb[1]
            btn_w = max(cw + 72, int(w * 0.36))
            btn_h = ch + 28
            d.rounded_rectangle(
                [tx_center - btn_w // 2, cta_y - btn_h // 2, tx_center + btn_w // 2, cta_y + btn_h // 2],
                radius=btn_h // 2,
                fill=theme["accent"],
            )
            d.text((tx_center, cta_y), cta_txt, font=f_cta, fill=theme["accent_text"], anchor="mm")

        if contact.strip():
            d.text((tx_center, int(h * 0.935)), shape_ar(contact.strip()), font=f_contact, fill=theme["muted"], anchor="mm")

    cta_layer = _make_text_layer((w, h), draw_cta)

    # Pre-render Product Card & resized base product image
    card_layer = None
    fitted_product = None
    if product_img is not None:
        bx1, by1, bx2, by2 = img_box
        bw, bh = bx2 - bx1, by2 - by1
        card_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card_layer)
        cd.rounded_rectangle(
            [bx1, by1, bx2, by2],
            radius=28,
            fill=theme["card_bg"],
            outline=(ac[0], ac[1], ac[2], 150),
            width=3,
        )
        fitted_product = _fit_image_contain(product_img, bw - 28, bh - 28)

    # Ambient glow blob (blurred once)
    glow_blob = Image.new("RGBA", (w // 2, w // 2), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow_blob)
    gd.ellipse((20, 20, w // 2 - 20, w // 2 - 20), fill=(ac[0], ac[1], ac[2], 42))
    glow_blob = glow_blob.filter(ImageFilter.GaussianBlur(radius=45))

    # Launch FFmpeg subprocess piping raw RGB24 frames + audio
    filename = f"ad_video_{int(time.time() * 1000)}.mp4"
    out_path = os.path.join(output_dir, filename)
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

    cmd = [
        ffmpeg_exe,
        "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24",
        "-s", f"{w}x{h}",
        "-r", str(fps),
        "-i", "-",
        "-i", audio_path,
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "22",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        "-movflags", "+faststart",
        out_path,
    ]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    try:
        for i in range(total_frames):
            t = i / fps
            prog = i / max(total_frames - 1, 1)

            frame = base_bg.copy()

            # Animated floating glow
            gx = int(w * 0.25 + math.sin(t * 1.1) * (w * 0.22))
            gy = int(h * 0.22 + math.cos(t * 0.8) * (h * 0.14))
            frame.alpha_composite(glow_blob, (max(0, min(w - glow_blob.width, gx)), max(0, min(h - glow_blob.height, gy))))

            # Header fade-in (0.0s -> 0.5s)
            h_alpha = _ease_out_cubic(t / 0.5)
            frame = Image.alpha_composite(frame, _apply_opacity(header_layer, h_alpha))

            # Product card + Ken Burns zoom + gentle float
            if card_layer is not None and fitted_product is not None:
                p_alpha = _ease_out_cubic(max(0.0, t - 0.15) / 0.6)
                frame = Image.alpha_composite(frame, _apply_opacity(card_layer, p_alpha))

                zoom = 1.0 + 0.06 * math.sin(prog * math.pi)
                zw = max(1, int(fitted_product.width * zoom))
                zh = max(1, int(fitted_product.height * zoom))
                zoomed = fitted_product.resize((zw, zh), Image.Resampling.BILINEAR)
                if p_alpha < 0.999:
                    zoomed = _apply_opacity(zoomed, p_alpha)

                bx1, by1, bx2, by2 = img_box
                bw, bh = bx2 - bx1, by2 - by1
                float_y = int(math.sin(t * 2.2) * 6)
                px = bx1 + (bw - zw) // 2
                py = by1 + (bh - zh) // 2 + float_y
                frame.alpha_composite(zoomed, (px, py))

            # Offer text fade/slide in (0.6s -> 1.3s)
            o_alpha = _ease_out_cubic(max(0.0, t - 0.6) / 0.7)
            if o_alpha > 0.01:
                slide_y = int((1.0 - o_alpha) * 28)
                frame.alpha_composite(_apply_opacity(offer_layer, o_alpha), (0, slide_y))

            # CTA fade-in (1.4s -> 2.1s) + subtle pulse
            c_alpha = _ease_out_cubic(max(0.0, t - 1.4) / 0.7)
            if c_alpha > 0.01:
                pulse_y = int(math.sin(t * 4.0) * 3) if t > 2.2 else 0
                frame.alpha_composite(_apply_opacity(cta_layer, c_alpha), (0, pulse_y))

            # Bottom progress bar
            fdraw = ImageDraw.Draw(frame)
            bar_w = int(w * prog)
            fdraw.rectangle([0, h - 6, bar_w, h], fill=ac + (255,))

            try:
                proc.stdin.write(frame.convert("RGB").tobytes())
            except BrokenPipeError:
                break

        try:
            proc.stdin.close()
        except BrokenPipeError:
            pass
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"FFmpeg exited with code {ret}")
    finally:
        if proc.poll() is None:
            proc.kill()

    return {
        "filename": filename,
        "path": out_path,
        "width": w,
        "height": h,
        "duration": round(duration, 2),
        "size_bytes": os.path.getsize(out_path),
    }
