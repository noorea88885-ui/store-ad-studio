import json
import os
import threading
import time
import uuid
from flask import Flask, jsonify, render_template, request, send_from_directory
from generators.ai_director import ai_direct_storyboard
from generators.audio_gen import ARABIC_VOICES, generate_ad_script, generate_voiceover
from generators.html_video_gen import STUDIO_THEMES, build_preview_html, render_studio_html_video
from generators.image_gen import generate_ad_image
from generators.motion_ad_gen import generate_motion_graphics_ad, render_cloud_ultra_lite_ad
from generators.prompt_parser import parse_prompt_to_storyboard
from generators.scene_video_gen import build_default_scenes, generate_multi_scene_video
from generators.studio_audio import build_synced_master_audio
from generators.video_gen import generate_ad_video

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
os.makedirs(OUTPUT_DIR, exist_ok=True)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024 * 1024  # 64MB max upload


def _load_config() -> dict:
    cfg = {}
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                cfg = json.load(f)
        except Exception:
            cfg = {}
    # Allow cloud environment variables as defaults (keeps secrets out of Git)
    for env_key, cfg_key in (
        ("PIXABAY_API_KEY", "pixabay_api_key"),
        ("PEXELS_API_KEY", "pexels_api_key"),
        ("GEMINI_API_KEY", "gemini_api_key"),
    ):
        if os.environ.get(env_key) and not cfg.get(cfg_key):
            cfg[cfg_key] = os.environ[env_key].strip()
    return cfg


def _save_config(cfg: dict) -> None:
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/brand-kit", methods=["GET", "POST"])
def api_brand_kit():
    cfg = _load_config()
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        cfg["brand_kit"] = data
        _save_config(cfg)
        return jsonify({"ok": True})
    return jsonify({"brand_kit": cfg.get("brand_kit", {})})


@app.route("/api/ai-direct", methods=["POST"])
def api_ai_direct():
    try:
        cfg = _load_config()
        prompt = request.form.get("prompt", "") or (request.get_json(silent=True) or {}).get("prompt", "")
        store_name = request.form.get("store_name", "") or (request.get_json(silent=True) or {}).get("store_name", "")
        address = request.form.get("address", "") or (request.get_json(silent=True) or {}).get("address", "")
        phones = request.form.get("phones", "") or (request.get_json(silent=True) or {}).get("phones", "")
        gemini_key = request.form.get("gemini_api_key", "").strip() or cfg.get("gemini_api_key", "")
        flyer_bytes = None
        if "flyer_image" in request.files and request.files["flyer_image"].filename:
            flyer_bytes = request.files["flyer_image"].read()

        result = ai_direct_storyboard(
            prompt=prompt,
            gemini_api_key=gemini_key,
            flyer_bytes=flyer_bytes,
            store_name=store_name,
            address=address,
            phones=phones,
        )
        return jsonify({"ok": True, "plan": result})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


@app.route("/api/settings", methods=["GET", "POST"])
def api_settings():
    cfg = _load_config()
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        for k in ("pexels_api_key", "pixabay_api_key", "gemini_api_key"):
            if k in data:
                cfg[k] = str(data[k]).strip()
        _save_config(cfg)
        return jsonify({
            "ok": True,
            "has_pexels_key": bool(cfg.get("pexels_api_key")),
            "has_pixabay_key": bool(cfg.get("pixabay_api_key")),
            "has_gemini_key": bool(cfg.get("gemini_api_key")),
        })
    return jsonify({
        "pexels_api_key": cfg.get("pexels_api_key", ""),
        "pixabay_api_key": cfg.get("pixabay_api_key", ""),
        "gemini_api_key": cfg.get("gemini_api_key", ""),
        "has_pexels_key": bool(cfg.get("pexels_api_key")),
        "has_pixabay_key": bool(cfg.get("pixabay_api_key") or os.environ.get("PIXABAY_API_KEY")),
        "has_gemini_key": bool(cfg.get("gemini_api_key") or os.environ.get("GEMINI_API_KEY")),
    })


JOBS: dict[str, dict] = {}
JOBS_LOCK = threading.Lock()


