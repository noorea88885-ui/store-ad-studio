"""
Procedural Design Engine for Store Ad Studio PRO.
Combines 10 layout archetypes × 20 curated color palettes × 8 geometric background
patterns = 1,600 genuinely distinct, repeatable ad designs (#1 .. #1600).
"""
from __future__ import annotations

COLOR_PALETTES: list[dict] = [
    {
        "id": "luxury_noir_gold",
        "label": "داكن ذهبي فاخر",
        "category": "luxury",
        "is_light": False,
        "bg1": "#08090d", "bg2": "#14120e", "bg3": "#1d180e",
        "accent": "#e8b954", "accent2": "#f6d98e",
        "text": "#f8f5ee", "muted": "#b8b0a0", "btn_text": "#120f09",
    },
    {
        "id": "modern_cobalt",
        "label": "أزرق تقني حديث",
        "category": "tech",
        "is_light": False,
        "bg1": "#050816", "bg2": "#0b1433", "bg3": "#142252",
        "accent": "#38bdf8", "accent2": "#818cf8",
        "text": "#f8fafc", "muted": "#a5b4cf", "btn_text": "#04101d",
    },
    {
        "id": "royal_emerald",
        "label": "زمردي ملكي",
        "category": "luxury",
        "is_light": False,
        "bg1": "#041210", "bg2": "#082924", "bg3": "#0e3d35",
        "accent": "#34d399", "accent2": "#f5c451",
        "text": "#f3fcf8", "muted": "#a8cec0", "btn_text": "#041b16",
    },
    {
        "id": "vibrant_retail",
        "label": "عروض مرجانية نارية",
        "category": "promo",
        "is_light": False,
        "bg1": "#15070c", "bg2": "#2c0d19", "bg3": "#401222",
        "accent": "#fb923c", "accent2": "#f43f5e",
        "text": "#fff7f2", "muted": "#e5b8c2", "btn_text": "#1f0802",
    },
    {
        "id": "law_navy_gold",
        "label": "كحلي رسمي وذهبي (قانون وشركات)",
        "category": "corporate",
        "is_light": False,
        "bg1": "#07101f", "bg2": "#0d1b36", "bg3": "#15284c",
        "accent": "#d4af37", "accent2": "#f1d675",
        "text": "#f7f9fc", "muted": "#b4c1d9", "btn_text": "#0a111f",
    },
    {
        "id": "crimson_flash",
        "label": "أحمر تخفيضات قوي",
        "category": "promo",
        "is_light": False,
        "bg1": "#1a0609", "bg2": "#3a0b14", "bg3": "#5c111f",
        "accent": "#fbbf24", "accent2": "#fde047",
        "text": "#fffaf5", "muted": "#ecc4c9", "btn_text": "#1e0808",
    },
    {
        "id": "neon_violet",
        "label": "بنفسجي نيون عصري",
        "category": "tech",
        "is_light": False,
        "bg1": "#0f0722", "bg2": "#1f1042", "bg3": "#321866",
        "accent": "#c084fc", "accent2": "#f472b6",
        "text": "#faf5ff", "muted": "#d4c1ec", "btn_text": "#160726",
    },
    {
        "id": "midnight_teal",
        "label": "تركواز ليلي فاخر",
        "category": "tech",
        "is_light": False,
        "bg1": "#041318", "bg2": "#072630", "bg3": "#0c3d4c",
        "accent": "#22d3ee", "accent2": "#67e8f9",
        "text": "#f0fdff", "muted": "#a5cfd8", "btn_text": "#03151a",
    },
    {
        "id": "ivory_minimal",
        "label": "أبيض عاجي مينيمال",
        "category": "light",
        "is_light": True,
        "bg1": "#faf8f4", "bg2": "#f1ece3", "bg3": "#e5dfd3",
        "accent": "#1d4ed8", "accent2": "#3b82f6",
        "text": "#111827", "muted": "#4b5563", "btn_text": "#ffffff",
    },
    {
        "id": "pearl_gold",
        "label": "لؤلؤي فاتح بذهبي",
        "category": "light",
        "is_light": True,
        "bg1": "#fcfaf5", "bg2": "#f4efe4", "bg3": "#ebe3d0",
        "accent": "#b45309", "accent2": "#d97706",
        "text": "#1c1917", "muted": "#57534e", "btn_text": "#ffffff",
    },
    {
        "id": "medical_sky",
        "label": "طبي أبيض وسماوي",
        "category": "light",
        "is_light": True,
        "bg1": "#f4faff", "bg2": "#e4f2fd", "bg3": "#d1e7fa",
        "accent": "#0284c7", "accent2": "#0ea5e9",
        "text": "#0c2233", "muted": "#41627a", "btn_text": "#ffffff",
    },
    {
        "id": "espresso_bronze",
        "label": "قهوة وبرونزي دافئ",
        "category": "lifestyle",
        "is_light": False,
        "bg1": "#120c08", "bg2": "#241811", "bg3": "#382419",
        "accent": "#e09f67", "accent2": "#f3c79e",
        "text": "#fdf6ef", "muted": "#c9b3a1", "btn_text": "#1c110a",
    },
    {
        "id": "beauty_rose",
        "label": "وردي مخملي (تجميل وعطور)",
        "category": "lifestyle",
        "is_light": False,
        "bg1": "#1c0b14", "bg2": "#311223", "bg3": "#471a33",
        "accent": "#f9a8d4", "accent2": "#fbcfe8",
        "text": "#fff5fa", "muted": "#e0bdd0", "btn_text": "#240817",
    },
    {
        "id": "soft_blush",
        "label": "زهري فاتح راقي",
        "category": "light",
        "is_light": True,
        "bg1": "#fff5f7", "bg2": "#fce7ec", "bg3": "#f7d4de",
        "accent": "#be123c", "accent2": "#e11d48",
        "text": "#2e0f19", "muted": "#6e4250", "btn_text": "#ffffff",
    },
    {
        "id": "auto_carbon_orange",
        "label": "كاربون وبرتقالي (سيارات)",
        "category": "promo",
        "is_light": False,
        "bg1": "#0c0e12", "bg2": "#181c24", "bg3": "#262c38",
        "accent": "#f97316", "accent2": "#fdba74",
        "text": "#f8fafc", "muted": "#b0b8c5", "btn_text": "#1a0a02",
    },
    {
        "id": "saffron_spice",
        "label": "زعفران وعنبر (مطاعم)",
        "category": "lifestyle",
        "is_light": False,
        "bg1": "#170e04", "bg2": "#2d1a07", "bg3": "#47270a",
        "accent": "#f59e0b", "accent2": "#fcd34d",
        "text": "#fffaf0", "muted": "#dec39e", "btn_text": "#1f1103",
    },
    {
        "id": "olive_heritage",
        "label": "زيتوني وعاجي تراثي",
        "category": "corporate",
        "is_light": False,
        "bg1": "#0d140c", "bg2": "#182616", "bg3": "#253b22",
        "accent": "#bef264", "accent2": "#d9f99d",
        "text": "#f7fee7", "muted": "#bfd0ab", "btn_text": "#111f0a",
    },
    {
        "id": "slate_silver",
        "label": "رمادي فضي تنفيذي",
        "category": "corporate",
        "is_light": False,
        "bg1": "#0f172a", "bg2": "#1e293b", "bg3": "#334155",
        "accent": "#e2e8f0", "accent2": "#94a3b8",
        "text": "#f8fafc", "muted": "#cbd5e1", "btn_text": "#0f172a",
    },
    {
        "id": "ruby_velvet",
        "label": "ياقوتي مخملي فخم",
        "category": "luxury",
        "is_light": False,
        "bg1": "#19060d", "bg2": "#300a19", "bg3": "#4d0f28",
        "accent": "#f4c067", "accent2": "#f8dba0",
        "text": "#fff7f9", "muted": "#ddb9c6", "btn_text": "#1f0811",
    },
    {
        "id": "mint_fresh_light",
        "label": "نعناعي فاتح منعش",
        "category": "light",
        "is_light": True,
        "bg1": "#f2fdf8", "bg2": "#dff7ec", "bg3": "#c5efdd",
        "accent": "#047857", "accent2": "#10b981",
        "text": "#062c22", "muted": "#376557", "btn_text": "#ffffff",
    },
]

