"""
20 Completely Distinct, Prestigious Animated Commercial Video Models (HTML5/CSS3/SVG + Google Cairo).
Each model features its own unique motion language, layout architecture, lighting mood,
and transition choreography across all 5 synchronized ad scenes (Hook -> Showcase -> Pillars -> Location -> CTA).
"""
from __future__ import annotations

import html
import json

CINEMATIC_MODELS: list[dict] = [
    {"id": "noir_spotlight", "num": "01", "name_ar": "كشّاف سينمائي فاخر", "name_en": "Noir Spotlight", "mood": "فاخر", "accent": "#e8b954", "bg": "#050507", "theme_fallback": "luxury_noir_gold", "layout_fallback": "corporate_showcase", "desc": "كشّاف ذهبي دوّار ولمعة معدنية وشعار الألماس"},
    {"id": "cyber_kinetic", "num": "02", "name_ar": "ضربات نصية خاطفة", "name_en": "Kinetic Impact", "mood": "حركي", "accent": "#38bdf8", "bg": "#050814", "theme_fallback": "modern_cobalt", "layout_fallback": "flash_sale", "desc": "دخول نصوص خاطف واهتزاز وموجات طاقة زرقاء"},
    {"id": "split_curtain", "num": "03", "name_ar": "ستارة انقسام فاخرة", "name_en": "Editorial Split", "mood": "فاخر", "accent": "#e6bc82", "bg": "#1f1611", "theme_fallback": "espresso_bronze", "layout_fallback": "split_hero", "desc": "انقسام عاجي × إسبرسو بحركة ستارة متقابلة"},
    {"id": "floating_3d_cards", "num": "04", "name_ar": "بطاقات ثلاثية الأبعاد", "name_en": "3D Carousel", "mood": "3D", "accent": "#34d399", "bg": "#051c19", "theme_fallback": "royal_emerald", "layout_fallback": "glass_stack", "desc": "بطاقات 3D تدور بعمق حقيقي فوق شبكة متوهّجة"},
    {"id": "flash_promo_red", "num": "05", "name_ar": "بوستر العروض النارية", "name_en": "Flash Promo Punch", "mood": "عروض", "accent": "#fbbf24", "bg": "#3b060f", "theme_fallback": "crimson_flash", "layout_fallback": "flash_sale", "desc": "أشرطة مائلة متحركة وختم عروض نابض"},
    {"id": "liquid_ivory_light", "num": "06", "name_ar": "الأبيض الفاخر الهادئ", "name_en": "Minimal Pearl", "mood": "أبيض", "accent": "#1d4ed8", "bg": "#f8fafc", "theme_fallback": "ivory_minimal", "layout_fallback": "minimal_frame", "desc": "أبيض آبل مشرق مع إضاءة أورورا وكشف ناعم"},
    {"id": "golden_arch_royal", "num": "07", "name_ar": "البوابة الملكية المرسومة", "name_en": "Royal Arch Draw", "mood": "رسمي", "accent": "#d4af37", "bg": "#09142b", "theme_fallback": "law_navy_gold", "layout_fallback": "editorial_grid", "desc": "بوابة ذهبية ملكية تُرسم حياً بالـ SVG وشرارات"},
    {"id": "ticker_broadcast", "num": "08", "name_ar": "شاشة أخبار وبث مباشر", "name_en": "TV Broadcast", "mood": "بث مباشر", "accent": "#dc2626", "bg": "#0f172a", "theme_fallback": "slate_silver", "layout_fallback": "magazine_banner", "desc": "شارة بث مباشر وشريط ماركات إخباري متحرك"},
    {"id": "circular_iris_reveal", "num": "09", "name_ar": "كشف الدائرة والمدارات", "name_en": "Iris & Orbit", "mood": "حركي", "accent": "#f9a8d4", "bg": "#1d0618", "theme_fallback": "beauty_rose", "layout_fallback": "spotlight_circle", "desc": "كشف دائري سينمائي وحلقات مدارية دوّارة"},
    {"id": "mask_wipe_kinetic", "num": "10", "name_ar": "المسح الحركي الخاطف", "name_en": "Mask Wipe Kinetic", "mood": "حركي", "accent": "#f97316", "bg": "#0b0d12", "theme_fallback": "auto_carbon_orange", "layout_fallback": "diagonal_stripe", "desc": "أشرطة برتقالية خاطفة تكشف النصوص وخطوط سرعة"},
    {"id": "emerald_vault", "num": "11", "name_ar": "الخزنة الزمردية الملكية", "name_en": "Emerald Vault", "mood": "فاخر", "accent": "#10b981", "bg": "#041411", "theme_fallback": "royal_emerald", "layout_fallback": "split_hero", "desc": "أبواب زمردية تفتح على العرض بوهج ذهبي"},
    {"id": "neon_synthwave", "num": "12", "name_ar": "أفق النيون المستقبلي", "name_en": "Horizon Neon", "mood": "تقني", "accent": "#e879f9", "bg": "#120624", "theme_fallback": "neon_violet", "layout_fallback": "glass_stack", "desc": "شبكة أفق ثلاثية الأبعاد تندفع نحو الكاميرا"},
    {"id": "marble_gallery", "num": "13", "name_ar": "المعرض الرملي الراقي", "name_en": "Sand Atelier", "mood": "أبيض", "accent": "#b45309", "bg": "#f5efe6", "theme_fallback": "pearl_gold", "layout_fallback": "minimal_frame", "desc": "ألوان رملية وبرونزية راقية كالمعارض الفنية"},
    {"id": "diagonal_slice", "num": "14", "name_ar": "التقطيع القطري الحركي", "name_en": "Diagonal Slice", "mood": "حركي", "accent": "#22d3ee", "bg": "#051923", "theme_fallback": "midnight_teal", "layout_fallback": "diagonal_stripe", "desc": "شرائح مائلة تنفتح بتزامن خاطف بكل مشهد"},
    {"id": "aperture_lens", "num": "15", "name_ar": "عدسة الكاميرا السينمائية", "name_en": "Aperture Lens", "mood": "رسمي", "accent": "#e2e8f0", "bg": "#0c0f16", "theme_fallback": "slate_silver", "layout_fallback": "spotlight_circle", "desc": "حلقات عدسة فضية دوّارة وتركيز كاميرا حاد"},
    {"id": "ribbon_royal", "num": "16", "name_ar": "الشرائط المخملية الملكية", "name_en": "Velvet Ribbon", "mood": "فاخر", "accent": "#f4c067", "bg": "#210712", "theme_fallback": "ruby_velvet", "layout_fallback": "editorial_grid", "desc": "خلفية ياقوتية مع شرائط حريرية ذهبية متموّجة"},
    {"id": "prism_glass", "num": "17", "name_ar": "المنشور الزجاجي الكريستالي", "name_en": "Crystal Prism", "mood": "تقني", "accent": "#60a5fa", "bg": "#071124", "theme_fallback": "modern_cobalt", "layout_fallback": "glass_stack", "desc": "أشكال كريستالية زجاجية عائمة مع انعكاس ضوئي"},
    {"id": "urgency_poster", "num": "18", "name_ar": "بوستر التخفيضات السريع", "name_en": "Urgency Poster", "mood": "عروض", "accent": "#facc15", "bg": "#111111", "theme_fallback": "auto_carbon_orange", "layout_fallback": "flash_sale", "desc": "أصفر × أسود جريء جداً مع شريط طوارئ عروض"},
    {"id": "swiss_grid", "num": "19", "name_ar": "الشبكة السويسرية الجريئة", "name_en": "Swiss Editorial", "mood": "رسمي", "accent": "#ef4444", "bg": "#ffffff", "theme_fallback": "ivory_minimal", "layout_fallback": "sidebar_accent", "desc": "تصميم سويسري حاد أبيض وأسود وأحمر قرمزي"},
    {"id": "aurora_midnight", "num": "20", "name_ar": "الشفق القطبي الفاخر", "name_en": "Aurora Midnight", "mood": "تقني", "accent": "#2dd4bf", "bg": "#040b18", "theme_fallback": "midnight_teal", "layout_fallback": "corporate_showcase", "desc": "أمواج ضوء قطبية متمايلة خلف زجاج فاخر"},
]