def _parse_studio_form(req):
    store_name = req.form.get("store_name", "متجرنا").strip()
    headline = req.form.get("headline", "أحدث الأجهزة الكهربائية والمنزلية").strip()
    sub_headline = req.form.get("sub_headline", "أجهزة ذكية • موبايلات • تاب • iPad").strip()
    badge_text = req.form.get("badge_text", "وجهتكم الأولى للتسوق").strip()
    offer_badge = req.form.get("offer_badge", "").strip()
    script_dialect = req.form.get("script_dialect", "iraqi_ad").strip()
    showcase_caption = req.form.get("showcase_caption", "تشكيلة متكاملة من أحدث الموديلات العالمية").strip()
    pillars_title = req.form.get("pillars_title", "مزايا وخيارات دفع مرنة").strip()
    address = req.form.get("address", "").strip()
    service_tag = req.form.get("service_tag", "توصيل سريع • ضمان حقيقي • خدمة فورية").strip()
    phones_raw = req.form.get("phones", "").strip()
    phones = [p.strip() for p in phones_raw.replace("-", "\n").replace("،", "\n").splitlines() if p.strip()]
    website = req.form.get("website", "").strip()
    cta = req.form.get("cta", "اطلب الآن").strip()
    brands_raw = req.form.get("brands", "iPhone, Samsung, LG, TCL, GREE, Toshiba, Midea, Xiaomi")
    brands = [b.strip() for b in brands_raw.replace("•", ",").replace("،", ",").split(",") if b.strip()]
    pillars = [
        {"title": req.form.get("pillar_1_title", "البيع بالنقد").strip(), "desc": req.form.get("pillar_1_desc", "أسعار منافسة وعروض مستمرة").strip()},
        {"title": req.form.get("pillar_2_title", "البيع بالأقساط").strip(), "desc": req.form.get("pillar_2_desc", "دفعات ميسّرة تناسب الجميع").strip()},
        {"title": req.form.get("pillar_3_title", "البيع بالجملة").strip(), "desc": req.form.get("pillar_3_desc", "تجهيز خاص للمحال والتجار").strip()},
    ]
    default_scripts = [
        f"أهلاً بكم في {store_name}! {badge_text}.",
        f"نوفر لكم {headline}، {sub_headline}، من أشهر الماركات العالمية.",
        f"ومتوفر لدينا {'، '.join(p['title'] for p in pillars if p['title'])} بأفضل الأسعار!",
        f"عنواننا: {address or store_name}. {service_tag}.",
        f"{cta} وتواصل معنا عبر الأرقام الظاهرة على الشاشة!",
    ]
    scene_scripts = [req.form.get(f"script_{i}", "").strip() or default_scripts[i] for i in range(5)]
    logo_bytes = req.files["logo_image"].read() if "logo_image" in req.files and req.files["logo_image"].filename else None
    showcase_bytes = req.files["showcase_image"].read() if "showcase_image" in req.files and req.files["showcase_image"].filename else None
    custom_music_bytes = req.files["music_file"].read() if "music_file" in req.files and req.files["music_file"].filename else None
    custom_voice_bytes = req.files["voice_file"].read() if "voice_file" in req.files and req.files["voice_file"].filename else None
    scene_images = {}
    for idx in range(4):
        fkey = f"scene_image_{idx}"
        if fkey in req.files and req.files[fkey].filename:
            scene_images[idx] = req.files[fkey].read()
    # If user didn't upload a real product photo for a scene, allow selected smart Pixabay URL
    auto_urls = {i: req.form.get(f"auto_scene_url_{i}", "").strip() for i in range(4)}
    if any(auto_urls.values()):
        from generators.smart_media import download_safe_image_bytes
        for idx, u in auto_urls.items():
            if idx not in scene_images and u:
                dl = download_safe_image_bytes(u, max_dim=1080)
                if dl:
                    scene_images[idx] = dl
    cfg = _load_config()
    gemini_key = req.form.get("gemini_api_key", "").strip() or cfg.get("gemini_api_key", "") or os.environ.get("GEMINI_API_KEY", "")
    def _float(key, default, lo, hi):
        try:
            return max(lo, min(hi, float(req.form.get(key, default))))
        except Exception:
            return default

    manual_durs_raw = req.form.get("manual_durations", "").strip()
    manual_durations = None
    if manual_durs_raw:
        try:
            parsed_d = [float(x.strip()) for x in manual_durs_raw.replace("،", ",").split(",") if x.strip()]
            if len(parsed_d) == 5 and all(d > 0.3 for d in parsed_d):
                manual_durations = parsed_d
        except Exception:
            manual_durations = None

    return {
        "store_name": store_name, "headline": headline, "sub_headline": sub_headline,
        "badge_text": badge_text, "offer_badge": offer_badge, "script_dialect": script_dialect,
        "showcase_caption": showcase_caption, "pillars_title": pillars_title,
        "address": address, "service_tag": service_tag, "phones": phones, "website": website,
        "cta": cta, "brands": brands, "pillars": pillars, "scene_scripts": scene_scripts,
        "voice": req.form.get("voice", "gemini:Charon"), "rate": req.form.get("rate", "+6%"),
        "pitch": req.form.get("pitch", "+0Hz"), "voice_style": req.form.get("voice_style", "natural_ad"),
        "music_style": req.form.get("music_style", "luxury_ambient"),
        "enable_sfx": req.form.get("enable_sfx", "true").lower() == "true",
        "scene_gap_sec": _float("scene_gap_sec", 0.32, 0.0, 2.5),
        "manual_durations": manual_durations,
        "gemini_api_key": gemini_key,
        "aspect": req.form.get("aspect", "9:16"), "theme_name": req.form.get("theme", "luxury_noir_gold"),
        "template_layout": req.form.get("template_layout", "corporate_showcase"),
        "cinematic_model": req.form.get("cinematic_model", "noir_spotlight").strip(),
        "bg_pattern": req.form.get("bg_pattern", "grid"),
        "media_layout": req.form.get("media_layout", "auto"),
        "img_scale": _float("img_scale", 1.0, 0.60, 1.20),
        "text_scale": _float("text_scale", 1.0, 0.75, 1.25),
        "element_gap": int(_float("element_gap", 24, 10, 64)),
        "caption_margin": int(_float("caption_margin", 44, 24, 140)),
        "auto_brand_color": req.form.get("auto_brand_color", "false").lower() == "true",
        "enable_captions": req.form.get("enable_captions", "true").lower() == "true",
        "show_watermark": req.form.get("show_watermark", "true").lower() == "true",
        "logo_bytes": logo_bytes, "showcase_bytes": showcase_bytes,
        "custom_music_bytes": custom_music_bytes, "custom_voice_bytes": custom_voice_bytes,
        "scene_images": scene_images,
    }


