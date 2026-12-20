import base64
import colorsys
import html
import io
import json
import os
import subprocess
import time
import imageio_ffmpeg
from PIL import Image
from playwright.sync_api import sync_playwright

BROWSER_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    "/usr/bin/google-chrome",
]

STUDIO_THEMES = {
    "luxury_noir_gold": {
        "label": "داكن فخم ذهبي (Luxury Gold)",
        "bg1": "#08090d",
        "bg2": "#14120e",
        "bg3": "#1d180e",
        "accent": "#e8b954",
        "accent2": "#f6d98e",
        "accent_rgb": "232,185,84",
        "text": "#f8f5ee",
        "muted": "#b8b0a0",
        "card_bg": "rgba(22, 20, 18, 0.72)",
        "card_border": "rgba(232, 185, 84, 0.34)",
        "btn_text": "#120f09",
    },
    "modern_cobalt": {
        "label": "عصري تقني أزرق (Tech Cobalt)",
        "bg1": "#050816",
        "bg2": "#0b1433",
        "bg3": "#142252",
        "accent": "#38bdf8",
        "accent2": "#818cf8",
        "accent_rgb": "56,189,248",
        "text": "#f8fafc",
        "muted": "#a5b4cf",
        "card_bg": "rgba(15, 25, 58, 0.68)",
        "card_border": "rgba(56, 189, 248, 0.36)",
        "btn_text": "#04101d",
    },
    "royal_emerald": {
        "label": "زمردي ملكي (Royal Emerald)",
        "bg1": "#041210",
        "bg2": "#082924",
        "bg3": "#0e3d35",
        "accent": "#34d399",
        "accent2": "#f5c451",
        "accent_rgb": "52,211,153",
        "text": "#f3fcf8",
        "muted": "#a8cec0",
        "card_bg": "rgba(9, 40, 34, 0.70)",
        "card_border": "rgba(52, 211, 153, 0.34)",
        "btn_text": "#041b16",
    },
    "vibrant_retail": {
        "label": "تجاري حيوي للعروض (Vibrant Coral)",
        "bg1": "#15070c",
        "bg2": "#2c0d19",
        "bg3": "#401222",
        "accent": "#fb923c",
        "accent2": "#f43f5e",
        "accent_rgb": "251,146,60",
        "text": "#fff7f2",
        "muted": "#e5b8c2",
        "card_bg": "rgba(46, 15, 28, 0.70)",
        "card_border": "rgba(251, 146, 60, 0.36)",
        "btn_text": "#1f0802",
    },
}

VIDEO_DIMENSIONS = {
    "9:16": (720, 1280),
    "9:16_hd": (1080, 1920),
    "1:1": (1080, 1080),
    "16:9": (1280, 720),
}


def _find_browser() -> str:
    for path in BROWSER_CANDIDATES:
        if os.path.exists(path):
            return path
    raise RuntimeError("لم يتم العثور على متصفح Chrome أو Edge على الجهاز.")


def _bytes_to_data_uri(img_bytes: bytes | None, max_dim: int = 1280) -> str:
    if not img_bytes:
        return ""
    img = Image.open(io.BytesIO(img_bytes))
    has_alpha = img.mode in ("RGBA", "LA") or ("transparency" in img.info)
    if has_alpha:
        img = img.convert("RGBA")
        if max(img.size) > max_dim:
            img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="PNG", optimize=True)
        mime = "image/png"
    else:
        img = img.convert("RGB")
        if max(img.size) > max_dim:
            img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=88)
        mime = "image/jpeg"
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def extract_brand_theme(logo_bytes: bytes | None, fallback_theme: str = "luxury_noir_gold") -> dict:
    """Extract a vivid dominant brand accent from the uploaded logo while preserving dark luxury contrast."""
    base = dict(STUDIO_THEMES.get(fallback_theme, STUDIO_THEMES["luxury_noir_gold"]))
    if not logo_bytes:
        return base
    try:
        img = Image.open(io.BytesIO(logo_bytes)).convert("RGBA")
        img.thumbnail((96, 96))
        pixels = list(img.getdata())
        best = None
        best_score = -1.0
        for r, g, b, a in pixels:
            if a < 180:
                continue
            h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
            if v < 0.25 or s < 0.28:
                continue
            score = s * v
            if score > best_score:
                best_score = score
                best = (h, s, v)
        if best is None:
            return base
        h, s, v = best
        # Produce bright tasteful accent and lighter pair
        ar, ag, ab = [int(c * 255) for c in colorsys.hsv_to_rgb(h, min(0.82, max(0.45, s)), max(0.78, v))]
        a2r, a2g, a2b = [int(c * 255) for c in colorsys.hsv_to_rgb((h + 0.04) % 1.0, min(0.55, s), 0.96)]
        b2r, b2g, b2b = [int(c * 255) for c in colorsys.hsv_to_rgb(h, 0.45, 0.14)]
        b3r, b3g, b3b = [int(c * 255) for c in colorsys.hsv_to_rgb(h, 0.50, 0.22)]
        base.update({
            "accent": f"#{ar:02x}{ag:02x}{ab:02x}",
            "accent2": f"#{a2r:02x}{a2g:02x}{a2b:02x}",
            "accent_rgb": f"{ar},{ag},{ab}",
            "bg2": f"#{b2r:02x}{b2g:02x}{b2b:02x}",
            "bg3": f"#{b3r:02x}{b3g:02x}{b3b:02x}",
            "card_border": f"rgba({ar},{ag},{ab},0.38)",
        })
    except Exception:
        pass
    return base


