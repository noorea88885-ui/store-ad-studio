import asyncio
import os
import time
import edge_tts

ARABIC_VOICES = [
    {"id": "gemini:Charon", "name": "⭐ معلق إعلاني فخم وواقعي (رجل) - Gemini 3.8 AI", "accent": "عراقي/بشري", "gender": "ذكر"},
    {"id": "gemini:Orus", "name": "⭐ صوت حماسي وواثق (رجل) - Gemini 3.8 AI", "accent": "عراقي/بشري", "gender": "ذكر"},
    {"id": "gemini:Aoede", "name": "⭐ معلقة إعلانات دافئة (امرأة) - Gemini 3.8 AI", "accent": "عراقي/بشري", "gender": "أنثى"},
    {"id": "gemini:Kore", "name": "⭐ صوت نسائي راقٍ (امرأة) - Gemini 3.8 AI", "accent": "عراقي/بشري", "gender": "أنثى"},
    {"id": "gemini:Fenrir", "name": "⭐ صوت عميق ومهيب للشركات (رجل) - Gemini 3.8 AI", "accent": "عراقي/بشري", "gender": "ذكر"},
    {"id": "gemini:Puck", "name": "⭐ صوت شبابي حيوي للعروض والموبايلات (رجل) - Gemini 3.8 AI", "accent": "عراقي/بشري", "gender": "ذكر"},
    {"id": "gemini:Leda", "name": "⭐ صوت نسائي مقنع وناعم (امرأة) - Gemini 3.8 AI", "accent": "عراقي/بشري", "gender": "أنثى"},
    {"id": "gemini:Zephyr", "name": "⭐ صوت نسائي مشرق وحماسي للعروض (امرأة) - Gemini 3.8 AI", "accent": "عراقي/بشري", "gender": "أنثى"},
    {"id": "ar-IQ-BasselNeural", "name": "باسل - عراقي (رجل) - Edge مجاني", "accent": "عراقي", "gender": "ذكر"},
    {"id": "ar-IQ-RanaNeural", "name": "رنا - عراقي (امرأة) - Edge مجاني", "accent": "عراقي", "gender": "أنثى"},
    {"id": "ar-SA-HamedNeural", "name": "حامد - سعودي (رجل)", "accent": "سعودي", "gender": "ذكر"},
    {"id": "ar-SA-ZariyahNeural", "name": "زارية - سعودي (امرأة)", "accent": "سعودي", "gender": "أنثى"},
    {"id": "ar-EG-ShakirNeural", "name": "شاكر - مصري (رجل)", "accent": "مصري", "gender": "ذكر"},
    {"id": "ar-EG-SalmaNeural", "name": "سلمى - مصري (امرأة)", "accent": "مصري", "gender": "أنثى"},
    {"id": "ar-AE-HamdanNeural", "name": "حمدان - إماراتي (رجل)", "accent": "خليجي", "gender": "ذكر"},
    {"id": "ar-AE-FatimaNeural", "name": "فاطمة - إماراتي (امرأة)", "accent": "خليجي", "gender": "أنثى"},
    {"id": "ar-JO-TaimNeural", "name": "تيم - أردني (رجل)", "accent": "شامي", "gender": "ذكر"},
    {"id": "ar-JO-SanaNeural", "name": "سناء - أردني (امرأة)", "accent": "شامي", "gender": "أنثى"},
    {"id": "ar-SY-LaithNeural", "name": "ليث - سوري (رجل)", "accent": "شامي", "gender": "ذكر"},
    {"id": "ar-SY-AmanyNeural", "name": "أماني - سوري (امرأة)", "accent": "شامي", "gender": "أنثى"},
]