@app.route("/api/preview-html", methods=["POST"])
def api_preview_html():
    try:
        p = _parse_studio_form(request)
        cin_model = p.get("cinematic_model", "").strip()
        if cin_model:
            from generators.cinematic_models import build_model_html, MODEL_BY_ID
            from generators.html_video_gen import VIDEO_DIMENSIONS, _bytes_to_data_uri
            if cin_model in MODEL_BY_ID:
                w, h = VIDEO_DIMENSIONS.get(p["aspect"], (720, 1280))
                s_uris = {str(k): _bytes_to_data_uri(b, max_dim=800) for k, b in (p["scene_images"] or {}).items() if b}
                html_str = build_model_html(
                    model_id=cin_model, width=w, height=h,
                    store_name=p["store_name"], headline=p["headline"], sub_headline=p["sub_headline"],
                    badge_text=p["badge_text"], pillars=p["pillars"], brands=p["brands"],
                    address=p["address"], phones=p["phones"], cta=p["cta"],
                    scene_scripts=p["scene_scripts"],
                    logo_uri=_bytes_to_data_uri(p["logo_bytes"], max_dim=360),
                    showcase_uri=_bytes_to_data_uri(p["showcase_bytes"], max_dim=800),
                    scene_uris=s_uris, enable_captions=p["enable_captions"],
                    show_watermark=p["show_watermark"], autoplay=True,
                    offer_badge=p["offer_badge"],
                )
                return jsonify({"ok": True, "html": html_str, "aspect": p["aspect"], "mode": "cinematic_model", "model": cin_model})
        use_lite_engine = (
            os.environ.get("RENDER", "").lower() == "true"
            or os.environ.get("CLOUD_LITE_MODE", "") == "1"
        )
        if use_lite_engine:
            from generators.cloud_cinematic_gen import build_cinematic_preview_html
            html_str = build_cinematic_preview_html(
                store_name=p["store_name"],
                headline=p["headline"],
                sub_headline=p["sub_headline"],
                pillars=p["pillars"],
                brands_line=", ".join(p["brands"][:6]),
                address=p["address"],
                contact=" - ".join(p["phones"]),
                cta=p["cta"],
                aspect="9:16" if p["aspect"] == "9:16_hd" else p["aspect"],
                theme_name=p["theme_name"],
                template_layout=p["template_layout"],
                bg_pattern=p["bg_pattern"],
                media_layout=p["media_layout"],
                img_scale=p["img_scale"],
                text_scale=p["text_scale"],
                element_gap=p["element_gap"],
                caption_margin=p["caption_margin"],
                showcase_bytes=p["showcase_bytes"],
                scene_images=p["scene_images"],
                scene_scripts=p["scene_scripts"],
                enable_captions=p["enable_captions"],
                show_watermark=p["show_watermark"],
                logo_bytes=p["logo_bytes"],
                cinematic_model=cin_model,
                offer_badge=p["offer_badge"],
            )
            return jsonify({"ok": True, "html": html_str, "aspect": "9:16" if p["aspect"] == "9:16_hd" else p["aspect"], "mode": "cloud_cinematic"})
        html_str = build_preview_html(
            store_name=p["store_name"], headline=p["headline"], sub_headline=p["sub_headline"],
            badge_text=p["badge_text"], showcase_caption=p["showcase_caption"], pillars_title=p["pillars_title"],
            pillars=p["pillars"], brands=p["brands"], address=p["address"], service_tag=p["service_tag"],
            phones=p["phones"], website=p["website"], cta=p["cta"], aspect=p["aspect"],
            theme_name=p["theme_name"], template_layout=p["template_layout"],
            bg_pattern=p["bg_pattern"], media_layout=p["media_layout"],
            img_scale=p["img_scale"], text_scale=p["text_scale"],
            element_gap=p["element_gap"], caption_margin=p["caption_margin"],
            auto_brand_color=p["auto_brand_color"], enable_captions=p["enable_captions"],
            show_watermark=p["show_watermark"], scene_scripts=p["scene_scripts"],
            showcase_bytes=p["showcase_bytes"], scene_images=p["scene_images"], logo_bytes=p["logo_bytes"],
        )
        return jsonify({"ok": True, "html": html_str, "aspect": p["aspect"]})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


def _cleanup_old_outputs(max_files: int = 30, max_age_hours: int = 12) -> None:
    """Keep cloud storage clean when multiple friends test the studio."""
    try:
        now = time.time()
        files = []
        for name in os.listdir(OUTPUT_DIR):
            if name.startswith("tutorial_"):
                continue  # keep tutorial videos
            full = os.path.join(OUTPUT_DIR, name)
            if os.path.isfile(full) and name.endswith((".mp4", ".mp3", ".png")):
                files.append((os.path.getmtime(full), full))
        files.sort(reverse=True)
        for idx, (mtime, full) in enumerate(files):
            if idx >= max_files or (now - mtime) > max_age_hours * 3600:
                try:
                    os.remove(full)
                except OSError:
                    pass
    except Exception:
        pass


@app.route("/api/health", methods=["GET"])
def api_health():
    return jsonify({"ok": True, "status": "healthy", "service": "store_ad_studio_pro"})