def _build_ad_html(payload: dict) -> str:
    w = payload["width"]
    h = payload["height"]
    theme = payload["theme"]
    is_wide = w > h
    scale = min(w / 720.0, h / 1280.0) if not is_wide else min(w / 1280.0, h / 720.0)

    store_name = html.escape(payload["store_name"])
    headline = html.escape(payload["headline"])
    sub_headline = html.escape(payload["sub_headline"])
    badge_text = html.escape(payload.get("badge_text", "وجهتكم الأولى للتسوق"))
    showcase_caption = html.escape(payload.get("showcase_caption", "تشكيلة متكاملة من أحدث الموديلات العالمية"))
    pillars_title = html.escape(payload.get("pillars_title", "مزايا وخيارات دفع مرنة"))
    pillars = payload.get("pillars") or []
    brands = [html.escape(b.strip()) for b in payload.get("brands", []) if b.strip()]
    address = html.escape(payload.get("address", ""))
    service_tag = html.escape(payload.get("service_tag", "توصيل سريع • ضمان حقيقي • خدمة فورية"))
    phones = [html.escape(p.strip()) for p in payload.get("phones", []) if p.strip()]
    website = html.escape(payload.get("website", ""))
    cta = html.escape(payload.get("cta", "اطلب الآن"))

    logo_uri = payload.get("logo_uri", "")
    scene_uris = payload.get("scene_uris", {})

    s0_img = scene_uris.get("0", "")
    s1_img = scene_uris.get("1", "") or payload.get("showcase_uri", "")
    s2_img = scene_uris.get("2", "")
    s3_img = scene_uris.get("3", "")

    # Vector icons for pillars
    pillar_icons = [
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="6" width="20" height="12" rx="2"/><circle cx="12" cy="12" r="2.5"/><path d="M6 12h.01M18 12h.01"/></svg>',
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/><path d="m9 16 2 2 4-4"/></svg>',
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/><path d="m3.3 7 8.7 5 8.7-5M12 22V12"/></svg>',
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/></svg>',
    ]

    pillars_html = ""
    for i, p in enumerate(pillars[:3]):
        title_p = html.escape(p.get("title", "") if isinstance(p, dict) else str(p))
        desc_p = html.escape(p.get("desc", "") if isinstance(p, dict) else "")
        icon_svg = pillar_icons[i % len(pillar_icons)]
        pillars_html += f"""
        <div class="pillar-card" id="pillar-{i}">
          <div class="pillar-icon">{icon_svg}</div>
          <div class="pillar-text">
            <div class="pillar-title">{title_p}</div>
            {f'<div class="pillar-desc">{desc_p}</div>' if desc_p else ''}
          </div>
          <div class="pillar-shine" id="pillar-shine-{i}"></div>
        </div>"""

    brands_pills_html = "".join(f'<span class="brand-chip">{b}</span>' for b in brands)
    brands_track = (brands_pills_html * 3) if brands_pills_html else ""

    logo_block_intro = (
        f'<div class="logo-ring" id="s0-logo"><img src="{logo_uri}" alt="logo"/></div>'
        if logo_uri
        else f'''<div class="logo-ring monogram" id="s0-logo">
            <svg viewBox="0 0 48 48" fill="none">
              <polygon points="24,4 42,14 42,34 24,44 6,34 6,14" stroke="{theme['accent']}" stroke-width="2.5" fill="rgba({theme['accent_rgb']},0.12)"/>
              <path d="M24 12 L33 24 L24 36 L15 24 Z" fill="{theme['accent']}" opacity="0.9"/>
            </svg>
          </div>'''
    )

    logo_block_outro = (
        f'<div class="outro-logo-wrap" id="s4-logo"><div class="halo" id="s4-halo"></div><img src="{logo_uri}" alt="logo"/></div>'
        if logo_uri
        else f'''<div class="outro-logo-wrap" id="s4-logo"><div class="halo" id="s4-halo"></div>
            <div class="outro-emblem">
              <svg viewBox="0 0 64 64" fill="none">
                <polygon points="32,4 58,18 58,46 32,60 6,46 6,18" stroke="{theme['accent']}" stroke-width="2.5" fill="rgba({theme['accent_rgb']},0.14)"/>
                <path d="M32 15 L46 32 L32 49 L18 32 Z" fill="{theme['accent']}"/>
              </svg>
            </div>
          </div>'''
    )

    phones_html = "".join(
        f'''<div class="contact-pill">
              <svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/></svg>
              <span dir="ltr">{p}</span>
            </div>'''
        for p in phones
    )

    # Particles deterministic layout
    particles_js = json.dumps([
        {
            "x": (i * 73) % 100,
            "y": (i * 41) % 100,
            "r": 2 + (i % 5) * 1.1,
            "sp": 3.0 + (i % 4) * 1.6,
            "ph": (i * 1.3) % 6.28,
            "op": 0.16 + (i % 4) * 0.09,
        }
        for i in range(28)
    ])

    scene_bounds_json = json.dumps(payload["scene_bounds"])
    headline_words_html = " ".join(
        f'<span class="word" data-wi="{idx}">{html.escape(word)}</span>'
        for idx, word in enumerate(payload["headline"].split())
    )

    enable_captions = bool(payload.get("enable_captions", False))
    show_watermark = bool(payload.get("show_watermark", False))
    scene_scripts = payload.get("scene_scripts") or []
    captions_json = json.dumps(scene_scripts, ensure_ascii=False)
    wm_logo = f'<img src="{logo_uri}"/>' if logo_uri else ""
    watermark_html = (
        f'<div class="wm-badge" id="wm-badge">{wm_logo}<span>{store_name}</span></div>'
        if show_watermark else ""
    )
    caption_html = '<div class="sub-caption" id="sub-caption"></div>' if enable_captions else ""
    layout = payload.get("template_layout", "corporate_showcase")
    bg_pattern = payload.get("bg_pattern", "grid")
    media_layout = payload.get("media_layout", "auto")
    img_scale = max(0.60, min(1.20, float(payload.get("img_scale", 1.0))))
    text_scale = max(0.75, min(1.25, float(payload.get("text_scale", 1.0))))
    element_gap = max(10, min(64, int(payload.get("element_gap", 24))))
    caption_margin = max(24, min(140, int(payload.get("caption_margin", 56))))
    layout_class = f"layout-{html.escape(layout)} pat-{html.escape(bg_pattern)} media-{html.escape(media_layout)}"
    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8"/>