def generate_ad_script(
    store_name: str,
    product_name: str = "",
    price: str = "",
    old_price: str = "",
    discount: str = "",
    cta: str = "اطلب الآن",
    tone: str = "energetic",
    ad_type: str = "general_store",
    address: str = "",
) -> str:
    """Create a ready-to-read Arabic voiceover script for general store or product ads."""
    store = store_name.strip() or "متجرنا"
    product = product_name.strip() or "أحدث الأجهزة والمنتجات"
    cta_part = cta.strip() or "اطلب الآن"
    addr_part = f" عنواننا: {address.strip()}." if address.strip() else ""
    disc_part = f" مع {discount}" if discount.strip() else ""

    if ad_type == "general_store":
        return (
            f"مرحباً بكم في {store}! كل ما تحتاجونه في مكان واحد، تشكيلة واسعة من {product} بأعلى جودة وأفضل الأسعار{disc_part}. "
            f"تسوقوا بكل سهولة، نوفر لكم خدمة توصيل سريعة لباب البيت مع الدفع عند الاستلام لجميع المحافظات.{addr_part} "
            f"{cta_part} وتواصلوا معنا عبر رسائل الصفحة أو أرقامنا الظاهرة على الشاشة!"
        )
    if ad_type == "appliances_showroom":
        return (
            f"في {store}، نجمع لكم أحدث الأجهزة الكهربائية والمنزلية بجميع أصنافها وموديلاتها العالمية، مع ضمان حقيقي وأسعار تنافسية{disc_part}. "
            f"اطلبوا الآن واستمتعوا بتوصيل سريع لباب البيت والدفع عند الاستلام.{addr_part} "
            f"{cta_part} وزوروا معرضنا أو راسلونا الآن!"
        )
    if ad_type == "delivery_service":
        return (
            f"مع {store}، طلبك يوصلك لباب البيت بأسرع وقت وبأعلى أمان! "
            f"تشكيلة متكاملة من {product}، تجهيز فوري للطلبات، وتوصيل لجميع المناطق مع الدفع عند الاستلام.{addr_part} "
            f"{cta_part} ودع الباقي علينا!"
        )

    # Single product ad
    price_part = f"بسعر {price} فقط" if price.strip() else "بسعر منافس جداً"
    old_part = f" بدلاً من {old_price}" if old_price.strip() else ""

    if tone == "luxury":
        return (
            f"من {store}، نقدم لكم {product} بتصميم استثنائي وجودة عالية تليق بكم. "
            f"متوفر الآن {price_part}{old_part}{disc_part}. "
            f"الكمية محدودة، {cta_part} واستمتع بتجربة تسوق فاخرة."
        )
    if tone == "calm":
        return (
            f"مرحباً بكم في {store}. إذا كنتم تبحثون عن {product} يجمع بين الأناقة والعملية، "
            f"فهذا العرض لكم. احصلوا عليه الآن {price_part}{old_part}{disc_part}. "
            f"{cta_part} وتواصلوا معنا عبر رسائل الصفحة."
        )
    return (
        f"عرض خاص ومحدود من {store}! وصل حديثاً {product} بأعلى جودة وأفضل أداء. "
        f"لا تفوّت الفرصة، متوفر الآن {price_part}{old_part}{disc_part}! "
        f"{cta_part} قبل نفاد الكمية!"
    )


async def _synthesize_edge_tts(text: str, voice: str, rate: str, pitch: str, out_path: str) -> None:
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
    await communicate.save(out_path)


def generate_voiceover(
    text: str,
    output_dir: str,
    voice: str = "ar-IQ-BasselNeural",
    rate: str = "+0%",
    pitch: str = "+0Hz",
) -> dict:
    """Synthesize Arabic voiceover MP3 using Microsoft Edge Neural TTS."""
    if not text or not text.strip():
        raise ValueError("نص التعليق الصوتي فارغ.")

    os.makedirs(output_dir, exist_ok=True)
    filename = f"ad_voice_{int(time.time() * 1000)}.mp3"
    out_path = os.path.join(output_dir, filename)

    asyncio.run(_synthesize_edge_tts(text.strip(), voice, rate, pitch, out_path))

    return {
        "filename": filename,
        "path": out_path,
        "voice": voice,
        "size_bytes": os.path.getsize(out_path),
    }