@app.route("/api/generate-studio-async", methods=["POST"])
def api_generate_studio_async():
    _cleanup_old_outputs()
    p = _parse_studio_form(request)
    job_id = uuid.uuid4().hex[:12]
    with JOBS_LOCK:
        JOBS[job_id] = {"status": "running", "progress": 4, "stage": "جاري توليد التعليق الصوتي وهندسة الموسيقى..."}

    def worker():
        try:
            audio_master = build_synced_master_audio(
                scene_texts=p["scene_scripts"], output_dir=OUTPUT_DIR, voice=p["voice"],
                rate=p["rate"], pitch=p["pitch"], voice_style=p["voice_style"],
                music_style=p["music_style"],
                custom_music_bytes=p["custom_music_bytes"],
                custom_voice_bytes=p["custom_voice_bytes"],
                enable_sfx=p["enable_sfx"],
                gemini_api_key=p["gemini_api_key"],
                scene_gap_sec=p["scene_gap_sec"],
                manual_durations=p["manual_durations"],
            )
            with JOBS_LOCK:
                JOBS[job_id].update({"progress": 22, "stage": "تم تجهيز الصوت الماستر • جاري تصيير المشاهد..."})

            def on_prog(done, total):
                pct = 22 + int((done / max(total, 1)) * 75)
                with JOBS_LOCK:
                    JOBS[job_id].update({"progress": min(97, pct), "stage": f"جاري تصيير الإطارات ({done}/{total})..."})

            use_lite_engine = (
                (os.environ.get("RENDER", "").lower() == "true" or os.environ.get("CLOUD_LITE_MODE", "") == "1")
                and os.environ.get("ENABLE_CLOUD_PLAYWRIGHT", "") != "1"
            )
            cin_model = p.get("cinematic_model", "").strip()
            if use_lite_engine:
                from generators.cloud_cinematic_gen import render_cloud_cinematic_ad
                from generators.cinematic_models import MODEL_BY_ID
                meta = MODEL_BY_ID.get(cin_model)
                eff_theme = meta["theme_fallback"] if meta else p["theme_name"]
                eff_layout = meta["layout_fallback"] if meta else p["template_layout"]
                video_res = render_cloud_cinematic_ad(
                    output_dir=OUTPUT_DIR,
                    audio_path=audio_master["audio_path"],
                    store_name=p["store_name"],
                    headline=p["headline"],
                    sub_headline=p["sub_headline"],
                    pillars=p["pillars"],
                    brands_line=", ".join(p["brands"][:6]),
                    address=p["address"],
                    contact=" - ".join(p["phones"]),
                    cta=p["cta"],
                    aspect="9:16" if p["aspect"] == "9:16_hd" else p["aspect"],
                    theme_name=eff_theme,
                    template_layout=eff_layout,
                    bg_pattern=p["bg_pattern"],
                    media_layout=p["media_layout"],
                    img_scale=p["img_scale"],
                    text_scale=p["text_scale"],
                    element_gap=p["element_gap"],
                    caption_margin=p["caption_margin"],
                    showcase_bytes=p["showcase_bytes"],
                    scene_images=p["scene_images"],
                    scene_durations=[s["duration"] for s in audio_master["scenes"]],
                    scene_scripts=p["scene_scripts"],
                    enable_captions=p["enable_captions"],
                    show_watermark=p["show_watermark"],
                    logo_bytes=p["logo_bytes"],
                    cinematic_model=cin_model,
                    offer_badge=p["offer_badge"],
                    on_progress=on_prog,
                )
            elif cin_model:
                from generators.cinematic_models import build_model_html, MODEL_BY_ID
                from generators.html_video_gen import VIDEO_DIMENSIONS, _bytes_to_data_uri, _find_browser
                from playwright.sync_api import sync_playwright
                import imageio_ffmpeg, subprocess as _sp
                if cin_model not in MODEL_BY_ID:
                    cin_model = "noir_spotlight"
                w, h = VIDEO_DIMENSIONS.get(p["aspect"], (720, 1280))
                s_uris = {str(k): _bytes_to_data_uri(b, max_dim=1080) for k, b in (p["scene_images"] or {}).items() if b}
                html_str = build_model_html(
                    model_id=cin_model, width=w, height=h,
                    store_name=p["store_name"], headline=p["headline"], sub_headline=p["sub_headline"],
                    badge_text=p["badge_text"], pillars=p["pillars"], brands=p["brands"],
                    address=p["address"], phones=p["phones"], cta=p["cta"],
                    scene_scripts=p["scene_scripts"], scene_bounds=audio_master["scenes"],
                    logo_uri=_bytes_to_data_uri(p["logo_bytes"], max_dim=512),
                    showcase_uri=_bytes_to_data_uri(p["showcase_bytes"], max_dim=1080),
                    scene_uris=s_uris, enable_captions=p["enable_captions"],
                    show_watermark=p["show_watermark"], autoplay=False,
                    offer_badge=p["offer_badge"],
                )
                stamp = int(time.time() * 1000)
                hp = os.path.abspath(os.path.join(OUTPUT_DIR, "_cache", f"cm_{stamp}.html"))
                os.makedirs(os.path.dirname(hp), exist_ok=True)
                with open(hp, "w", encoding="utf-8") as hf:
                    hf.write(html_str)
                fps = int(os.environ.get("RENDER_FPS", "18"))
                total_dur = float(audio_master["scenes"][-1]["end"])
                total_frames = max(1, int(total_dur * fps))
                out_fname = f"studio_model_{cin_model}_{stamp}.mp4"
                out_path = os.path.join(OUTPUT_DIR, out_fname)
                ff = imageio_ffmpeg.get_ffmpeg_exe()
                proc = _sp.Popen([
                    ff, "-y", "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(fps), "-i", "-",
                    "-i", audio_master["audio_path"], "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out_path,
                ], stdin=_sp.PIPE, stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)
                try:
                    with sync_playwright() as pw:
                        br = pw.chromium.launch(executable_path=_find_browser(), headless=True, args=["--disable-gpu-sandbox", "--no-sandbox", "--disable-dev-shm-usage"])
                        pg = br.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
                        pg.goto("file:///" + hp.replace("\\", "/"), wait_until="networkidle", timeout=20000)
                        try:
                            pg.evaluate("() => document.fonts.ready")
                        except Exception:
                            pass
                        for fi in range(total_frames):
                            pg.evaluate(f"window.__seek({fi / fps:.4f})")
                            jb = pg.screenshot(type="jpeg", quality=89, animations="disabled")
                            if fi % 10 == 0 or fi == total_frames - 1:
                                on_prog(fi + 1, total_frames)
                            try:
                                proc.stdin.write(jb)
                            except BrokenPipeError:
                                break
                        br.close()
                    try:
                        proc.stdin.close()
                    except BrokenPipeError:
                        pass
                    proc.wait()
                finally:
                    if proc.poll() is None:
                        proc.kill()
                    try:
                        os.remove(hp)
                    except OSError:
                        pass
                video_res = {
                    "filename": out_fname, "path": out_path, "width": w, "height": h,
                    "duration": round(total_dur, 2), "scenes_count": len(audio_master["scenes"]),
                    "size_bytes": os.path.getsize(out_path),
                }
            else:
                video_res = render_studio_html_video(
                    output_dir=OUTPUT_DIR, master_audio_path=audio_master["audio_path"],
                    scene_bounds=audio_master["scenes"], store_name=p["store_name"],
                    headline=p["headline"], sub_headline=p["sub_headline"], badge_text=p["badge_text"],
                    showcase_caption=p["showcase_caption"], pillars_title=p["pillars_title"],
                    pillars=p["pillars"], brands=p["brands"], address=p["address"],
                    service_tag=p["service_tag"], phones=p["phones"], website=p["website"],
                    cta=p["cta"], aspect=p["aspect"], theme_name=p["theme_name"],
                    template_layout=p["template_layout"], bg_pattern=p["bg_pattern"],
                    media_layout=p["media_layout"], img_scale=p["img_scale"],
                    text_scale=p["text_scale"], element_gap=p["element_gap"],
                    caption_margin=p["caption_margin"],
                    auto_brand_color=p["auto_brand_color"],
                    enable_captions=p["enable_captions"], show_watermark=p["show_watermark"],
                    scene_scripts=p["scene_scripts"], showcase_bytes=p["showcase_bytes"],
                    scene_images=p["scene_images"], logo_bytes=p["logo_bytes"], on_progress=on_prog,
                )
            video_res["url"] = f"/outputs/{video_res['filename']}"
            with JOBS_LOCK:
                JOBS[job_id] = {
                    "status": "done", "progress": 100, "stage": "تم إنتاج الفيديو بنجاح!",
                    "video": video_res,
                    "audio": {
                        "filename": audio_master["audio_filename"],
                        "url": f"/outputs/{audio_master['audio_filename']}",
                        "voice_used": audio_master.get("voice_used", ""),
                        "model_used": audio_master.get("model_used", ""),
                        "accent_note": audio_master.get("accent_note", ""),
                    },
                    "timeline": audio_master["scenes"],
                }
        except Exception as exc:
            with JOBS_LOCK:
                JOBS[job_id] = {"status": "error", "progress": 0, "stage": "حدث خطأ", "error": str(exc)}

    threading.Thread(target=worker, daemon=True).start()
    return jsonify({"ok": True, "job_id": job_id})


