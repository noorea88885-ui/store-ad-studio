import re

KEYWORD_VISUAL_MAP = [
    (
        ("توصيل", "شحن", "مندوب", "لباب البيت", "استلام", "دليفري"),
        "delivery box",
        "photorealistic friendly delivery courier handing a package box to a smiling customer at house front door, delivery van in background, daylight",
        "توصيل سريع",
    ),
    (
        ("اجهزة", "أجهزة", "كهربائية", "منزلية", "مكيف", "ثلاجة", "غسالة", "شاشة", "تلفزيون"),
        "modern kitchen",
        "photorealistic modern luxury home appliances and electronics showroom interior with TVs, air conditioners and appliances, customers browsing, 8k",
        "أحدث الأجهزة",
    ),
    (
        ("موبايل", "موبايلات", "هاتف", "هواتف", "ايفون", "آيفون", "قيمنق", "العاب", "ألعاب", "بلايستيشن", "لابتوب"),
        "smartphone",
        "photorealistic modern smartphone and gaming electronics store display with latest phones and consoles, sleek lighting, 8k",
        "أحدث التقنيات",
    ),
    (
        ("ملابس", "ازياء", "أزياء", "موضة", "احذية", "أحذية", "عطور", "مكياج", "تجميل"),
        "fashion store",
        "photorealistic luxury modern fashion and beauty boutique store interior with stylish displays and happy shoppers, warm lighting, 8k",
        "تشكيلة عصرية",
    ),
    (
        ("مطعم", "كافيه", "قهوة", "مشويات", "حلويات", "مأكولات", "وجبات"),
        "restaurant",
        "photorealistic inviting modern restaurant and cafe interior with delicious food served to smiling customers, warm cinematic lighting, 8k",
        "مذاق لا يقاوم",
    ),
    (
        ("معرض", "محل", "متجر", "شركة", "تسوق", "زبائن", "عملاء", "عروض", "تخفيضات", "خصم", "اقساط", "أقساط", "جملة"),
        "shopping",
        "photorealistic modern commercial retail store showroom with bright displays and happy customers shopping, warm architectural lighting, 8k",
        "عروض حصرية",
    ),
    (
        ("عنوان", "موقع", "شارع", "قضاء", "محافظة", "بغداد", "صلاح الدين", "البصرة", "اربيل"),
        "storefront",
        "photorealistic modern commercial store exterior and welcoming entrance in daylight, architectural photography, 8k",
        "زورونا الآن",
    ),
]

MOTIONS = ["zoom_in", "pan_right", "pan_left", "zoom_out"]


def _match_visual(text: str, idx: int) -> tuple[str, str, str]:
    lowered = text.lower()
    for keywords, pexels_q, ai_p, banner in KEYWORD_VISUAL_MAP:
        if any(kw in lowered for kw in keywords):
            return pexels_q, ai_p, banner
    defaults = [
        (
            "modern retail store shopping customers interior",
            "photorealistic modern bustling commercial store interior with happy shoppers, warm lighting, 8k",
            "عرض مميز",
        ),
        (
            "happy customer receiving shopping bag store",
            "photorealistic smiling store staff handing shopping bags to happy customers inside a modern store, 8k",
            "خدمة احترافية",
        ),
        (
            "delivery man handing package customer door",
            "photorealistic friendly delivery courier handing a package box to a smiling customer at front door, daylight",
            "توصيل سريع",
        ),
    ]
    return defaults[idx % len(defaults)]


def parse_prompt_to_storyboard(
    full_prompt: str,
    store_name: str = "",
    contact: str = "",
    address: str = "",
    cta: str = "اطلب الآن",
) -> dict:
    """Convert one full promotional prompt into multi-scene storyboard + Arabic voiceover script."""
    raw = (full_prompt or "").strip()
    if not raw:
        raw = "إعلان ترويجي عام لمتجرنا، نوفر أحدث المنتجات والأجهزة بجميع أصنافها بأفضل الأسعار، مع خدمة استلام وتوصيل سريع لباب البيت والدفع عند الاستلام."

    # Split into natural clauses
    parts = [p.strip() for p in re.split(r"[\n\.،؛!]+", raw) if len(p.strip()) >= 6]
    if not parts:
        parts = [raw]

    # Group or cap to 3-4 visual scenes + 1 outro scene
    visual_parts = parts[:4]
    if len(visual_parts) < 3:
        # Pad with complementary store promo scenes so the video feels rich and dynamic
        extras = [
            "تشكيلة واسعة وجودة عالية تلبي جميع احتياجاتكم",
            "خدمة توصيل سريعة لباب البيت والدفع عند الاستلام",
            "اطلبوا الآن واستفيدوا من أفضل العروض",
        ]
        for ex in extras:
            if len(visual_parts) >= 3:
                break
            visual_parts.append(ex)

    store = store_name.strip() or "متجرنا"
    scenes = []
    for idx, part in enumerate(visual_parts):
        pexels_q, ai_p, banner = _match_visual(part, idx)
        # Split long clause into title + subtitle
        words = part.split()
        if len(words) > 7:
            mid = len(words) // 2
            cap_title = " ".join(words[:mid])
            cap_sub = " ".join(words[mid:mid + 8])
        else:
            cap_title = part
            cap_sub = store

        scenes.append({
            "type": "realistic",
            "motion": MOTIONS[idx % len(MOTIONS)],
            "banner": banner,
            "caption_title": cap_title,
            "caption_sub": cap_sub,
            "pexels_query": pexels_q,
            "prompt": ai_p,
        })

    # Final branded outro scene
    scenes.append({
        "type": "outro",
        "motion": "static",
        "banner": "",
        "caption_title": store,
        "caption_sub": contact.strip() or cta.strip() or "اطلب الآن",
        "pexels_query": "",
        "prompt": "",
    })

    # Build clean voiceover script directly from the prompt
    voice_script = raw
    if store_name.strip() and store_name.strip() not in raw:
        voice_script = f"من {store_name.strip()}، {voice_script}"
    if cta.strip() and cta.strip() not in voice_script:
        voice_script = f"{voice_script}. {cta.strip()}!"

    return {
        "scenes": scenes,
        "voice_script": voice_script,
    }