LAYOUT_ARCHETYPES: list[dict] = [
    {"id": "corporate_showcase", "label": "إطار فخم مركزي (Luxury Showcase)"},
    {"id": "flash_sale", "label": "بوستر عروض جريء (Flash Poster)"},
    {"id": "editorial_grid", "label": "قوس مجلة فاخرة (Editorial Arch)"},
    {"id": "split_hero", "label": "تقسيم نصفي (Split Hero)"},
    {"id": "spotlight_circle", "label": "دائرة سبوتلايت (Spotlight Circle)"},
    {"id": "diagonal_stripe", "label": "شريط مائل ديناميكي (Diagonal)"},
    {"id": "glass_stack", "label": "بطاقات زجاجية عائمة (Glass Stack)"},
    {"id": "minimal_frame", "label": "إطار مينيمال نظيف (Minimal Frame)"},
    {"id": "sidebar_accent", "label": "شريط جانبي هندسي (Sidebar Accent)"},
    {"id": "magazine_banner", "label": "غلاف مجلة عصرية (Magazine Cover)"},
]

BG_PATTERNS: list[dict] = [
    {"id": "grid", "label": "شبكة معمارية"},
    {"id": "diagonal", "label": "خطوط قطرية"},
    {"id": "rings", "label": "دوائر متحدة المركز"},
    {"id": "bokeh", "label": "بوكيه سينمائي"},
    {"id": "dots", "label": "نقاط حديثة"},
    {"id": "frame", "label": "إطارات زوايا ملكية"},
    {"id": "beams", "label": "أشعة إضاءة"},
    {"id": "clean", "label": "تدرج نظيف"},
]