@app.route("/api/job/<job_id>", methods=["GET"])
def api_job_status(job_id):
    with JOBS_LOCK:
        job = JOBS.get(job_id)
    if not job:
        return jsonify({"ok": False, "error": "المهمة غير موجودة"}), 404
    return jsonify({"ok": True, "job": job})


@app.route("/api/outputs/<path:filename>", methods=["DELETE"])
def api_delete_output(filename):
    safe = os.path.basename(filename)
    target = os.path.join(OUTPUT_DIR, safe)
    if not os.path.exists(target):
        return jsonify({"ok": False, "error": "الملف غير موجود"}), 404
    os.remove(target)
    return jsonify({"ok": True})


@app.route("/api/studio-themes", methods=["GET"])
def api_studio_themes():
    from generators.design_engine import get_design_catalog
    return jsonify(get_design_catalog())


@app.route("/api/cinematic-models", methods=["GET"])
def api_cinematic_models():
    from generators.cinematic_models import get_cinematic_models_catalog
    return jsonify(get_cinematic_models_catalog())


@app.route("/api/polish-script", methods=["POST"])
def api_polish_script():
    """Rewrite 5 ad scene scripts into engaging Iraqi commercial dialect or broadcast Fusha."""
    try:
        from generators.ai_director import polish_commercial_scripts
        data = request.get_json(silent=True) or {}
        cfg = _load_config()
        gem_key = (
            str(data.get("gemini_api_key", "")).strip()
            or cfg.get("gemini_api_key", "")
            or os.environ.get("GEMINI_API_KEY", "")
        )
        res = polish_commercial_scripts(
            scene_scripts=data.get("scene_scripts") or [],
            store_name=str(data.get("store_name", "")).strip(),
            headline=str(data.get("headline", "")).strip(),
            sub_headline=str(data.get("sub_headline", "")).strip(),
            offer_badge=str(data.get("offer_badge", "")).strip(),
            pillars=data.get("pillars") or [],
            address=str(data.get("address", "")).strip(),
            cta=str(data.get("cta", "اطلب الآن")).strip(),
            dialect=str(data.get("dialect", "iraqi_ad")).strip(),
            gemini_api_key=gem_key,
        )
        return jsonify({"ok": True, **res})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


@app.route("/api/preview-voice", methods=["POST"])
def api_preview_voice():
    """Generate a quick single-voice preview MP3 (no music, no video render) before full montage."""
    try:
        data = request.get_json(silent=True) or {}
        text = str(data.get("text", "")).strip() or "أهلاً بكم، نوفر لكم أحدث الأجهزة الكهربائية والمنزلية مع جميع المزايا والضمان."
        text = text[:260]
        voice = str(data.get("voice", "gemini:Charon")).strip()
        rate = str(data.get("rate", "+6%")).strip()
        voice_style = str(data.get("voice_style", "natural_ad")).strip()
        cfg = _load_config()
        gem_key = (
            str(data.get("gemini_api_key", "")).strip()
            or cfg.get("gemini_api_key", "")
            or os.environ.get("GEMINI_API_KEY", "")
        )
        res = build_synced_master_audio(
            scene_texts=[text],
            output_dir=OUTPUT_DIR,
            voice=voice,
            rate=rate,
            pitch="+0Hz",
            voice_style=voice_style,
            music_style="none",
            enable_sfx=False,
            gemini_api_key=gem_key,
            lead_in_sec=0.1,
            scene_gap_sec=0.0,
            outro_tail_sec=0.25,
        )
        return jsonify({
            "ok": True,
            "filename": res["audio_filename"],
            "url": f"/outputs/{res['audio_filename']}",
            "duration": res["total_duration"],
            "voice_used": res.get("voice_used", voice),
            "model_used": res.get("model_used", ""),
            "accent_note": res.get("accent_note", ""),
        })
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


@app.route("/api/smart-media/suggest", methods=["POST"])
def api_smart_media_suggest():
    """Suggest Pixabay product & lifestyle/delivery people photos matched to each Arabic scene."""
    try:
        from generators.smart_media import suggest_scene_media
        data = request.get_json(silent=True) or {}
        cfg = _load_config()
        pix_key = (
            str(data.get("pixabay_api_key", "")).strip()
            or cfg.get("pixabay_api_key", "")
            or os.environ.get("PIXABAY_API_KEY", "")
        )
        gem_key = (
            str(data.get("gemini_api_key", "")).strip()
            or cfg.get("gemini_api_key", "")
            or os.environ.get("GEMINI_API_KEY", "")
        )
        res = suggest_scene_media(
            scene_texts=data.get("scene_scripts") or [],
            headline=str(data.get("headline", "")).strip(),
            store_name=str(data.get("store_name", "")).strip(),
            pixabay_api_key=pix_key,
            gemini_api_key=gem_key,
            aspect=str(data.get("aspect", "9:16")),
            mode=str(data.get("mode", "products_and_people")),
        )
        return jsonify(res), (200 if res.get("ok") else 400)
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


