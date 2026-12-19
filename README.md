---
title: Store Ad Studio PRO
emoji: 🎬
colorFrom: yellow
colorTo: gray
sdk: docker
app_port: 7860
pinned: false
---

# استوديو إعلانات PRO

محرك موشن جرافيك سينمائي (HTML5 / CSS3 / SVG + Playwright + FFmpeg) لإنتاج إعلانات فيديو احترافية للمتاجر والشركات مع تعليق صوتي عربي متزامن، موسيقى خلفية تلقائية (**Auto-Ducking**)، مؤثرات صوتية، ترجمة نصية متزامنة، وعلامة مائية.

## متغيرات البيئة الاختيارية (في إعدادات Space → Secrets)
- `GEMINI_API_KEY`: لقراءة صور البروشورات عبر المخرج الذكي (`AI Director`).
- `PIXABAY_API_KEY`: لجلب لقطات فيديو حقيقية إضافية.
- `PEXELS_API_KEY`: اختياري.

## فحص الصحة
- `GET /api/health`
