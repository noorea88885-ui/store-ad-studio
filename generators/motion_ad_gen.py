import io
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


def _ease_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def _draw_bg_with_accents(w: int, h: int, theme: dict) -> Image.Image:
    bg = _draw_gradient((w, h), theme["bg_top"], theme["bg_bottom"])
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    ac = theme["accent"]

    # Subtle architectural grid lines
    step = 90
    for x in range(0, w, step):
        od.line([(x, 0), (x, h)], fill=ac + (12,), width=1)
    for y in range(0, h, step):
        od.line([(0, y), (w, y)], fill=ac + (12,), width=1)

    # Corner accent diagonal beams
    od.line([(0, int(h * 0.06)), (w, int(h * 0.01))], fill=ac + (85,), width=4)
    od.line([(0, int(h * 0.99)), (w, int(h * 0.94))], fill=ac + (85,), width=4)

    # Soft ambient radial glow
    od.ellipse((w // 6, h // 5, 5 * w // 6, 3 * h // 5), fill=ac + (28,))
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=24))
    return Image.alpha_composite(bg, overlay)


def _make_card(w: int, h: int, x1: int, y1: int, x2: int, y2: int, theme: dict, radius: int = 28) -> Image.Image:
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    ac = theme["accent"]
    d.rounded_rectangle(
        [x1, y1, x2, y2],
        radius=radius,
        fill=theme["card_bg"],
        outline=ac + (160,),
        width=3,
    )
    return layer


