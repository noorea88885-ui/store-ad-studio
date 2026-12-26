import base64
import io
import json
import re
import requests
from PIL import Image


def _extract_experience(text: str) -> str:
    m = re.search(r"خبرة\s*(\d+)\s*(سنة|سنوات|عام|أعوام)?", text)
    if m:
        return f"خبرة {m.group(1)} {m.group(2) or 'سنوات'}"
    return ""


def _extract_store_name(raw: str, fallback: str) -> str:
    """Try to extract the actual business name from the beginning of the prompt."""
    cleaned = re.sub(r"\s+", " ", raw).strip()
    # Stop before manager/experience/phone/offer connectors
    stop_pat = r"\s+(?:إدارة|ادارة|لإدارة|خبرة|بإدارة|بادارة|يقدم|نوفر|نقدم|في جميع|بعنوان|العنوان|هاتف|رقم|تخفيض|خصم|عرض|بأسعار|باسعار|متخصص)\b|[،,\.\-\n]"
    parts = re.split(stop_pat, cleaned, maxsplit=1)
    candidate = parts[0].strip() if parts else ""
    if 3 <= len(candidate) <= 42:
        return candidate
    if fallback.strip():
        return fallback.strip()
    words = cleaned.split()
    return " ".join(words[:4]) if words else "مؤسستنا المميزة"


def _extract_manager(raw: str) -> str:
    m = re.search(r"(?:إدارة|ادارة|بإدارة|بادارة)\s+([^،,\.\n]+?)(?=\s+(?:خبرة|في|العنوان|بعنوان|للتواصل|هاتف|رقم)|$)", raw)
    return m.group(1).strip() if m else ""


def _detect_category(text: str) -> str:
    t = text.lower()
    if any(k in t for k in ("محاماة", "محامي", "محامية", "قانون", "قضايا", "محكمة", "استشارات قانونية", "عقود", "حقوق")):
        return "law"
    if any(k in t for k in ("عيادة", "طبيب", "دكتور", "دكتورة", "أسنان", "اسنان", "مختبر", "صيدلية", "مستشفى", "مركز طبي")):
        return "medical"
    if any(k in t for k in ("عقار", "عقارات", "شقة", "شقق", "مقاولات", "بناء", "ديكور", "هندسة", "مهندس")):
        return "realestate"
    if any(k in t for k in ("معهد", "مدرسة", "دورة", "دورات", "تدريب", "أستاذ", "استاذ", "تعليم", "أكاديمية", "اكاديمية")):
        return "education"
    if any(k in t for k in ("مطعم", "كافيه", "برغر", "مشويات", "حلويات", "بيتزا", "عصير", "قهوة", "مأكولات")):
        return "restaurant"
    if any(k in t for k in ("ملابس", "أزياء", "ازياء", "عطور", "مكياج", "تجميل", "بوتيك", "فستان", "أحذية", "صالون")):
        return "fashion"
    if any(k in t for k in ("خصم", "تخفيض", "تخفيضات", "سعر", "عرض خاص", "أرخص", "%", "د.ع", "ريال")):
        return "flash_sale"
    if any(k in t for k in ("موبايل", "هاتف", "آيفون", "ايفون", "لابتوب", "قيمنق", "بلايستيشن", "أجهزة", "اجهزة", "كهربائية", "ثلاجة", "غسالة", "مكيف")):
        return "electronics"
    return "general"


