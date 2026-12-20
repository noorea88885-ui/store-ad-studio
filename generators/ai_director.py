import base64
import io
import json
import re
import requests
from PIL import Image


def _detect_category_and_theme(text: str) -> tuple[str, str, str]:
    t = text.lower()
    if any(k in t for k in ("خصم", "تخفيض", "تخفيضات", "سعر", "عرض خاص", "أرخص", "%", "د.ع", "ريال")):
        return "flash_sale", "vibrant_retail", "upbeat_modern"
    if any(k in t for k in ("مطعم", "كافيه", "برغر", "مشويات", "حلويات", "بيتزا", "عصير", "قهوة")):
        return "editorial_grid", "luxury_noir_gold", "upbeat_modern"
    if any(k in t for k in ("ملابس", "أزياء", "ازياء", "عطور", "مكياج", "تجميل", "بوتيك", "فستان", "أحذية")):
        return "editorial_grid", "royal_emerald", "luxury_ambient"
    if any(k in t for k in ("موبايل", "هاتف", "آيفون", "لابتوب", "قيمنق", "بلايستيشن", "إلكترونيات", "الكترونيات")):
        return "corporate_showcase", "modern_cobalt", "upbeat_modern"
    return "corporate_showcase", "luxury_noir_gold", "luxury_ambient"


def _local_smart_direct(prompt: str, store_name: str = "", address: str = "", phones: str = "") -> dict:
    """Fast zero-API-key Arabic commercial director extracting structure and writing punchy 5-scene scripts."""
    raw = (prompt or "").strip()
    template, theme, music = _detect_category_and_theme(raw)

    # Extract phone numbers automatically if present
    found_phones = re.findall(r"(?:\+?964|0)?7\d{9}", raw)
    phones_out = " - ".join(dict.fromkeys(found_phones)) if found_phones else (phones.strip() or "07700000000")

    # Extract discount percent if present
    disc_m = re.search(r"(\d+\s*%)", raw)
    badge = f"خصم حصري {disc_m.group(1)}" if disc_m else ("عروض وتخفيضات كبرى" if template == "flash_sale" else "وجهتكم الأولى للتسوق")

    # Extract English brand names if mentioned
    found_brands = re.findall(r"\b[A-Za-z][A-Za-z0-9]{1,12}\b", raw)
    ignore = {"iPad", "Pro", "Max", "Plus", "TV", "HD", "AC", "AI", "MP4"}
    brands_clean = [b for b in dict.fromkeys(found_brands) if b not in ignore]
    brands_str = ", ".join(brands_clean) if brands_clean else "iPhone, Samsung, LG, TCL, GREE, Toshiba, Midea, Xiaomi"

    store = store_name.strip() or "متجرنا المميز"
    addr = address.strip() or "توصيل سريع لجميع المحافظات"

    if template == "flash_sale":
        headline = "تخفيضات كبرى لفترة محدودة!"
        sub = raw[:68] if len(raw) > 10 else "أقوى العروض بأقل الأسعار في السوق"
        pillars = [
            {"title": "أسعار استثنائية", "desc": "وفّر أكثر مع عروضنا الحصرية"},
            {"title": "جودة مضمونة", "desc": "منتجات أصلية مع ضمان حقيقي"},
            {"title": "توصيل فوري", "desc": "يصلك الطلب لباب بيتك بسرعة"},
        ]
        scripts = [
            f"عرض لا يتكرر من {store}! {badge}.",
            f"لا تفوّت الفرصة على {headline} {sub}.",
            "أسعار استثنائية، جودة مضمونة، وتوصيل فوري لباب بيتك!",
            f"العنوان: {addr}. الكمية محدودة جداً!",
            "اطلب الآن وتواصل معنا فوراً قبل انتهاء العرض!",
        ]
    elif template == "editorial_grid":
        is_food = any(k in raw for k in ("مطعم", "كافيه", "مشويات", "حلويات", "بيتزا", "برغر", "قهوة"))
        headline = "نكهة وتجربة لا تُنسى" if is_food else "أناقة عصرية تليق بذوقك"
        sub = raw[:68] if len(raw) > 10 else ("أشهى الأطباق الطازجة يومياً" if is_food else "أحدث الموديلات والتشكيلات العالمية")
        pillars = [
            {"title": "جودة استثنائية" if not is_food else "مكونات طازجة", "desc": "عناية فائقة بكل التفاصيل"},
            {"title": "خدمة راقية", "desc": "اهتمام متكامل براحة الزبائن"},
            {"title": "توصيل سريع", "desc": "طلبك يصلك بأفضل حال"},
        ]
        scripts = [
            f"مرحباً بكم في {store}! حيث تجدون {headline}.",
            f"نقدم لكم {sub} بأعلى معايير الجودة والذوق الرفيع.",
            f"مع {pillars[0]['title']}، خدمة راقية، وتوصيل سريع أينما كنتم.",
            f"زورونا في {addr} واستمتعوا بتجربة مختلفة.",
            "احجز أو اطلب الآن عبر الأرقام الظاهرة على الشاشة!",
        ]
    else:
        headline = "أحدث الأجهزة الكهربائية والمنزلية"
        sub = "أجهزة ذكية • موبايلات • تاب • iPad"
        pillars = [
            {"title": "البيع بالنقد", "desc": "أسعار منافسة وعروض مستمرة"},
            {"title": "البيع بالأقساط", "desc": "دفعات ميسّرة تناسب الجميع"},
            {"title": "البيع بالجملة", "desc": "تجهيز خاص للمحال والتجار"},
        ]
        scripts = [
            f"أهلاً بكم في {store}! {badge}.",
            f"نوفر لكم {headline}، {sub}، من أشهر الماركات العالمية.",
            "ومتوفر لدينا البيع بالنقد، والأقساط، والجملة بأفضل الأسعار وضمان حقيقي!",
            f"عنواننا: {addr}، مع خدمة سريعة وتجهيز فوري للطلبات.",
            "اطلب الآن وتواصل معنا عبر الأرقام الظاهرة على الشاشة!",
        ]

    return {
        "source": "local",
        "template_layout": template,
        "theme": theme,
        "music_style": music,
        "store_name": store,
        "badge_text": badge,
        "headline": headline,
        "sub_headline": sub,
        "brands": brands_str,
        "address": addr,
        "phones": phones_out,
        "service_tag": "توصيل سريع • ضمان حقيقي • خدمة فورية",
        "cta": "اطلب الآن",
        "pillars_title": "مزايا وخيارات تناسب الجميع",
        "pillars": pillars,
        "scripts": scripts,
    }


