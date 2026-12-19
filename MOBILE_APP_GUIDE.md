# دليل تحويل «استوديو إعلانات PRO» إلى تطبيق موبايل حقيقي (Android / iOS)

## 1. الاستخدام الفوري على الموبايل (PWA — جاهز الآن)
1. شغّل [open_mobile_access.bat](file:///d:/view/store_ad_studio/open_mobile_access.bat) كمسؤول (مرة واحدة لفتح المنفذ `5455`).
2. من هاتفك (على نفس شبكة الواي فاي)، افتح: `http://192.168.0.29:5455`
3. اضغط زر **«📲 تثبيت التطبيق»** الذي سيظهر في الشريط السفلي (أو من قائمة المتصفح اختر **إضافة إلى الشاشة الرئيسية**).

## 2. رفع الخادم للسحابة (ليعمل التطبيق من أي مكان بالإنترنت)
تم تجهيز ملفات [Dockerfile](file:///d:/view/store_ad_studio/Dockerfile) و[requirements.txt](file:///d:/view/store_ad_studio/requirements.txt).
يمكنك رفعه خلال دقائق على **Railway** أو **Render** أو أي **VPS (Ubuntu + Docker)**:
```bash
docker build -t store-ad-studio .
docker run -d -p 5455:5455 --restart always store-ad-studio
```

> مسار Chromium على Linux (`/usr/bin/chromium`) مضاف بالفعل في `generators/html_video_gen.py` وجاهز للتشغيل المباشر داخل Docker.

## 3. التغليف كتطبيق APK / Google Play / App Store
بعد نشر الخادم السحابي والحصول على رابط `https://your-domain.com`:
- **الخيار الأسرع (Capacitor):** إنشاء مشروع Capacitor يشير إلى رابط السحابة + تفعيل مشاركة الملفات الأصلية.
- **الخيار الاحترافي (Flutter):** بناء واجهة Flutter أصلية تتصل بنفس نقاط النهاية الجاهزة:
  - `GET /api/studio-themes`
  - `GET /api/voices`
  - `GET / POST /api/brand-kit`
  - `POST /api/ai-direct`
  - `POST /api/generate-studio`
  - `GET /api/outputs`
