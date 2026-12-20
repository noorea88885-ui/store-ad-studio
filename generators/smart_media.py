"""
Smart Product & People Visual Matcher (Pixabay Free API + optional Gemini query builder).
Fetches crisp commercial product shots and realistic lifestyle/delivery people photos
aligned to each Arabic scene script, then lets the user preview, swap, or override any scene
with their real uploaded product photo.
"""
from __future__ import annotations

import io
import json
import os
import re
import requests
from PIL import Image

AR_TO_EN_KEYWORDS: list[tuple[list[str], str]] = [
    (["ثلاجة", "ثلاجات", "براد", "فريزر"], "modern stainless refrigerator kitchen"),
    (["غسالة", "غسالات"], "modern washing machine laundry room"),
    (["مكيف", "مكيفات", "سبلت", "تبريد", "تكييف"], "modern air conditioner living room"),
    (["شاشة", "شاشات", "تلفاز", "تلفزيون", "4k", "tv"], "smart tv living room modern"),
    (["موبايل", "موبايلات", "هاتف", "هواتف", "ايفون", "آيفون", "سامسونج", "شاومي", "iphone", "samsung"], "smartphone modern hand closeup"),
    (["ايباد", "آيباد", "تاب", "تابلت", "ipad", "tablet"], "tablet device modern desk"),
    (["لابتوب", "حاسوب", "كمبيوتر", "laptop"], "modern laptop desk workspace"),
    (["بلايستيشن", "ألعاب", "العاب", "gaming", "playstation"], "gaming console controller neon"),
    (["مكنسة", "فرن", "مايكروويف", "مطبخ", "منزلية", "كهربائية"], "modern home appliances kitchen"),
    (["عطر", "عطور", "perfume"], "luxury perfume bottle studio"),
    (["مكياج", "تجميل", "بشرة", "cosmetic"], "skincare beauty product luxury"),
    (["ملابس", "أزياء", "ازياء", "بوتيك", "فستان", "fashion"], "fashion clothing boutique rack"),
    (["ساعة", "ساعات", "watch"], "luxury wristwatch studio"),
    (["حذاء", "أحذية", "احذية", "shoes"], "modern sneakers studio display"),
    (["مطعم", "أكل", "اكل", "برجر", "شاورما", "بيتزا", "دجاج", "وجبة"], "gourmet restaurant food platter"),
    (["قهوة", "كافيه", "coffee"], "artisan coffee cup cafe"),
    (["أثاث", "اثاث", "غرفة نوم", "كنب", "صالون", "sofa"], "modern luxury living room furniture"),
    (["محاماة", "محامي", "قضية", "قضايا", "محاكم", "قانون", "استشارة"], "lawyer office legal consultation"),
    (["عيادة", "طبيب", "دكتور", "أسنان", "اسنان", "صحة"], "modern doctor clinic consultation"),
    (["سيارة", "سيارات", "معرض سيارات"], "luxury car showroom modern"),
    (["عقار", "عقارات", "شقة", "منزل", "فيلا"], "modern luxury house interior"),
    (["توصيل", "شحن", "مندوب", "طلب", "طلبات", "باب المنزل"], "delivery courier box happy customer"),
    (["أقساط", "اقساط", "تقسيط", "نقد", "دفع", "أسعار", "اسعار", "ضمان", "عروض", "تخفيضات", "خصم"], "happy customer shopping store payment"),
    (["جملة", "تجار", "معرض", "تجهيز", "شركة", "متجر", "محل"], "modern electronics showroom store"),
    (["اتصل", "تواصل", "اطلب", "احجز", "واتساب", "عنوان", "زورونا", "أرقام", "ارقام"], "customer service smiling phone"),
]

MODE_HINTS = {
    "products_and_people": [
        "happy customer modern showroom",
        "modern product display studio",
        "smiling salesperson payment card",
        "delivery courier box smiling doorstep",
    ],
    "products_only": [
        "modern electronics appliances showroom",
        "luxury product studio display",
        "modern gadgets minimal table",
        "wrapped delivery package studio",
    ],
    "people_only": [
        "smiling middle eastern customer shopping",
        "happy family modern home",
        "friendly business advisor consulting",
        "delivery driver handing box customer",
    ],
}