def _image_to_jpeg_b64(img_bytes: bytes, max_dim: int = 1024) -> str:
    img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
    if max(img.size) > max_dim:
        img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def ai_direct_storyboard(
    prompt: str = "",
    gemini_api_key: str = "",
    flyer_bytes: bytes | None = None,
    store_name: str = "",
    address: str = "",
    phones: str = "",
) -> dict:
    """
    Use Gemini Flash Vision (if API key provided) to read flyer images and/or prompts
    and return a complete structured commercial storyboard. Falls back seamlessly to local smart mode.
    """
    key = (gemini_api_key or "").strip()
    if not key:
        return _local_smart_direct(prompt, store_name, address, phones)

    instruction = (
        "أنت مخرج إعلانات تجارية عربية محترف. حلّل الوصف التالي والصورة المرفقة (إن وجدت)، "
        "وأرجع كائن JSON فقط بدون أي نص إضافي أو علامات markdown، يحتوي على المفاتيح التالية بدقة:\n"
        "{\n"
        '  "template_layout": "corporate_showcase أو flash_sale أو editorial_grid",\n'
        '  "theme": "luxury_noir_gold أو modern_cobalt أو royal_emerald أو vibrant_retail",\n'
        '  "music_style": "luxury_ambient أو upbeat_modern",\n'
        '  "store_name": "اسم المتجر/الشركة بالعربية",\n'
        '  "badge_text": "شارة قصيرة جذابة 3-4 كلمات",\n'
        '  "headline": "عنوان رئيسي قوي 3-6 كلمات",\n'
        '  "sub_headline": "وصف مختصر",\n'
        '  "brands": "أسماء الماركات مفصولة بفاصلة إنجليزية إن وجدت",\n'
        '  "address": "العنوان الكامل إن وجد",\n'
        '  "phones": "أرقام الهواتف مفصولة بـ - إن وجدت",\n'
        '  "website": "الموقع إن وجد أو فارغ",\n'
        '  "service_tag": "شعار خدمة قصير من 3 مزايا",\n'
        '  "cta": "زر الدعوة للطلب مثل اطلب الآن",\n'
        '  "pillars_title": "عنوان قسم المزايا",\n'
        '  "pillars": [{"title":"...","desc":"..."},{"title":"...","desc":"..."},{"title":"...","desc":"..."}],\n'
        '  "scripts": ["جملة تعليق قصيرة لمشهد 1", "جملة لمشهد 2", "جملة لمشهد 3", "جملة لمشهد 4", "جملة ختام لمشهد 5"]\n'
        "}\n"
        f"بيانات إضافية من المستخدم: اسم المتجر={store_name}, العنوان={address}, الهواتف={phones}, الوصف={prompt}"
    )

    parts = [{"text": instruction}]
    if flyer_bytes:
        parts.append({
            "inline_data": {
                "mime_type": "image/jpeg",
                "data": _image_to_jpeg_b64(flyer_bytes),
            }
        })

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={key}"
    try:
        resp = requests.post(
            url,
            json={
                "contents": [{"parts": parts}],
                "generationConfig": {"temperature": 0.4, "responseMimeType": "application/json"},
            },
            timeout=25,
        )
        if resp.status_code != 200:
            raise RuntimeError(f"Gemini HTTP {resp.status_code}")
        data = resp.json()
        txt = data["candidates"][0]["content"]["parts"][0]["text"].strip()
        txt = re.sub(r"^```(?:json)?\s*|\s*```$", "", txt, flags=re.DOTALL).strip()
        parsed = json.loads(txt)
        parsed["source"] = "gemini"
        return parsed
    except Exception:
        fallback = _local_smart_direct(prompt, store_name, address, phones)
        fallback["warning"] = "تعذر الاتصال بـ Gemini API، تم استخدام المخرج الذكي المحلي."
        return fallback