MODEL_BY_ID = {m["id"]: m for m in CINEMATIC_MODELS}


def get_cinematic_models_catalog() -> dict:
    return {"total": len(CINEMATIC_MODELS), "models": CINEMATIC_MODELS}


# Signature styling definitions for each of the 20 models (unique bg, motion, frame, entrance, accent!)
MODEL_CONFIGS: dict[str, dict] = {
    "noir_spotlight": {"bg": "#050507", "fg": "#f8f4ea", "mut": "#cbbd9c", "ac": "#e8b954", "ac2": "#fff0b8", "btn_fg": "#120d04", "motion": "spotlight", "light": False, "card": "rgba(18,16,12,0.78)", "rad": "28px"},
    "cyber_kinetic": {"bg": "#050814", "fg": "#ffffff", "mut": "#a5c8f2", "ac": "#38bdf8", "ac2": "#818cf8", "btn_fg": "#02101c", "motion": "slam", "light": False, "card": "rgba(10,24,54,0.78)", "rad": "14px"},
    "split_curtain": {"bg": "#1f1611", "fg": "#f7f2e8", "mut": "#5c4330", "ac": "#9c6628", "ac2": "#f0cb90", "btn_fg": "#1e140e", "motion": "curtain", "light": False, "card": "rgba(31,22,17,0.92)", "rad": "6px", "split_bot": "#f7f2e8", "split_fg": "#1f1611"},
    "floating_3d_cards": {"bg": "#041a16", "fg": "#f0fdf9", "mut": "#a7dfd0", "ac": "#34d399", "ac2": "#f5c451", "btn_fg": "#021c15", "motion": "cards3d", "light": False, "card": "rgba(12,56,48,0.88)", "rad": "30px"},
    "flash_promo_red": {"bg": "#36050e", "fg": "#ffffff", "mut": "#fde2b8", "ac": "#fbbf24", "ac2": "#fb7185", "btn_fg": "#280508", "motion": "ribbons", "light": False, "card": "rgba(74,10,22,0.85)", "rad": "16px"},
    "liquid_ivory_light": {"bg": "#fafbfd", "fg": "#0f172a", "mut": "#475569", "ac": "#1d4ed8", "ac2": "#7c3aed", "btn_fg": "#ffffff", "motion": "aurora_light", "light": True, "card": "rgba(255,255,255,0.86)", "rad": "26px"},
    "golden_arch_royal": {"bg": "#09142b", "fg": "#f8fafc", "mut": "#c6d4ea", "ac": "#d4af37", "ac2": "#f5df8c", "btn_fg": "#0a111f", "motion": "arch_draw", "light": False, "card": "rgba(16,32,64,0.80)", "rad": "24px"},
    "ticker_broadcast": {"bg": "#0f172a", "fg": "#ffffff", "mut": "#cbd5e1", "ac": "#dc2626", "ac2": "#f59e0b", "btn_fg": "#ffffff", "motion": "broadcast", "light": False, "card": "rgba(30,41,59,0.92)", "rad": "10px"},
    "circular_iris_reveal": {"bg": "#1d0618", "fg": "#fff5fa", "mut": "#f5c2df", "ac": "#f9a8d4", "ac2": "#fbbf24", "btn_fg": "#240618", "motion": "iris", "light": False, "card": "rgba(56,12,44,0.84)", "rad": "99px"},
    "mask_wipe_kinetic": {"bg": "#0b0d12", "fg": "#f8fafc", "mut": "#cbd5e1", "ac": "#f97316", "ac2": "#fdba74", "btn_fg": "#180a02", "motion": "wipe", "light": False, "card": "rgba(22,26,34,0.88)", "rad": "8px"},
    "emerald_vault": {"bg": "#03120f", "fg": "#f4fcf9", "mut": "#a6d6c6", "ac": "#10b981", "ac2": "#f0c965", "btn_fg": "#021811", "motion": "vault", "light": False, "card": "rgba(8,40,32,0.86)", "rad": "22px"},
    "neon_synthwave": {"bg": "#120624", "fg": "#faf5ff", "mut": "#d8b4fe", "ac": "#e879f9", "ac2": "#38bdf8", "btn_fg": "#1a042e", "motion": "synthwave", "light": False, "card": "rgba(32,12,62,0.84)", "rad": "20px"},
    "marble_gallery": {"bg": "#f5efe6", "fg": "#261e17", "mut": "#6b5a4b", "ac": "#b45309", "ac2": "#d97706", "btn_fg": "#ffffff", "motion": "atelier", "light": True, "card": "rgba(255,252,246,0.92)", "rad": "4px"},
    "diagonal_slice": {"bg": "#051923", "fg": "#f0f9ff", "mut": "#bae6fd", "ac": "#22d3ee", "ac2": "#0ea5e9", "btn_fg": "#03141c", "motion": "diag_slice", "light": False, "card": "rgba(10,40,56,0.86)", "rad": "14px"},
    "aperture_lens": {"bg": "#0c0f16", "fg": "#f8fafc", "mut": "#cbd5e1", "ac": "#e2e8f0", "ac2": "#94a3b8", "btn_fg": "#0c0f16", "motion": "aperture", "light": False, "card": "rgba(24,30,42,0.84)", "rad": "28px"},
    "ribbon_royal": {"bg": "#210712", "fg": "#fff7f9", "mut": "#e2b8c7", "ac": "#f4c067", "ac2": "#f8dba0", "btn_fg": "#22060f", "motion": "velvet", "light": False, "card": "rgba(56,14,32,0.84)", "rad": "26px"},
    "prism_glass": {"bg": "#071124", "fg": "#f8fafc", "mut": "#bfdbfe", "ac": "#60a5fa", "ac2": "#c084fc", "btn_fg": "#061022", "motion": "prism", "light": False, "card": "rgba(20,38,74,0.68)", "rad": "30px"},
    "urgency_poster": {"bg": "#111111", "fg": "#ffffff", "mut": "#e5e5e5", "ac": "#facc15", "ac2": "#fde047", "btn_fg": "#111111", "motion": "urgency", "light": False, "card": "rgba(28,28,28,0.92)", "rad": "8px"},
    "swiss_grid": {"bg": "#ffffff", "fg": "#111111", "mut": "#444444", "ac": "#ef4444", "ac2": "#111111", "btn_fg": "#ffffff", "motion": "swiss", "light": True, "card": "rgba(248,248,248,0.96)", "rad": "0px"},
    "aurora_midnight": {"bg": "#040b18", "fg": "#f0fdfa", "mut": "#99f6e4", "ac": "#2dd4bf", "ac2": "#818cf8", "btn_fg": "#031a17", "motion": "aurora_dark", "light": False, "card": "rgba(10,24,48,0.72)", "rad": "28px"},
}