<link rel="preconnect" href="https://fonts.googleapis.com"/>
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin/>
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800;900&family=Tajawal:wght@500;700;800&display=swap" rel="stylesheet"/>
<style>
  :root {{
    --w: {w}px;
    --h: {h}px;
    --s: {scale:.4f};
    --bg1: {theme['bg1']};
    --bg2: {theme['bg2']};
    --bg3: {theme['bg3']};
    --accent: {theme['accent']};
    --accent2: {theme['accent2']};
    --accent-rgb: {theme['accent_rgb']};
    --text: {theme['text']};
    --muted: {theme['muted']};
    --card-bg: {theme['card_bg']};
    --card-border: {theme['card_border']};
    --btn-text: {theme['btn_text']};
    --img-scale: {img_scale:.2f};
    --txt-scale: {text_scale:.2f};
    --el-gap: {element_gap}px;
    --cap-margin: {caption_margin}px;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: var(--w); height: var(--h);
    overflow: hidden;
    font-family: 'Cairo', 'Tajawal', 'Segoe UI', Tahoma, sans-serif;
    background: var(--bg1);
    color: var(--text);
    -webkit-font-smoothing: antialiased;
  }}
  #stage {{
    position: relative;
    width: var(--w); height: var(--h);
    overflow: hidden;
    background: radial-gradient(circle at 75% 18%, var(--bg3) 0%, var(--bg2) 48%, var(--bg1) 100%);
  }}
  /* Architectural background grid */
  .bg-grid {{
    position: absolute; inset: -10%;
    background-image:
      linear-gradient(to right, rgba(var(--accent-rgb), 0.06) 1px, transparent 1px),
      linear-gradient(to bottom, rgba(var(--accent-rgb), 0.06) 1px, transparent 1px);
    background-size: calc(64px * var(--s)) calc(64px * var(--s));
    mask-image: radial-gradient(circle at center, black 35%, transparent 85%);
    -webkit-mask-image: radial-gradient(circle at center, black 35%, transparent 85%);
  }}
  .orb {{
    position: absolute;
    border-radius: 50%;
    pointer-events: none;
  }}
  #orb1 {{
    width: calc(560px * var(--s)); height: calc(560px * var(--s));
    background: radial-gradient(circle, rgba(var(--accent-rgb), 0.24) 0%, rgba(var(--accent-rgb), 0.08) 38%, transparent 72%);
    top: -14%; left: -16%;
  }}
  #orb2 {{
    width: calc(500px * var(--s)); height: calc(500px * var(--s));
    background: radial-gradient(circle, rgba(var(--accent-rgb), 0.18) 0%, transparent 68%);
    bottom: -12%; right: -14%;
  }}
  .particles {{ position: absolute; inset: 0; pointer-events: none; }}
  .dot {{
    position: absolute; border-radius: 50%;
    background: var(--accent2);
    box-shadow: 0 0 12px rgba(var(--accent-rgb), 0.8);
  }}
  .beam {{
    position: absolute; top: -40%; left: -60%;
    width: 45%; height: 180%;
    background: linear-gradient(90deg, transparent, rgba(var(--accent-rgb), 0.09), transparent);
    transform: rotate(24deg);
    pointer-events: none;
  }}
  /* Top thin brand corner frame */
  .corner-line {{
    position: absolute; left: calc(32px * var(--s)); right: calc(32px * var(--s));
    height: 1px;
    background: linear-gradient(90deg, transparent, rgba(var(--accent-rgb), 0.55), transparent);
    pointer-events: none;
  }}
  .corner-line.top {{ top: calc(28px * var(--s)); }}
  .corner-line.bot {{ bottom: calc(42px * var(--s)); }}

  /* Scene wrapper */
  .scene {{
    position: absolute; inset: 0;
    display: flex; flex-direction: column;
    align-items: center; justify-content: center;
    padding: calc(70px * var(--s)) calc(46px * var(--s));
    text-align: center;
    opacity: 0;
    pointer-events: none;
    will-change: transform, opacity;
  }}

  /* Scene 0: Hero Intro */
  .badge-pill {{
    display: inline-flex; align-items: center; gap: calc(10px * var(--s));
    padding: calc(10px * var(--s)) calc(26px * var(--s));
    border-radius: 999px;
    background: rgba(var(--accent-rgb), 0.14);
    border: 1px solid rgba(var(--accent-rgb), 0.45);
    color: var(--accent2);
    font-size: calc(22px * var(--s));
    font-weight: 700;
    letter-spacing: 0.3px;
    margin-bottom: calc(28px * var(--s));
  }}
  .badge-dot {{
    width: calc(10px * var(--s)); height: calc(10px * var(--s));
    border-radius: 50%; background: var(--accent);
    box-shadow: 0 0 10px var(--accent);
  }}
  .logo-ring {{
    width: calc(150px * var(--s)); height: calc(150px * var(--s));
    border-radius: calc(36px * var(--s));
    background: rgba(255,255,255,0.04);
    border: 2px solid rgba(var(--accent-rgb), 0.55);
    box-shadow: 0 24px 60px rgba(0,0,0,0.45), 0 0 50px rgba(var(--accent-rgb), 0.22);
    display: grid; place-items: center;
    padding: calc(16px * var(--s));
    margin-bottom: calc(26px * var(--s));
    overflow: hidden;
  }}
  .logo-ring img {{ width: 100%; height: 100%; object-fit: contain; }}
  .logo-ring svg {{ width: 78%; height: 78%; }}
  .store-eyebrow {{
    font-size: calc(32px * var(--s));
    font-weight: 800;
    background: linear-gradient(135deg, var(--accent2), var(--accent));
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: calc(18px * var(--s));
  }}
  .hero-headline {{
    font-size: calc(56px * var(--s));
    font-weight: 900;
    line-height: 1.28;
    max-width: 96%;
    text-shadow: 0 8px 32px rgba(0,0,0,0.45);
  }}
  .hero-headline .word {{
    display: inline-block;
    margin: 0 calc(6px * var(--s));
  }}
  .divider-bar {{
    height: calc(5px * var(--s));
    width: calc(180px * var(--s));
    border-radius: 99px;
    background: linear-gradient(90deg, transparent, var(--accent), var(--accent2), transparent);
    margin: calc(28px * var(--s)) auto;
  }}
  .hero-sub {{
    font-size: calc(28px * var(--s));
    font-weight: 600;
    color: var(--muted);
    max-width: 92%;
    line-height: 1.5;
  }}
  .scene-bg-photo {{
    position: absolute; inset: 0; width: 100%; height: 100%;
    object-fit: cover; opacity: 0.22; filter: blur(4px);
    z-index: -1;
  }}

  /* Scene 1: Showcase Stage */
  .section-kicker {{
    font-size: calc(22px * var(--s));
    font-weight: 700;
    color: var(--accent);
    padding: calc(8px * var(--s)) calc(22px * var(--s));
    border-radius: 99px;
    background: rgba(var(--accent-rgb), 0.12);
    border: 1px solid rgba(var(--accent-rgb), 0.35);
    margin-bottom: calc(14px * var(--s));
  }}
  .scene-title {{
    font-size: calc(40px * var(--s));
    font-weight: 800;
    margin-bottom: calc(24px * var(--s));
    line-height: 1.3;
  }}
  .showcase-frame {{
    position: relative;
    width: 100%;
    max-width: calc(630px * var(--s));
    height: calc(540px * var(--s));
    border-radius: calc(30px * var(--s));
    padding: calc(12px * var(--s));
    background: linear-gradient(145deg, rgba(var(--accent-rgb), 0.45), rgba(255,255,255,0.06), rgba(var(--accent-rgb), 0.20));
    box-shadow: 0 36px 80px rgba(0,0,0,0.55), 0 0 60px rgba(var(--accent-rgb), 0.18);
    overflow: hidden;
  }}
  .showcase-inner {{
    position: relative;
    width: 100%; height: 100%;
    border-radius: calc(22px * var(--s));
    overflow: hidden;
    background: #111318;
    display: grid; place-items: center;
  }}
  .showcase-blur-bg {{
    position: absolute; inset: -10%; width: 120%; height: 120%;
    object-fit: cover; filter: blur(22px) brightness(0.45);
  }}
  .showcase-main-img {{
    position: relative; z-index: 2;
    max-width: 100%; max-height: 100%;
    object-fit: contain;
    border-radius: calc(14px * var(--s));
  }}
  .showcase-sheen {{
    position: absolute; inset: 0; z-index: 3; pointer-events: none;
    background: linear-gradient(115deg, transparent 35%, rgba(255,255,255,0.22) 50%, transparent 65%);
  }}
  .showcase-caption-bar {{
    margin-top: calc(24px * var(--s));
    font-size: calc(26px * var(--s));
    font-weight: 700;
    color: var(--text);
  }}
  /* Brands marquee */
  .marquee-wrap {{
    position: relative;
    width: calc({w}px);
    overflow: hidden;
    margin-top: calc(26px * var(--s));
    padding: calc(14px * var(--s)) 0;
    background: rgba(255,255,255,0.03);
    border-top: 1px solid rgba(var(--accent-rgb), 0.22);
    border-bottom: 1px solid rgba(var(--accent-rgb), 0.22);
    direction: ltr;
  }}
  .marquee-track {{
    display: flex; gap: calc(16px * var(--s));
    white-space: nowrap; width: max-content;
    will-change: transform;
  }}
  .brand-chip {{
    display: inline-flex; align-items: center; justify-content: center;
    padding: calc(9px * var(--s)) calc(24px * var(--s));
    border-radius: calc(14px * var(--s));
    background: rgba(var(--accent-rgb), 0.12);
    border: 1px solid rgba(var(--accent-rgb), 0.36);
    color: var(--accent2);
    font-size: calc(22px * var(--s));
    font-weight: 800;
    letter-spacing: 0.5px;
  }}

  /* Scene 2: Pillars Grid */
  .pillars-stack {{
    width: 100%;
    max-width: calc(610px * var(--s));
    display: flex; flex-direction: column;
    gap: calc(22px * var(--s));
    margin-top: calc(12px * var(--s));
  }}
  .pillar-card {{
    position: relative;
    display: flex; align-items: center; gap: calc(22px * var(--s));
    padding: calc(28px * var(--s)) calc(30px * var(--s));
    border-radius: calc(26px * var(--s));
    background: var(--card-bg);
    border: 1px solid var(--card-border);
    box-shadow: 0 20px 50px rgba(0,0,0,0.40);
    text-align: right;
    overflow: hidden;
  }}
  .pillar-card::before {{
    content: "";
    position: absolute; right: 0; top: 18%; bottom: 18%;
    width: calc(6px * var(--s));
    border-radius: 99px;
    background: linear-gradient(180deg, var(--accent2), var(--accent));
  }}
  .pillar-icon {{
    flex-shrink: 0;
    width: calc(74px * var(--s)); height: calc(74px * var(--s));
    border-radius: calc(20px * var(--s));
    background: linear-gradient(135deg, rgba(var(--accent-rgb), 0.24), rgba(var(--accent-rgb), 0.08));
    border: 1px solid rgba(var(--accent-rgb), 0.45);
    color: var(--accent2);
    display: grid; place-items: center;
    padding: calc(16px * var(--s));
  }}
  .pillar-icon svg {{ width: 100%; height: 100%; }}
  .pillar-title {{
    font-size: calc(34px * var(--s));
    font-weight: 800;
    color: var(--text);
    line-height: 1.25;
  }}
  .pillar-desc {{
    font-size: calc(22px * var(--s));
    color: var(--muted);
    margin-top: calc(4px * var(--s));
  }}
  .pillar-shine {{
    position: absolute; inset: 0; pointer-events: none;
    background: linear-gradient(110deg, transparent 35%, rgba(255,255,255,0.16) 50%, transparent 65%);
  }}

  /* Scene 3: Location Card */
  .loc-card {{
    width: 100%;
    max-width: calc(610px * var(--s));
    border-radius: calc(32px * var(--s));
    background: var(--card-bg);
    border: 1.5px solid var(--card-border);
    box-shadow: 0 30px 70px rgba(0,0,0,0.48);
    padding: calc(42px * var(--s)) calc(34px * var(--s));
    display: flex; flex-direction: column; align-items: center; gap: calc(20px * var(--s));
  }}
  .map-pin-stage {{
    position: relative;
    width: calc(140px * var(--s)); height: calc(140px * var(--s));
    display: grid; place-items: center;
  }}
  .radar-ring {{
    position: absolute; inset: 0;
    border-radius: 50%;
    border: 2px solid var(--accent);
    opacity: 0;
  }}
  .pin-circle {{
    width: calc(92px * var(--s)); height: calc(92px * var(--s));
    border-radius: 50%;
    background: linear-gradient(135deg, var(--accent2), var(--accent));
    color: var(--btn-text);
    display: grid; place-items: center;
    box-shadow: 0 12px 32px rgba(var(--accent-rgb), 0.45);
  }}
  .pin-circle svg {{ width: calc(46px * var(--s)); height: calc(46px * var(--s)); }}
  .loc-photo {{
    width: 100%; height: calc(260px * var(--s));
    border-radius: calc(20px * var(--s));
    object-fit: cover;
    border: 1px solid rgba(var(--accent-rgb), 0.35);
  }}
  .loc-address {{
    font-size: calc(36px * var(--s));
    font-weight: 800;
    line-height: 1.4;
    color: var(--text);
  }}
  .service-badge {{
    padding: calc(12px * var(--s)) calc(26px * var(--s));
    border-radius: 99px;
    background: rgba(var(--accent-rgb), 0.14);
    border: 1px solid rgba(var(--accent-rgb), 0.40);
    color: var(--accent2);
    font-size: calc(23px * var(--s));
    font-weight: 700;
  }}

  /* Scene 4: Outro */
  .outro-logo-wrap {{
    position: relative;
    width: calc(190px * var(--s)); height: calc(190px * var(--s));
    display: grid; place-items: center;
    margin-bottom: calc(26px * var(--s));
  }}
  .outro-logo-wrap img {{
    position: relative; z-index: 2;
    max-width: 100%; max-height: 100%;
    object-fit: contain;
    border-radius: calc(28px * var(--s));
    border: 2px solid rgba(var(--accent-rgb), 0.55);
    padding: calc(12px * var(--s));
    background: rgba(255,255,255,0.05);
  }}
  .outro-emblem {{
    position: relative; z-index: 2;
    width: calc(150px * var(--s)); height: calc(150px * var(--s));
  }}
  .outro-emblem svg {{ width: 100%; height: 100%; }}
  .halo {{
    position: absolute; inset: -16%;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(var(--accent-rgb), 0.36), transparent 68%);
  }}
  .outro-store {{
    font-size: calc(48px * var(--s));
    font-weight: 900;
    background: linear-gradient(135deg, #ffffff 10%, var(--accent2) 55%, var(--accent) 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: calc(14px * var(--s));
  }}
  .outro-addr {{
    font-size: calc(25px * var(--s));
    color: var(--muted);
    font-weight: 600;
    margin-bottom: calc(28px * var(--s));
  }}
  .contacts-col {{
    display: flex; flex-direction: column; gap: calc(14px * var(--s));
    width: 100%; max-width: calc(500px * var(--s));
    margin-bottom: calc(30px * var(--s));
  }}
  .contact-pill {{
    display: flex; align-items: center; justify-content: center; gap: calc(14px * var(--s));
    padding: calc(15px * var(--s)) calc(26px * var(--s));
    border-radius: calc(20px * var(--s));
    background: var(--card-bg);
    border: 1px solid var(--card-border);
    font-size: calc(30px * var(--s));
    font-weight: 800;
    color: var(--text);
  }}
  .contact-pill svg {{ color: #25d366; width: calc(28px * var(--s)); height: calc(28px * var(--s)); }}
  .web-pill {{
    font-size: calc(24px * var(--s));
    color: var(--accent2);
    font-weight: 700;
    letter-spacing: 0.6px;
    margin-bottom: calc(26px * var(--s));
  }}
  .cta-btn {{
    position: relative; overflow: hidden;
    padding: calc(18px * var(--s)) calc(62px * var(--s));
    border-radius: 999px;
    background: linear-gradient(135deg, var(--accent2), var(--accent));
    color: var(--btn-text);
    font-size: calc(34px * var(--s));
    font-weight: 900;
    box-shadow: 0 18px 46px rgba(var(--accent-rgb), 0.42);
  }}
  .cta-shine {{
    position: absolute; inset: 0;
    background: linear-gradient(110deg, transparent 35%, rgba(255,255,255,0.55) 50%, transparent 65%);
  }}

  /* Bottom cinematic flash & progress */
  /* Template: flash_sale (high-energy retail & discounts) */
  .layout-flash_sale .bg-grid {{
    background-image: repeating-linear-gradient(-45deg, rgba(var(--accent-rgb),0.06) 0, rgba(var(--accent-rgb),0.06) 2px, transparent 2px, transparent 36px);
  }}
  .layout-flash_sale .badge-pill {{
    background: linear-gradient(135deg, var(--accent2), var(--accent));
    color: var(--btn-text);
    border: none;
    transform: rotate(-2deg);
    box-shadow: 0 12px 34px rgba(var(--accent-rgb), 0.45);
    font-size: calc(26px * var(--s));
    padding: calc(12px * var(--s)) calc(32px * var(--s));
  }}
  .layout-flash_sale .badge-dot {{ background: var(--btn-text); box-shadow: none; }}
  .layout-flash_sale .showcase-frame {{
    border-radius: calc(22px * var(--s));
    box-shadow: 0 0 0 3px rgba(var(--accent-rgb),0.65), 0 34px 90px rgba(var(--accent-rgb),0.28);
  }}
  .layout-flash_sale .hero-headline {{
    letter-spacing: -0.5px;
    font-size: calc(62px * var(--s));
  }}

  /* Template: editorial_grid (luxury restaurants, cafes, fashion & beauty) */
  .layout-editorial_grid .bg-grid {{
    background-image: radial-gradient(rgba(var(--accent-rgb),0.12) 1px, transparent 1px);
    background-size: calc(38px * var(--s)) calc(38px * var(--s));
  }}
  .layout-editorial_grid .showcase-frame {{
    border-radius: calc(280px * var(--s)) calc(280px * var(--s)) calc(28px * var(--s)) calc(28px * var(--s));
    padding: calc(14px * var(--s));
    max-width: calc(560px * var(--s));
    height: calc(580px * var(--s));
  }}
  .layout-editorial_grid .showcase-inner {{
    border-radius: calc(266px * var(--s)) calc(266px * var(--s)) calc(20px * var(--s)) calc(20px * var(--s));
  }}
  .layout-editorial_grid .logo-ring {{
    border-radius: 50%;
  }}
  .layout-editorial_grid .corner-line {{
    background: linear-gradient(90deg, transparent, rgba(var(--accent-rgb),0.75), transparent);
    height: 2px;
  }}

  /* Extended 8 background patterns & 10 layout archetypes */
  .pat-diagonal .bg-grid {{
    background-image: repeating-linear-gradient(-45deg, rgba(var(--accent-rgb), 0.08) 0 2px, transparent 2px calc(38px * var(--s)));
    background-size: auto;
  }}
  .pat-rings .bg-grid {{
    background-image: repeating-radial-gradient(circle at 50% 44%, rgba(var(--accent-rgb), 0.11) 0 2px, transparent 2px calc(74px * var(--s)));
    background-size: auto;
  }}
  .pat-bokeh .bg-grid {{
    background-image:
      radial-gradient(circle at 18% 24%, rgba(var(--accent-rgb), 0.22) 0, transparent 28%),
      radial-gradient(circle at 82% 72%, rgba(var(--accent-rgb), 0.18) 0, transparent 30%),
      radial-gradient(circle at 60% 35%, rgba(var(--accent-rgb), 0.10) 0, transparent 25%);
    background-size: auto;
  }}
  .pat-dots .bg-grid {{
    background-image: radial-gradient(rgba(var(--accent-rgb), 0.22) 2px, transparent 2px);
    background-size: calc(36px * var(--s)) calc(36px * var(--s));
  }}
  .pat-frame .bg-grid {{
    background-image: none;
    inset: calc(28px * var(--s));
    border: calc(3px * var(--s)) solid rgba(var(--accent-rgb), 0.42);
    border-radius: calc(20px * var(--s));
    mask-image: none; -webkit-mask-image: none;
  }}
  .pat-beams .bg-grid {{
    background-image: repeating-linear-gradient(112deg, transparent 0 calc(110px * var(--s)), rgba(var(--accent-rgb), 0.08) calc(110px * var(--s)) calc(170px * var(--s)));
    background-size: auto;
  }}
  .pat-clean .bg-grid {{ background-image: none; }}

  .layout-split_hero .scene-inner {{
    gap: calc(var(--el-gap) * var(--s));
    justify-content: space-between;
  }}
  .layout-spotlight_circle .media-frame,
  .layout-spotlight_circle .logo-ring {{
    border-radius: 999px !important;
    box-shadow: 0 0 0 calc(8px * var(--s)) rgba(var(--accent-rgb), 0.18), 0 18px 44px rgba(0,0,0,0.45);
  }}
  .layout-diagonal_stripe::before {{
    content: ""; position: absolute; top: 0; left: 0; right: 0; height: calc(110px * var(--s));
    background: linear-gradient(135deg, rgba(var(--accent-rgb), 0.34), transparent);
    clip-path: polygon(0 0, 100% 0, 100% 45%, 0 100%);
    z-index: 2; pointer-events: none;
  }}
  .layout-glass_stack .pillar-card,
  .layout-glass_stack .media-frame {{
    backdrop-filter: blur(16px);
    box-shadow: 0 14px 36px rgba(0,0,0,0.35), inset 0 1px 0 rgba(255,255,255,0.18);
  }}
  .layout-minimal_frame {{
    box-shadow: inset 0 0 0 calc(26px * var(--s)) var(--bg1), inset 0 0 0 calc(28px * var(--s)) rgba(var(--accent-rgb), 0.45);
  }}
  .layout-sidebar_accent::before {{
    content: ""; position: absolute; top: 0; bottom: 0; right: 0; width: calc(22px * var(--s));
    background: linear-gradient(180deg, var(--accent), var(--accent2));
    z-index: 4; pointer-events: none;
  }}
  .layout-magazine_banner::before {{
    content: ""; position: absolute; top: 0; left: 0; right: 0; height: calc(74px * var(--s));
    background: linear-gradient(90deg, var(--accent), var(--accent2));
    opacity: 0.92; z-index: 2; pointer-events: none;
  }}
  .scene .headline, .scene h1 {{ font-size: calc(1em * var(--txt-scale)); }}
  .media-frame {{ transform: scale(var(--img-scale)); transform-origin: center center; }}
  .scene-inner {{ gap: calc(var(--el-gap) * var(--s)); }}
  .media-text_top .showcase-wrap, .media-text_top .media-frame {{ order: 2; }}
  .media-text_top .scene-sub, .media-text_top .brands-wrap {{ order: 1; }}
  .media-minimal_text .media-frame {{ display: none !important; }}

  /* Live Subtitle Caption Bar & Corner Watermark */
  .wm-badge {{
    position: absolute; top: calc(44px * var(--s)); right: calc(34px * var(--s));
    display: inline-flex; align-items: center; gap: calc(8px * var(--s));
    padding: calc(7px * var(--s)) calc(16px * var(--s));
    border-radius: 999px;
    background: rgba(10, 12, 18, 0.56);
    border: 1px solid rgba(var(--accent-rgb), 0.36);
    color: var(--text);
    font-size: calc(18px * var(--s));
    font-weight: 700;
    z-index: 35;
  }}
  .wm-badge img {{ width: calc(22px * var(--s)); height: calc(22px * var(--s)); border-radius: 6px; object-fit: contain; }}
  .sub-caption {{
    position: absolute;
    left: calc(36px * var(--s)); right: calc(36px * var(--s));
    bottom: calc(var(--cap-margin) * var(--s));
    padding: calc(12px * var(--s)) calc(20px * var(--s));
    border-radius: calc(16px * var(--s));
    background: rgba(8, 10, 16, 0.72);
    border: 1px solid rgba(var(--accent-rgb), 0.32);
    color: #fff;
    font-size: calc(22px * var(--s));
    font-weight: 700;
    text-align: center;
    line-height: 1.45;
    z-index: 36;
    opacity: 0;
  }}

  #flash {{
    position: absolute; inset: 0;
    background: radial-gradient(circle, rgba(var(--accent-rgb), 0.38), transparent 70%);
    opacity: 0; pointer-events: none; z-index: 40;
  }}
  .progress-rail {{
    position: absolute; bottom: 0; left: 0; right: 0;
    height: calc(7px * var(--s));
    background: rgba(255,255,255,0.08);
    z-index: 50;
  }}
  #progress-fill {{
    height: 100%; width: 0%;
    background: linear-gradient(90deg, var(--accent), var(--accent2));
    box-shadow: 0 0 14px var(--accent);
  }}