def _clean_query(q: str) -> str:
    q = re.sub(r"[^a-zA-Z0-9\s]", " ", q or "")
    words = [w for w in q.split() if len(w) > 1][:5]
    return " ".join(words) or "modern electronics store"


def _heuristic_query_for_scene(scene_text: str, headline: str, idx: int, mode: str) -> str:
    low = (scene_text + " " + (headline if idx in (0, 1) else "")).lower()
    defaults = MODE_HINTS.get(mode, MODE_HINTS["products_and_people"])

    # In products_and_people mode: keep product shots strong on scenes 1 & 2, lifestyle/delivery on 0 & 3
    if mode == "products_only":
        for kws, eng in AR_TO_EN_KEYWORDS:
            if any(k in low for k in kws) and not any(p in eng for p in ("courier", "advisor", "smiling", "lawyer", "doctor")):
                return eng
        return defaults[idx % len(defaults)]

    if mode == "people_only":
        if any(k in low for k in ("توصيل", "شحن", "طلب", "عنوان", "زورونا")):
            return "delivery courier box happy customer"
        if any(k in low for k in ("محاماة", "محامي", "قانون")):
            return "lawyer consulting client office"
        if any(k in low for k in ("طبيب", "دكتور", "عيادة")):
            return "friendly doctor smiling clinic"
        if any(k in low for k in ("أقساط", "نقد", "ضمان", "دفع", "أسعار")):
            return "happy customer smiling store payment"
        return defaults[idx % len(defaults)]

    # products_and_people (default): match exact Arabic keywords first
    for kws, eng in AR_TO_EN_KEYWORDS:
        if any(k in low for k in kws):
            return eng
    return defaults[idx % len(defaults)]


def _gemini_scene_queries(
    scene_texts: list[str],
    headline: str,
    store_name: str,
    api_key: str,
    mode: str,
) -> list[str] | None:
    if not api_key or not api_key.strip():
        return None
    mode_rule = {
        "products_and_people": "Use commercial PRODUCT shots for product/offer scenes, and realistic smiling CUSTOMER / SALESPERSON / DELIVERY COURIER people shots for welcome, benefits, or delivery scenes.",
        "products_only": "Use ONLY clean commercial product, showroom, or packaging photo queries (NO portraits).",
        "people_only": "Use ONLY realistic smiling people matching each scene (customer, salesperson, advisor, or delivery courier).",
    }.get(mode, "Match products for product scenes and realistic people for service/delivery scenes.")

    prompt = (
        f"Business: {store_name}\nHeadline: {headline}\n"
        f"Scenes (Arabic):\n"
        + "\n".join(f"{i}: {t}" for i, t in enumerate(scene_texts[:4]))
        + f"\n\nRule: {mode_rule}\n"
        "IMPORTANT: Use SHORT CONCRETE 1-to-2 word visual noun queries that work great on Pixabay (e.g. 'kitchen appliance', 'refrigerator', 'smartphone', 'shopping', 'credit card', 'delivery box', 'television', 'air conditioner'). Avoid vague words like 'latest', 'display', 'store', 'modern'.\n"
        "Return ONLY a JSON array of exactly 4 short English queries (no punctuation, no Arabic)."
    )
    models = [
        "gemini-3.5-flash-lite",
        "gemini-3.1-flash-lite",
        "gemini-flash-lite-latest",
        "gemini-flash-latest",
    ]
    for model in models:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key.strip()}"
        try:
            resp = requests.post(
                url,
                json={"contents": [{"parts": [{"text": prompt}]}]},
                timeout=12,
            )
            if resp.status_code != 200:
                continue
            raw = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
            m = re.search(r"\[[\s\S]*?\]", raw)
            if not m:
                continue
            arr = json.loads(m.group(0))
            if isinstance(arr, list) and len(arr) >= 4:
                return [_clean_query(str(x)) for x in arr[:4]]
        except Exception:
            continue
    return None