def _local_smart_direct(prompt: str, store_name: str = "", address: str = "", phones: str = "") -> dict:
    """Smart zero-API-key Arabic commercial director for ANY business or profession."""
    raw = (prompt or "").strip()
    category = _detect_category(raw)
    exp = _extract_experience(raw)
    manager = _extract_manager(raw)

    # Always prefer the name extracted from the user's prompt when prompt is non-empty!
    extracted_name = _extract_store_name(raw, store_name) if raw else (store_name.strip() or "متجرنا المميز")

    found_phones = re.findall(r"(?:\+?964|0)?7\d{9}", raw)
    phones_out = " - ".join(dict.fromkeys(found_phones)) if found_phones else (phones.strip() or "")

    disc_m = re.search(r"(\d+\s*%)", raw)
    found_brands = re.findall(r"\b[A-Za-z][A-Za-z0-9]{1,12}\b", raw)
    ignore = {"iPad", "Pro", "Max", "Plus", "TV", "HD", "AC", "AI", "MP4"}
    brands_clean = [b for b in dict.fromkeys(found_brands) if b not in ignore]

    addr = address.strip() or "تواصل معنا لمعرفة التفاصيل والموقع"
    if "صلاح الدين" in raw or "بلد" in raw or "بغداد" in raw or "البصرة" in raw or "أربيل" in raw or "اربيل" in raw or "الموصل" in raw or "النجف" in raw or "كربلاء" in raw:
        m_city = re.search(r"(صلاح الدين[^،,\.\n]*|بغداد[^،,\.\n]*|البصرة[^،,\.\n]*|أربيل[^،,\.\n]*|اربيل[^،,\.\n]*|الموصل[^،,\.\n]*|النجف[^،,\.\n]*|كربلاء[^،,\.\n]*)", raw)
        if m_city:
            addr = m_city.group(1).strip()

    if category == "law":
        sub_parts = []
        if manager:
            sub_parts.append(f"إدارة {manager}")
        if exp:
            sub_parts.append(exp)
        sub_line = " • ".join(sub_parts) or "استشارات وتمثيل قانوني شامل"
        badge = f"{exp} في خدمتك" if exp else "ثقة • خبرة • سرية تامة"
        return {
            "source": "local",
            "template_layout": "editorial_grid",
            "cinematic_model": "golden_arch_royal",
            "theme": "luxury_noir_gold",
            "music_style": "epic_prestige",
            "offer_badge": exp or "ثقة وسرية تامة",
            "store_name": extracted_name,
            "badge_text": badge,
            "headline": "العدالة والخبرة في جميع القضايا",
            "sub_headline": sub_line,
            "brands": "قضايا مدنية, قضايا جنائية, أحوال شخصية, عقود وشركات, استشارات قانونية",
            "address": addr,
            "phones": phones_out,
            "website": "",
            "service_tag": "سرية تامة • دقة قانونية • متابعة مستمرة",
            "cta": "احجز استشارتك الآن",
            "pillars_title": "خدماتنا القانونية المتخصصة",
            "pillars": [
                {"title": "الترافع في جميع القضايا", "desc": "مدنية • جنائية • تجارية • أحوال شخصية"},
                {"title": exp or "خبرة قانونية متميزة", "desc": f"بإدارة {manager}" if manager else "فريق محاماة محترف وموثوق"},
                {"title": "استشارات وصياغة عقود", "desc": "حماية قانونية كاملة لأعمالك وحقوقك"},
            ],
            "scripts": [
                f"مرحباً بكم في {extracted_name}! {badge}.",
                f"{sub_line}، دفاع قوي وتمثيل قانوني موثوق في جميع القضايا.",
                "نتولى القضايا المدنية والجنائية والأحوال الشخصية وصياغة العقود باحترافية وسرية تامة.",
                f"{'عنواننا: ' + addr + '.' if addr else 'نرحب بكم في مكتبنا.'} متابعة دقيقة لكل قضية خطوة بخطوة.",
                "احجز استشارتك القانونية الآن وتواصل معنا عبر الأرقام الظاهرة على الشاشة!",
            ],
        }

    if category == "medical":
        sub_line = f"إشراف {manager}" if manager else (exp or "أحدث الأجهزة الطبية وكادر متخصص")
        return {
            "source": "local",
            "template_layout": "corporate_showcase",
            "cinematic_model": "liquid_ivory_light",
            "theme": "modern_cobalt",
            "music_style": "luxury_ambient",
            "offer_badge": exp or "حجز سريع وعناية فائقة",
            "store_name": extracted_name,
            "badge_text": exp or "رعاية صحية متكاملة",
            "headline": "صحتك وراحتك أولويتنا",
            "sub_headline": sub_line,
            "brands": "تشخيص دقيق, أجهزة حديثة, تعقيم كامل, رعاية متواصلة",
            "address": addr,
            "phones": phones_out,
            "website": "",
            "service_tag": "حجز مسبق • تعقيم عالمي • عناية فائقة",
            "cta": "احجز موعدك الآن",
            "pillars_title": "لماذا تختار عيادتنا؟",
            "pillars": [
                {"title": "كادر طبي متخصص", "desc": exp or "خبرة عالية في التشخيص والعلاج"},
                {"title": "أحدث الأجهزة والتقنيات", "desc": "نتائج دقيقة وراحة تامة للمراجع"},
                {"title": "تعقيم ورعاية متكاملة", "desc": "التزام كامل بأعلى معايير السلامة"},
            ],
            "scripts": [
                f"أهلاً بكم في {extracted_name}! رعاية طبية حديثة تليق بكم.",
                f"{sub_line}، بأحدث الأجهزة والتقنيات الطبية العالمية.",
                "تشخيص دقيق، تعقيم متكامل، ومتابعة مستمرة لضمان أفضل النتائج.",
                f"الموقع: {addr}. نرحب بكم ونتمنى لكم دوام الصحة والعافية.",
                "احجز موعدك الآن وتواصل معنا عبر الأرقام الظاهرة على الشاشة!",
            ],
        }

    if category == "realestate":
        return {
            "source": "local",
            "template_layout": "corporate_showcase",
            "cinematic_model": "emerald_vault",
            "theme": "luxury_noir_gold",
            "music_style": "epic_prestige",
            "offer_badge": exp or "استشارة عقارية مجانية",
            "store_name": extracted_name,
            "badge_text": exp or "ثقة وجودة في التنفيذ",
            "headline": "نبني مستقبلك بأعلى معايير الجودة",
            "sub_headline": f"إدارة {manager}" if manager else (raw[:66] or "تصميم • تنفيذ • استشارات هندسية"),
            "brands": "تصميم عصري, تنفيذ متقن, تسليم بالموعد, استشارات عقارية",
            "address": addr,
            "phones": phones_out,
            "website": "",
            "service_tag": "ضمان التنفيذ • أسعار مدروسة • التزام تام",
            "cta": "تواصل معنا الآن",
            "pillars_title": "خدماتنا العقارية والهندسية",
            "pillars": [
                {"title": "تنفيذ هندسي متقن", "desc": "إشراف دقيق بأفضل المواد العالمية"},
                {"title": "تصاميم عصرية راقية", "desc": "حلول مبتكرة تناسب جميع الأذواق"},
                {"title": "التزام كامل بالمواعيد", "desc": "مصداقية عالية وخيارات دفع مرنة"},
            ],
            "scripts": [
                f"مرحباً بكم في {extracted_name}! شريككم الموثوق في العقار والهندسة.",
                raw[:110] or "نقدم لكم أرقى التصاميم والمشاريع بأعلى معايير الجودة.",
                "إشراف هندسي متقن، مواد عالمية، والتزام تام بالمواعيد.",
                f"الموقع: {addr}. نضع خبرتنا بين أيديكم.",
                "تواصل معنا الآن عبر الأرقام الظاهرة على الشاشة!",
            ],
        }

    if category == "education":
        return {
            "source": "local",
            "template_layout": "corporate_showcase",
            "cinematic_model": "cyber_kinetic",
            "theme": "modern_cobalt",
            "music_style": "upbeat_modern",
            "offer_badge": "مقاعد محدودة",
            "store_name": extracted_name,
            "badge_text": "سجّل الآن • مقاعد محدودة",
            "headline": "طوّر مهاراتك واصنع مستقبلك",
            "sub_headline": f"بإشراف {manager}" if manager else (exp or "دورات عملية وتدريب احترافي"),
            "brands": "تدريب عملي, شهادات معتمدة, مدربون خبراء, متابعة مستمرة",
            "address": addr,
            "phones": phones_out,
            "website": "",
            "service_tag": "تدريب عملي • شهادات • متابعة مستمرة",
            "cta": "سجّل الآن",
            "pillars_title": "ماذا نقدّم للمتدربين؟",
            "pillars": [
                {"title": "مناهج عملية حديثة", "desc": "تطبيق مباشر يجهّزك لسوق العمل"},
                {"title": "نخبة من المدربين", "desc": exp or "خبرة عملية وأسلوب مبسّط"},
                {"title": "متابعة وشهادات", "desc": "دعم متواصل حتى إتمام الدورة"},
            ],
            "scripts": [
                f"أهلاً بكم في {extracted_name}! فرصتك لبداية قوية ومميزة.",
                raw[:110] or "نوفر لك برامج تدريبية عملية وحديثة بإشراف مختصين.",
                "تطبيق عملي، أسلوب واضح، ومتابعة مستمرة حتى الإتقان.",
                f"العنوان: {addr}. المقاعد محدودة للدفعة الجديدة.",
                "سجّل الآن وتواصل معنا عبر الأرقام الظاهرة على الشاشة!",
            ],
        }

    if category in ("restaurant", "fashion"):
        is_food = category == "restaurant"
        headline = "نكهة وتجربة لا تُنسى" if is_food else "أناقة عصرية تليق بذوقك"
        sub = raw[:68] if len(raw) > 10 else ("أشهى الأطباق الطازجة يومياً" if is_food else "أحدث الموديلات والتشكيلات العالمية")
        return {
            "source": "local",
            "template_layout": "editorial_grid",
            "cinematic_model": "split_curtain" if is_food else "ribbon_royal",
            "theme": "luxury_noir_gold" if is_food else "royal_emerald",
            "music_style": "iraqi_modern_beat" if is_food else "luxury_ambient",
            "offer_badge": "طازج يومياً" if is_food else "تشكيلة حصرية",
            "store_name": extracted_name,
            "badge_text": "جديدنا اليوم" if is_food else "تشكيلة حصرية",
            "headline": headline,
            "sub_headline": sub,
            "brands": "طازج يومياً, نكهات أصيلة, خدمة سريعة, توصيل لباب البيت" if is_food else "موديلات حديثة, خامات فاخرة, أسعار مناسبة, توصيل سريع",
            "address": addr,
            "phones": phones_out,
            "website": "",
            "service_tag": "جودة عالية • خدمة راقية • توصيل سريع",
            "cta": "اطلب الآن",
            "pillars_title": "لماذا يختارنا الزبائن؟",
            "pillars": [
                {"title": "مكونات طازجة" if is_food else "جودة استثنائية", "desc": "عناية فائقة بكل التفاصيل"},
                {"title": "خدمة راقية", "desc": "اهتمام متكامل براحة الزبائن"},
                {"title": "توصيل سريع", "desc": "طلبك يصلك بأفضل حال"},
            ],
            "scripts": [
                f"مرحباً بكم في {extracted_name}! حيث تجدون {headline}.",
                f"نقدم لكم {sub} بأعلى معايير الجودة والذوق الرفيع.",
                "عناية بالتفاصيل، خدمة راقية، وتوصيل سريع أينما كنتم.",
                f"زورونا في {addr} واستمتعوا بتجربة مختلفة.",
                "اطلب الآن عبر الأرقام الظاهرة على الشاشة!",
            ],
        }

    if category == "flash_sale":
        badge = f"خصم حصري {disc_m.group(1)}" if disc_m else "عروض وتخفيضات كبرى"
        return {
            "source": "local",
            "template_layout": "flash_sale",
            "cinematic_model": "flash_promo_red",
            "theme": "vibrant_retail",
            "music_style": "iraqi_modern_beat",
            "offer_badge": badge,
            "store_name": extracted_name,
            "badge_text": badge,
            "headline": "تخفيضات كبرى لفترة محدودة!",
            "sub_headline": raw[:68] or "أقوى العروض بأقل الأسعار في السوق",
            "brands": ", ".join(brands_clean) if brands_clean else "عروض حصرية, أسعار تنافسية, كمية محدودة, توصيل سريع",
            "address": addr,
            "phones": phones_out,
            "website": "",
            "service_tag": "توصيل سريع • ضمان حقيقي • كمية محدودة",
            "cta": "اطلب الآن",
            "pillars_title": "لا تفوّت هذه الفرصة!",
            "pillars": [
                {"title": "أسعار استثنائية", "desc": "وفّر أكثر مع عروضنا الحصرية"},
                {"title": "جودة مضمونة", "desc": "منتجات أصلية مع ضمان حقيقي"},
                {"title": "توصيل فوري", "desc": "يصلك الطلب لباب بيتك بسرعة"},
            ],
            "scripts": [
                f"عرض لا يتكرر من {extracted_name}! {badge}.",
                f"لا تفوّت الفرصة: {raw[:90]}.",
                "أسعار استثنائية، جودة مضمونة، وتوصيل فوري لباب بيتك!",
                f"العنوان: {addr}. الكمية محدودة جداً!",
                "اطلب الآن وتواصل معنا فوراً قبل انتهاء العرض!",
            ],
        }

    if category == "electronics":
        return {
            "source": "local",
            "template_layout": "corporate_showcase",
            "cinematic_model": "noir_spotlight",
            "theme": "luxury_noir_gold",
            "music_style": "iraqi_modern_beat",
            "offer_badge": "نقداً وبالتقسيط المريح",
            "store_name": extracted_name,
            "badge_text": exp or "وجهتكم الأولى للتسوق",
            "headline": "أحدث الأجهزة الكهربائية والمنزلية",
            "sub_headline": "أجهزة ذكية • موبايلات • تاب • iPad",
            "brands": ", ".join(brands_clean) if brands_clean else "iPhone, Samsung, LG, TCL, GREE, Toshiba, Midea, Xiaomi",
            "address": addr,
            "phones": phones_out,
            "website": "",
            "service_tag": "توصيل سريع • ضمان حقيقي • خدمة فورية",
            "cta": "اطلب الآن",
            "pillars_title": "مزايا وخيارات تناسب الجميع",
            "pillars": [
                {"title": "البيع بالنقد", "desc": "أسعار منافسة وعروض مستمرة"},
                {"title": "البيع بالأقساط", "desc": "دفعات ميسّرة تناسب الجميع"},
                {"title": "البيع بالجملة", "desc": "تجهيز خاص للمحال والتجار"},
            ],
            "scripts": [
                f"أهلاً بكم في {extracted_name}! كل ما تحتاجه بمكان واحد.",
                "نوفر لكم أحدث الأجهزة الكهربائية والمنزلية والموبايلات من أشهر الماركات العالمية.",
                "ومتوفر لدينا البيع بالنقد، والأقساط، والجملة بأفضل الأسعار وضمان حقيقي!",
                f"عنواننا: {addr}، مع خدمة سريعة وتجهيز فوري للطلبات.",
                "اطلب الآن وتواصل معنا عبر الأرقام الظاهرة على الشاشة!",
            ],
        }

    # Smart generic fallback for ANY other business — NEVER hardcodes electronics!
    sub_parts = []
    if manager:
        sub_parts.append(f"إدارة {manager}")
    if exp:
        sub_parts.append(exp)
    sub_gen = " • ".join(sub_parts) or (raw[:68] if raw else "جودة عالية وخدمة متميزة")
    return {
        "source": "local",
        "template_layout": "corporate_showcase",
        "cinematic_model": "noir_spotlight",
        "theme": "luxury_noir_gold",
        "music_style": "luxury_ambient",
        "offer_badge": exp or "جودة مضمونة",
        "store_name": extracted_name,
        "badge_text": exp or "جودة • ثقة • احترافية",
        "headline": extracted_name,
        "sub_headline": sub_gen,
        "brands": ", ".join(brands_clean) if brands_clean else "جودة مضمونة, خدمة احترافية, خبرة متميزة, أسعار مناسبة",
        "address": addr,
        "phones": phones_out,
        "website": "",
        "service_tag": "خدمة احترافية • استجابة سريعة • ثقة تامة",
        "cta": "تواصل معنا الآن",
        "pillars_title": "لماذا تختارنا؟",
        "pillars": [
            {"title": exp or "خبرة واحترافية", "desc": f"بإدارة {manager}" if manager else "أعلى معايير الدقة والإتقان"},
            {"title": "خدمة شاملة", "desc": "تلبية متكاملة لجميع احتياجاتك"},
            {"title": "مصداقية وثقة", "desc": "رضا عملائنا هو أولويتنا"},
        ],
        "scripts": [
            f"مرحباً بكم في {extracted_name}! {exp or 'خياركم الأول للجودة والاحترافية'}.",
            f"{raw[:120]}." if raw else "نقدم لكم خدماتنا بأعلى معايير الإتقان.",
            "خبرة عالية، خدمة شاملة، والتزام كامل برضا عملائنا.",
            f"للتفاصيل والموقع: {addr}.",
            "تواصل معنا الآن عبر الأرقام الظاهرة على الشاشة!",
        ],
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
        '  "cinematic_model": "noir_spotlight أو flash_promo_red أو golden_arch_royal أو liquid_ivory_light أو ribbon_royal أو cyber_kinetic أو split_curtain أو floating_3d_cards أو emerald_vault",\n'
        '  "theme": "luxury_noir_gold أو modern_cobalt أو royal_emerald أو vibrant_retail",\n'
        '  "music_style": "iraqi_modern_beat أو luxury_ambient أو upbeat_modern أو epic_prestige",\n'
        '  "offer_badge": "شارة عرض/سعر/خصم بارزة قصيرة 2-4 كلمات مثل: خصم 25% أو نقداً وبالتقسيط",\n'
        '  "store_name": "اسم المتجر/المكتب/الشركة بالعربية",\n'
        '  "badge_text": "شارة قصيرة جذابة 3-4 كلمات",\n'
        '  "headline": "عنوان رئيسي قوي 3-6 كلمات",\n'
        '  "sub_headline": "وصف مختصر",\n'
        '  "brands": "أسماء الماركات أو التخصصات مفصولة بفاصلة",\n'
        '  "address": "العنوان الكامل إن وجد",\n'
        '  "phones": "أرقام الهواتف مفصولة بـ - إن وجدت",\n'
        '  "website": "الموقع إن وجد أو فارغ",\n'
        '  "service_tag": "شعار خدمة قصير من 3 مزايا",\n'
        '  "cta": "زر الدعوة للطلب المناسب للنشاط",\n'
        '  "pillars_title": "عنوان قسم المزايا",\n'
        '  "pillars": [{"title":"...","desc":"..."},{"title":"...","desc":"..."},{"title":"...","desc":"..."}],\n'
        '  "scripts": ["جملة تعليق قصيرة لمشهد 1", "جملة لمشهد 2", "جملة لمشهد 3", "جملة لمشهد 4", "جملة ختام لمشهد 5"]\n'
        "}\n"
        f"بيانات إضافية: الوصف={prompt}, اسم سابق={store_name}, العنوان={address}, الهواتف={phones}"
    )

    parts = [{"text": instruction}]
    if flyer_bytes:
        parts.append({
            "inline_data": {
                "mime_type": "image/jpeg",
                "data": _image_to_jpeg_b64(flyer_bytes),
            }
        })

    models_to_try = [
        "gemini-3.5-flash-lite",
        "gemini-3.1-flash-lite",
        "gemini-flash-lite-latest",
        "gemini-flash-latest",
        "gemini-2.5-flash",
    ]
    last_err = ""
    for model_name in models_to_try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={key}"
        try:
            resp = requests.post(
                url,
                json={
                    "contents": [{"parts": parts}],
                    "generationConfig": {"temperature": 0.4, "responseMimeType": "application/json"},
                },
                timeout=25,
            )
            if resp.status_code == 200:
                data = resp.json()
                txt = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                txt = re.sub(r"^```(?:json)?\s*|\s*```$", "", txt, flags=re.DOTALL).strip()
                parsed = json.loads(txt)
                parsed["source"] = f"gemini ({model_name})"
                return parsed
            try:
                err_msg = resp.json().get("error", {}).get("message", "")[:120]
            except Exception:
                err_msg = ""
            last_err = f"HTTP {resp.status_code} ({model_name}): {err_msg}"
            # If the key itself is invalid (400/401/403), stop retrying other models
            if resp.status_code in (400, 401, 403) and ("API key" in err_msg or "API_KEY" in err_msg):
                break
        except Exception as exc:
            last_err = f"{model_name}: {str(exc)[:100]}"

    fallback = _local_smart_direct(prompt, store_name, address, phones)
    fallback["warning"] = f"تعذر الاتصال بـ Gemini ({last_err})، تم استخدام المخرج المحلي."
    return fallback