</style>
</head>
<body>
<div id="stage" class="{layout_class}">
  <div class="bg-grid" id="bg-grid"></div>
  <div class="orb" id="orb1"></div>
  <div class="orb" id="orb2"></div>
  <div class="beam" id="beam"></div>
  <div class="particles" id="particles"></div>
  <div class="corner-line top"></div>
  <div class="corner-line bot"></div>

  <!-- Scene 0: Hero Intro -->
  <section class="scene" id="scene-0">
    {f'<img class="scene-bg-photo" src="{s0_img}" />' if s0_img else ''}
    {logo_block_intro}
    <div class="badge-pill" id="s0-badge"><span class="badge-dot"></span>{badge_text}</div>
    <div class="store-eyebrow" id="s0-store">{store_name}</div>
    <h1 class="hero-headline" id="s0-head">{headline_words_html}</h1>
    <div class="divider-bar" id="s0-div"></div>
    <div class="hero-sub" id="s0-sub">{sub_headline}</div>
  </section>

  <!-- Scene 1: Showcase Stage -->
  <section class="scene" id="scene-1">
    <div class="section-kicker" id="s1-kick">تشكيلة متكاملة</div>
    <h2 class="scene-title" id="s1-title">{store_name}</h2>
    <div class="showcase-frame" id="s1-frame">
      <div class="showcase-inner">
        {f'<img class="showcase-blur-bg" src="{s1_img}"/><img class="showcase-main-img" id="s1-img" src="{s1_img}"/>'
         if s1_img else f'<div style="padding:32px;font-size:calc(34px*var(--s));font-weight:800;color:var(--accent2);">{headline}</div>'}
        <div class="showcase-sheen" id="s1-sheen"></div>
      </div>
    </div>
    <div class="showcase-caption-bar" id="s1-cap">{showcase_caption}</div>
    {f'<div class="marquee-wrap"><div class="marquee-track" id="s1-marquee">{brands_track}</div></div>' if brands_track else ''}
  </section>

  <!-- Scene 2: Commercial Pillars -->
  <section class="scene" id="scene-2">
    {f'<img class="scene-bg-photo" src="{s2_img}" />' if s2_img else ''}
    <div class="section-kicker" id="s2-kick">لماذا تختارنا؟</div>
    <h2 class="scene-title" id="s2-title">{pillars_title}</h2>
    <div class="pillars-stack">{pillars_html}</div>
  </section>

  <!-- Scene 3: Location / Trust -->
  <section class="scene" id="scene-3">
    <div class="section-kicker" id="s3-kick">موقعنا والخدمة</div>
    <div class="loc-card" id="s3-card">
      {f'<img class="loc-photo" src="{s3_img}" />' if s3_img else '''
      <div class="map-pin-stage">
        <div class="radar-ring" id="r1"></div>
        <div class="radar-ring" id="r2"></div>
        <div class="pin-circle">
          <svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 2C8.1 2 5 5.1 5 9c0 5.2 7 13 7 13s7-7.8 7-13c0-3.9-3.1-7-7-7zm0 9.5A2.5 2.5 0 1 1 12 6.5a2.5 2.5 0 0 1 0 5z"/></svg>
        </div>
      </div>'''}
      <div class="loc-address">{address or store_name}</div>
      <div class="service-badge">{service_tag}</div>
    </div>
  </section>

  <!-- Scene 4: Brand Outro -->
  <section class="scene" id="scene-4">
    {logo_block_outro}
    <div class="outro-store" id="s4-store">{store_name}</div>
    {f'<div class="outro-addr" id="s4-addr">{address}</div>' if address else ''}
    <div class="contacts-col" id="s4-contacts">{phones_html}</div>
    {f'<div class="web-pill" id="s4-web" dir="ltr">{website}</div>' if website else ''}
    <div class="cta-btn" id="s4-cta">{cta}<div class="cta-shine" id="s4-cta-shine"></div></div>
  </section>

  {watermark_html}
  {caption_html}
  <div id="flash"></div>
  <div class="progress-rail"><div id="progress-fill"></div></div>