def search_pixabay_photos(
    query: str,
    api_key: str,
    orientation: str = "vertical",
    per_page: int = 8,
) -> list[dict]:
    """Search Pixabay for crisp free commercial photos."""
    key = (api_key or os.environ.get("PIXABAY_API_KEY", "")).strip()
    if not key:
        return []
    ori = "horizontal" if orientation == "horizontal" else ("all" if orientation == "all" else "vertical")
    params = {
        "key": key,
        "q": _clean_query(query),
        "image_type": "photo",
        "safesearch": "true",
        "orientation": ori,
        "per_page": max(3, min(20, per_page)),
        "order": "popular",
    }
    try:
        r = requests.get("https://pixabay.com/api/", params=params, timeout=12)
        if r.status_code != 200:
            return []
        hits = r.json().get("hits") or []
        if not hits and ori != "all":
            params["orientation"] = "all"
            r = requests.get("https://pixabay.com/api/", params=params, timeout=12)
            hits = (r.json().get("hits") or []) if r.status_code == 200 else []
        bad_tags = {"monochrome", "black-and-white", "grayscale", "calculator", "math", "algebra", "drawing", "illustration", "vector", "spices"}
        out = []
        for h in hits:
            tags_str = (h.get("tags") or "").lower()
            if any(bt in tags_str for bt in bad_tags):
                continue
            img_url = h.get("largeImageURL") or h.get("webformatURL")
            prev_url = h.get("webformatURL") or h.get("previewURL") or img_url
            if not img_url:
                continue
            out.append({
                "id": h.get("id"),
                "preview_url": prev_url,
                "image_url": img_url,
                "tags": h.get("tags", ""),
                "width": h.get("imageWidth", 0),
                "height": h.get("imageHeight", 0),
            })
        # If filtering removed everything, return original non-empty hits
        if not out:
            for h in hits:
                img_url = h.get("largeImageURL") or h.get("webformatURL")
                prev_url = h.get("webformatURL") or h.get("previewURL") or img_url
                if img_url:
                    out.append({
                        "id": h.get("id"),
                        "preview_url": prev_url,
                        "image_url": img_url,
                        "tags": h.get("tags", ""),
                        "width": h.get("imageWidth", 0),
                        "height": h.get("imageHeight", 0),
                    })
        return out
    except Exception:
        return []


def suggest_scene_media(
    scene_texts: list[str],
    headline: str,
    store_name: str,
    pixabay_api_key: str,
    gemini_api_key: str = "",
    aspect: str = "9:16",
    mode: str = "products_and_people",
) -> dict:
    """Return 4 scene suggestions (scenes 0..3) with English queries + Pixabay candidate lists."""
    key = (pixabay_api_key or os.environ.get("PIXABAY_API_KEY", "")).strip()
    if not key:
        return {
            "ok": False,
            "error": "مفتاح Pixabay API غير موجود. أضفه من خانة الإعدادات لجلب صور المنتجات والأشخاص مجاناً.",
            "scenes": [],
        }
    orientation = "horizontal" if aspect == "16:9" else ("all" if aspect == "1:1" else "vertical")
    padded = (scene_texts or [])[:4]
    while len(padded) < 4:
        padded.append("")

    queries = _gemini_scene_queries(padded, headline, store_name, gemini_api_key, mode)
    source = "gemini+pixabay" if queries else "smart+pixabay"
    if not queries:
        queries = [_heuristic_query_for_scene(padded[i], headline, i, mode) for i in range(4)]

    scenes = []
    for i in range(4):
        q = queries[i]
        candidates = search_pixabay_photos(q, key, orientation=orientation, per_page=8)
        if not candidates:
            # Broader fallback query
            fallback_q = MODE_HINTS.get(mode, MODE_HINTS["products_and_people"])[i % 4]
            candidates = search_pixabay_photos(fallback_q, key, orientation="all", per_page=8)
            if candidates:
                q = fallback_q
        scenes.append({
            "scene_index": i,
            "query": q,
            "candidates": candidates,
        })
    return {
        "ok": True,
        "source": source,
        "mode": mode,
        "scenes": scenes,
    }


def download_safe_image_bytes(url: str, max_dim: int = 1080) -> bytes | None:
    """Download an image URL safely (Pixabay HTTPS only) and return resized JPEG bytes."""
    if not url or not url.startswith(("https://pixabay.com/", "https://cdn.pixabay.com/")):
        return None
    try:
        r = requests.get(url, timeout=15)
        if r.status_code != 200 or not r.content:
            return None
        img = Image.open(io.BytesIO(r.content)).convert("RGB")
        if max(img.size) > max_dim:
            img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=88)
        return buf.getvalue()
    except Exception:
        return None