def _local_polish_scripts(
    store_name: str,
    headline: str,
    sub_headline: str,
    offer_badge: str,
    pillars: list,
    address: str,
    cta: str,
    dialect: str = "iraqi_ad",
) -> list[str]:
    st = (store_name or "متجرنا").strip()
    hl = (headline or "أحدث المنتجات والعروض").strip()
    sub = (sub_headline or "").strip()
    off = (offer_badge or "").strip()
    addr = (address or st).strip()
    cta_t = (cta or "اطلب الآن").strip()
    p_titles = []
    for pl in (pillars or [])[:3]:
        t = pl.get("title", "").strip() if isinstance(pl, dict) else str(pl).strip()
        if t:
            p_titles.append(t)
    p_line = "، ".join(p_titles) if p_titles else "جودة عالية وضمان حقيقي"

    if dialect == "fusha_luxury":
        cta_end = cta_t if "الآن" in cta_t else f"{cta_t} الآن"
        return [
            f"في {st}... حيثُ تَلتَقي الجودةُ الفائقةُ بالثقةِ الحقيقية.",
            f"نُقَدِّمُ لكُم {hl}{('، ' + sub) if sub else ''}، بأرقى المعاييرِ العالمية.",
            f"ومَعَ {off or 'عروضِنَا الحصرية'}... نوفّرُ لكُم {p_line} بكلِّ احترافية.",
            f"عنوانُنا: {addr}... خِدمةٌ سريعةٌ وضمانٌ يَمنَحُكُم راحةَ البال.",
            f"{cta_end}، وتواصلوا معنا عبر الأرقامِ الظاهرةِ على الشاشة.",
        ]
    # iraqi_ad: natural, warm, high-converting Baghdadi commercial voiceover
    return [
        f"تدوّر على الأصلي وبسعر يريّح بالك؟... أهلاً بيك بـ {st}!",
        f"يمّنا {hl}{('، ' + sub) if sub else ''}، كلشي تحتاجه ومن أرقى الماركات العالمية.",
        f"{(off + '! ') if off else ''}نوفّرلك {p_line}، بضمان حقيقي يطَمّن قلبك.",
        f"تگدر تزورنا بـ {addr}... وتوصيلنا سريع يوصلك لباب بيتك!",
        f"لا تفوّت العرض... {cta_t} وراسلنا أو اتصل هسه على الأرقام الظاهرة على الشاشة!",
    ]