</div>

<script>
const SCENES = {scene_bounds_json};
const SCRIPTS = {captions_json};
const TOTAL = SCENES[SCENES.length - 1].end;
const PARTICLES = {particles_js};

const pBox = document.getElementById('particles');
const pEls = PARTICLES.map(p => {{
  const el = document.createElement('div');
  el.className = 'dot';
  el.style.width = p.r + 'px';
  el.style.height = p.r + 'px';
  el.style.opacity = p.op;
  pBox.appendChild(el);
  return el;
}});

function clamp(v, a=0, b=1) {{ return Math.max(a, Math.min(b, v)); }}
function easeOut(t) {{ t = clamp(t); return 1 - Math.pow(1 - t, 3); }}
function easeBack(t) {{
  t = clamp(t);
  const c1 = 1.70158, c3 = c1 + 1;
  return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2);
}}

window.__seek = function(t) {{
  t = clamp(t, 0, TOTAL);
  // Global progress
  document.getElementById('progress-fill').style.width = (t / TOTAL * 100).toFixed(3) + '%';

  // Background ambient drift
  document.getElementById('bg-grid').style.transform = `translate3d(${{Math.sin(t*0.25)*18}}px, ${{(t*14)%64}}px, 0)`;
  document.getElementById('orb1').style.transform = `translate3d(${{Math.sin(t*0.55)*55}}px, ${{Math.cos(t*0.42)*45}}px, 0)`;
  document.getElementById('orb2').style.transform = `translate3d(${{Math.cos(t*0.48)*-50}}px, ${{Math.sin(t*0.38)*-40}}px, 0)`;
  const beamPos = ((t * 28) % 240) - 60;
  document.getElementById('beam').style.left = beamPos + '%';

  // Floating particles
  pEls.forEach((el, i) => {{
    const p = PARTICLES[i];
    const py = (p.y - t * p.sp) % 100;
    const ny = py < 0 ? py + 100 : py;
    const nx = p.x + Math.sin(t * 0.9 + p.ph) * 2.5;
    el.style.left = nx + '%';
    el.style.top = ny + '%';
  }});

  // Active scene opacity + transition flash
  const fadeDur = 0.42;
  let flashOp = 0;
  SCENES.forEach((sc, idx) => {{
    const el = document.getElementById('scene-' + idx);
    if (!el) return;
    let op = 0;
    let scScale = 1.0;
    if (t >= sc.start - 0.05 && t <= sc.end + fadeDur) {{
      const fi = easeOut((t - sc.start) / fadeDur);
      const fo = idx === SCENES.length - 1 ? 1.0 : easeOut((sc.end + fadeDur - t) / fadeDur);
      op = Math.min(fi, fo);
      scScale = 1.04 - 0.04 * fi;
      if (idx > 0 && Math.abs(t - sc.start) < 0.25) {{
        flashOp = Math.max(flashOp, (1 - Math.abs(t - sc.start) / 0.25) * 0.55);
      }}
    }}
    el.style.opacity = op.toFixed(4);
    el.style.transform = `scale(${{scScale.toFixed(4)}})`;

    const lt = Math.max(0, t - sc.start);
    const lp = clamp(lt / Math.max(0.1, sc.duration));

    // Scene-specific choreography
    if (idx === 0) {{
      const logo = document.getElementById('s0-logo');
      if (logo) {{
        const e = easeBack(lt / 0.65);
        logo.style.transform = `scale(${{(0.6 + 0.4 * e).toFixed(3)}}) translateY(${{((1 - easeOut(lt/0.55))*24).toFixed(1)}}px)`;
        logo.style.opacity = easeOut(lt / 0.4).toFixed(3);
      }}
      const badge = document.getElementById('s0-badge');
      badge.style.transform = `translateY(${{((1 - easeOut((lt-0.18)/0.45))*20).toFixed(1)}}px)`;
      badge.style.opacity = easeOut((lt - 0.18) / 0.4).toFixed(3);

      const st = document.getElementById('s0-store');
      st.style.transform = `translateY(${{((1 - easeOut((lt-0.30)/0.45))*22).toFixed(1)}}px)`;
      st.style.opacity = easeOut((lt - 0.30) / 0.4).toFixed(3);

      document.querySelectorAll('#s0-head .word').forEach((wEl, wi) => {{
        const we = easeOut((lt - 0.42 - wi * 0.14) / 0.45);
        wEl.style.opacity = we.toFixed(3);
        wEl.style.transform = `translateY(${{((1 - we) * 26).toFixed(1)}}px)`;
      }});

      const dv = document.getElementById('s0-div');
      dv.style.transform = `scaleX(${{easeOut((lt - 0.85) / 0.55).toFixed(3)}})`;
      const sb = document.getElementById('s0-sub');
      sb.style.opacity = easeOut((lt - 1.05) / 0.5).toFixed(3);
      sb.style.transform = `translateY(${{((1 - easeOut((lt-1.05)/0.5))*16).toFixed(1)}}px)`;
    }}

    if (idx === 1) {{
      const k = document.getElementById('s1-kick');
      const ti = document.getElementById('s1-title');
      const fr = document.getElementById('s1-frame');
      const im = document.getElementById('s1-img');
      const sh = document.getElementById('s1-sheen');
      const cp = document.getElementById('s1-cap');
      const mq = document.getElementById('s1-marquee');

      k.style.opacity = easeOut(lt / 0.4).toFixed(3);
      ti.style.opacity = easeOut((lt - 0.1) / 0.45).toFixed(3);
      const fe = easeBack((lt - 0.15) / 0.75);
      fr.style.opacity = easeOut((lt - 0.15) / 0.45).toFixed(3);
      fr.style.transform = `perspective(1000px) rotateY(${{((1 - easeOut((lt-0.15)/0.8)) * 10).toFixed(2)}}deg) scale(${{(0.88 + 0.12 * fe).toFixed(3)}})`;
      if (im) {{
        const zoom = 1.0 + lp * 0.08;
        im.style.transform = `scale(${{zoom.toFixed(4)}})`;
      }}
      const sheenX = ((lt * 0.85) % 2.4 - 0.7) * 100;
      sh.style.transform = `translateX(${{sheenX.toFixed(1)}}%)`;
      cp.style.opacity = easeOut((lt - 0.55) / 0.45).toFixed(3);
      cp.style.transform = `translateY(${{((1 - easeOut((lt-0.55)/0.45))*18).toFixed(1)}}px)`;
      if (mq) {{
        mq.style.transform = `translateX(${{(-(lt * 85) % 900).toFixed(1)}}px)`;
      }}
    }}

    if (idx === 2) {{
      document.getElementById('s2-kick').style.opacity = easeOut(lt / 0.4).toFixed(3);
      document.getElementById('s2-title').style.opacity = easeOut((lt - 0.1) / 0.45).toFixed(3);
      for (let i = 0; i < 3; i++) {{
        const card = document.getElementById('pillar-' + i);
        const shine = document.getElementById('pillar-shine-' + i);
        if (!card) continue;
        const ce = easeBack((lt - 0.25 - i * 0.28) / 0.65);
        const co = easeOut((lt - 0.25 - i * 0.28) / 0.35);
        const dir = i % 2 === 0 ? 1 : -1;
        card.style.opacity = co.toFixed(3);
        card.style.transform = `translateX(${{((1 - ce) * 90 * dir).toFixed(1)}}px)`;
        if (shine) {{
          const sx = (((lt - 0.6 - i * 0.4) * 1.1) % 2.5 - 0.75) * 100;
          shine.style.transform = `translateX(${{sx.toFixed(1)}}%)`;
        }}
      }}
    }}

    if (idx === 3) {{
      document.getElementById('s3-kick').style.opacity = easeOut(lt / 0.4).toFixed(3);
      const card = document.getElementById('s3-card');
      const ce = easeBack((lt - 0.15) / 0.7);
      card.style.opacity = easeOut((lt - 0.15) / 0.4).toFixed(3);
      card.style.transform = `scale(${{(0.86 + 0.14 * ce).toFixed(3)}}) translateY(${{((1 - easeOut((lt-0.15)/0.6))*28).toFixed(1)}}px)`;
      const r1 = document.getElementById('r1');
      const r2 = document.getElementById('r2');
      if (r1 && r2) {{
        const p1 = (lt * 0.75) % 1;
        const p2 = (lt * 0.75 + 0.5) % 1;
        r1.style.transform = `scale(${{(0.6 + p1 * 1.05).toFixed(3)}})`;
        r1.style.opacity = ((1 - p1) * 0.75).toFixed(3);
        r2.style.transform = `scale(${{(0.6 + p2 * 1.05).toFixed(3)}})`;
        r2.style.opacity = ((1 - p2) * 0.75).toFixed(3);
      }}
    }}

    if (idx === 4) {{
      const l = document.getElementById('s4-logo');
      const h = document.getElementById('s4-halo');
      const st = document.getElementById('s4-store');
      const ad = document.getElementById('s4-addr');
      const ct = document.getElementById('s4-contacts');
      const wb = document.getElementById('s4-web');
      const btn = document.getElementById('s4-cta');
      const sh = document.getElementById('s4-cta-shine');

      if (l) {{
        const le = easeBack(lt / 0.7);
        l.style.transform = `scale(${{(0.6 + 0.4 * le).toFixed(3)}})`;
        l.style.opacity = easeOut(lt / 0.4).toFixed(3);
      }}
      if (h) {{
        h.style.transform = `scale(${{(0.95 + Math.sin(t * 3.0) * 0.14).toFixed(3)}})`;
      }}
      st.style.opacity = easeOut((lt - 0.25) / 0.45).toFixed(3);
      if (ad) ad.style.opacity = easeOut((lt - 0.45) / 0.45).toFixed(3);
      ct.style.opacity = easeOut((lt - 0.65) / 0.45).toFixed(3);
      ct.style.transform = `translateY(${{((1 - easeOut((lt-0.65)/0.5))*20).toFixed(1)}}px)`;
      if (wb) wb.style.opacity = easeOut((lt - 0.85) / 0.4).toFixed(3);
      const pulse = lt > 1.0 ? 1.0 + Math.sin(t * 5.0) * 0.045 : easeBack((lt - 0.9) / 0.55);
      btn.style.opacity = easeOut((lt - 0.9) / 0.35).toFixed(3);
      btn.style.transform = `scale(${{pulse.toFixed(4)}})`;
      sh.style.transform = `translateX(${{(((lt * 1.1) % 2.4 - 0.7) * 100).toFixed(1)}}%)`;
    }}
  }});

  document.getElementById('flash').style.opacity = flashOp.toFixed(3);
  const subEl = document.getElementById('sub-caption');
  if (subEl && SCRIPTS.length) {{
    let activeIdx = 0;
    for (let i = 0; i < SCENES.length; i++) {{
      if (t >= SCENES[i].start && t <= SCENES[i].end) {{ activeIdx = i; break; }}
    }}
    const sc = SCENES[activeIdx];
    const txt = SCRIPTS[activeIdx] || '';
    const lt = Math.max(0, t - sc.start);
    const rem = Math.max(0, sc.end - t);
    const sop = txt ? Math.min(easeOut(lt / 0.35), easeOut(rem / 0.30)) : 0;
    subEl.textContent = txt;
    subEl.style.opacity = sop.toFixed(3);
    subEl.style.transform = `translateY(${{((1 - easeOut(lt/0.35))*12).toFixed(1)}}px)`;
  }}
}};