TOTAL_DESIGNS = len(LAYOUT_ARCHETYPES) * len(COLOR_PALETTES) * len(BG_PATTERNS)  # 1,600

PALETTE_BY_ID = {p["id"]: p for p in COLOR_PALETTES}
# Backward-compatibility aliases
PALETTE_BY_ID.setdefault("luxury_gold", PALETTE_BY_ID["luxury_noir_gold"])
PALETTE_BY_ID.setdefault("modern_purple", PALETTE_BY_ID["neon_violet"])
PALETTE_BY_ID.setdefault("fresh_emerald", PALETTE_BY_ID["royal_emerald"])
PALETTE_BY_ID.setdefault("bold_red", PALETTE_BY_ID["crimson_flash"])
PALETTE_BY_ID.setdefault("minimal_light", PALETTE_BY_ID["ivory_minimal"])


def _hex_to_rgb(hx: str) -> tuple[int, int, int]:
    hx = hx.lstrip("#")
    if len(hx) == 3:
        hx = "".join(c * 2 for c in hx)
    return (int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16))


def resolve_palette_css(theme_id: str) -> dict:
    """Return CSS-friendly theme dictionary compatible with html_video_gen.py."""
    p = PALETTE_BY_ID.get(theme_id, COLOR_PALETTES[0])
    ar, ag, ab = _hex_to_rgb(p["accent"])
    br, bg, bb = _hex_to_rgb(p["bg2"])
    is_light = p.get("is_light", False)
    return {
        **p,
        "accent_rgb": f"{ar},{ag},{ab}",
        "card_bg": f"rgba(255,255,255,0.82)" if is_light else f"rgba({br},{bg},{bb},0.74)",
        "card_border": f"rgba({ar},{ag},{ab},0.38)",
    }


def resolve_palette_pil(theme_id: str) -> dict:
    """Return RGB/RGBA tuple dictionary compatible with Pillow cloud renderer."""
    p = PALETTE_BY_ID.get(theme_id, COLOR_PALETTES[0])
    bg1 = _hex_to_rgb(p["bg1"])
    bg3 = _hex_to_rgb(p["bg3"])
    bg2 = _hex_to_rgb(p["bg2"])
    acc = _hex_to_rgb(p["accent"])
    acc2 = _hex_to_rgb(p["accent2"])
    txt = _hex_to_rgb(p["text"])
    mut = _hex_to_rgb(p["muted"])
    btn_txt = _hex_to_rgb(p["btn_text"])
    is_light = p.get("is_light", False)
    return {
        "id": p["id"],
        "label": p["label"],
        "is_light": is_light,
        "bg_top": bg1,
        "bg_bottom": bg3,
        "accent": acc,
        "accent2": acc2,
        "accent_text": btn_txt,
        "text": txt,
        "muted": mut,
        "card_bg": (255, 255, 255, 228) if is_light else (bg2[0], bg2[1], bg2[2], 222),
        "badge_bg": acc,
    }


def decode_design_id(design_id: int) -> dict:
    """Deterministically decode design #1..#1600 into (layout, theme, bg_pattern)."""
    idx = (max(1, int(design_id)) - 1) % TOTAL_DESIGNS
    n_pat = len(BG_PATTERNS)
    n_pal = len(COLOR_PALETTES)
    pat_idx = idx % n_pat
    pal_idx = (idx // n_pat) % n_pal
    lay_idx = (idx // (n_pat * n_pal)) % len(LAYOUT_ARCHETYPES)
    return {
        "design_id": idx + 1,
        "template_layout": LAYOUT_ARCHETYPES[lay_idx]["id"],
        "theme": COLOR_PALETTES[pal_idx]["id"],
        "bg_pattern": BG_PATTERNS[pat_idx]["id"],
    }


def encode_design_id(template_layout: str, theme: str, bg_pattern: str) -> int:
    """Encode (layout, theme, bg_pattern) into design #1..#1600."""
    lay_ids = [x["id"] for x in LAYOUT_ARCHETYPES]
    pal_ids = [x["id"] for x in COLOR_PALETTES]
    pat_ids = [x["id"] for x in BG_PATTERNS]
    li = lay_ids.index(template_layout) if template_layout in lay_ids else 0
    pi = pal_ids.index(theme) if theme in pal_ids else 0
    bi = pat_ids.index(bg_pattern) if bg_pattern in pat_ids else 0
    return li * (len(COLOR_PALETTES) * len(BG_PATTERNS)) + pi * len(BG_PATTERNS) + bi + 1


def get_design_catalog() -> dict:
    return {
        "total_designs": TOTAL_DESIGNS,
        "themes": [
            {
                "id": p["id"],
                "label": p["label"],
                "category": p["category"],
                "is_light": p["is_light"],
                "accent": p["accent"],
                "accent2": p["accent2"],
                "bg1": p["bg1"],
                "bg3": p["bg3"],
            }
            for p in COLOR_PALETTES
        ],
        "layouts": LAYOUT_ARCHETYPES,
        "patterns": BG_PATTERNS,
    }