@app.route("/api/generate-studio", methods=["POST"])
def api_generate_studio():
    """World-class HTML5/CSS3/SVG + Auto-Ducked Music + SFX + Exact Per-Scene Voiceover Sync."""
    try:
        store_name = request.form.get("store_name", "متجرنا").strip()
        headline = request.form.get("headline", "أحدث الأجهزة الكهربائية والمنزلية").strip()
        sub_headline = request.form.get("sub_headline", "أجهزة ذكية • موبايلات • تاب • iPad").strip()
        badge_text = request.form.get("badge_text", "وجهتكم الأولى للتسوق").strip()
        showcase_caption = request.form.get("showcase_caption", "تشكيلة متكاملة من أحدث الموديلات العالمية").strip()
        pillars_title = request.form.get("pillars_title", "مزايا وخيارات دفع مرنة").strip()
        address = request.form.get("address", "").strip()
        service_tag = request.form.get("service_tag", "توصيل سريع • ضمان حقيقي • خدمة فورية").strip()
        phones_raw = request.form.get("phones", "").strip()
        phones = [p.strip() for p in phones_raw.replace("-", "\n").replace("،", "\n").splitlines() if p.strip()]
        website = request.form.get("website", "").strip()
        cta = request.form.get("cta", "اطلب الآن").strip()
        brands_raw = request.form.get("brands", "iPhone, Samsung, LG, TCL, GREE, Toshiba, Midea, Xiaomi")
        brands = [b.strip() for b in brands_raw.replace("•", ",").replace("،", ",").split(",") if b.strip()]

        pillars = [
            {
                "title": request.form.get("pillar_1_title", "البيع بالنقد").strip(),
                "desc": request.form.get("pillar_1_desc", "أسعار منافسة وعروض مستمرة").strip(),
            },
            {
                "title": request.form.get("pillar_2_title", "البيع بالأقساط").strip(),
                "desc": request.form.get("pillar_2_desc", "دفعات ميسّرة تناسب الجميع").strip(),
            },
            {
                "title": request.form.get("pillar_3_title", "البيع بالجملة").strip(),
                "desc": request.form.get("pillar_3_desc", "تجهيز خاص للمحال والتجار").strip(),
            },
        ]

        # 5 per-scene narration scripts (for exact frame-accurate sync!)
        default_scripts = [
            f"أهلاً بكم في {store_name}! {badge_text}.",
            f"نوفر لكم {headline}، {sub_headline}، من أشهر الماركات العالمية.",
            f"ومتوفر لدينا {'، '.join(p['title'] for p in pillars if p['title'])} بأفضل الأسعار!",
            f"عنواننا: {address or store_name}. {service_tag}.",
            f"{cta} وتواصل معنا عبر الأرقام الظاهرة على الشاشة!",
        ]
        scene_scripts = []
        for idx in range(5):
            val = request.form.get(f"script_{idx}", "").strip()
            scene_scripts.append(val if val else default_scripts[idx])

        voice = request.form.get("voice", "ar-IQ-BasselNeural")
        rate = request.form.get("rate", "+6%")
        pitch = request.form.get("pitch", "+0Hz")
        music_style = request.form.get("music_style", "luxury_ambient")
        enable_sfx = request.form.get("enable_sfx", "true").lower() == "true"
        aspect = request.form.get("aspect", "9:16")
        theme_name = request.form.get("theme", "luxury_noir_gold")
        template_layout = request.form.get("template_layout", "corporate_showcase")
        auto_brand_color = request.form.get("auto_brand_color", "false").lower() == "true"
        enable_captions = request.form.get("enable_captions", "true").lower() == "true"
        show_watermark = request.form.get("show_watermark", "true").lower() == "true"

        logo_bytes = request.files["logo_image"].read() if "logo_image" in request.files and request.files["logo_image"].filename else None
        showcase_bytes = request.files["showcase_image"].read() if "showcase_image" in request.files and request.files["showcase_image"].filename else None
        scene_images = {}
        for idx in range(4):
            fkey = f"scene_image_{idx}"
            if fkey in request.files and request.files[fkey].filename:
                scene_images[idx] = request.files[fkey].read()

        cfg_g = _load_config()
        gemini_key_s = request.form.get("gemini_api_key", "").strip() or cfg_g.get("gemini_api_key", "")
        audio_master = build_synced_master_audio(
            scene_texts=scene_scripts,
            output_dir=OUTPUT_DIR,
            voice=voice,
            rate=rate,
            pitch=pitch,
            music_style=music_style,
            enable_sfx=enable_sfx,
            gemini_api_key=gemini_key_s,
        )

        video_res = render_studio_html_video(
            output_dir=OUTPUT_DIR,
            master_audio_path=audio_master["audio_path"],
            scene_bounds=audio_master["scenes"],
            store_name=store_name,
            headline=headline,
            sub_headline=sub_headline,
            badge_text=badge_text,
            showcase_caption=showcase_caption,
            pillars_title=pillars_title,
            pillars=pillars,
            brands=brands,
            address=address,
            service_tag=service_tag,
            phones=phones,
            website=website,
            cta=cta,
            aspect=aspect,
            theme_name=theme_name,
            template_layout=template_layout,
            auto_brand_color=auto_brand_color,
            enable_captions=enable_captions,
            show_watermark=show_watermark,
            scene_scripts=scene_scripts,
            showcase_bytes=showcase_bytes,
            scene_images=scene_images,
            logo_bytes=logo_bytes,
        )
        video_res["url"] = f"/outputs/{video_res['filename']}"
        audio_url = f"/outputs/{audio_master['audio_filename']}"
        return jsonify({
            "ok": True,
            "video": video_res,
            "audio": {"filename": audio_master["audio_filename"], "url": audio_url},
            "timeline": audio_master["scenes"],
        })
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