window.__seek(0);
</script>
</body>
</html>"""


def build_preview_html(
    store_name: str,
    headline: str,
    sub_headline: str,
    badge_text: str = "وجهتكم الأولى للتسوق",
    showcase_caption: str = "تشكيلة متكاملة من أحدث الموديلات العالمية",
    pillars_title: str = "مزايا وخيارات دفع مرنة",
    pillars: list[dict] | None = None,
    brands: list[str] | None = None,
    address: str = "",
    service_tag: str = "توصيل سريع • ضمان حقيقي • خدمة فورية",
    phones: list[str] | None = None,
    website: str = "",
    cta: str = "اطلب الآن",
    aspect: str = "9:16",
    theme_name: str = "luxury_noir_gold",
    template_layout: str = "corporate_showcase",
    bg_pattern: str = "grid",
    media_layout: str = "auto",
    img_scale: float = 1.0,
    text_scale: float = 1.0,
    element_gap: int = 24,
    caption_margin: int = 56,
    auto_brand_color: bool = False,
    enable_captions: bool = True,
    show_watermark: bool = True,
    scene_scripts: list[str] | None = None,
    showcase_bytes: bytes | None = None,
    scene_images: dict[int, bytes] | None = None,
    logo_bytes: bytes | None = None,
) -> str:
    """Build an auto-looping live animated HTML5 preview (0.3s, zero FFmpeg wait)."""
    from generators.design_engine import resolve_palette_css
    w, h = VIDEO_DIMENSIONS.get(aspect, (720, 1280))
    theme = (
        extract_brand_theme(logo_bytes, theme_name)
        if auto_brand_color and logo_bytes
        else resolve_palette_css(theme_name)
    )
    scene_uris = {str(k): _bytes_to_data_uri(b, max_dim=800) for k, b in (scene_images or {}).items() if b}
    bounds = [
        {"index": i, "start": i * 3.5, "end": (i + 1) * 3.5, "duration": 3.5}
        for i in range(5)
    ]
    payload = {
        "width": w,
        "height": h,
        "theme": theme,
        "template_layout": template_layout,
        "bg_pattern": bg_pattern,
        "media_layout": media_layout,
        "img_scale": img_scale,
        "text_scale": text_scale,
        "element_gap": element_gap,
        "caption_margin": caption_margin,
        "enable_captions": enable_captions,
        "show_watermark": show_watermark,
        "scene_scripts": scene_scripts or [],
        "store_name": store_name.strip() or "متجرنا",
        "headline": headline.strip() or "أحدث الأجهزة والمنتجات",
        "sub_headline": sub_headline.strip() or "جودة عالية وأسعار منافسة",
        "badge_text": badge_text,
        "showcase_caption": showcase_caption,
        "pillars_title": pillars_title,
        "pillars": pillars or [],
        "brands": brands or [],
        "address": address,
        "service_tag": service_tag,
        "phones": phones or [],
        "website": website,
        "cta": cta,
        "logo_uri": _bytes_to_data_uri(logo_bytes, max_dim=400),
        "showcase_uri": _bytes_to_data_uri(showcase_bytes, max_dim=800),
        "scene_uris": scene_uris,
        "scene_bounds": bounds,
    }
    html_str = _build_ad_html(payload)
    autoplay_js = """