def build_model_html(
    model_id: str,
    width: int,
    height: int,
    store_name: str,
    headline: str,
    sub_headline: str,
    badge_text: str = "وجهتكم الأولى للتسوق",
    pillars: list | None = None,
    brands: list[str] | None = None,
    address: str = "",
    phones: list[str] | None = None,
    cta: str = "اطلب الآن",
    scene_scripts: list[str] | None = None,
    scene_bounds: list[dict] | None = None,
    logo_uri: str = "",
    showcase_uri: str = "",
    scene_uris: dict[str, str] | None = None,
    enable_captions: bool = True,
    show_watermark: bool = True,
    autoplay: bool = False,
    offer_badge: str = "",
) -> str:
    """Build a full 5-scene animated HTML5/CSS3/SVG commercial tailored to one of the 20 signature models."""
    cfg = MODEL_CONFIGS.get(model_id, MODEL_CONFIGS["noir_spotlight"])
    meta = MODEL_BY_ID.get(model_id, CINEMATIC_MODELS[0])
    motion = cfg["motion"]
    s = min(width / 720.0, height / 1280.0) if width <= height else min(width / 1280.0, height / 720.0)

    bounds = scene_bounds or [{"index": i, "start": i * 3.0, "end": (i + 1) * 3.0, "duration": 3.0} for i in range(5)]
    scripts = scene_scripts or ["", "", "", "", ""]
    while len(scripts) < 5:
        scripts.append("")
    s_uris = scene_uris or {}
    img0 = s_uris.get("0", "")
    img1 = s_uris.get("1", "") or showcase_uri
    img2 = s_uris.get("2", "")
    img3 = s_uris.get("3", "")

    st_name = html.escape(store_name.strip() or "متجرنا")
    hl = html.escape(headline.strip() or "أحدث الأجهزة الكهربائية والمنزلية")
    sub = html.escape(sub_headline.strip() or "جودة عالية وأسعار منافسة")
    bdg = html.escape(badge_text.strip() or "وجهتكم الأولى للتسوق")
    off_txt = html.escape((offer_badge or "").strip())
    addr = html.escape(address.strip() or st_name)
    cta_e = html.escape(cta.strip() or "اطلب الآن")
    ph_list = [html.escape(x.strip()) for x in (phones or []) if x.strip()][:2]
    br_list = [html.escape(x.strip()) for x in (brands or []) if x.strip()][:8]

    pl_items = []
    for i_p, pl in enumerate((pillars or [
        {"title": "البيع بالنقد", "desc": "أسعار منافسة وعروض مستمرة"},
        {"title": "البيع بالأقساط", "desc": "دفعات ميسّرة تناسب الجميع"},
        {"title": "البيع بالجملة", "desc": "تجهيز خاص للمحال والتجار"},
    ])[:3]):
        if isinstance(pl, dict):
            pl_items.append((html.escape(pl.get("title", "")), html.escape(pl.get("desc", ""))))
        else:
            pl_items.append((html.escape(str(pl)), ""))

    logo_html = (
        f'<div class="emblem"><img src="{logo_uri}" alt="logo"/></div>'
        if logo_uri
        else f'''<div class="emblem"><svg viewBox="0 0 64 64" width="{int(84*s)}" height="{int(84*s)}" fill="none">
          <polygon points="32,4 58,18 58,46 32,60 6,46 6,18" stroke="{cfg['ac']}" stroke-width="2.6"/>
          <path d="M32 14 L46 32 L32 50 L18 32 Z" fill="{cfg['ac']}"/></svg></div>'''
    )

    def _photo_card(src_uri: str, fallback_html: str, show_offer: bool = False) -> str:
        seal = f'<div class="offer-seal" id="offerSeal">{off_txt}</div>' if (show_offer and off_txt) else ""
        if src_uri:
            return (
                f'<div class="photo-card">'
                f'<img class="ph-blur" src="{src_uri}" alt=""/>'
                f'<img class="ph-main" src="{src_uri}" alt=""/>'
                f'{seal}</div>'
            )
        return f'<div class="hero-card">{seal}{fallback_html}</div>'

    pillars_html = "".join(
        f'''<div class="p-card" id="pc-{i}">
              <div class="p-num">0{i+1}</div>
              <div class="p-body"><div class="p-t">{t}</div>{f'<div class="p-d">{d}</div>' if d else ''}</div>
            </div>'''
        for i, (t, d) in enumerate(pl_items)
    )
    brands_html = "".join(f'<span class="b-chip">{b}</span>' for b in br_list)
    phones_html = "".join(f'<div class="ph-pill" dir="ltr">{ph}</div>' for ph in ph_list)

    # Unique ambient background layer markup per motion archetype
    bg_layer = ""
    if motion == "spotlight":
        bg_layer = '<div class="beam" id="amb1"></div><div id="dusts"></div><div class="flare" id="amb2"></div>'
    elif motion == "slam":
        bg_layer = '<div class="ring-fx" id="amb1"></div><div class="ring-fx" id="amb2"></div><div class="flash-fx" id="flash"></div>'
    elif motion == "curtain":
        bg_layer = '<div class="curt-top" id="amb1"></div><div class="curt-bot" id="amb2"></div><div class="curt-line" id="amb3"></div>'
    elif motion in ("cards3d", "synthwave"):
        bg_layer = '<div class="grid-floor" id="amb1"></div><div class="horizon-glow"></div>'
    elif motion in ("ribbons", "urgency"):
        bg_layer = f'<div class="rib-top" id="amb1">★ {st_name} ★ {bdg} ★ {cta_e} ★ {st_name} ★ {bdg} ★</div><div class="rib-bot" id="amb2">⚡ {hl} • {st_name} • {hl} • {st_name} ⚡</div>'
    elif motion in ("aurora_light", "aurora_dark"):
        bg_layer = '<div class="ablob b1" id="amb1"></div><div class="ablob b2" id="amb2"></div><div class="ablob b3" id="amb3"></div>'
    elif motion == "arch_draw":
        bg_layer = f'<svg class="svg-arch" viewBox="0 0 720 1280" fill="none" preserveAspectRatio="none"><path id="arch1" d="M 64 1170 L 64 360 A 296 296 0 0 1 656 360 L 656 1170 Z" stroke="{cfg["ac"]}" stroke-width="3.5" stroke-dasharray="3200" stroke-dashoffset="3200"/><path id="arch2" d="M 92 1142 L 92 360 A 268 268 0 0 1 628 360 L 628 1142 Z" stroke="{cfg["ac2"]}" stroke-opacity="0.4" stroke-width="1.6" stroke-dasharray="2950" stroke-dashoffset="2950"/></svg><div id="sparks"></div>'
    elif motion == "broadcast":
        bg_layer = f'<div class="live-tag"><span class="live-dot" id="amb1"></span>مباشر</div><div class="tv-ticker"><div id="amb2">★ {" ★ ".join(br_list) if br_list else st_name} ★ ضمان حقيقي وتوصيل سريع ★ {st_name} ★</div></div>'
    elif motion in ("iris", "aperture"):
        bg_layer = '<div class="orbit o1" id="amb1"></div><div class="orbit o2" id="amb2"></div><div class="orbit o3"></div>'
    elif motion in ("wipe", "diag_slice"):
        bg_layer = '<div class="speed-wrap" id="speeds"></div><div class="diag-top" id="amb1"></div>'
    elif motion == "vault":
        bg_layer = '<div class="vault-l" id="amb1"></div><div class="vault-r" id="amb2"></div><div class="vault-glow"></div>'
    elif motion == "atelier":
        bg_layer = '<div class="mat-frame"></div>'
    elif motion == "velvet":
        bg_layer = '<div class="silk s1" id="amb1"></div><div class="silk s2" id="amb2"></div>'
    elif motion == "prism":
        bg_layer = '<div class="prism pr1" id="amb1"></div><div class="prism pr2" id="amb2"></div><div class="prism pr3" id="amb3"></div>'
    elif motion == "swiss":
        bg_layer = '<div class="swiss-bar"></div><div class="swiss-rule"></div>'

    wm_html = f'<div class="wm">{st_name}</div>' if show_watermark else ""
    cap_html = '<div class="cap" id="cap"></div>' if enable_captions else ""
    hud_html = (
        f'<div class="hud"><button id="pp" type="button">⏸</button>'
        + "".join(f'<button type="button" data-sc="{i}" class="{"on" if i==0 else ""}">{i+1}</button>' for i in range(5))
        + '</div>'
        if autoplay else ""
    )

    bounds_js = json.dumps(bounds)
    scripts_js = json.dumps(scripts, ensure_ascii=False)
    is_light = "true" if cfg["light"] else "false"
    auto_js = """
    let playing = true, curT = 0, lastTs = performance.now();
    const totalD = SCENES[SCENES.length-1].end;
    const pp = document.getElementById('pp');
    if (pp) pp.onclick = () => { playing = !playing; pp.textContent = playing ? '⏸' : '▶'; };
    document.querySelectorAll('[data-sc]').forEach(b => b.onclick = () => {
      curT = SCENES[parseInt(b.dataset.sc, 10)].start + 0.05; window.__seek(curT);
    });
    function loop(now){
      const dt = Math.min(0.05, (now - lastTs)/1000); lastTs = now;
      if (playing) { curT = (curT + dt) % totalD; window.__seek(curT); }
      requestAnimationFrame(loop);
    }
    requestAnimationFrame(loop);
    """ if autoplay else "window.__seek(0);"

    return f"""<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="UTF-8"/>
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800;900&display=swap" rel="stylesheet"/>
<style>
:root{{--s:{s:.4f};--bg:{cfg['bg']};--fg:{cfg['fg']};--mut:{cfg['mut']};--ac:{cfg['ac']};--ac2:{cfg['ac2']};--bfg:{cfg['btn_fg']};--card:{cfg['card']};--rad:{cfg['rad']}}}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:{width}px;height:{height}px;overflow:hidden;font-family:'Cairo',Tahoma,sans-serif;background:var(--bg);color:var(--fg)}}
#stage{{position:relative;width:{width}px;height:{height}px;overflow:hidden;background:var(--bg)}}
.amb{{position:absolute;inset:0;pointer-events:none;z-index:1;overflow:hidden}}
/* Signature ambient FX */
.beam{{position:absolute;top:-22%;left:50%;width:130%;height:110%;margin-left:-65%;background:conic-gradient(from 165deg at 50% 0%,transparent 0deg,rgba(232,185,84,0.20) 14deg,rgba(255,235,175,0.06) 28deg,transparent 44deg);transform-origin:50% 0%;filter:blur(10px)}}
.flare{{position:absolute;top:0;bottom:0;width:calc(180px * var(--s));background:linear-gradient(90deg,transparent,rgba(255,240,190,0.16),transparent);transform:skewX(-18deg)}}
.dust{{position:absolute;border-radius:50%;background:var(--ac2)}}
.ring-fx{{position:absolute;left:50%;top:50%;border-radius:50%;border:3px solid var(--ac);transform:translate(-50%,-50%)}}
.flash-fx{{position:absolute;inset:0;background:var(--ac);opacity:0}}
.curt-top{{position:absolute;top:0;left:0;right:0;height:50%;background:{cfg['bg']}}}
.curt-bot{{position:absolute;bottom:0;left:0;right:0;height:50%;background:{cfg.get('split_bot','rgba(255,255,255,0.05)')}}}
.curt-line{{position:absolute;top:50%;left:0;height:calc(5px * var(--s));background:var(--ac)}}
.grid-floor{{position:absolute;bottom:-12%;left:-20%;right:-20%;height:44%;transform:rotateX(68deg);background-image:linear-gradient(var(--ac) 1.5px,transparent 1.5px),linear-gradient(90deg,var(--ac) 1.5px,transparent 1.5px);background-size:calc(62px * var(--s)) calc(62px * var(--s));opacity:0.22}}
.horizon-glow{{position:absolute;left:0;right:0;bottom:26%;height:calc(90px * var(--s));background:radial-gradient(ellipse,var(--ac),transparent 72%);opacity:0.35}}
.rib-top,.rib-bot{{position:absolute;left:-25%;width:150%;padding:calc(12px * var(--s)) 0;background:var(--ac);color:var(--bfg);font-size:calc(24px * var(--s));font-weight:900;white-space:nowrap;text-align:center;transform:rotate(-3.5deg);box-shadow:0 8px 28px rgba(0,0,0,0.45)}}
.rib-top{{top:calc(108px * var(--s))}} .rib-bot{{bottom:calc(146px * var(--s))}}
.ablob{{position:absolute;border-radius:50%;filter:blur(calc(72px * var(--s)));opacity:0.46}}
.b1{{width:calc(500px * var(--s));height:calc(500px * var(--s));background:var(--ac)}}
.b2{{width:calc(440px * var(--s));height:calc(440px * var(--s));background:var(--ac2)}}
.b3{{width:calc(380px * var(--s));height:calc(380px * var(--s));background:{'#a7f3d0' if cfg['light'] else '#38bdf8'};opacity:0.30}}
.svg-arch{{position:absolute;inset:0;width:100%;height:100%}}
.spark{{position:absolute;width:3px;height:14px;border-radius:99px;background:linear-gradient(var(--ac2),transparent)}}
.live-tag{{position:absolute;top:calc(42px * var(--s));left:calc(38px * var(--s));display:flex;align-items:center;gap:8px;padding:calc(8px * var(--s)) calc(18px * var(--s));border-radius:8px;background:var(--ac);color:#fff;font-size:calc(20px * var(--s));font-weight:900}}
.live-dot{{width:10px;height:10px;border-radius:50%;background:#fff}}
.tv-ticker{{position:absolute;bottom:calc(20px * var(--s));left:0;right:0;height:calc(54px * var(--s));background:rgba(0,0,0,0.68);border-top:2px solid var(--ac2);display:flex;align-items:center;overflow:hidden;font-size:calc(22px * var(--s));font-weight:800;color:var(--ac2);white-space:nowrap}}
.orbit{{position:absolute;left:50%;top:50%;border-radius:50%;transform:translate(-50%,-50%)}}
.o1{{width:calc(560px * var(--s));height:calc(560px * var(--s));border:2.5px dashed var(--ac);opacity:0.42}}
.o2{{width:calc(660px * var(--s));height:calc(660px * var(--s));border:1.5px solid var(--ac2);opacity:0.30}}
.o3{{width:calc(440px * var(--s));height:calc(440px * var(--s));background:radial-gradient(circle,var(--ac),transparent 72%);opacity:0.14}}
.spd{{position:absolute;height:2.5px;background:linear-gradient(90deg,transparent,var(--ac),transparent);opacity:0.32}}
.diag-top{{position:absolute;top:0;left:0;right:0;height:calc(160px * var(--s));background:linear-gradient(135deg,var(--ac),transparent);opacity:0.22;clip-path:polygon(0 0,100% 0,100% 35%,0 100%)}}
.vault-l,.vault-r{{position:absolute;top:0;bottom:0;width:50%;background:linear-gradient(180deg,rgba(16,185,129,0.22),rgba(0,0,0,0.8));border-color:var(--ac);border-style:solid;border-width:0}}
.vault-l{{left:0;border-right-width:3px}} .vault-r{{right:0;border-left-width:3px}}
.mat-frame{{position:absolute;inset:calc(26px * var(--s));border:2px solid var(--ac);opacity:0.45}}
.silk{{position:absolute;left:-20%;width:140%;height:calc(220px * var(--s));border-radius:50%;filter:blur(48px);opacity:0.24}}
.s1{{top:14%;background:var(--ac)}} .s2{{bottom:16%;background:var(--ac2)}}
.prism{{position:absolute;border:1.5px solid rgba(255,255,255,0.24);background:linear-gradient(135deg,rgba(255,255,255,0.10),transparent);backdrop-filter:blur(6px)}}
.pr1{{width:calc(260px * var(--s));height:calc(260px * var(--s));top:10%;right:-40px;transform:rotate(28deg)}}
.pr2{{width:calc(220px * var(--s));height:calc(220px * var(--s));bottom:18%;left:-40px;transform:rotate(-20deg)}}
.pr3{{width:calc(140px * var(--s));height:calc(140px * var(--s));top:44%;left:14%;transform:rotate(45deg);border-color:var(--ac)}}
.swiss-bar{{position:absolute;top:0;bottom:0;right:0;width:calc(28px * var(--s));background:var(--ac)}}
.swiss-rule{{position:absolute;top:calc(96px * var(--s));left:0;right:0;height:2px;background:#111}}
/* Scenes */
.scene{{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:calc(115px * var(--s)) calc(46px * var(--s)) calc(175px * var(--s));text-align:center;gap:calc(22px * var(--s));opacity:0;z-index:10;pointer-events:none}}
.emblem{{width:calc(148px * var(--s));height:calc(148px * var(--s));border-radius:calc(36px * var(--s));background:rgba(12,14,20,{'0.08' if cfg['light'] else '0.78'});border:2px solid var(--ac);display:grid;place-items:center;box-shadow:0 0 60px color-mix(in srgb,var(--ac) 32%,transparent)}}
.emblem img{{width:78%;height:78%;object-fit:contain}}
.pill{{display:inline-flex;align-items:center;gap:10px;padding:calc(9px * var(--s)) calc(26px * var(--s));border-radius:99px;background:var(--card);border:1.5px solid var(--ac);color:var(--ac2);font-size:calc(22px * var(--s));font-weight:700}}
.pill .pdot{{width:9px;height:9px;border-radius:50%;background:var(--ac)}}
.hero-title{{font-size:calc(58px * var(--s));font-weight:900;line-height:1.22;color:{'#111' if cfg['light'] else '#fff'};text-shadow:{'none' if cfg['light'] else '0 8px 30px rgba(0,0,0,0.45)'}}}
.hero-accent{{color:var(--ac)}}
.hero-sub{{font-size:calc(29px * var(--s));font-weight:600;color:var(--mut);line-height:1.45;max-width:92%}}
.divider{{height:2.5px;width:calc(220px * var(--s));background:linear-gradient(90deg,transparent,var(--ac),transparent)}}
.hero-card{{position:relative;width:94%;padding:calc(44px * var(--s)) calc(28px * var(--s));border-radius:var(--rad);background:var(--card);border:1.5px solid var(--ac);box-shadow:0 24px 60px rgba(0,0,0,{'0.10' if cfg['light'] else '0.45'})}}
.photo-card{{position:relative;width:94%;height:calc(540px * var(--s));border-radius:var(--rad);overflow:hidden;border:2px solid var(--ac);background:rgba(8,10,16,0.65);box-shadow:0 26px 64px rgba(0,0,0,0.48)}}
.photo-card .ph-blur{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:blur(22px) brightness(0.46);transform:scale(1.14);opacity:0.9}}
.photo-card .ph-main{{position:relative;z-index:2;width:100%;height:100%;object-fit:contain;padding:calc(12px * var(--s));filter:drop-shadow(0 16px 28px rgba(0,0,0,0.52));transform-origin:center center}}
.offer-seal{{position:absolute;top:calc(16px * var(--s));left:calc(16px * var(--s));z-index:6;padding:calc(9px * var(--s)) calc(22px * var(--s));border-radius:99px;background:linear-gradient(135deg,var(--ac),var(--ac2));color:var(--bfg);font-size:calc(21px * var(--s));font-weight:900;box-shadow:0 10px 28px rgba(0,0,0,0.42),0 0 24px color-mix(in srgb,var(--ac) 50%,transparent);border:1.5px solid rgba(255,255,255,0.62);white-space:nowrap}}
.offer-cta-pill{{display:inline-flex;align-items:center;gap:8px;padding:calc(8px * var(--s)) calc(24px * var(--s));border-radius:99px;background:linear-gradient(135deg,var(--ac),var(--ac2));color:var(--bfg);font-size:calc(22px * var(--s));font-weight:900;box-shadow:0 8px 24px rgba(0,0,0,0.38)}}
.brands{{display:flex;flex-wrap:wrap;justify-content:center;gap:calc(10px * var(--s));margin-top:calc(8px * var(--s))}}
.b-chip{{padding:calc(7px * var(--s)) calc(18px * var(--s));border-radius:99px;background:var(--card);border:1px solid var(--ac);color:var(--fg);font-size:calc(19px * var(--s));font-weight:700}}
.p-list{{width:94%;display:flex;flex-direction:column;gap:calc(16px * var(--s))}}
.p-card{{display:flex;align-items:center;gap:calc(18px * var(--s));padding:calc(22px * var(--s)) calc(24px * var(--s));border-radius:var(--rad);background:var(--card);border:1.5px solid var(--ac);text-align:right}}
.p-num{{width:calc(58px * var(--s));height:calc(58px * var(--s));border-radius:calc(16px * var(--s));background:var(--ac);color:var(--bfg);display:grid;place-items:center;font-size:calc(24px * var(--s));font-weight:900;flex-shrink:0}}
.p-t{{font-size:calc(30px * var(--s));font-weight:800;color:var(--fg)}}
.p-d{{font-size:calc(20px * var(--s));font-weight:600;color:var(--mut)}}
.ph-pill{{padding:calc(10px * var(--s)) calc(28px * var(--s));border-radius:99px;background:var(--card);border:1.5px solid var(--ac);font-size:calc(30px * var(--s));font-weight:900;color:var(--fg)}}
.cta-btn{{padding:calc(18px * var(--s)) calc(62px * var(--s));border-radius:99px;background:var(--ac);color:var(--bfg);font-size:calc(32px * var(--s));font-weight:900;white-space:nowrap;box-shadow:0 0 42px color-mix(in srgb,var(--ac) 48%,transparent)}}
.wm{{position:absolute;top:calc(36px * var(--s));right:calc(34px * var(--s));padding:calc(6px * var(--s)) calc(18px * var(--s));border-radius:99px;background:var(--card);border:1px solid var(--ac);font-size:calc(18px * var(--s));font-weight:800;z-index:30}}
.cap{{position:absolute;left:calc(34px * var(--s));right:calc(34px * var(--s));bottom:calc({78 if motion=='broadcast' else 48}px * var(--s));padding:calc(12px * var(--s)) calc(20px * var(--s));border-radius:16px;background:rgba(8,10,16,0.82);border:1px solid var(--ac);color:#fff;font-size:calc(21px * var(--s));font-weight:700;text-align:center;z-index:32;opacity:0}}
.rail{{position:absolute;bottom:0;left:0;right:0;height:6px;background:rgba(255,255,255,0.1);z-index:40}}
#rfill{{height:100%;width:0%;background:var(--ac)}}
.hud{{position:absolute;top:14px;left:14px;z-index:50;display:flex;gap:5px;background:rgba(0,0,0,0.62);border:1px solid rgba(255,255,255,0.22);padding:5px 9px;border-radius:99px}}
.hud button{{background:transparent;border:none;color:#fff;font-size:14px;font-weight:800;cursor:pointer;padding:2px 7px;border-radius:99px}}
.hud button.on{{background:var(--ac);color:var(--bfg)}}
</style></head><body><div id="stage">
<div class="amb">{bg_layer}</div>
{wm_html}{hud_html}
<div class="scene" id="sc0">
  {logo_html}
  <div class="pill"><span class="pdot"></span><span>{bdg}</span></div>
  <div class="hero-title hero-accent">{st_name}</div>
  <div class="hero-sub">{hl}</div>
  <div class="divider"></div>
</div>
<div class="scene" id="sc1">
  <div class="pill"><span class="pdot"></span><span>{st_name}</span></div>
  {_photo_card(img1, f'<div class="hero-title">{hl}</div><div class="divider" style="margin:20px auto"></div><div class="hero-sub">{sub}</div>', show_offer=True)}
  <div class="brands">{brands_html}</div>
</div>
<div class="scene" id="sc2">
  <div class="hero-title" style="font-size:calc(44px * var(--s))">مميزاتنا <span class="hero-accent">وخدماتنا</span></div>
  <div class="divider"></div>
  {_photo_card(img2, '') if img2 else f'<div class="p-list">{pillars_html}</div>'}
</div>
<div class="scene" id="sc3">
  <div class="pill"><span class="pdot"></span><span>زورونا أو اطلبوا الآن</span></div>
  {_photo_card(img3, f'<div class="hero-title" style="font-size:calc(44px * var(--s))">{addr}</div><div class="divider" style="margin:22px auto"></div><div class="hero-sub">توصيل سريع • ضمان حقيقي • خدمة فورية</div>')}
</div>
<div class="scene" id="sc4">
  {logo_html}
  <div class="hero-title hero-accent">{st_name}</div>
  <div class="hero-sub">{addr}</div>
  {phones_html}
  {f'<div class="offer-cta-pill">★ {off_txt}</div>' if off_txt else ''}
  <div class="cta-btn" id="ctaBtn">{cta_e}</div>
</div>
{cap_html}
<div class="rail"><div id="rfill"></div></div>
</div><script>
const SCENES = {bounds_js};
const SCRIPTS = {scripts_js};
const MOTION = {json.dumps(motion)};
const eOut = x => {{ x = Math.max(0, Math.min(1, x)); return 1 - Math.pow(1 - x, 3); }};
const bounce = x => {{ x = Math.max(0, Math.min(1, x)); const c = 1.70158; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); }};

// Optional dynamic particles/sparks/speed lines
const dbox = document.getElementById('dusts');
const dPts = dbox ? Array.from({{length:22}},(_,i)=>({{x:(i*79)%720,y:(i*137)%1280,r:2+(i%4)*1.3,v:22+(i%4)*10}})) : [];
const dEls = dPts.map(p=>{{const e=document.createElement('div');e.className='dust';e.style.width=e.style.height=p.r+'px';dbox.appendChild(e);return e;}});
const spBox = document.getElementById('sparks');
const spPts = spBox ? Array.from({{length:18}},(_,i)=>({{x:90+(i*33)%540,y:(i*97)%1150,v:85+(i%4)*32}})) : [];
const spEls = spPts.map(()=>{{const d=document.createElement('div');d.className='spark';spBox.appendChild(d);return d;}});
const spdBox = document.getElementById('speeds');
const spdPts = spdBox ? Array.from({{length:9}},(_,i)=>({{y:110+i*120,w:160+(i%3)*120,v:420+(i%4)*150}})) : [];
const spdEls = spdPts.map(p=>{{const d=document.createElement('div');d.className='spd';d.style.top=p.y+'px';d.style.width=p.w+'px';spdBox.appendChild(d);return d;}});

window.__seek = function(t) {{
  const totalD = SCENES[SCENES.length - 1].end;
  const rf = document.getElementById('rfill');
  if (rf) rf.style.width = Math.min(100, (t / totalD) * 100) + '%';

  // Ambient motion specific to each model
  const a1 = document.getElementById('amb1'), a2 = document.getElementById('amb2'), a3 = document.getElementById('amb3');
  if (MOTION === 'spotlight') {{
    if (a1) a1.style.transform = `rotate(${{Math.sin(t*0.7)*14}}deg)`;
    if (a2) a2.style.left = `${{-240 + ((t*220)%1240)}}px`;
    dEls.forEach((e,i)=>{{e.style.left=dPts[i].x+'px';e.style.top=((dPts[i].y-t*dPts[i].v+2560)%1280)+'px';e.style.opacity=0.2+0.4*Math.abs(Math.sin(t*1.6+i));}});
  }} else if (MOTION === 'slam') {{
    [a1,a2].forEach((r,k)=>{{if(!r)return;const sz=((t+k*0.7)*320)%1100;r.style.width=r.style.height=sz+'px';r.style.opacity=(1-sz/1100)*0.55;}});
    const fl = document.getElementById('flash');
    if (fl) {{ let fv=0; SCENES.forEach(s=>{{if(Math.abs(t-s.start)<0.09)fv=0.28;}}); fl.style.opacity=fv; }}
  }} else if (MOTION === 'curtain') {{
    const k = eOut(t / 0.85);
    if (a1) a1.style.transform = `translateY(${{-(1-k)*100}}%)`;
    if (a2) a2.style.transform = `translateY(${{(1-k)*100}}%)`;
    if (a3) a3.style.width = (eOut((t-0.3)/0.8)*100)+'%';
  }} else if (MOTION === 'cards3d' || MOTION === 'synthwave') {{
    if (a1) a1.style.backgroundPosition = `0px ${{(t*80)%62}}px`;
  }} else if (MOTION === 'ribbons' || MOTION === 'urgency') {{
    if (a1) a1.style.left = `${{-160 - ((t*140)%320)}}px`;
    if (a2) a2.style.left = `${{-480 + ((t*140)%320)}}px`;
  }} else if (MOTION === 'aurora_light' || MOTION === 'aurora_dark') {{
    if (a1) {{ a1.style.left = `${{-120+Math.sin(t*0.75)*120}}px`; a1.style.top = `${{100+Math.cos(t*0.65)*90}}px`; }}
    if (a2) {{ a2.style.left = `${{260+Math.cos(t*0.85)*120}}px`; a2.style.top = `${{540+Math.sin(t*0.6)*95}}px`; }}
    if (a3) {{ a3.style.left = `${{60+Math.sin(t*0.55)*140}}px`; a3.style.top = `${{800+Math.cos(t*0.8)*75}}px`; }}
  }} else if (MOTION === 'arch_draw') {{
    const p1 = document.getElementById('arch1'), p2 = document.getElementById('arch2');
    if (p1) p1.setAttribute('stroke-dashoffset', String(3200*(1-eOut(t/1.8))));
    if (p2) p2.setAttribute('stroke-dashoffset', String(2950*(1-eOut((t-0.3)/1.8))));
    spEls.forEach((d,i)=>{{d.style.left=spPts[i].x+'px';d.style.top=((spPts[i].y-t*spPts[i].v+2400)%1200)+'px';d.style.opacity=0.25+0.55*Math.abs(Math.sin(t*2.8+i));}});
  }} else if (MOTION === 'broadcast') {{
    if (a1) a1.style.opacity = 0.25 + 0.75*Math.abs(Math.sin(t*5));
    if (a2) a2.style.transform = `translateX(${{-180+((t*180)%920)}}px)`;
  }} else if (MOTION === 'iris' || MOTION === 'aperture') {{
    if (a1) a1.style.transform = `translate(-50%,-50%) rotate(${{t*36}}deg)`;
    if (a2) a2.style.transform = `translate(-50%,-50%) rotate(${{-t*22}}deg) scale(${{1+Math.sin(t*2)*0.04}})`;
  }} else if (MOTION === 'wipe' || MOTION === 'diag_slice') {{
    spdEls.forEach((d,i)=>{{d.style.left=`${{-240+((t*spdPts[i].v)%1150)}}px`;}});
  }} else if (MOTION === 'vault') {{
    const vk = eOut(Math.min(1, t/1.15));
    if (a1) a1.style.transform = `translateX(${{-vk*95}}%)`;
    if (a2) a2.style.transform = `translateX(${{vk*95}}%)`;
  }} else if (MOTION === 'velvet') {{
    if (a1) a1.style.transform = `translateX(${{Math.sin(t*0.8)*45}}px) rotate(${{Math.sin(t*0.5)*4}}deg)`;
    if (a2) a2.style.transform = `translateX(${{-Math.sin(t*0.7)*45}}px) rotate(${{-Math.sin(t*0.5)*4}}deg)`;
  }} else if (MOTION === 'prism') {{
    if (a1) a1.style.transform = `rotate(${{28+t*10}}deg) translateY(${{Math.sin(t)*18}}px)`;
    if (a2) a2.style.transform = `rotate(${{-20-t*8}}deg) translateY(${{Math.cos(t)*16}}px)`;
    if (a3) a3.style.transform = `rotate(${{45+t*14}}deg)`;
  }}

  // Active scene choreography + unique entrance per model!
  let activeIdx = 0;
  SCENES.forEach((sc, i) => {{
    const el = document.getElementById('sc' + i);
    if (!el) return;
    const isAct = (t >= sc.start && t < sc.end) || (i === SCENES.length - 1 && t >= sc.end);
    if (isAct) activeIdx = i;
    const lt = t - sc.start;
    const enter = eOut(lt / 0.55);
    const exit = (i < SCENES.length - 1 && t > sc.end - 0.35) ? Math.max(0, (sc.end - t) / 0.35) : 1;
    const op = isAct ? Math.min(enter, exit) : 0;
    el.style.opacity = op;
    if (isAct) {{
      if (MOTION === 'slam') el.style.transform = `scale(${{0.82 + 0.18*bounce(lt/0.45)}})`;
      else if (MOTION === 'iris') el.style.clipPath = `circle(${{eOut(lt/0.65)*980}}px at 50% 50%)`;
      else if (MOTION === 'cards3d') el.style.transform = `perspective(950px) rotateY(${{(1-enter)*28}}deg) translateZ(${{-(1-enter)*120}}px)`;
      else if (MOTION === 'wipe' || MOTION === 'diag_slice') el.style.transform = `translateX(${{(1-enter)*-90}}px)`;
      else el.style.transform = `translateY(${{(1-enter)*32}}px) scale(${{0.96+0.04*enter}})`;
      // Beat-by-beat child stagger for cinematic rhythm
      const kids = el.querySelectorAll('.emblem, .pill, .hero-title, .hero-sub, .photo-card, .hero-card, .brands, .ph-pill, .offer-cta-pill, .cta-btn');
      kids.forEach((kd, ki) => {{
        const kk = eOut((lt - ki * 0.085) / 0.44);
        kd.style.opacity = kk;
        if (kd.id !== 'ctaBtn') {{
          kd.style.transform = `translateY(${{(1-kk)*24}}px) scale(${{0.96+0.04*kk}})`;
        }}
      }});
      // Subtle continuous Ken-Burns zoom on uncropped main product photo
      const pm = el.querySelector('.ph-main');
      if (pm) {{
        const scDur = Math.max(1.5, sc.end - sc.start);
        const kp = Math.max(0, Math.min(1, lt / scDur));
        pm.style.transform = `scale(${{1.0 + kp * 0.065}})`;
      }}
      // Elastic pop-in for commercial offer badge
      const seal = el.querySelector('.offer-seal');
      if (seal) {{
        const sk = bounce((lt - 0.28) / 0.44);
        seal.style.opacity = Math.max(0, Math.min(1, (lt - 0.22) / 0.2));
        seal.style.transform = `scale(${{Math.max(0.01, sk)}}) rotate(${{-2 + Math.sin(t*3)*1.8}}deg)`;
      }}
      if (i === 2) {{
        [0,1,2].forEach(k=>{{
          const pc = document.getElementById('pc-'+k);
          if (pc) {{ const pk = eOut((lt - 0.15 - k*0.18)/0.45); pc.style.opacity=pk; pc.style.transform=`translateX(${{(1-pk)*70}}px)`; }}
        }});
      }}
      if (i === 4) {{
        const cb = document.getElementById('ctaBtn');
        if (cb) cb.style.transform = `scale(${{1 + Math.sin(t*5)*0.048}})`;
      }}
    }}
  }});

  document.querySelectorAll('[data-sc]').forEach(b => b.classList.toggle('on', parseInt(b.dataset.sc, 10) === activeIdx));
  const cap = document.getElementById('cap');
  if (cap) {{
    const txt = SCRIPTS[activeIdx] || '';
    cap.textContent = txt;
    cap.style.opacity = txt ? 1 : 0;
  }}
}};
{auto_js}
</script></body></html>"""