@app.route("/api/voices", methods=["GET"])
def list_voices():
    return jsonify({"voices": ARABIC_VOICES})


@app.route("/api/generate-script", methods=["POST"])
def api_generate_script():
    data = request.get_json(silent=True) or {}
    script = generate_ad_script(
        store_name=data.get("store_name", ""),
        product_name=data.get("product_name", ""),
        price=data.get("price", ""),
        old_price=data.get("old_price", ""),
        discount=data.get("discount", ""),
        cta=data.get("cta", "اطلب الآن"),
        tone=data.get("tone", "energetic"),
        ad_type=data.get("ad_type", "general_store"),
        address=data.get("address", ""),
    )
    return jsonify({"script": script})


@app.route("/api/generate-image", methods=["POST"])
def api_generate_image():
    try:
        product_bytes = None
        if "product_image" in request.files:
            file = request.files["product_image"]
            if file and file.filename:
                product_bytes = file.read()

        use_ai = request.form.get("use_ai_image", "false").lower() == "true"

        result = generate_ad_image(
            output_dir=OUTPUT_DIR,
            store_name=request.form.get("store_name", "متجري"),
            product_name=request.form.get("product_name", "منتج مميز"),
            subtitle=request.form.get("subtitle", ""),
            price=request.form.get("price", ""),
            old_price=request.form.get("old_price", ""),
            discount=request.form.get("discount", ""),
            cta=request.form.get("cta", "اطلب الآن"),
            contact=request.form.get("contact", ""),
            aspect=request.form.get("aspect", "1:1"),
            theme_name=request.form.get("theme", "luxury_gold"),
            product_image_bytes=product_bytes,
            ai_prompt=request.form.get("ai_prompt", ""),
            use_ai_image=use_ai,
        )
        result["url"] = f"/outputs/{result['filename']}"
        return jsonify({"ok": True, "image": result})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


@app.route("/api/generate-audio", methods=["POST"])
def api_generate_audio():
    data = request.get_json(silent=True) or {}
    text = data.get("text", "")
    voice = data.get("voice", "ar-IQ-BasselNeural")
    rate = data.get("rate", "+0%")
    pitch = data.get("pitch", "+0Hz")
    try:
        result = generate_voiceover(
            text=text,
            output_dir=OUTPUT_DIR,
            voice=voice,
            rate=rate,
            pitch=pitch,
        )
        result["url"] = f"/outputs/{result['filename']}"
        return jsonify({"ok": True, "audio": result})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


@app.route("/api/build-from-prompt", methods=["POST"])
def api_build_from_prompt():
    data = request.get_json(silent=True) or {}
    result = parse_prompt_to_storyboard(
        full_prompt=data.get("full_prompt", ""),
        store_name=data.get("store_name", ""),
        contact=data.get("contact", ""),
        address=data.get("address", ""),
        cta=data.get("cta", "اطلب الآن"),
    )
    return jsonify(result)


@app.route("/api/default-scenes", methods=["POST"])
def api_default_scenes():
    data = request.get_json(silent=True) or {}
    scenes = build_default_scenes(
        store_name=data.get("store_name", ""),
        product_name=data.get("product_name", ""),
        subtitle=data.get("subtitle", ""),
        price=data.get("price", ""),
        discount=data.get("discount", ""),
        address=data.get("address", ""),
        cta=data.get("cta", "اطلب الآن"),
        contact=data.get("contact", ""),
        ad_type=data.get("ad_type", "general_store"),
    )
    return jsonify({"scenes": scenes})