<script>
(function(){
  const start = performance.now();
  const loopMs = (SCENES[SCENES.length-1].end) * 1000;
  function tick(now){
    const elapsed = ((now - start) % loopMs) / 1000;
    window.__seek(elapsed);
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
})();
</script>
</body>"""
    return html_str.replace("</body>", autoplay_js)


def render_studio_html_video(
    output_dir: str,
    master_audio_path: str,
    scene_bounds: list[dict],
    store_name: str,
    headline: str,
    sub_headline: str,
    badge_text: str = "وجهتكم الأولى للتسوق",
    showcase_caption: str = "تشكيلة متكاملة من أحدث الموديلات العالمية",
    pillars_title: str = "مزايا وخيارات دفع مرنة",
    pillars: list[dict] | None = None,
    brands: list[str] | None = None,
    address: str = "",
    service_tag: str = "توصيل سريع • ضمان حقيقي • خدمة فورية",
    phones: list[str] | None = None,
    website: str = "",
    cta: str = "اطلب الآن",
    aspect: str = "9:16",
    theme_name: str = "luxury_noir_gold",
    template_layout: str = "corporate_showcase",
    bg_pattern: str = "grid",
    media_layout: str = "auto",
    img_scale: float = 1.0,
    text_scale: float = 1.0,
    element_gap: int = 24,
    caption_margin: int = 56,
    auto_brand_color: bool = False,
    enable_captions: bool = True,
    show_watermark: bool = True,
    scene_scripts: list[str] | None = None,
    showcase_bytes: bytes | None = None,
    scene_images: dict[int, bytes] | None = None,
    logo_bytes: bytes | None = None,
    fps: int = 0,
    on_progress=None,
) -> dict:
    """Render an agency-grade HTML5/CSS3/SVG commercial MP4 using headless Chrome/Edge + FFmpeg."""
    from generators.design_engine import resolve_palette_css
    if not fps or fps <= 0:
        fps = int(os.environ.get("RENDER_FPS", "15"))
    os.makedirs(output_dir, exist_ok=True)
    w, h = VIDEO_DIMENSIONS.get(aspect, (720, 1280))
    theme = (
        extract_brand_theme(logo_bytes, theme_name)
        if auto_brand_color and logo_bytes
        else resolve_palette_css(theme_name)
    )

    scene_uris = {}
    if scene_images:
        for k, b in scene_images.items():
            if b:
                scene_uris[str(k)] = _bytes_to_data_uri(b, max_dim=1080)

    payload = {
        "width": w,
        "height": h,
        "theme": theme,
        "template_layout": template_layout,
        "bg_pattern": bg_pattern,
        "media_layout": media_layout,
        "img_scale": img_scale,
        "text_scale": text_scale,
        "element_gap": element_gap,
        "caption_margin": caption_margin,
        "enable_captions": enable_captions,
        "show_watermark": show_watermark,
        "scene_scripts": scene_scripts or [],
        "store_name": store_name.strip() or "متجرنا",
        "headline": headline.strip() or "أحدث الأجهزة والمنتجات",
        "sub_headline": sub_headline.strip() or "جودة عالية وأسعار منافسة",
        "badge_text": badge_text,
        "showcase_caption": showcase_caption,
        "pillars_title": pillars_title,
        "pillars": pillars or [
            {"title": "البيع بالنقد", "desc": "أسعار منافسة وعروض مستمرة"},
            {"title": "البيع بالأقساط", "desc": "دفعات ميسّرة تناسب الجميع"},
            {"title": "البيع بالجملة", "desc": "تجهيز خاص للمحال والتجار"},
        ],
        "brands": brands or ["iPhone", "Samsung", "LG", "TCL", "GREE", "Toshiba", "Midea", "Xiaomi"],
        "address": address,
        "service_tag": service_tag,
        "phones": phones or [],
        "website": website,
        "cta": cta,
        "logo_uri": _bytes_to_data_uri(logo_bytes, max_dim=512),
        "showcase_uri": _bytes_to_data_uri(showcase_bytes, max_dim=1080),
        "scene_uris": scene_uris,
        "scene_bounds": scene_bounds,
    }

    html_content = _build_ad_html(payload)
    stamp = int(time.time() * 1000)
    html_path = os.path.abspath(os.path.join(output_dir, "_cache", f"studio_{stamp}.html"))
    os.makedirs(os.path.dirname(html_path), exist_ok=True)
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_content)

    total_duration = float(scene_bounds[-1]["end"])
    total_frames = max(1, int(total_duration * fps))
    out_filename = f"studio_pro_{stamp}.mp4"
    out_path = os.path.join(output_dir, out_filename)
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

    cmd = [
        ffmpeg_exe, "-y",
        "-f", "image2pipe",
        "-vcodec", "mjpeg",
        "-r", str(fps),
        "-i", "-",
        "-i", master_audio_path,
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
    browser_exe = _find_browser()

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=browser_exe,
                headless=True,
                args=["--disable-gpu-sandbox", "--no-sandbox", "--disable-dev-shm-usage"],
            )
            page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
            page.goto(f"file:///{html_path.replace(os.sep, '/')}", wait_until="networkidle", timeout=20000)
            # Wait briefly for Google Fonts to finish loading if online
            try:
                page.evaluate("() => document.fonts.ready")
            except Exception:
                pass

            for i in range(total_frames):
                t = i / fps
                page.evaluate(f"window.__seek({t:.4f})")
                jpg_bytes = page.screenshot(type="jpeg", quality=90, animations="disabled")
                if on_progress and (i % 10 == 0 or i == total_frames - 1):
                    try:
                        on_progress(i + 1, total_frames)
                    except Exception:
                        pass
                try:
                    proc.stdin.write(jpg_bytes)
                except BrokenPipeError:
                    break

            browser.close()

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
        try:
            os.remove(html_path)
        except OSError:
            pass

    return {
        "filename": out_filename,
        "path": out_path,
        "width": w,
        "height": h,
        "duration": round(total_duration, 2),
        "scenes_count": len(scene_bounds),
        "size_bytes": os.path.getsize(out_path),
    }
