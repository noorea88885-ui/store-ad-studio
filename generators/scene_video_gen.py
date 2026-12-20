import io
import os
import subprocess
import tempfile
import time
import urllib.parse
import imageio_ffmpeg
import requests
from mutagen.mp3 import MP3
from PIL import Image, ImageDraw, ImageFilter
from generators.image_gen import (
    FONT_BOLD_CANDIDATES,
    FONT_REG_CANDIDATES,
    THEMES,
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


def build_default_scenes(
    store_name: str,
    product_name: str = "",
    subtitle: str = "",
    price: str = "",
    discount: str = "",
    delivery_text: str = "توصيل لباب البيت • الدفع عند الاستلام",
    address: str = "",
    cta: str = "اطلب الآن",
    contact: str = "",
    ad_type: str = "general_store",
) -> list[dict]:
    """Generate a 5-scene commercial storyboard for general store, appliances, delivery, or product ads."""
    store = store_name.strip() or "متجرنا"
    product = product_name.strip() or "أحدث الأجهزة والمنتجات"
    disc = discount.strip() or "عروض حصرية"
    addr = address.strip() or store

    if ad_type == "appliances_showroom":
        return [
            {
                "type": "realistic",
                "motion": "zoom_in",
                "banner": disc,
                "caption_title": "أحدث الأجهزة المنزلية والكهربائية",
                "caption_sub": store,
                "pexels_query": "electronics store shopping tv appliances",
                "prompt": "photorealistic modern luxury home appliances and electronics showroom interior with TVs, refrigerators, washing machines, air conditioners, warm architectural lighting, customers browsing, 8k commercial",
            },
            {
                "type": "realistic",
                "motion": "pan_right",
                "banner": "بجميع الأصناف والموديلات",
                "caption_title": product,
                "caption_sub": subtitle.strip() or "جودة عالمية وضمان حقيقي",
                "pexels_query": "modern kitchen home appliances family living room",
                "prompt": "photorealistic sleek modern kitchen and living room with smart TV, modern air conditioner and stylish home appliances, family enjoying comfortable home, daylight, commercial ad",
            },
            {
                "type": "realistic",
                "motion": "pan_left",
                "banner": "تجربة تسوق مميزة",
                "caption_title": "أفضل الأسعار التنافسية",
                "caption_sub": price.strip() or "تخفيضات مستمرة على جميع الأقسام",
                "pexels_query": "salesperson helping customer shopping store",
                "prompt": "photorealistic friendly store sales specialist showing modern electronics and home appliances to smiling couple in a bright clean showroom, commercial photography",
            },
            {
                "type": "realistic",
                "motion": "zoom_out",
                "banner": "توصيل سريع",
                "caption_title": delivery_text,
                "caption_sub": addr,
                "pexels_query": "delivery man handing package box customer door",
                "prompt": "photorealistic friendly delivery courier wearing neat uniform handing an appliance package box to a smiling customer at house front door, delivery van in background, daylight",
            },
            {
                "type": "outro",
                "motion": "static",
                "banner": "",
                "caption_title": store,
                "caption_sub": contact.strip() or cta.strip() or "اطلب الآن",
                "pexels_query": "",
                "prompt": "",
            },
        ]

    if ad_type == "delivery_service":
        return [
            {
                "type": "realistic",
                "motion": "zoom_in",
                "banner": "اطلب بسهولة",
                "caption_title": f"كل ما تحتاجه من {store}",
                "caption_sub": product,
                "pexels_query": "woman ordering online shopping smartphone home",
                "prompt": "photorealistic smiling customer ordering online on smartphone from a cozy modern living room, warm natural lighting, commercial lifestyle photography",
            },
            {
                "type": "realistic",
                "motion": "pan_right",
                "banner": "تجهيز فوري",
                "caption_title": "تغليف آمن وتجهيز سريع للطلبات",
                "caption_sub": subtitle.strip() or "فحص وجودة قبل الشحن",
                "pexels_query": "warehouse worker packing cardboard box order",
                "prompt": "photorealistic clean modern store warehouse staff carefully packing commercial boxes and electronics orders, bright professional lighting, 8k",
            },
            {
                "type": "realistic",
                "motion": "pan_left",
                "banner": "توصيل لجميع المحافظات",
                "caption_title": delivery_text,
                "caption_sub": "سرعة وأمان حتى باب بيتك",
                "pexels_query": "delivery courier giving package to customer",
                "prompt": "photorealistic friendly delivery driver wearing uniform and cap handing a neatly packed box to a happy customer at front door, white delivery van parked behind, daylight",
            },
            {
                "type": "realistic",
                "motion": "zoom_out",
                "banner": disc,
                "caption_title": "رضاكم هو هدفنا الأول",
                "caption_sub": addr,
                "pexels_query": "happy family opening delivery box at home",
                "prompt": "photorealistic happy family opening a newly delivered package box together at home smiling, warm cinematic lighting, commercial ad",
            },
            {
                "type": "outro",
                "motion": "static",
                "banner": "",
                "caption_title": store,
                "caption_sub": contact.strip() or cta.strip() or "اطلب الآن",
                "pexels_query": "",
                "prompt": "",
            },
        ]

    if ad_type == "single_product":
        price_line = f"{product} - {price}" if price.strip() else product
        return [
            {
                "type": "realistic",
                "motion": "zoom_in",
                "banner": disc,
                "caption_title": product,
                "caption_sub": store,
                "pexels_query": "luxury gadget smartwatch product display",
                "prompt": f"photorealistic luxury commercial product display of {product} in a modern showroom, dramatic studio lighting, 8k",
            },
            {
                "type": "realistic",
                "motion": "pan_right",
                "banner": "جودة عالية",
                "caption_title": price_line,
                "caption_sub": subtitle.strip() or "اطلبه الآن قبل نفاد الكمية",
                "pexels_query": "person using smartphone smartwatch lifestyle",
                "prompt": f"photorealistic happy customer using {product} in a bright modern lifestyle setting, authentic commercial photography, 8k",
            },
            {
                "type": "realistic",
                "motion": "zoom_out",
                "banner": "الدفع عند الاستلام",
                "caption_title": delivery_text,
                "caption_sub": addr,
                "pexels_query": "delivery man handing package customer",
                "prompt": "photorealistic friendly delivery courier handing a package box to a smiling customer at house front door, delivery van in background, daylight",
            },
            {
                "type": "outro",
                "motion": "static",
                "banner": "",
                "caption_title": store,
                "caption_sub": contact.strip() or cta.strip() or "اطلب الآن",
                "pexels_query": "",
                "prompt": "",
            },
        ]

    # Default: general_store
    return [
        {
            "type": "realistic",
            "motion": "zoom_in",
            "banner": disc,
            "caption_title": f"أهلاً بكم في {store}",
            "caption_sub": subtitle.strip() or "كل ما تحتاجونه تحت سقف واحد",
            "pexels_query": "modern retail store shopping customers interior",
            "prompt": "photorealistic modern bustling commercial retail store showroom with bright displays, shelves of products and happy shoppers browsing, warm architectural lighting, 8k",
        },
        {
            "type": "realistic",
            "motion": "pan_right",
            "banner": "تشكيلة واسعة",
            "caption_title": product,
            "caption_sub": price.strip() or "جودة عالية وأسعار تنافس جميع الأسواق",
            "pexels_query": "shopping electronics store shelves smartphones",
            "prompt": f"photorealistic wide variety of modern products and {product} neatly arranged in a stylish store display, customers inspecting products, cinematic commercial photography",
        },
        {
            "type": "realistic",
            "motion": "pan_left",
            "banner": "استلام وتجهيز الطلبات",
            "caption_title": "خدمة سريعة واحترافية",
            "caption_sub": "نجهز طلبك بأعلى عناية",
            "pexels_query": "cashier handing shopping bag customer store",
            "prompt": "photorealistic smiling store staff handing shopping bags and packed order boxes to happy customers inside a modern store counter, warm lighting",
        },
        {
            "type": "realistic",
            "motion": "zoom_out",
            "banner": "توصيل لباب البيت",
            "caption_title": delivery_text,
            "caption_sub": addr,
            "pexels_query": "delivery driver handing box customer door",
            "prompt": "photorealistic friendly delivery courier wearing clean uniform handing a package box to a smiling customer at house front door, delivery van in background, daylight",
        },
        {
            "type": "outro",
            "motion": "static",
            "banner": "",
            "caption_title": store,
            "caption_sub": contact.strip() or cta.strip() or "اطلب الآن",
            "pexels_query": "",
            "prompt": "",
        },
    ]


def _fetch_pixabay_video(query: str, api_key: str, cache_dir: str, pick_index: int = 0) -> str | None:
    """Download a free HD stock video from Pixabay matching query."""
    if not api_key or not api_key.strip() or not query.strip():
        return None
    params = {
        "key": api_key.strip(),
        "q": query.strip(),
        "video_type": "film",
        "per_page": 6,
        "safesearch": "true",
    }
    try:
        resp = requests.get("https://pixabay.com/api/videos/", params=params, timeout=15)
        if resp.status_code != 200:
            return None
        hits = resp.json().get("hits", [])
        if not hits:
            return None

        vid = hits[pick_index % len(hits)]
        vid_id = vid.get("id", int(time.time()))
        os.makedirs(cache_dir, exist_ok=True)
        cache_path = os.path.join(cache_dir, f"pixabay_{vid_id}.mp4")
        if os.path.exists(cache_path) and os.path.getsize(cache_path) > 10000:
            return cache_path

        videos_dict = vid.get("videos", {})
        chosen_url = None
        for quality in ("medium", "large", "small", "tiny"):
            qobj = videos_dict.get(quality)
            if qobj and qobj.get("url"):
                chosen_url = qobj["url"]
                break
        if not chosen_url:
            return None

        dl = requests.get(chosen_url, timeout=45)
        if dl.status_code == 200 and dl.content:
            with open(cache_path, "wb") as fp:
                fp.write(dl.content)
            return cache_path
    except Exception:
        return None
    return None


def _fetch_pexels_video(query: str, api_key: str, aspect: str, cache_dir: str, pick_index: int = 0) -> str | None:
    """Download a free HD stock video from Pexels matching query and orientation."""
    if not api_key or not api_key.strip() or not query.strip():
        return None
    orientation = "portrait" if aspect == "9:16" else ("landscape" if aspect == "16:9" else "square")
    headers = {"Authorization": api_key.strip()}
    params = {"query": query.strip(), "orientation": orientation, "per_page": 5, "size": "medium"}
    try:
        resp = requests.get("https://api.pexels.com/videos/search", headers=headers, params=params, timeout=15)
        if resp.status_code != 200:
            return None
        videos = resp.json().get("videos", [])
        if not videos:
            # Retry without strict orientation
            params.pop("orientation", None)
            resp = requests.get("https://api.pexels.com/videos/search", headers=headers, params=params, timeout=15)
            if resp.status_code != 200:
                return None
            videos = resp.json().get("videos", [])
        if not videos:
            return None

        vid = videos[pick_index % len(videos)]
        vid_id = vid.get("id", int(time.time()))
        os.makedirs(cache_dir, exist_ok=True)
        cache_path = os.path.join(cache_dir, f"pexels_{vid_id}.mp4")
        if os.path.exists(cache_path) and os.path.getsize(cache_path) > 10000:
            return cache_path

        files = sorted(vid.get("video_files", []), key=lambda f: f.get("width") or 0, reverse=True)
        chosen = None
        for f in files:
            fw = f.get("width") or 0
            if 500 <= fw <= 1400 and f.get("link"):
                chosen = f["link"]
                break
        if not chosen and files:
            chosen = files[0].get("link")
        if not chosen:
            return None

        dl = requests.get(chosen, timeout=45)
        if dl.status_code == 200 and dl.content:
            with open(cache_path, "wb") as fp:
                fp.write(dl.content)
            return cache_path
    except Exception:
        return None
    return None


def _decode_video_frames(video_path: str, w: int, h: int, fps: int, num_frames: int) -> list[Image.Image]:
    """Use FFmpeg to decode and center-crop/scale an MP4 clip into exactly num_frames RGBA Images."""
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={fps}"
    cmd = [
        ffmpeg_exe,
        "-stream_loop", "-1",
        "-i", video_path,
        "-vf", vf,
        "-frames:v", str(num_frames),
        "-f", "rawvideo",
        "-pix_fmt", "rgb24",
        "-",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    frame_bytes = w * h * 3
    frames = []
    try:
        for _ in range(num_frames):
            raw = proc.stdout.read(frame_bytes)
            if len(raw) < frame_bytes:
                break
            img = Image.frombytes("RGB", (w, h), raw).convert("RGBA")
            frames.append(img)
    finally:
        proc.stdout.close()
        proc.wait()
    return frames


def _fetch_realistic_scene(prompt: str, w: int, h: int, seed: int = 0) -> Image.Image | None:
    if not prompt.strip():
        return None
    full_prompt = f"{prompt.strip()}, photorealistic, high detail, cinematic commercial"
    encoded = urllib.parse.quote(full_prompt)
    url = f"https://image.pollinations.ai/prompt/{encoded}?width={w}&height={h}&seed={seed}&nologo=true"
    try:
        resp = requests.get(url, timeout=30)
        if resp.status_code == 200 and resp.content:
            return Image.open(io.BytesIO(resp.content)).convert("RGBA")
    except Exception:
        return None
    return None


def _build_scrim_and_caption(
    size: tuple[int, int],
    title: str,
    sub: str,
    f_title,
    f_sub,
    accent_color: tuple,
) -> Image.Image:
    w, h = size
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)

    scrim_top = int(h * 0.62)
    for y in range(scrim_top, h):
        ratio = (y - scrim_top) / max(h - scrim_top, 1)
        alpha = int(215 * (ratio ** 1.2))
        draw.line([(0, y), (w, y)], fill=(8, 10, 16, alpha))

    cur_y = int(h * 0.74)
    if title.strip():
        for line in wrap_ar(title.strip(), 24)[:2]:
            draw.text((w // 2 + 2, cur_y + 2), line, font=f_title, fill=(0, 0, 0, 180), anchor="ma")
            draw.text((w // 2, cur_y), line, font=f_title, fill=(255, 255, 255, 255), anchor="ma")
            cur_y += int(f_title.size * 1.38)

    if sub.strip():
        cur_y += 6
        for line in wrap_ar(sub.strip(), 30)[:2]:
            draw.text((w // 2 + 1, cur_y + 1), line, font=f_sub, fill=(0, 0, 0, 180), anchor="ma")
            draw.text((w // 2, cur_y), line, font=f_sub, fill=accent_color + (255,), anchor="ma")
            cur_y += int(f_sub.size * 1.35)

    return layer


def _build_outro_frame(
    size: tuple[int, int],
    theme: dict,
    store_name: str,
    contact: str,
    cta: str,
    address: str,
    logo_img: Image.Image | None,
    f_title,
    f_sub,
    f_cta,
) -> Image.Image:
    w, h = size
    ac = theme["accent"]
    frame = _draw_gradient((w, h), theme["bg_top"], theme["bg_bottom"])

    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.line([(0, int(h * 0.08)), (w, int(h * 0.02))], fill=ac + (90,), width=4)
    od.line([(0, int(h * 0.92)), (w, int(h * 0.98))], fill=ac + (90,), width=4)
    od.ellipse((w // 4, h // 5, 3 * w // 4, h // 2), fill=ac + (30,))
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=28))
    frame = Image.alpha_composite(frame, overlay)
    draw = ImageDraw.Draw(frame)

    cur_y = int(h * 0.22)
    if logo_img is not None:
        logo_fit = _fit_image_contain(logo_img, int(w * 0.42), int(h * 0.22))
        frame.alpha_composite(logo_fit, ((w - logo_fit.width) // 2, cur_y))
        cur_y += logo_fit.height + int(h * 0.04)
    else:
        cur_y = int(h * 0.34)

    for line in wrap_ar(store_name.strip() or "متجرنا", 22)[:2]:
        draw.text((w // 2, cur_y), line, font=f_title, fill=ac + (255,), anchor="ma")
        cur_y += int(f_title.size * 1.38)

    if address.strip():
        cur_y += 10
        for line in wrap_ar(address.strip(), 30)[:2]:
            draw.text((w // 2, cur_y), line, font=f_sub, fill=theme["text"] + (255,), anchor="ma")
            cur_y += int(f_sub.size * 1.35)

    if contact.strip():
        cur_y += 12
        for line in wrap_ar(contact.strip(), 32)[:2]:
            draw.text((w // 2, cur_y), line, font=f_sub, fill=theme["muted"] + (255,), anchor="ma")
            cur_y += int(f_sub.size * 1.35)

    cta_y = int(h * 0.80)
    if cta.strip():
        cta_txt = shape_ar(cta.strip())
        cb = draw.textbbox((0, 0), cta_txt, font=f_cta)
        cw, ch = cb[2] - cb[0], cb[3] - cb[1]
        bw = max(cw + 84, int(w * 0.42))
        bh = ch + 32
        draw.rounded_rectangle(
            [w // 2 - bw // 2, cta_y - bh // 2, w // 2 + bw // 2, cta_y + bh // 2],
            radius=bh // 2,
            fill=ac + (255,),
        )
        draw.text((w // 2, cta_y), cta_txt, font=f_cta, fill=theme["accent_text"] + (255,), anchor="mm")

    return frame


def _render_ken_burns(bg_oversized: Image.Image, target_w: int, target_h: int, progress: float, motion: str) -> Image.Image:
    ow, oh = bg_oversized.size
    if motion == "zoom_out":
        scale = 1.0 + 0.20 * (1.0 - progress)
    elif motion == "zoom_in":
        scale = 1.0 + 0.20 * progress
    else:
        scale = 1.16

    cw = int(ow / scale)
    ch = int(oh / scale)

    if motion == "pan_right":
        left = int((ow - cw) * progress)
        top = (oh - ch) // 2
    elif motion == "pan_left":
        left = int((ow - cw) * (1.0 - progress))
        top = (oh - ch) // 2
    else:
        left = (ow - cw) // 2
        top = (oh - ch) // 2

    cropped = bg_oversized.crop((left, top, left + cw, top + ch))
    return cropped.resize((target_w, target_h), Image.Resampling.BILINEAR)


def _build_banner_layer(size: tuple[int, int], banner_text: str, font, theme: dict) -> Image.Image | None:
    if not banner_text or not banner_text.strip():
        return None
    w, h = size
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    txt = shape_ar(banner_text.strip())
    bb = draw.textbbox((0, 0), txt, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pad_x, pad_y = 28, 14
    x2 = w - int(w * 0.05)
    x1 = x2 - tw - pad_x * 2
    y1 = int(h * 0.05)
    y2 = y1 + th + pad_y * 2
    draw.rounded_rectangle([x1, y1, x2, y2], radius=22, fill=theme["accent"] + (240,))
    draw.text(((x1 + x2) // 2, (y1 + y2) // 2), txt, font=font, fill=theme["accent_text"] + (255,), anchor="mm")
    return layer


def generate_multi_scene_video(
    output_dir: str,
    audio_path: str,
    scenes: list[dict],
    store_name: str,
    contact: str = "",
    address: str = "",
    cta: str = "اطلب الآن",
    aspect: str = "9:16",
    theme_name: str = "luxury_gold",
    scene_uploads: dict[int, tuple[bytes, str]] | None = None,
    logo_bytes: bytes | None = None,
    video_source: str = "pixabay",
    pexels_api_key: str = "",
    pixabay_api_key: str = "",
    fps: int = 20,
) -> dict:
    """Render a multi-scene video ad using real MP4 clips (Pexels or uploaded) or AI images + Arabic voiceover."""
    os.makedirs(output_dir, exist_ok=True)
    cache_dir = os.path.join(output_dir, "_cache")
    w, h = VIDEO_SIZES.get(aspect, (720, 1280))
    theme = THEMES.get(theme_name, THEMES["luxury_gold"])
    scene_uploads = scene_uploads or {}

    audio_info = MP3(audio_path)
    total_duration = max(6.0, float(audio_info.info.length) + 0.8)
    num_scenes = max(1, len(scenes))
    scene_dur = total_duration / num_scenes
    frames_per_scene = max(1, int(scene_dur * fps) + 2)

    f_title = _pick_font(FONT_BOLD_CANDIDATES, int(h * 0.038) if aspect != "16:9" else int(h * 0.052))
    f_sub = _pick_font(FONT_REG_CANDIDATES, int(h * 0.026) if aspect != "16:9" else int(h * 0.036))
    f_cta = _pick_font(FONT_BOLD_CANDIDATES, int(h * 0.030) if aspect != "16:9" else int(h * 0.042))
    f_banner = _pick_font(FONT_BOLD_CANDIDATES, int(h * 0.025) if aspect != "16:9" else int(h * 0.036))

    logo_img = Image.open(io.BytesIO(logo_bytes)).convert("RGBA") if logo_bytes else None

    prepared_scenes = []
    temp_files = []
    ow, oh = int(w * 1.22), int(h * 1.22)
    base_seed = int(time.time()) % 10000

    try:
        for idx, sc in enumerate(scenes):
            sc_type = sc.get("type", "realistic")
            if sc_type == "outro":
                outro_img = _build_outro_frame(
                    (w, h), theme, store_name, contact, cta, address, logo_img, f_title, f_sub, f_cta
                )
                prepared_scenes.append({"type": "outro", "frame": outro_img})
                continue

            overlay = _build_scrim_and_caption(
                (w, h),
                sc.get("caption_title", ""),
                sc.get("caption_sub", ""),
                f_title,
                f_sub,
                theme["accent"],
            )
            banner_layer = _build_banner_layer((w, h), sc.get("banner", ""), f_banner, theme)

            # 1. Check user upload (could be video or image)
            clip_path = None
            raw_img = None
            if idx in scene_uploads:
                up_bytes, up_name = scene_uploads[idx]
                ext = os.path.splitext(up_name.lower())[1]
                if ext in (".mp4", ".mov", ".webm", ".mkv", ".avi"):
                    tf = tempfile.NamedTemporaryFile(delete=False, suffix=ext)
                    tf.write(up_bytes)
                    tf.close()
                    temp_files.append(tf.name)
                    clip_path = tf.name
                else:
                    raw_img = Image.open(io.BytesIO(up_bytes)).convert("RGBA")

            # 2. If no upload and stock video selected + key provided, fetch real stock video
            if clip_path is None and raw_img is None and video_source == "pixabay" and pixabay_api_key.strip():
                query = sc.get("pexels_query") or sc.get("prompt", "")
                clip_path = _fetch_pixabay_video(query, pixabay_api_key, cache_dir, pick_index=idx)
            elif clip_path is None and raw_img is None and video_source == "pexels" and pexels_api_key.strip():
                query = sc.get("pexels_query") or sc.get("prompt", "")
                clip_path = _fetch_pexels_video(query, pexels_api_key, aspect, cache_dir, pick_index=idx)

            # 3. Decode real video clip frames if we have a video clip
            if clip_path is not None:
                vid_frames = _decode_video_frames(clip_path, w, h, fps, frames_per_scene)
                if vid_frames:
                    prepared_scenes.append({
                        "type": "video_clip",
                        "frames": vid_frames,
                        "overlay": overlay,
                        "banner": banner_layer,
                    })
                    continue

            # 4. Fallback to AI image or gradient with Ken Burns motion
            if raw_img is None:
                raw_img = _fetch_realistic_scene(sc.get("prompt", ""), w, h, seed=base_seed + idx * 17)
            if raw_img is None:
                raw_img = _draw_gradient((w, h), theme["bg_top"], theme["bg_bottom"])

            oversized = _fit_image_cover(raw_img, ow, oh)
            prepared_scenes.append({
                "type": "realistic",
                "oversized": oversized,
                "overlay": overlay,
                "banner": banner_layer,
                "motion": sc.get("motion", "zoom_in"),
            })

        def render_scene_frame(sc_data: dict, local_prog: float, local_frame_idx: int) -> Image.Image:
            if sc_data["type"] == "outro":
                return sc_data["frame"].copy()
            if sc_data["type"] == "video_clip":
                vframes = sc_data["frames"]
                bg = vframes[local_frame_idx % len(vframes)].copy()
            else:
                bg = _render_ken_burns(sc_data["oversized"], w, h, local_prog, sc_data["motion"])

            cap_ease = min(1.0, local_prog / 0.20)
            cap_slide = int((1.0 - cap_ease) * 28)
            bg.alpha_composite(sc_data["overlay"], (0, cap_slide))
            if sc_data["banner"] is not None:
                b_ease = min(1.0, local_prog / 0.22)
                b_slide_x = int((1.0 - b_ease) * (w * 0.35))
                bg.alpha_composite(sc_data["banner"], (b_slide_x, 0))
            return bg

        filename = f"ad_reel_{int(time.time() * 1000)}.mp4"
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
        total_frames = int(total_duration * fps)
        fade_frames = max(1, int(0.4 * fps))

        try:
            for i in range(total_frames):
                t = i / fps
                sc_idx = min(num_scenes - 1, int(t / scene_dur))
                local_t = t - sc_idx * scene_dur
                local_prog = min(1.0, max(0.0, local_t / scene_dur))
                local_f_idx = max(0, int(local_t * fps))

                frame = render_scene_frame(prepared_scenes[sc_idx], local_prog, local_f_idx)

                if sc_idx > 0 and local_f_idx < fade_frames:
                    alpha = local_f_idx / fade_frames
                    prev_frame = render_scene_frame(prepared_scenes[sc_idx - 1], 1.0, frames_per_scene - 1)
                    frame = Image.blend(prev_frame, frame, alpha)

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
    finally:
        for tf_path in temp_files:
            try:
                os.remove(tf_path)
            except OSError:
                pass