def generate_motion_graphics_ad(
    output_dir: str,
    audio_path: str,
    store_name: str,
    headline: str = "أحدث الأجهزة الكهربائية والمنزلية",
    sub_headline: str = "أجهزة ذكية • موبايلات • تاب • iPad",
    pillars: list[str] | None = None,
    brands_line: str = "iPhone • Samsung • LG • TCL • GREE • Toshiba • Midea",
    address: str = "",
    contact: str = "",
    cta: str = "اطلب الآن",
    aspect: str = "9:16",
    theme_name: str = "luxury_gold",
    showcase_bytes: bytes | None = None,
    scene_images: dict[int, bytes] | None = None,
    scene_durations: list[float] | None = None,
    scene_scripts: list[str] | None = None,
    enable_captions: bool = False,
    show_watermark: bool = False,
    logo_bytes: bytes | None = None,
    fps: int = 15,
    on_progress=None,
) -> dict:
    """Render a clean, low-RAM (~70MB) Motion Graphics commercial MP4 with exact per-scene audio sync."""
    os.makedirs(output_dir, exist_ok=True)
    w, h = VIDEO_SIZES.get(aspect, (720, 1280))
    theme = THEMES.get(theme_name, THEMES.get("luxury_noir_gold", THEMES["luxury_gold"]))
    ac = theme["accent"]
    pillars = [
        (pl.get("title", "") if isinstance(pl, dict) else str(pl))
        for pl in (pillars or ["البيع بالنقد", "البيع بالأقساط", "البيع بالجملة"])
    ]
    scene_images = scene_images or {}

    audio_info = MP3(audio_path)
    total_duration = max(10.0, float(audio_info.info.length) + 0.4)
    num_scenes = 5
    if scene_durations and len(scene_durations) == num_scenes:
        # Normalize durations to match exact total audio length
        s_sum = sum(scene_durations) or total_duration
        durations = [d * (total_duration / s_sum) for d in scene_durations]
    else:
        durations = [total_duration / num_scenes] * num_scenes

    # Cumulative start/end timestamps for exact audio-visual sync
    scene_bounds = []
    cur_t = 0.0
    for d in durations:
        scene_bounds.append((cur_t, cur_t + d))
        cur_t += d

    f_xl = _pick_font(FONT_BOLD_CANDIDATES, int(h * 0.044) if aspect != "16:9" else int(h * 0.062))
    f_lg = _pick_font(FONT_BOLD_CANDIDATES, int(h * 0.034) if aspect != "16:9" else int(h * 0.048))
    f_md = _pick_font(FONT_REG_CANDIDATES, int(h * 0.025) if aspect != "16:9" else int(h * 0.035))
    f_sm = _pick_font(FONT_REG_CANDIDATES, int(h * 0.021) if aspect != "16:9" else int(h * 0.028))

    base_bg = _draw_bg_with_accents(w, h, theme)
    logo_img = Image.open(io.BytesIO(logo_bytes)).convert("RGBA") if logo_bytes else None
    showcase_img = Image.open(io.BytesIO(showcase_bytes)).convert("RGBA") if showcase_bytes else None
    if 1 not in scene_images and showcase_img is not None:
        scene_images[1] = showcase_bytes

    def _embed_uploaded_photo(base_layer: Image.Image, img_bytes: bytes, y1: int, y2: int) -> Image.Image:
        pad_x = int(w * 0.06)
        out = Image.alpha_composite(base_layer, _make_card(w, h, pad_x, y1, w - pad_x, y2, theme, radius=26))
        up_img = Image.open(io.BytesIO(img_bytes)).convert("RGBA")
        fitted = _fit_image_contain(up_img, w - pad_x * 2 - 24, y2 - y1 - 24)
        out.alpha_composite(fitted, ((w - fitted.width) // 2, y1 + (y2 - y1 - fitted.height) // 2))
        return out

    # Moving bokeh glow
    bokeh = Image.new("RGBA", (w // 2, w // 2), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bokeh)
    bd.ellipse((20, 20, w // 2 - 20, w // 2 - 20), fill=ac + (34,))
    bokeh = bokeh.filter(ImageFilter.GaussianBlur(radius=45))

    # --- Pre-render Scene 1: Brand Hook & Headline (or uploaded image 0) ---
    s1_title = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d1 = ImageDraw.Draw(s1_title)
    st_txt = shape_ar(store_name.strip() or "متجرنا")
    sb = d1.textbbox((0, 0), st_txt, font=f_lg)
    sw, sh = sb[2] - sb[0], sb[3] - sb[1]
    if 0 in scene_images:
        d1.rounded_rectangle([w // 2 - sw // 2 - 36, int(h * 0.08), w // 2 + sw // 2 + 36, int(h * 0.08) + sh + 24], radius=28, fill=ac + (255,))
        d1.text((w // 2, int(h * 0.08) + 12 + sh // 2), st_txt, font=f_lg, fill=theme["accent_text"] + (255,), anchor="mm")
        s1_title = _embed_uploaded_photo(s1_title, scene_images[0], int(h * 0.20), int(h * 0.68))
        d1 = ImageDraw.Draw(s1_title)
        d1.text((w // 2, int(h * 0.76)), shape_ar(headline), font=f_lg, fill=theme["text"] + (255,), anchor="mm")
    else:
        d1.rounded_rectangle([w // 2 - sw // 2 - 36, int(h * 0.24), w // 2 + sw // 2 + 36, int(h * 0.24) + sh + 28], radius=30, fill=ac + (255,))
        d1.text((w // 2, int(h * 0.24) + 14 + sh // 2), st_txt, font=f_lg, fill=theme["accent_text"] + (255,), anchor="mm")

        y = int(h * 0.40)
        for line in wrap_ar(headline, 22)[:3]:
            d1.text((w // 2, y), line, font=f_xl, fill=theme["text"] + (255,), anchor="ma")
            y += int(f_xl.size * 1.42)
        y += 18
        d1.line([(int(w * 0.25), y), (int(w * 0.75), y)], fill=ac + (220,), width=4)
        y += 28
        for line in wrap_ar(sub_headline, 30)[:2]:
            d1.text((w // 2, y), line, font=f_md, fill=ac + (255,), anchor="ma")
            y += int(f_md.size * 1.4)

    # --- Pre-render Scene 2: Showcase Card (uploaded image 1 or showcase_img) ---
    s2_card = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(s2_card)
    d2.text((w // 2, int(h * 0.11)), shape_ar("تشكيلة متكاملة تحت سقف واحد"), font=f_lg, fill=ac + (255,), anchor="mm")
    if 1 in scene_images:
        s2_card = _embed_uploaded_photo(s2_card, scene_images[1], int(h * 0.20), int(h * 0.72))
        d2 = ImageDraw.Draw(s2_card)
    else:
        for idx_b, line in enumerate(wrap_ar(headline + " • " + sub_headline, 24)[:4]):
            d2.text((w // 2, int(h * 0.34) + idx_b * int(f_lg.size * 1.6)), line, font=f_lg, fill=theme["text"] + (255,), anchor="ma")
    d2.text((w // 2, int(h * 0.80)), shape_ar(sub_headline), font=f_md, fill=theme["text"] + (255,), anchor="mm")
    d2.text((w // 2, int(h * 0.86)), shape_ar(brands_line), font=f_sm, fill=theme["muted"] + (255,), anchor="mm")

    # --- Pre-render Scene 3: 3 Commercial Pillars (or uploaded image 2) ---
    s3_cards = []
    if 2 in scene_images:
        s3_header = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d3h = ImageDraw.Draw(s3_header)
        d3h.text((w // 2, int(h * 0.11)), shape_ar("خيارات دفع مرنة تناسب الجميع"), font=f_lg, fill=ac + (255,), anchor="mm")
        s3_header = _embed_uploaded_photo(s3_header, scene_images[2], int(h * 0.19), int(h * 0.68))
        d3h = ImageDraw.Draw(s3_header)
        d3h.text((w // 2, int(h * 0.77)), shape_ar(" • ".join(pillars[:3])), font=f_lg, fill=theme["text"] + (255,), anchor="mm")
        d3h.text((w // 2, int(h * 0.84)), shape_ar(brands_line), font=f_sm, fill=ac + (255,), anchor="mm")
    else:
        card_w = int(w * 0.80)
        card_h = int(h * 0.13)
        start_y = int(h * 0.24)
        gap = int(h * 0.035)
        for idx_p, p_text in enumerate(pillars[:3]):
            cy1 = start_y + idx_p * (card_h + gap)
            cy2 = cy1 + card_h
            cx1 = (w - card_w) // 2
            cx2 = cx1 + card_w
            c_layer = _make_card(w, h, cx1, cy1, cx2, cy2, theme, radius=24)
            dc = ImageDraw.Draw(c_layer)
            dc.text((w // 2, (cy1 + cy2) // 2), shape_ar(p_text), font=f_xl, fill=ac + (255,), anchor="mm")
            s3_cards.append(c_layer)

        s3_header = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d3h = ImageDraw.Draw(s3_header)
        d3h.text((w // 2, int(h * 0.13)), shape_ar("خيارات دفع مرنة تناسب الجميع"), font=f_lg, fill=theme["text"] + (255,), anchor="mm")
        d3h.text((w // 2, int(h * 0.78)), shape_ar("أشهر الماركات العالمية بضمان حقيقي"), font=f_md, fill=theme["muted"] + (255,), anchor="mm")
        d3h.text((w // 2, int(h * 0.84)), shape_ar(brands_line), font=f_sm, fill=ac + (255,), anchor="mm")

    # --- Pre-render Scene 4: Location & Service Card (or uploaded image 3) ---
    if 3 in scene_images:
        s4_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d4 = ImageDraw.Draw(s4_layer)
        d4.text((w // 2, int(h * 0.11)), shape_ar("زوروا معرضنا أو اطلبوا الآن"), font=f_lg, fill=ac + (255,), anchor="mm")
        s4_layer = _embed_uploaded_photo(s4_layer, scene_images[3], int(h * 0.19), int(h * 0.66))
        d4 = ImageDraw.Draw(s4_layer)
        cur_y4 = int(h * 0.73)
        for line in wrap_ar(address.strip() or store_name, 26)[:2]:
            d4.text((w // 2, cur_y4), line, font=f_lg, fill=theme["text"] + (255,), anchor="ma")
            cur_y4 += int(f_lg.size * 1.4)
    else:
        s4_layer = _make_card(w, h, int(w * 0.08), int(h * 0.26), int(w * 0.92), int(h * 0.72), theme, radius=32)
        d4 = ImageDraw.Draw(s4_layer)
        d4.text((w // 2, int(h * 0.34)), shape_ar("زوروا معرضنا أو اطلبوا الآن"), font=f_lg, fill=ac + (255,), anchor="mm")
        cur_y4 = int(h * 0.43)
        for line in wrap_ar(address.strip() or store_name, 26)[:3]:
            d4.text((w // 2, cur_y4), line, font=f_lg, fill=theme["text"] + (255,), anchor="ma")
            cur_y4 += int(f_lg.size * 1.45)
        d4.text((w // 2, int(h * 0.63)), shape_ar("خدمة سريعة وتجهيز فوري للطلبات"), font=f_md, fill=theme["muted"] + (255,), anchor="mm")

    # --- Pre-render Scene 5: Luxury Brand Outro ---
    s5_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d5 = ImageDraw.Draw(s5_layer)
    cy5 = int(h * 0.22)
    if logo_img is not None:
        lf = _fit_image_contain(logo_img, int(w * 0.40), int(h * 0.20))
        s5_layer.alpha_composite(lf, ((w - lf.width) // 2, cy5))
        cy5 += lf.height + int(h * 0.04)
    else:
        cy5 = int(h * 0.30)

    d5.text((w // 2, cy5), shape_ar(store_name.strip() or "متجرنا"), font=f_xl, fill=ac + (255,), anchor="ma")
    cy5 += int(f_xl.size * 1.55)
    if address.strip():
        for line in wrap_ar(address.strip(), 30)[:2]:
            d5.text((w // 2, cy5), line, font=f_md, fill=theme["text"] + (255,), anchor="ma")
            cy5 += int(f_md.size * 1.4)
    if contact.strip():
        cy5 += 14
        for line in wrap_ar(contact.strip(), 32)[:2]:
            d5.text((w // 2, cy5), line, font=f_lg, fill=theme["muted"] + (255,), anchor="ma")
            cy5 += int(f_lg.size * 1.4)

    cta_y = int(h * 0.80)
    cta_txt = shape_ar(cta.strip() or "اطلب الآن")
    cb = d5.textbbox((0, 0), cta_txt, font=f_lg)
    bw = max((cb[2] - cb[0]) + 90, int(w * 0.44))
    bh = (cb[3] - cb[1]) + 34
    d5.rounded_rectangle([w // 2 - bw // 2, cta_y - bh // 2, w // 2 + bw // 2, cta_y + bh // 2], radius=bh // 2, fill=ac + (255,))
    d5.text((w // 2, cta_y), cta_txt, font=f_lg, fill=theme["accent_text"] + (255,), anchor="mm")

    def render_scene(sc_idx: int, local_prog: float, global_t: float) -> Image.Image:
        frame = base_bg.copy()
        gx = int(w * 0.25 + math.sin(global_t * 1.1) * (w * 0.20))
        gy = int(h * 0.22 + math.cos(global_t * 0.9) * (h * 0.14))
        frame.alpha_composite(bokeh, (max(0, min(w - bokeh.width, gx)), max(0, min(h - bokeh.height, gy))))

        if sc_idx == 0:
            e = _ease_out(local_prog / 0.28)
            frame.alpha_composite(s1_title, (0, int((1.0 - e) * 40)))
        elif sc_idx == 1:
            e = _ease_out(local_prog / 0.25)
            frame.alpha_composite(s2_card, (0, int((1.0 - e) * 32)))
        elif sc_idx == 2:
            frame.alpha_composite(s3_header, (0, 0))
            for idx_c, c_img in enumerate(s3_cards):
                delay = idx_c * 0.14
                ce = _ease_out(max(0.0, local_prog - delay) / 0.22)
                if ce > 0.01:
                    sx = int((1.0 - ce) * (w * 0.45)) * (1 if idx_c % 2 == 0 else -1)
                    frame.alpha_composite(c_img, (sx, 0))
        elif sc_idx == 3:
            e = _ease_out(local_prog / 0.28)
            frame.alpha_composite(s4_layer, (0, int((1.0 - e) * 35)))
        else:
            e = _ease_out(local_prog / 0.25)
            pulse = int(math.sin(global_t * 4.0) * 4) if local_prog > 0.3 else 0
            frame.alpha_composite(s5_layer, (0, int((1.0 - e) * 30) + pulse))

        return frame

    filename = f"ad_motion_{int(time.time() * 1000)}.mp4"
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
        "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        "-movflags", "+faststart",
        out_path,
    ]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    total_frames = int(total_duration * fps)
    fade_frames = max(1, int(0.35 * fps))

    try:
        for i in range(total_frames):
            t = i / fps
            sc_idx = num_scenes - 1
            for b_idx, (bs, be) in enumerate(scene_bounds):
                if t < be:
                    sc_idx = b_idx
                    break
            bs, be = scene_bounds[sc_idx]
            local_t = max(0.0, t - bs)
            cur_dur = max(0.1, be - bs)
            local_prog = min(1.0, local_t / cur_dur)
            local_f = int(local_t * fps)

            frame = render_scene(sc_idx, local_prog, t)
            if sc_idx > 0 and local_f < fade_frames:
                alpha = local_f / fade_frames
                prev_f = render_scene(sc_idx - 1, 1.0, t)
                frame = Image.blend(prev_f, frame, alpha)

            # Bottom subtle progress bar
            fd = ImageDraw.Draw(frame)
            fd.rectangle([0, h - 5, int(w * (i / max(total_frames - 1, 1))), h], fill=ac + (255,))
            if show_watermark:
                wm_txt = shape_ar(store_name.strip() or "متجرنا")
                wb = fd.textbbox((0, 0), wm_txt, font=f_sm)
                ww, wh = wb[2] - wb[0], wb[3] - wb[1]
                fd.rounded_rectangle([w - ww - 54, 28, w - 24, 28 + wh + 18], radius=20, fill=(10, 12, 18, 175), outline=ac + (120,), width=1)
                fd.text((w - 39 - ww // 2, 28 + (wh + 18) // 2), wm_txt, font=f_sm, fill=theme["text"] + (255,), anchor="mm")
            if enable_captions and scene_scripts and sc_idx < len(scene_scripts):
                cap_raw = scene_scripts[sc_idx].strip()
                if cap_raw:
                    cap_lines = wrap_ar(cap_raw, 34)[:2]
                    box_h = len(cap_lines) * int(f_sm.size * 1.45) + 22
                    by2 = h - 30
                    by1 = by2 - box_h
                    fd.rounded_rectangle([32, by1, w - 32, by2], radius=16, fill=(8, 10, 16, 200), outline=ac + (100,), width=1)
                    cy_cap = by1 + 12
                    for cl in cap_lines:
                        fd.text((w // 2, cy_cap), cl, font=f_sm, fill=(255, 255, 255, 255), anchor="ma")
                        cy_cap += int(f_sm.size * 1.45)

            if on_progress and (i % 15 == 0 or i == total_frames - 1):
                try:
                    on_progress(i + 1, total_frames)
                except Exception:
                    pass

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
        "duration": round(total_duration, 2),
        "scenes_count": num_scenes,
        "size_bytes": os.path.getsize(out_path),
    }


def render_cloud_ultra_lite_ad(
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
    caption_margin: int = 36,
    showcase_bytes: bytes | None = None,
    scene_images: dict[int, bytes] | None = None,
    scene_durations: list[float] | None = None,
    scene_scripts: list[str] | None = None,
    enable_captions: bool = True,
    show_watermark: bool = True,
    logo_bytes: bytes | None = None,
    preview_only: bool = False,
    on_progress=None,
) -> dict:
    """
    Ultra-low-RAM (<65MB) & ultra-fast cloud renderer for 512MB RAM hosts (Render Free Tier).
    Supports 1,600 procedural designs (10 layouts × 20 palettes × 8 patterns) and full
    spatial safe-zone controls (media_layout, img_scale, text_scale, element_gap, caption_margin).
    """
    import gc
    from generators.design_engine import resolve_palette_pil
    os.makedirs(output_dir, exist_ok=True)
    cache_dir = os.path.join(output_dir, "_cache")
    os.makedirs(cache_dir, exist_ok=True)
    w, h = VIDEO_SIZES.get(aspect, (720, 1280))
    theme = resolve_palette_pil(theme_name)
    ac = theme["accent"]
    ac2 = theme.get("accent2", ac)
    is_light = theme.get("is_light", False)
    scene_images = scene_images or {}
    img_scale = max(0.60, min(1.20, float(img_scale)))
    text_scale = max(0.75, min(1.25, float(text_scale)))
    element_gap = max(10, min(64, int(element_gap)))
    caption_margin = max(24, min(140, int(caption_margin)))
    pillars_t = [
        (pl.get("title", "") if isinstance(pl, dict) else str(pl))
        for pl in (pillars or ["البيع بالنقد", "البيع بالأقساط", "البيع بالجملة"])
    ]

    if preview_only:
        total_duration = sum(scene_durations) if (scene_durations and len(scene_durations) == 5) else 17.5
        num_scenes = 5
        durations = list(scene_durations) if (scene_durations and len(scene_durations) == 5) else [3.5] * 5
    else:
        audio_info = MP3(audio_path)
        total_duration = max(8.0, float(audio_info.info.length))
        num_scenes = 5
        if scene_durations and len(scene_durations) == num_scenes:
            s_sum = sum(scene_durations) or total_duration
            durations = [max(0.8, d * (total_duration / s_sum)) for d in scene_durations]
        else:
            durations = [total_duration / num_scenes] * num_scenes

    base_xl = int(h * 0.044) if aspect != "16:9" else int(h * 0.060)
    base_lg = int(h * 0.033) if aspect != "16:9" else int(h * 0.046)
    base_md = int(h * 0.025) if aspect != "16:9" else int(h * 0.034)
    base_sm = int(h * 0.021) if aspect != "16:9" else int(h * 0.027)
    f_xl = _pick_font(FONT_BOLD_CANDIDATES, max(18, int(base_xl * text_scale)))
    f_lg = _pick_font(FONT_BOLD_CANDIDATES, max(16, int(base_lg * text_scale)))
    f_md = _pick_font(FONT_REG_CANDIDATES, max(14, int(base_md * text_scale)))
    f_sm = _pick_font(FONT_REG_CANDIDATES, max(13, int(base_sm * min(text_scale, 1.12))))

    # Procedural background with 8 geometric patterns
    def _build_patterned_bg() -> Image.Image:
        bg = _draw_gradient((w, h), theme["bg_top"], theme["bg_bottom"])
        ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        line_alpha = 28 if is_light else 18
        if bg_pattern == "grid":
            step = max(60, w // 9)
            for gx in range(0, w, step):
                od.line([(gx, 0), (gx, h)], fill=ac + (line_alpha,), width=1)
            for gy in range(0, h, step):
                od.line([(0, gy), (w, gy)], fill=ac + (line_alpha,), width=1)
        elif bg_pattern == "diagonal":
            step = 56
            for offset in range(-h, w + h, step):
                od.line([(offset, 0), (offset + h, h)], fill=ac + (line_alpha,), width=2)
        elif bg_pattern == "rings":
            cx, cy = w // 2, int(h * 0.44)
            for rr in range(int(w * 0.16), int(max(w, h) * 0.85), int(w * 0.13)):
                od.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=ac + (line_alpha + 14,), width=2)
        elif bg_pattern == "bokeh":
            spots = [(0.18, 0.22, 0.24), (0.82, 0.30, 0.19), (0.25, 0.72, 0.22), (0.78, 0.78, 0.16), (0.50, 0.48, 0.28)]
            for sx, sy, sr in spots:
                r = int(min(w, h) * sr)
                od.ellipse([int(w * sx) - r, int(h * sy) - r, int(w * sx) + r, int(h * sy) + r], fill=ac + (24,))
            ov = ov.filter(ImageFilter.GaussianBlur(radius=30))
        elif bg_pattern == "dots":
            step = 44
            for gx in range(22, w, step):
                for gy in range(22, h, step):
                    od.ellipse([gx - 2, gy - 2, gx + 2, gy + 2], fill=ac + (line_alpha + 20,))
        elif bg_pattern == "frame":
            m = 28
            od.rectangle([m, m, w - m, h - m], outline=ac + (95,), width=3)
            od.rectangle([m + 12, m + 12, w - m - 12, h - m - 12], outline=ac2 + (55,), width=1)
        elif bg_pattern == "beams":
            for i_b in range(4):
                x0 = int(w * (0.1 + i_b * 0.26))
                od.polygon([(x0, 0), (x0 + 70, 0), (x0 - 90, h), (x0 - 190, h)], fill=ac + (14,))
        # Dramatic, unmistakable architectural structure for each of the 10 layouts
        if template_layout == "sidebar_accent":
            sb_w = int(w * 0.115)
            od.rectangle([w - sb_w, 0, w, h], fill=ac + (245,))
            od.rectangle([w - sb_w - 10, 0, w - sb_w - 4, h], fill=ac2 + (200,))
            for ky in range(60, h - 60, 72):
                od.rectangle([w - sb_w + 18, ky, w - 18, ky + 6], fill=theme["accent_text"] + (95,))
        elif template_layout == "diagonal_stripe":
            od.polygon([(0, 0), (w, 0), (w, int(h * 0.14)), (0, int(h * 0.28))], fill=ac + (225,))
            od.polygon([(0, int(h * 0.29)), (w, int(h * 0.15)), (w, int(h * 0.175)), (0, int(h * 0.315))], fill=ac2 + (210,))
            od.polygon([(0, int(h * 0.87)), (w, int(h * 0.77)), (w, h), (0, h)], fill=ac + (115,))
        elif template_layout == "flash_sale":
            od.rectangle([0, 0, w, int(h * 0.055)], fill=ac + (255,))
            od.rectangle([0, int(h * 0.055), w, int(h * 0.068)], fill=ac2 + (255,))
            od.rectangle([0, h - int(h * 0.04), w, h], fill=ac + (255,))
            # Corner lightning-style promo ribbons
            od.polygon([(0, int(h * 0.068)), (int(w * 0.34), int(h * 0.068)), (0, int(h * 0.22))], fill=ac + (70,))
            od.polygon([(w, h - int(h * 0.04)), (int(w * 0.66), h - int(h * 0.04)), (w, int(h * 0.82))], fill=ac2 + (70,))
        elif template_layout == "editorial_grid":
            # Classic luxury arch silhouette (tall arched cathedral/magazine frame)
            m = 34
            arch_r = (w - m * 2) // 2
            arch_top = int(h * 0.085)
            od.arc([m, arch_top, w - m, arch_top + arch_r * 2], 180, 360, fill=ac + (220,), width=4)
            od.line([(m, arch_top + arch_r), (m, h - 42)], fill=ac + (185,), width=4)
            od.line([(w - m, arch_top + arch_r), (w - m, h - 42)], fill=ac + (185,), width=4)
            od.line([(m, h - 42), (w - m, h - 42)], fill=ac + (185,), width=4)
            # Inner delicate hairline
            m2 = m + 12
            ar2 = (w - m2 * 2) // 2
            od.arc([m2, arch_top + 12, w - m2, arch_top + 12 + ar2 * 2], 180, 360, fill=ac2 + (110,), width=2)
        elif template_layout == "magazine_banner":
            od.rectangle([0, 0, w, int(h * 0.125)], fill=ac + (250,))
            od.rectangle([0, int(h * 0.125), w, int(h * 0.132)], fill=ac2 + (255,))
            od.line([(36, int(h * 0.155)), (w - 36, int(h * 0.155))], fill=ac + (165,), width=2)
            od.line([(36, h - 28), (w - 36, h - 28)], fill=ac + (145,), width=2)
        elif template_layout == "minimal_frame":
            # Thick gallery matte frame around the entire canvas
            bw = int(w * 0.055)
            frame_col = (255, 255, 255, 235) if not is_light else (20, 24, 34, 225)
            od.rectangle([0, 0, w, bw], fill=frame_col)
            od.rectangle([0, h - bw, w, h], fill=frame_col)
            od.rectangle([0, 0, bw, h], fill=frame_col)
            od.rectangle([w - bw, 0, w, h], fill=frame_col)
            od.rectangle([bw + 8, bw + 8, w - bw - 8, h - bw - 8], outline=ac + (180,), width=2)
        elif template_layout == "spotlight_circle":
            cx, cy = w // 2, int(h * 0.45)
            for idx_r, mult in enumerate([0.46, 0.37, 0.28]):
                rr = int(min(w, h) * mult)
                od.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=ac + (14 + idx_r * 10,), outline=ac + (100 + idx_r * 35,), width=3 if idx_r == 2 else 2)
        elif template_layout == "split_hero":
            split_y = int(h * 0.42)
            od.rectangle([0, 0, w, split_y], fill=ac + (245,))
            od.rectangle([0, split_y, w, split_y + 10], fill=ac2 + (255,))
            od.rectangle([0, split_y + 10, w, h], fill=theme["card_bg"][:3] + (210,))
        elif template_layout == "glass_stack":
            # Bold staggered offset backdrop cards creating 3D depth
            od.rounded_rectangle([int(w * 0.06), int(h * 0.14), int(w * 0.88), int(h * 0.78)], radius=36, fill=ac + (34,), outline=ac + (95,), width=2)
            od.rounded_rectangle([int(w * 0.12), int(h * 0.18), int(w * 0.94), int(h * 0.82)], radius=36, fill=theme["card_bg"][:3] + (120,), outline=ac2 + (145,), width=3)
        else:  # corporate_showcase
            cm, cl = 32, 56
            for x0, y0, dx, dy in [(cm, cm, 1, 1), (w - cm, cm, -1, 1), (cm, h - cm, 1, -1), (w - cm, h - cm, -1, -1)]:
                od.line([(x0, y0), (x0 + dx * cl, y0)], fill=ac + (235,), width=5)
                od.line([(x0, y0), (x0, y0 + dy * cl)], fill=ac + (235,), width=5)
        return Image.alpha_composite(bg, ov)

    base_bg = _build_patterned_bg()
    logo_img = Image.open(io.BytesIO(logo_bytes)).convert("RGBA") if logo_bytes else None
    if 1 not in scene_images and showcase_bytes:
        scene_images[1] = showcase_bytes

    # Safe vertical bounds strictly clear of watermark (top) and caption (bottom)
    safe_top = int(h * (0.14 if template_layout in ("magazine_banner", "diagonal_stripe") else 0.09))
    cap_reserve = (int(f_sm.size * 3.1) + caption_margin) if enable_captions else (caption_margin + 24)
    safe_bot = h - cap_reserve

    # Optical horizontal center shifts cleanly left when right sidebar is present
    content_cx = int(w * 0.44) if template_layout == "sidebar_accent" else (w // 2)
    hero_txt_color = (theme["accent_text"] + (255,)) if template_layout in ("split_hero", "diagonal_stripe") else (theme["text"] + (255,))
    # Header color strictly contrasts against top accent bands (split_hero / magazine_banner / diagonal_stripe)
    top_hdr_color = (theme["accent_text"] + (255,)) if template_layout in ("split_hero", "diagonal_stripe", "magazine_banner") else (ac + (255,))
    top_hdr_y = int(h * 0.068) if template_layout == "magazine_banner" else (safe_top + int(f_lg.size * 0.8))

    def _embed_photo(layer: Image.Image, b: bytes, y1: int, y2: int) -> Image.Image:
        y1 = max(safe_top, y1)
        y2 = min(safe_bot, max(y1 + 120, y2))
        up = Image.open(io.BytesIO(b)).convert("RGBA")
        box_h = y2 - y1
        if template_layout == "spotlight_circle":
            diam = min(int(w * 0.78), box_h)
            cx0 = content_cx - diam // 2
            cy0 = y1 + (box_h - diam) // 2
            ring = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            rd = ImageDraw.Draw(ring)
            rd.ellipse([cx0 - 10, cy0 - 10, cx0 + diam + 10, cy0 + diam + 10], outline=ac + (235,), width=6)
            out = Image.alpha_composite(layer, ring)
            # Crop photo into crisp circle
            sq = _fit_image_contain(up, diam * 2, diam * 2)
            # Use cover-crop for clean filled circle
            sw_u, sh_u = up.size
            sc_u = max(diam / sw_u, diam / sh_u)
            cov = up.resize((int(sw_u * sc_u), int(sh_u * sc_u)), Image.Resampling.LANCZOS)
            lx, ty = (cov.width - diam) // 2, (cov.height - diam) // 2
            cov = cov.crop((lx, ty, lx + diam, ty + diam))
            mask = Image.new("L", (diam, diam), 0)
            ImageDraw.Draw(mask).ellipse([0, 0, diam, diam], fill=255)
            out.paste(cov, (cx0, cy0), mask)
            return out
        if template_layout == "glass_stack":
            pad_x = int(w * 0.08)
            sh_l = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            ImageDraw.Draw(sh_l).rounded_rectangle([pad_x + 14, y1 + 14, w - pad_x + 14, y2 + 14], radius=30, fill=ac + (75,))
            out = Image.alpha_composite(layer, sh_l)
            out = Image.alpha_composite(out, _make_card(w, h, pad_x, y1, w - pad_x, y2, theme, radius=30))
        elif template_layout == "flash_sale":
            pad_x = int(w * 0.05)
            out = Image.alpha_composite(layer, _make_card(w, h, pad_x, y1, w - pad_x, y2, theme, radius=6))
            od_f = ImageDraw.Draw(out)
            od_f.rectangle([pad_x, y1, pad_x + 10, y2], fill=ac + (255,))
            od_f.rectangle([w - pad_x - 10, y1, w - pad_x, y2], fill=ac2 + (255,))
        else:
            pad_x = int(w * (0.10 if template_layout == "minimal_frame" else 0.06))
            right_x = (w - int(w * 0.145)) if template_layout == "sidebar_accent" else (w - pad_x)
            rad = 64 if template_layout == "editorial_grid" else (4 if template_layout == "minimal_frame" else 26)
            out = Image.alpha_composite(layer, _make_card(w, h, pad_x, y1, right_x, y2, theme, radius=rad))
            fit = _fit_image_contain(up, max(40, right_x - pad_x - 22), max(40, box_h - 22))
            out.alpha_composite(fit, (pad_x + (right_x - pad_x - fit.width) // 2, y1 + (box_h - fit.height) // 2))
            return out
        fit = _fit_image_contain(up, max(40, w - pad_x * 2 - 26), max(40, box_h - 22))
        out.alpha_composite(fit, ((w - fit.width) // 2, y1 + (box_h - fit.height) // 2))
        return out

    def _compute_image_zone(has_top_hdr: bool = True, has_bot_txt: bool = True) -> tuple[int, int]:
        avail = safe_bot - safe_top
        hdr_h = int(f_lg.size * 2.1) + element_gap if has_top_hdr else 0
        txt_h = int(f_md.size * 3.4) + element_gap if has_bot_txt else 0
        raw_img_h = int(max(160, (avail - hdr_h - txt_h) * img_scale))
        max_img_h = max(140, avail - hdr_h - txt_h)
        img_h = min(raw_img_h, max_img_h)
        if media_layout == "text_top":
            y2 = safe_bot - element_gap // 2
            y1 = max(safe_top + hdr_h + txt_h, y2 - img_h)
        elif media_layout == "image_top":
            y1 = safe_top + (int(f_lg.size * 1.4) if has_top_hdr else 0)
            y2 = min(safe_bot - txt_h, y1 + img_h)
        else:
            y1 = safe_top + hdr_h
            y2 = min(safe_bot - txt_h, y1 + img_h)
        return y1, max(y1 + 120, y2)

    def _draw_centered_lines(draw_obj, lines: list[str], y_start: int, font_obj, color_rgba, line_mult: float = 1.42) -> int:
        yy = y_start
        for ln in lines:
            if yy + font_obj.size > safe_bot:
                break
            draw_obj.text((content_cx, yy), ln, font=font_obj, fill=color_rgba, anchor="ma")
            yy += int(font_obj.size * line_mult)
        return yy

    # Build 5 crisp slide images respecting template_layout, media_layout & safe zones
    slides = []
    st_txt = shape_ar(store_name.strip() or "متجرنا")

    # Slide 0: Hero Intro (with distinct geometry per layout archetype!)
    s0 = base_bg.copy()
    d0 = ImageDraw.Draw(s0)
    sb = d0.textbbox((0, 0), st_txt, font=f_lg)
    sw, sh = sb[2] - sb[0], sb[3] - sb[1]
    if 0 in scene_images and media_layout != "minimal_text":
        y1, y2 = _compute_image_zone(has_top_hdr=True, has_bot_txt=True)
        pill_y = safe_top + 6
        pill_fill = (theme["accent_text"] + (255,)) if template_layout == "split_hero" else (ac + (255,))
        pill_txt = (ac + (255,)) if template_layout == "split_hero" else (theme["accent_text"] + (255,))
        d0.rounded_rectangle([content_cx - sw // 2 - 32, pill_y, content_cx + sw // 2 + 32, pill_y + sh + 20], radius=6 if template_layout == "flash_sale" else 24, fill=pill_fill)
        d0.text((content_cx, pill_y + 10 + sh // 2), st_txt, font=f_lg, fill=pill_txt, anchor="mm")
        if media_layout == "text_top":
            _draw_centered_lines(d0, wrap_ar(headline, 24)[:2], pill_y + sh + 20 + element_gap, f_lg, theme["text"] + (255,))
            s0 = _embed_photo(s0, scene_images[0], y1, y2)
        else:
            s0 = _embed_photo(s0, scene_images[0], y1, y2)
            d0 = ImageDraw.Draw(s0)
            _draw_centered_lines(d0, wrap_ar(headline, 24)[:2], y2 + element_gap, f_lg, theme["text"] + (255,))
    else:
        if template_layout == "split_hero":
            # Solid top band with inverted high-contrast store name + headline
            py = int(h * 0.11)
            d0.rounded_rectangle([w // 2 - sw // 2 - 30, py, w // 2 + sw // 2 + 30, py + sh + 20], radius=24, fill=theme["accent_text"] + (255,))
            d0.text((w // 2, py + 10 + sh // 2), st_txt, font=f_lg, fill=ac + (255,), anchor="mm")
            _draw_centered_lines(d0, wrap_ar(headline, 22)[:2], py + sh + 46, f_xl, theme["accent_text"] + (255,))
            # Bottom contrast block holds sub-headline & logo/tagline
            by_s = int(h * 0.50)
            if logo_img is not None:
                lf = _fit_image_contain(logo_img, int(w * 0.28), int(h * 0.12))
                s0.alpha_composite(lf, ((w - lf.width) // 2, by_s))
                d0 = ImageDraw.Draw(s0)
                by_s += lf.height + 24
            _draw_centered_lines(d0, wrap_ar(sub_headline, 28)[:3], by_s, f_lg, theme["text"] + (255,))
        elif template_layout == "magazine_banner":
            # Inverted store title directly inside the top masthead bar
            d0.text((w // 2, int(h * 0.062)), st_txt, font=f_xl, fill=theme["accent_text"] + (255,), anchor="mm")
            yy = int(h * 0.22)
            if logo_img is not None:
                lf = _fit_image_contain(logo_img, int(w * 0.30), int(h * 0.13))
                s0.alpha_composite(lf, ((w - lf.width) // 2, yy))
                d0 = ImageDraw.Draw(s0)
                yy += lf.height + element_gap
            yy = _draw_centered_lines(d0, wrap_ar(headline, 20)[:3], yy, f_xl, theme["text"] + (255,))
            yy += 16
            d0.rectangle([w // 2 - 70, yy, w // 2 + 70, yy + 6], fill=ac + (255,))
            yy += 28
            _draw_centered_lines(d0, wrap_ar(sub_headline, 28)[:2], yy, f_md, ac + (255,))
        elif template_layout == "minimal_frame":
            # Right-aligned clean editorial typography inside thick gallery mat
            rx = w - int(w * 0.12)
            yy = safe_top + int(h * 0.12)
            d0.text((rx, yy), st_txt, font=f_lg, fill=ac + (255,), anchor="ra")
            yy += int(f_lg.size * 1.9)
            d0.rectangle([rx - 120, yy, rx, yy + 6], fill=ac + (255,))
            yy += 28
            for ln in wrap_ar(headline, 20)[:3]:
                d0.text((rx, yy), ln, font=f_xl, fill=theme["text"] + (255,), anchor="ra")
                yy += int(f_xl.size * 1.44)
            yy += 22
            for ln in wrap_ar(sub_headline, 28)[:2]:
                d0.text((rx, yy), ln, font=f_md, fill=theme["muted"] + (255,), anchor="ra")
                yy += int(f_md.size * 1.45)
        elif template_layout == "flash_sale":
            # Bold promo poster banner with sharp rectangular block + accent bars
            yy = int(h * 0.21)
            d0.rectangle([int(w * 0.08), yy, int(w * 0.92), yy + sh + 34], fill=ac + (255,))
            d0.text((w // 2, yy + (sh + 34) // 2), st_txt, font=f_xl, fill=theme["accent_text"] + (255,), anchor="mm")
            yy += sh + 68
            s0 = Image.alpha_composite(s0, _make_card(w, h, int(w * 0.08), yy, int(w * 0.92), yy + int(h * 0.30), theme, radius=8))
            d0 = ImageDraw.Draw(s0)
            d0.rectangle([int(w * 0.08), yy, int(w * 0.08) + 12, yy + int(h * 0.30)], fill=ac + (255,))
            hy = yy + 38
            hy = _draw_centered_lines(d0, wrap_ar(headline, 20)[:3], hy, f_xl, theme["text"] + (255,))
            _draw_centered_lines(d0, wrap_ar(sub_headline, 28)[:2], yy + int(h * 0.33), f_md, ac2 + (255,))
        else:
            py = safe_top + int(h * 0.14)
            if logo_img is not None:
                lf = _fit_image_contain(logo_img, int(w * 0.28), int(h * 0.13))
                s0.alpha_composite(lf, (content_cx - lf.width // 2, py))
                d0 = ImageDraw.Draw(s0)
                py += lf.height + element_gap
            rad_p = 6 if template_layout == "diagonal_stripe" else 26
            d0.rounded_rectangle([content_cx - sw // 2 - 34, py, content_cx + sw // 2 + 34, py + sh + 24], radius=rad_p, fill=ac + (255,))
            d0.text((content_cx, py + 12 + sh // 2), st_txt, font=f_lg, fill=theme["accent_text"] + (255,), anchor="mm")
            yy = py + sh + 24 + element_gap * 2
            yy = _draw_centered_lines(d0, wrap_ar(headline, 22)[:3], yy, f_xl, theme["text"] + (255,))
            yy += element_gap // 2
            d0.line([(content_cx - int(w * 0.24), yy), (content_cx + int(w * 0.24), yy)], fill=ac + (225,), width=4)
            yy += element_gap
            _draw_centered_lines(d0, wrap_ar(sub_headline, 30)[:2], yy, f_md, ac + (255,))
    slides.append(s0)

    # Slide 1: Showcase
    s1 = base_bg.copy()
    d1 = ImageDraw.Draw(s1)
    d1.text((content_cx, top_hdr_y), st_txt, font=f_lg, fill=top_hdr_color, anchor="mm")
    if 1 in scene_images and media_layout != "minimal_text":
        y1, y2 = _compute_image_zone(has_top_hdr=True, has_bot_txt=True)
        if media_layout == "text_top":
            yy = _draw_centered_lines(d1, wrap_ar(sub_headline, 28)[:2], safe_top + int(f_lg.size * 1.8) + element_gap // 2, f_md, theme["text"] + (255,))
            s1 = _embed_photo(s1, scene_images[1], max(yy + element_gap // 2, y1), y2)
        else:
            s1 = _embed_photo(s1, scene_images[1], y1, y2)
            d1 = ImageDraw.Draw(s1)
            yy = _draw_centered_lines(d1, wrap_ar(sub_headline, 30)[:2], y2 + element_gap, f_md, theme["text"] + (255,))
            if brands_line.strip():
                _draw_centered_lines(d1, wrap_ar(brands_line[:52], 38)[:1], yy + 6, f_sm, ac + (255,))
    else:
        c_top = safe_top + int(f_lg.size * 2.1) + element_gap
        c_bot = safe_bot - int(f_md.size * 2.8) - element_gap
        s1 = Image.alpha_composite(s1, _make_card(w, h, int(w * 0.08), c_top, int(w * 0.92), c_bot, theme, radius=28))
        d1 = ImageDraw.Draw(s1)
        yy = c_top + (c_bot - c_top) // 4
        yy = _draw_centered_lines(d1, wrap_ar(headline, 22)[:2], yy, f_xl, theme["text"] + (255,))
        yy += element_gap
        _draw_centered_lines(d1, wrap_ar(sub_headline, 28)[:2], yy, f_md, ac + (255,))
        if brands_line.strip():
            _draw_centered_lines(d1, [shape_ar(brands_line[:48])], c_bot + element_gap, f_sm, ac + (255,))
    slides.append(s1)

    # Slide 2: 3 Commercial Pillars (auto-fit / wrap inside card width — zero overflow!)
    s2 = base_bg.copy()
    d2 = ImageDraw.Draw(s2)
    d2.text((content_cx, top_hdr_y), shape_ar("مميزاتنا وخدماتنا"), font=f_lg, fill=top_hdr_color if template_layout in ("split_hero", "diagonal_stripe", "magazine_banner") else (theme["text"] + (255,)), anchor="mm")
    if 2 in scene_images and media_layout != "minimal_text":
        y1, y2 = _compute_image_zone(has_top_hdr=True, has_bot_txt=True)
        s2 = _embed_photo(s2, scene_images[2], y1, y2)
        d2 = ImageDraw.Draw(s2)
        yy = _draw_centered_lines(d2, wrap_ar(" - ".join(pillars_t[:3]), 32)[:2], y2 + element_gap, f_md, ac + (255,))
        if brands_line.strip():
            _draw_centered_lines(d2, [shape_ar(brands_line[:46])], yy + 6, f_sm, theme["muted"] + (255,))
    else:
        avail_p = safe_bot - (safe_top + int(f_lg.size * 2.1))
        gap_p = max(14, min(element_gap + 6, int(avail_p * 0.06)))
        ch = max(78, min(int(h * 0.14), (avail_p - gap_p * 4) // 3))
        cw = int(w * 0.86)
        inner_max_w = cw - 52
        sy = safe_top + int(f_lg.size * 2.0) + max(16, (avail_p - (3 * ch + 2 * gap_p)) // 2)
        for i_p, pt in enumerate(pillars_t[:3]):
            yy1 = sy + i_p * (ch + gap_p)
            yy2 = yy1 + ch
            s2 = Image.alpha_composite(s2, _make_card(w, h, (w - cw) // 2, yy1, (w + cw) // 2, yy2, theme, radius=24))
            d2 = ImageDraw.Draw(s2)
            if template_layout in ("flash_sale", "sidebar_accent"):
                d2.rounded_rectangle([(w - cw) // 2, yy1, (w - cw) // 2 + 12, yy2], radius=6, fill=ac + (255,))
            # Auto-shrink font or wrap to 2 lines so text always stays neatly inside the card
            pt_s = shape_ar(pt)
            pf = f_lg
            tb = d2.textbbox((0, 0), pt_s, font=pf)
            if (tb[2] - tb[0]) > inner_max_w:
                pf = _pick_font(FONT_BOLD_CANDIDATES, max(16, int(f_lg.size * 0.78)))
                tb = d2.textbbox((0, 0), pt_s, font=pf)
            if (tb[2] - tb[0]) > inner_max_w:
                wlines = wrap_ar(pt, 24)[:2]
                pf_w = _pick_font(FONT_BOLD_CANDIDATES, max(15, int(f_lg.size * 0.72)))
                total_h = len(wlines) * int(pf_w.size * 1.32)
                wy = (yy1 + yy2 - total_h) // 2
                for wl in wlines:
                    d2.text((w // 2, wy), wl, font=pf_w, fill=ac + (255,), anchor="ma")
                    wy += int(pf_w.size * 1.32)
            else:
                d2.text((w // 2, (yy1 + yy2) // 2), pt_s, font=pf, fill=ac + (255,), anchor="mm")
    slides.append(s2)

    # Slide 3: Location / Trust
    s3 = base_bg.copy()
    if 3 in scene_images and media_layout != "minimal_text":
        d3 = ImageDraw.Draw(s3)
        d3.text((content_cx, top_hdr_y), shape_ar("زورونا أو اطلبوا الآن"), font=f_lg, fill=top_hdr_color, anchor="mm")
        y1, y2 = _compute_image_zone(has_top_hdr=True, has_bot_txt=True)
        s3 = _embed_photo(s3, scene_images[3], y1, y2)
        d3 = ImageDraw.Draw(s3)
        yy = _draw_centered_lines(d3, wrap_ar(address.strip() or store_name, 26)[:2], y2 + element_gap, f_md, theme["text"] + (255,))
        _draw_centered_lines(d3, [shape_ar("خدمة سريعة - جودة ومصداقية")], yy + 6, f_sm, theme["muted"] + (255,))
    else:
        c_top = safe_top + int(h * 0.08)
        c_bot = safe_bot - int(h * 0.06)
        s3 = Image.alpha_composite(s3, _make_card(w, h, int(w * 0.08), c_top, int(w * 0.92), c_bot, theme, radius=30))
        d3 = ImageDraw.Draw(s3)
        cy3 = c_top + (c_bot - c_top) // 5
        d3.text((w // 2, cy3), shape_ar("زورونا أو اطلبوا الآن"), font=f_lg, fill=ac + (255,), anchor="mm")
        cy3 += int(f_lg.size * 1.9) + element_gap // 2
        cy3 = _draw_centered_lines(d3, wrap_ar(address.strip() or store_name, 26)[:3], cy3, f_lg, theme["text"] + (255,))
        _draw_centered_lines(d3, [shape_ar("خدمة سريعة - جودة ومصداقية")], min(c_bot - int(f_md.size * 2), cy3 + element_gap), f_md, theme["muted"] + (255,))
    slides.append(s3)

    # Slide 4: Outro
    s4 = base_bg.copy()
    cy4 = safe_top + int(h * 0.06)
    if logo_img is not None:
        lf = _fit_image_contain(logo_img, int(w * 0.34), int(h * 0.16))
        s4.alpha_composite(lf, ((w - lf.width) // 2, cy4))
        cy4 += lf.height + element_gap
    else:
        cy4 += int(h * 0.05)
    d4 = ImageDraw.Draw(s4)
    cy4 = _draw_centered_lines(d4, [st_txt], cy4, f_xl, top_hdr_color if template_layout in ("split_hero", "diagonal_stripe") else (ac + (255,)))
    cy4 += element_gap // 2
    if address.strip():
        cy4 = _draw_centered_lines(d4, wrap_ar(address.strip(), 30)[:2], cy4, f_md, theme["text"] + (255,))
        cy4 += element_gap // 2
    if contact.strip():
        cy4 = _draw_centered_lines(d4, wrap_ar(contact.strip(), 32)[:2], cy4, f_lg, theme["muted"] + (255,))
    cta_y = min(safe_bot - int(f_lg.size * 1.4), max(cy4 + element_gap + 44, int(h * 0.72)))
    cta_txt = shape_ar(cta.strip() or "اطلب الآن")
    cb = d4.textbbox((0, 0), cta_txt, font=f_lg)
    bw = max((cb[2] - cb[0]) + 90, int(w * 0.44))
    bh = (cb[3] - cb[1]) + 34
    d4.rounded_rectangle([w // 2 - bw // 2, cta_y - bh // 2, w // 2 + bw // 2, cta_y + bh // 2], radius=bh // 2, fill=ac + (255,))
    d4.text((w // 2, cta_y), cta_txt, font=f_lg, fill=theme["accent_text"] + (255,), anchor="mm")
    slides.append(s4)

    # Decorate each slide with watermark + live caption + progress bar and save PNG
    stamp = int(time.time() * 1000)
    png_paths = []
    elapsed = 0.0
    for idx, sl in enumerate(slides):
        fd = ImageDraw.Draw(sl)
        if show_watermark:
            wb = fd.textbbox((0, 0), st_txt, font=f_sm)
            ww, wh = wb[2] - wb[0], wb[3] - wb[1]
            wm_right = (w - int(w * 0.14)) if template_layout == "sidebar_accent" else (w - 24)
            wm_bg = (255, 255, 255, 200) if is_light else (10, 12, 18, 180)
            fd.rounded_rectangle([wm_right - ww - 30, 26, wm_right, 26 + wh + 18], radius=20, fill=wm_bg, outline=ac + (135,), width=1)
            fd.text((wm_right - 15 - ww // 2, 26 + (wh + 18) // 2), st_txt, font=f_sm, fill=theme["text"] + (255,), anchor="mm")
        if enable_captions and scene_scripts and idx < len(scene_scripts):
            cap_raw = scene_scripts[idx].strip()
            if cap_raw:
                cap_lines = wrap_ar(cap_raw, 34)[:2]
                box_h = len(cap_lines) * int(f_sm.size * 1.45) + 22
                by2 = h - caption_margin
                by1 = by2 - box_h
                cap_bg = (20, 22, 28, 215) if is_light else (8, 10, 16, 210)
                fd.rounded_rectangle([32, by1, w - 32, by2], radius=16, fill=cap_bg, outline=ac + (120,), width=1)
                cy_cap = by1 + 12
                for cl in cap_lines:
                    fd.text((w // 2, cy_cap), cl, font=f_sm, fill=(255, 255, 255, 255), anchor="ma")
                    cy_cap += int(f_sm.size * 1.45)
        elapsed += durations[idx]
        fd.rectangle([0, h - 6, int(w * (elapsed / max(total_duration, 0.1))), h], fill=ac + (255,))
        if preview_only:
            buf = io.BytesIO()
            sl.convert("RGB").save(buf, format="JPEG", quality=82)
            png_paths.append(buf.getvalue())
        else:
            pp = os.path.join(cache_dir, f"slide_{stamp}_{idx}.png")
            sl.convert("RGB").save(pp, format="PNG")
            png_paths.append(pp)
            if on_progress:
                on_progress(idx + 1, 7)

    del slides, base_bg
    gc.collect()

    if preview_only:
        import base64
        uris = [f"data:image/jpeg;base64,{base64.b64encode(b).decode('ascii')}" for b in png_paths]
        return {"width": w, "height": h, "duration": round(total_duration, 2), "slides": uris, "durations": durations}

    # Build FFmpeg concat demuxer file for instant low-RAM MP4 encoding
    concat_path = os.path.abspath(os.path.join(cache_dir, f"concat_{stamp}.txt"))
    with open(concat_path, "w", encoding="utf-8") as cf:
        for pp, dur in zip(png_paths, durations):
            safe_p = os.path.abspath(pp).replace("\\", "/")
            cf.write(f"file '{safe_p}'\n")
            cf.write(f"duration {dur:.3f}\n")
        cf.write(f"file '{os.path.abspath(png_paths[-1]).replace(chr(92), '/')}'\n")

    filename = f"studio_cloud_{stamp}.mp4"
    out_path = os.path.join(output_dir, filename)
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

    cmd = [
        ffmpeg_exe, "-y",
        "-f", "concat", "-safe", "0", "-i", concat_path,
        "-i", audio_path,
        "-vf", "fps=10,format=yuv420p",
        "-c:v", "libx264",
        "-threads", "1",
        "-preset", "ultrafast",
        "-tune", "stillimage",
        "-crf", "24",
        "-c:a", "aac", "-b:a", "128k",
        "-shortest",
        "-movflags", "+faststart",
        out_path,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if on_progress:
        on_progress(7, 7)

    for tmp in png_paths + [concat_path]:
        try:
            os.remove(tmp)
        except OSError:
            pass

    return {
        "filename": filename,
        "path": out_path,
        "width": w,
        "height": h,
        "duration": round(total_duration, 2),
        "scenes_count": num_scenes,
        "size_bytes": os.path.getsize(out_path),
    }


def build_cloud_preview_html(**kwargs) -> str:
    """
    Build a 100% WYSIWYG interactive preview using the EXACT same slides rendered
    by render_cloud_ultra_lite_ad() on Render cloud (zero mismatch, <0.3s, <30MB RAM).
    """
    import json
    kwargs["preview_only"] = True
    kwargs.setdefault("audio_path", "")
    res = render_cloud_ultra_lite_ad(**kwargs)
    w, h = res["width"], res["height"]
    slides_json = json.dumps(res["slides"])
    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8"/>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: {w}px; height: {h}px; overflow: hidden; background: #07090f; font-family: Tahoma, sans-serif; }}
  .wrap {{ position: relative; width: {w}px; height: {h}px; overflow: hidden; }}
  .slide {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; opacity: 0; transition: opacity 0.25s ease; }}
  .slide.active {{ opacity: 1; }}
  .hud {{
    position: absolute; top: 14px; left: 14px; z-index: 20;
    display: flex; gap: 6px; align-items: center;
    background: rgba(0,0,0,0.62); border: 1px solid rgba(255,255,255,0.22);
    padding: 6px 10px; border-radius: 999px;
  }}
  .hud button {{
    background: transparent; border: none; color: #fff; font-size: 16px;
    font-weight: 700; cursor: pointer; padding: 2px 7px; border-radius: 999px;
  }}
  .hud button.on {{ background: #e8b954; color: #120f09; }}
</style>
</head>
<body>
<div class="wrap" id="wrap">
  <div class="hud" id="hud">
    <button id="pp" type="button">⏸</button>
  </div>
</div>
<script>
const SLIDES = {slides_json};
const wrap = document.getElementById('wrap');
const hud = document.getElementById('hud');
const pp = document.getElementById('pp');
const imgs = SLIDES.map((src, i) => {{
  const im = document.createElement('img');
  im.src = src; im.className = 'slide' + (i === 0 ? ' active' : '');
  wrap.insertBefore(im, hud);
  return im;
}});
const dots = SLIDES.map((_, i) => {{
  const b = document.createElement('button');
  b.type = 'button'; b.textContent = (i + 1);
  if (i === 0) b.className = 'on';
  b.onclick = () => show(i);
  hud.appendChild(b);
  return b;
}});
let cur = 0, playing = true;
function show(i) {{
  cur = (i + imgs.length) % imgs.length;
  imgs.forEach((im, k) => im.classList.toggle('active', k === cur));
  dots.forEach((d, k) => d.classList.toggle('on', k === cur));
}}
pp.onclick = () => {{ playing = !playing; pp.textContent = playing ? '⏸' : '▶'; }};
setInterval(() => {{ if (playing) show(cur + 1); }}, 3000);
</script>
</body>
</html>"""