def polish_commercial_scripts(
    scene_scripts: list[str],
    store_name: str = "",
    headline: str = "",
    sub_headline: str = "",
    offer_badge: str = "",
    pillars: list | None = None,
    address: str = "",
    cta: str = "اطلب الآن",
    dialect: str = "iraqi_ad",
    gemini_api_key: str = "",
) -> dict:
    """
    Polish 5 Arabic commercial voiceover lines into natural Iraqi commercial style
    or prestigious broadcast Fusha with breath pauses and light diacritics for TTS clarity.
    Uses Gemini text models (separate generous free quota from TTS) with instant local fallback.
    """
    dialect = dialect if dialect in ("iraqi_ad", "fusha_luxury") else "iraqi_ad"
    key = (gemini_api_key or "").strip()
    local_res = _local_polish_scripts(
        store_name, headline, sub_headline, offer_badge, pillars or [], address, cta, dialect
    )
    if not key:
        return {"scripts": local_res, "source": "local", "dialect": dialect}

    style_rule = (
        "لهجة عراقية بغدادية تجارية جذابة وطبيعية جداً وقريبة للقلب (مثل مذيعي الإعلانات العراقية المحترفين: "
        "يمّنا، تدوّر على، هسه، لباب بيتك، يريّح بالك). تجنّب الألفاظ المصرية أو المبالغة العامية غير المفهومة."
        if dialect == "iraqi_ad"
        else "لغة عربية فصحى إعلانية تلفزيونية فخمة ورزينة ذات هيبة، مع تشكيل خفيف ودقيق للكلمات الحساسة لضمان نطق صحيح 100%."
    )
    draft = "\n".join(f"{i+1}. {(s or '').strip()}" for i, s in enumerate((scene_scripts or [])[:5]))
    prompt = (
        "أنت كاتب نصوص إعلانات تلفزيونية وريلز عربي محترف.\n"
        f"أعد صياغة هذه الـ 5 مشاهد الإعلانية بأسلوب: {style_rule}\n"
        "قواعد إلزامية:\n"
        "- أرجع JSON فقط بصيغة: {\"scripts\": [\"...\", \"...\", \"...\", \"...\", \"...\"]} بدون أي نص إضافي.\n"
        "- كل مشهد جملة أو جملتين قصيرتين (7 إلى 15 كلمة) بإيقاع إعلاني مشوّق.\n"
        "- أضف علامات وقف تنفسية طبيعية (، و ...) بين العبارات ليكون الإلقاء الصوتي سلساً وواقعياً.\n"
        "- لا تكتب أرقام هواتف أو رموز أو إيموجي داخل النص الصوتي، قل (الأرقام الظاهرة على الشاشة).\n"
        "- حوّل علامة % إلى كلمة (بالمئة) ود.ع إلى (دينار عراقي).\n"
        f"اسم المتجر/المكتب: {store_name}\n"
        f"العنوان: {headline} | {sub_headline}\n"
        f"شارة العرض: {offer_badge}\n"
        f"الموقع: {address}\n"
        f"الدعوة للطلب: {cta}\n"
        f"النصوص الأولية:\n{draft}"
    )

    for model_name in ("gemini-2.5-flash", "gemini-2.0-flash", "gemini-flash-lite-latest"):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={key}"
        try:
            resp = requests.post(
                url,
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": 0.55, "responseMimeType": "application/json"},
                },
                timeout=18,
            )
            if resp.status_code == 200:
                txt = resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                txt = re.sub(r"^```(?:json)?\s*|\s*```$", "", txt, flags=re.DOTALL).strip()
                parsed = json.loads(txt)
                scripts = parsed.get("scripts")
                if isinstance(scripts, list) and len(scripts) == 5 and all(isinstance(x, str) and x.strip() for x in scripts):
                    return {"scripts": [x.strip() for x in scripts], "source": f"gemini ({model_name})", "dialect": dialect}
        except Exception:
            continue

    return {"scripts": local_res, "source": "local", "dialect": dialect}