@app.route("/api/generate-reel", methods=["POST"])
def api_generate_reel():
    try:
        store_name = request.form.get("store_name", "متجري")
        product_name = request.form.get("product_name", "منتج مميز")
        subtitle = request.form.get("subtitle", "")
        price = request.form.get("price", "")
        old_price = request.form.get("old_price", "")
        discount = request.form.get("discount", "")
        cta = request.form.get("cta", "اطلب الآن")
        contact = request.form.get("contact", "")
        address = request.form.get("address", "")
        aspect = request.form.get("aspect", "9:16")
        theme_name = request.form.get("theme", "luxury_gold")

        full_prompt = request.form.get("full_prompt", "").strip()
        ad_type = request.form.get("ad_type", "general_store")
        scenes_raw = request.form.get("scenes_json", "")
        parsed_prompt = None
        if scenes_raw.strip():
            scenes = json.loads(scenes_raw)
        elif full_prompt:
            parsed_prompt = parse_prompt_to_storyboard(
                full_prompt=full_prompt,
                store_name=store_name,
                contact=contact,
                address=address,
                cta=cta,
            )
            scenes = parsed_prompt["scenes"]
        else:
            scenes = build_default_scenes(
                store_name=store_name,
                product_name=product_name,
                subtitle=subtitle,
                price=price,
                discount=discount,
                address=address,
                cta=cta,
                contact=contact,
                ad_type=ad_type,
            )

        scene_uploads = {}
        for idx in range(len(scenes)):
            fkey = f"scene_image_{idx}"
            if fkey in request.files:
                f = request.files[fkey]
                if f and f.filename:
                    scene_uploads[idx] = (f.read(), f.filename)

        cfg = _load_config()
        video_source = request.form.get("video_source", "pixabay")
        pexels_key = request.form.get("pexels_api_key", "").strip() or cfg.get("pexels_api_key", "")
        pixabay_key = request.form.get("pixabay_api_key", "").strip() or cfg.get("pixabay_api_key", "")

        logo_bytes = None
        if "logo_image" in request.files:
            lf = request.files["logo_image"]
            if lf and lf.filename:
                logo_bytes = lf.read()

        voice = request.form.get("voice", "ar-IQ-BasselNeural")
        rate = request.form.get("rate", "+5%")
        pitch = request.form.get("pitch", "+0Hz")
        script_text = request.form.get("text", "").strip()
        if not script_text and parsed_prompt:
            script_text = parsed_prompt["voice_script"]
        elif not script_text and full_prompt:
            script_text = parse_prompt_to_storyboard(full_prompt, store_name, contact, address, cta)["voice_script"]
        elif not script_text:
            script_text = generate_ad_script(
                store_name=store_name,
                product_name=product_name,
                price=price,
                old_price=old_price,
                discount=discount,
                cta=cta,
                tone=request.form.get("tone", "energetic"),
                ad_type=ad_type,
                address=address,
            )

        audio_res = generate_voiceover(
            text=script_text,
            output_dir=OUTPUT_DIR,
            voice=voice,
            rate=rate,
            pitch=pitch,
        )
        audio_res["url"] = f"/outputs/{audio_res['filename']}"

        if video_source == "motion_graphics":
            scene_images = {}
            for idx_u, (up_bytes, up_name) in scene_uploads.items():
                ext = os.path.splitext(up_name.lower())[1]
                if ext not in (".mp4", ".mov", ".webm", ".mkv", ".avi"):
                    scene_images[idx_u] = up_bytes

            showcase_bytes = None
            if "product_image" in request.files and request.files["product_image"].filename:
                showcase_bytes = request.files["product_image"].read()

            headline = scenes[0].get("caption_title", "") if scenes else "أحدث الأجهزة والمنتجات"
            sub_headline = scenes[1].get("caption_title", "") if len(scenes) > 1 else subtitle
            # Proportional scene durations so speech aligns naturally with the 5 scenes
            scene_durations = [0.16, 0.28, 0.22, 0.18, 0.16]
            video_res = generate_motion_graphics_ad(
                output_dir=OUTPUT_DIR,
                audio_path=audio_res["path"],
                store_name=store_name,
                headline=headline or "أحدث الأجهزة والمنتجات",
                sub_headline=sub_headline or "تشكيلة متكاملة وأسعار منافسة",
                address=address,
                contact=contact,
                cta=cta,
                aspect=aspect,
                theme_name=theme_name,
                showcase_bytes=showcase_bytes,
                scene_images=scene_images,
                scene_durations=scene_durations,
                logo_bytes=logo_bytes,
            )
        else:
            video_res = generate_multi_scene_video(
                output_dir=OUTPUT_DIR,
                audio_path=audio_res["path"],
                scenes=scenes,
                store_name=store_name,
                contact=contact,
                address=address,
                cta=cta,
                aspect=aspect,
                theme_name=theme_name,
                scene_uploads=scene_uploads,
                logo_bytes=logo_bytes,
                video_source=video_source,
                pexels_api_key=pexels_key,
                pixabay_api_key=pixabay_key,
            )
        video_res["url"] = f"/outputs/{video_res['filename']}"
        return jsonify({"ok": True, "video": video_res, "audio": audio_res})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


@app.route("/api/generate-video", methods=["POST"])
def api_generate_video():
    try:
        product_bytes = None
        if "product_image" in request.files:
            file = request.files["product_image"]
            if file and file.filename:
                product_bytes = file.read()

        store_name = request.form.get("store_name", "متجري")
        product_name = request.form.get("product_name", "منتج مميز")
        subtitle = request.form.get("subtitle", "")
        price = request.form.get("price", "")
        old_price = request.form.get("old_price", "")
        discount = request.form.get("discount", "")
        cta = request.form.get("cta", "اطلب الآن")
        contact = request.form.get("contact", "")
        aspect = request.form.get("aspect", "9:16")
        theme_name = request.form.get("theme", "luxury_gold")
        use_ai = request.form.get("use_ai_image", "false").lower() == "true"
        ai_prompt = request.form.get("ai_prompt", "")

        voice = request.form.get("voice", "ar-IQ-BasselNeural")
        rate = request.form.get("rate", "+5%")
        pitch = request.form.get("pitch", "+0Hz")
        script_text = request.form.get("text", "").strip()
        if not script_text and parsed_prompt:
            script_text = parsed_prompt["voice_script"]
        elif not script_text and full_prompt:
            script_text = parse_prompt_to_storyboard(full_prompt, store_name, contact, address, cta)["voice_script"]
        elif not script_text:
            script_text = generate_ad_script(
                store_name=store_name,
                product_name=product_name,
                price=price,
                old_price=old_price,
                discount=discount,
                cta=cta,
                tone=request.form.get("tone", "energetic"),
                ad_type=ad_type,
                address=address,
            )

        audio_res = generate_voiceover(
            text=script_text,
            output_dir=OUTPUT_DIR,
            voice=voice,
            rate=rate,
            pitch=pitch,
        )
        audio_res["url"] = f"/outputs/{audio_res['filename']}"

        video_res = generate_ad_video(
            output_dir=OUTPUT_DIR,
            audio_path=audio_res["path"],
            store_name=store_name,
            product_name=product_name,
            subtitle=subtitle,
            price=price,
            old_price=old_price,
            discount=discount,
            cta=cta,
            contact=contact,
            aspect=aspect,
            theme_name=theme_name,
            product_image_bytes=product_bytes,
            ai_prompt=ai_prompt,
            use_ai_image=use_ai,
        )
        video_res["url"] = f"/outputs/{video_res['filename']}"
        return jsonify({"ok": True, "video": video_res, "audio": audio_res})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


@app.route("/api/outputs", methods=["GET"])
def api_list_outputs():
    items = []
    for name in sorted(os.listdir(OUTPUT_DIR), reverse=True):
        if name.endswith((".mp4", ".png", ".mp3")):
            full = os.path.join(OUTPUT_DIR, name)
            ftype = "video" if name.endswith(".mp4") else ("image" if name.endswith(".png") else "audio")
            items.append({
                "filename": name,
                "url": f"/outputs/{name}",
                "type": ftype,
                "size_bytes": os.path.getsize(full),
            })
    return jsonify({"items": items[:30]})


@app.route("/outputs/<path:filename>")
def serve_output(filename):
    return send_from_directory(OUTPUT_DIR, filename)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5455))
    app.run(host="0.0.0.0", port=port, debug=False)
