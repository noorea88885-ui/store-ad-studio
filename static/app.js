const $ = (id) => document.getElementById(id);
let selectedTheme = "luxury_noir_gold";

let lastVideoUrl = "";
let lastVideoName = "";
let deferredInstallPrompt = null;

function updateShareButtons(url, name) {
  lastVideoUrl = url;
  lastVideoName = name;
  ["btnShareVideo", "mBtnShare"].forEach((id) => {
    const b = $(id);
    if (b) b.classList.remove("disabled");
  });
}

async function shareLatestVideo() {
  if (!lastVideoUrl) return;
  try {
    const fullUrl = new URL(lastVideoUrl, window.location.origin).href;
    if (navigator.share) {
      const resp = await fetch(lastVideoUrl);
      const blob = await resp.blob();
      const file = new File([blob], lastVideoName || "store_ad.mp4", { type: "video/mp4" });
      if (navigator.canShare && navigator.canShare({ files: [file] })) {
        await navigator.share({ title: "إعلان فيديو احترافي", files: [file] });
        return;
      }
      await navigator.share({ title: "إعلان فيديو احترافي", url: fullUrl });
      return;
    }
    await navigator.clipboard.writeText(fullUrl);
    showToast("تم نسخ رابط الفيديو للمشاركة 📋");
  } catch (e) {
    // user cancelled share
  }
}

window.addEventListener("beforeinstallprompt", (e) => {
  e.preventDefault();
  deferredInstallPrompt = e;
  const mb = $("mBtnInstall");
  if (mb) mb.style.display = "inline-flex";
});

$("mBtnInstall").addEventListener("click", async () => {
  if (!deferredInstallPrompt) return;
  deferredInstallPrompt.prompt();
  await deferredInstallPrompt.userChoice;
  deferredInstallPrompt = null;
  $("mBtnInstall").style.display = "none";
});

$("btnShareVideo").addEventListener("click", shareLatestVideo);
$("mBtnShare").addEventListener("click", shareLatestVideo);
$("mBtnProduce").addEventListener("click", produceStudioVideo);

function showToast(msg) {
  const toast = $("toast");
  toast.textContent = msg;
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 3600);
}

let selectedModel = "noir_spotlight";
let cinematicModels = [];
let activeModelMood = "all";

function renderCinematicModels() {
  const box = $("cinematicModelsGrid");
  if (!box) return;
  box.innerHTML = "";
  const list = activeModelMood === "all"
    ? cinematicModels
    : cinematicModels.filter((m) => m.mood === activeModelMood);
  list.forEach((m) => {
    const card = document.createElement("div");
    card.className = "model-card" + (m.id === selectedModel ? " active" : "");
    card.innerHTML = `
      <div class="model-swatch" style="background:linear-gradient(135deg, ${m.bg}, ${m.accent});">
        <span class="model-num">${m.num}</span>
        <span class="model-mood">${m.mood}</span>
      </div>
      <div class="model-title">${m.name_ar}</div>
      <div class="model-desc">${m.desc}</div>
      <button type="button" class="btn btn-outline btn-sm" data-prev="${m.id}" style="margin-top:2px; padding:3px 6px; font-size:0.68rem;">▶ تشغيل حي</button>
    `;
    card.addEventListener("click", (ev) => {
      selectedModel = m.id;
      if (m.theme_fallback) selectedTheme = m.theme_fallback;
      if (m.layout_fallback && $("templateLayout")) $("templateLayout").value = m.layout_fallback;
      box.querySelectorAll(".model-card").forEach((c) => c.classList.remove("active"));
      card.classList.add("active");
      if (ev.target && ev.target.dataset && ev.target.dataset.prev) {
        openLivePreview();
      } else {
        showToast(`تم اختيار نموذج ${m.num}: ${m.name_ar} ✨`);
      }
    });
    box.appendChild(card);
  });
}

async function loadCinematicModels() {
  try {
    const res = await fetch("/api/cinematic-models");
    const data = await res.json();
    cinematicModels = data.models || [];
    renderCinematicModels();
  } catch (e) {}
}

let designCatalog = { total_designs: 1600, themes: [], layouts: [], patterns: [] };
let activeThemeCategory = "all";

function syncDesignIdFromSelectors() {
  const layIds = designCatalog.layouts.map((x) => x.id);
  const palIds = designCatalog.themes.map((x) => x.id);
  const patIds = designCatalog.patterns.map((x) => x.id);
  if (!layIds.length || !palIds.length || !patIds.length) return;
  const li = Math.max(0, layIds.indexOf($("templateLayout").value));
  const pi = Math.max(0, palIds.indexOf(selectedTheme));
  const bi = Math.max(0, patIds.indexOf($("bgPattern").value));
  const id = li * (palIds.length * patIds.length) + pi * patIds.length + bi + 1;
  if ($("designIdInput")) $("designIdInput").value = id;
}

function applyDesignId(idVal) {
  const layIds = designCatalog.layouts.map((x) => x.id);
  const palIds = designCatalog.themes.map((x) => x.id);
  const patIds = designCatalog.patterns.map((x) => x.id);
  if (!layIds.length || !palIds.length || !patIds.length) return;
  const total = layIds.length * palIds.length * patIds.length;
  const idx = (Math.max(1, parseInt(idVal, 10) || 1) - 1) % total;
  const bi = idx % patIds.length;
  const pi = Math.floor(idx / patIds.length) % palIds.length;
  const li = Math.floor(idx / (patIds.length * palIds.length)) % layIds.length;
  $("templateLayout").value = layIds[li];
  $("bgPattern").value = patIds[bi];
  selectedTheme = palIds[pi];
  if ($("designIdInput")) $("designIdInput").value = idx + 1;
  renderThemesGrid();
  showToast(`تم تطبيق التصميم رقم #${idx + 1} 🎨`);
}

function renderThemesGrid() {
  const box = $("themeSwatches");
  if (!box) return;
  box.innerHTML = "";
  const list = activeThemeCategory === "all"
    ? designCatalog.themes
    : designCatalog.themes.filter((t) => t.category === activeThemeCategory);
  list.forEach((t) => {
    const card = document.createElement("div");
    card.className = "theme-card" + (t.id === selectedTheme ? " active" : "");
    card.innerHTML = `
      <div class="theme-swatch" style="background:linear-gradient(135deg, ${t.bg3}, ${t.accent});"></div>
      <div class="theme-name">${t.label}</div>
    `;
    card.addEventListener("click", () => {
      selectedTheme = t.id;
      box.querySelectorAll(".theme-card").forEach((c) => c.classList.remove("active"));
      card.classList.add("active");
      syncDesignIdFromSelectors();
    });
    box.appendChild(card);
  });
}

async function loadThemes() {
  try {
    const res = await fetch("/api/studio-themes");
    const data = await res.json();
    designCatalog = {
      total_designs: data.total_designs || 1600,
      themes: data.themes || [],
      layouts: data.layouts || [],
      patterns: data.patterns || [],
    };
    if ($("designCountTag")) {
      $("designCountTag").textContent = `${designCatalog.total_designs.toLocaleString("en-US")} نموذج`;
    }
    if ($("designIdInput")) $("designIdInput").max = designCatalog.total_designs;
    renderThemesGrid();
    syncDesignIdFromSelectors();
  } catch (e) {
    // silent
  }
}

async function loadVoices() {
  try {
    const res = await fetch("/api/voices");
    const data = await res.json();
    const sel = $("voiceSelect");
    sel.innerHTML = "";
    data.voices.forEach((v) => {
      const opt = document.createElement("option");
      opt.value = v.id;
      opt.textContent = v.name;
      sel.appendChild(opt);
    });
  } catch (e) {
    showToast("تعذر تحميل قائمة الأصوات");
  }
}

async function loadHistory() {
  try {
    const res = await fetch("/api/outputs");
    const data = await res.json();
    const list = $("historyList");
    list.innerHTML = "";
    if (!data.items.length) {
      list.innerHTML = '<div class="placeholder">لا توجد ملفات بعد</div>';
      return;
    }
    data.items.forEach((item) => {
      const row = document.createElement("div");
      row.className = "history-item";
      const icon = item.type === "video" ? "🎬" : (item.type === "image" ? "🖼️" : "🎙️");
      const mb = item.size_bytes > 1048576
        ? (item.size_bytes / 1048576).toFixed(2) + " MB"
        : Math.round(item.size_bytes / 1024) + " KB";
      row.innerHTML = `
        <span>${icon} ${item.filename} (${mb})</span>
        <div style="display:flex; gap:6px;">
          ${item.type === "video" ? `<button class="btn btn-outline btn-sm" data-play="${item.url}" data-name="${item.filename}">تشغيل</button>` : ""}
          <a class="btn btn-outline btn-sm" href="${item.url}" download="${item.filename}">تحميل</a>
          <button class="btn btn-outline btn-sm" data-del="${item.filename}" title="حذف">🗑️</button>
        </div>
      `;
      list.appendChild(row);
    });
    list.querySelectorAll("button[data-del]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const fname = btn.dataset.del;
        const r = await fetch(`/api/outputs/${encodeURIComponent(fname)}`, { method: "DELETE" });
        if ((await r.json()).ok) {
          showToast("تم حذف الملف 🗑️");
          loadHistory();
        }
      });
    });
    list.querySelectorAll("button[data-play]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const url = btn.dataset.play;
        $("videoPreviewBox").innerHTML = `<video controls autoplay playsinline src="${url}?t=${Date.now()}"></video>`;
        const dl = $("downloadVideoLink");
        dl.href = url;
        dl.setAttribute("download", btn.dataset.name);
        dl.classList.remove("disabled");
        updateShareButtons(url, btn.dataset.name);
      });
    });
  } catch (e) {
    // silent
  }
}

function autoBuildScripts() {
  const store = $("storeName").value.trim() || "متجرنا";
  const badge = $("badgeText").value.trim() || "كل ما تحتاجه بمكان واحد";
  const offer = $("offerBadge") ? $("offerBadge").value.trim() : "";
  const head = $("headline").value.trim() || "أحدث الأجهزة والمنتجات";
  const sub = $("subHeadline").value.trim();
  const p1 = $("p1t").value.trim();
  const p2 = $("p2t").value.trim();
  const p3 = $("p3t").value.trim();
  const addr = $("address").value.trim();
  const srv = $("serviceTag").value.trim();
  const cta = $("cta").value.trim() || "اطلب الآن";
  const pillars = [p1, p2, p3].filter(Boolean).join("، ");
  const dialect = $("scriptDialect") ? $("scriptDialect").value : "iraqi_ad";

  if (dialect === "iraqi_ad") {
    $("script0").value = `تدوّر على الأصلي وبسعر يريّح بالك؟... أهلاً بيك بـ ${store}!`;
    $("script1").value = `يمّنا ${head}${sub ? "، " + sub : ""}، كلشي تحتاجه ومن أشهر الماركات العالمية.`;
    $("script2").value = `${offer ? offer + "! " : ""}نوفّرلك ${pillars || "أفضل العروض"} بضمان حقيقي يطمّن قلبك.`;
    $("script3").value = `تگدر تزورنا بـ ${addr || store}${srv ? "... و" + srv : ""}.`;
    $("script4").value = `لا تفوّت العرض... ${cta} وراسلنا أو اتصل هسه على الأرقام الظاهرة على الشاشة!`;
  } else {
    $("script0").value = `في ${store}... ${badge}.`;
    $("script1").value = `نُقَدِّمُ لكُم ${head}${sub ? "، " + sub : ""}، من أرقى الماركاتِ العالمية.`;
    $("script2").value = `${offer ? "ومعَ " + offer + "... " : ""}نوفرُ لكُم ${pillars || "مزايا حصرية"} بأعلى جودةٍ وضمانٍ حقيقي.`;
    $("script3").value = `عنوانُنا: ${addr || store}${srv ? "... " + srv : ""}.`;
    $("script4").value = `${cta.includes("الآن") ? cta : cta + " الآن"}، وتواصلوا معنا عبر الأرقامِ الظاهرةِ على الشاشة!`;
  }
  showToast("تم تحديث نصوص المشاهد الـ 5 بأسلوب إعلاني متقن ✨");
}

function collectStudioFormData() {
  const form = new FormData();
  form.append("theme", selectedTheme);
  form.append("cinematic_model", selectedModel);
  form.append("template_layout", $("templateLayout").value);
  form.append("bg_pattern", $("bgPattern") ? $("bgPattern").value : "grid");
  form.append("aspect", $("aspect").value);
  form.append("media_layout", $("mediaLayout") ? $("mediaLayout").value : "auto");
  form.append("img_scale", ($("imgScale") ? parseInt($("imgScale").value, 10) / 100 : 1.0).toFixed(2));
  form.append("text_scale", ($("textScale") ? parseInt($("textScale").value, 10) / 100 : 1.0).toFixed(2));
  form.append("element_gap", $("elementGap") ? $("elementGap").value : "24");
  form.append("caption_margin", $("captionMargin") ? $("captionMargin").value : "44");
  form.append("scene_gap_sec", $("sceneGapSec") ? $("sceneGapSec").value : "0.32");
  if ($("manualDurations") && $("manualDurations").value.trim()) {
    form.append("manual_durations", $("manualDurations").value.trim());
  }
  form.append("auto_brand_color", $("autoBrandColor").checked ? "true" : "false");
  form.append("enable_captions", $("enableCaptions").checked ? "true" : "false");
  form.append("show_watermark", $("showWatermark").checked ? "true" : "false");

  form.append("store_name", $("storeName").value);
  form.append("badge_text", $("badgeText").value);
  form.append("offer_badge", $("offerBadge") ? $("offerBadge").value : "");
  form.append("script_dialect", $("scriptDialect") ? $("scriptDialect").value : "iraqi_ad");
  form.append("headline", $("headline").value);
  form.append("sub_headline", $("subHeadline").value);
  form.append("brands", $("brands").value);
  form.append("address", $("address").value);
  form.append("phones", $("phones").value);
  form.append("website", $("website").value);
  form.append("service_tag", $("serviceTag").value);
  form.append("cta", $("cta").value);

  form.append("pillar_1_title", $("p1t").value);
  form.append("pillar_1_desc", $("p1d").value);
  form.append("pillar_2_title", $("p2t").value);
  form.append("pillar_2_desc", $("p2d").value);
  form.append("pillar_3_title", $("p3t").value);
  form.append("pillar_3_desc", $("p3d").value);

  form.append("voice", $("voiceSelect").value);
  form.append("voice_style", $("voiceStyle") ? $("voiceStyle").value : "natural_ad");
  form.append("music_style", $("musicStyle").value);
  form.append("enable_sfx", $("enableSfx").checked ? "true" : "false");
  const rv = parseInt($("voiceRate").value, 10);
  form.append("rate", (rv >= 0 ? "+" : "") + rv + "%");

  for (let i = 0; i < 5; i++) form.append(`script_${i}`, $(`script${i}`).value);
  for (let i = 0; i < 4; i++) {
    const picked = getSelectedSmartMediaUrl(i);
    if (picked) form.append(`auto_scene_url_${i}`, picked);
  }
  if ($("logoImage").files[0]) form.append("logo_image", $("logoImage").files[0]);
  if ($("showcaseImage").files[0]) form.append("showcase_image", $("showcaseImage").files[0]);
  if ($("sceneImg0").files[0]) form.append("scene_image_0", $("sceneImg0").files[0]);
  if ($("sceneImg3").files[0]) form.append("scene_image_3", $("sceneImg3").files[0]);
  if ($("musicFile") && $("musicFile").files[0]) form.append("music_file", $("musicFile").files[0]);
  if (recordedVoiceBlob) {
    form.append("voice_file", recordedVoiceBlob, "mic_voiceover.webm");
  } else if ($("voiceFile") && $("voiceFile").files[0]) {
    form.append("voice_file", $("voiceFile").files[0]);
  }
  return form;
}

async function openLivePreview() {
  const btn = $("btnLivePreview");
  btn.disabled = true;
  try {
    const res = await fetch("/api/preview-html", { method: "POST", body: collectStudioFormData() });
    const data = await res.json();
    if (!data.ok) throw new Error(data.error || "تعذرت المعاينة");
    const frame = $("livePreviewFrame");
    const wrap = frame.parentElement;
    frame.srcdoc = data.html;
    $("previewModal").style.display = "grid";
    const isWide = data.aspect === "16:9";
    const fw = isWide ? 1280 : (data.aspect === "1:1" ? 1080 : (data.aspect === "9:16_hd" ? 1080 : 720));
    const fh = isWide ? 720 : (data.aspect === "1:1" ? 1080 : (data.aspect === "9:16_hd" ? 1920 : 1280));
    frame.style.width = fw + "px";
    frame.style.height = fh + "px";
    wrap.style.aspectRatio = `${fw} / ${fh}`;
    setTimeout(() => {
      const scale = wrap.clientWidth / fw;
      frame.style.transform = `scale(${scale})`;
    }, 30);
  } catch (err) {
    showToast("خطأ: " + err.message);
  } finally {
    btn.disabled = false;
  }
}

async function produceStudioVideo() {
  const btnTop = $("btnProduceStudio");
  const btnBot = $("btnProduceStudioBottom");
  const pBox = $("renderProgressBox");
  const rpStage = $("rpStage");
  const rpPct = $("rpPct");
  const rpBar = $("rpBar");

  btnTop.disabled = true;
  btnBot.disabled = true;
  pBox.style.display = "block";
  rpStage.textContent = "جاري بدء المهمة...";
  rpPct.textContent = "0%";
  rpBar.style.width = "4%";

  try {
    const res = await fetch("/api/generate-studio-async", { method: "POST", body: collectStudioFormData() });
    const start = await res.json();
    if (!start.ok) throw new Error(start.error || "فشل بدء التصيير");

    let job = null;
    let pollRetries = 0;
    while (true) {
      await new Promise((r) => setTimeout(r, 1200));
      let jr;
      try {
        jr = await fetch(`/api/job/${start.job_id}`);
      } catch (netErr) {
        if (++pollRetries <= 4) continue;
        throw new Error("انقطع الاتصال بالخادم، يرجى المحاولة مرة أخرى.");
      }
      const rawText = await jr.text();
      let jd;
      try {
        jd = JSON.parse(rawText);
      } catch (parseErr) {
        if (++pollRetries <= 4) continue;
        throw new Error("الخادم أعاد استجابة فارغة، يرجى إعادة المحاولة (تم تحسين الذاكرة).");
      }
      pollRetries = 0;
      if (!jd.ok) throw new Error(jd.error || "انقطعت المهمة");
      job = jd.job;
      rpStage.textContent = job.stage || "...";
      rpPct.textContent = `${job.progress || 0}%`;
      rpBar.style.width = `${job.progress || 0}%`;
      if (job.status === "done") break;
      if (job.status === "error") throw new Error(job.error || "فشل الإنتاج");
    }

    const vUrl = `${job.video.url}?t=${Date.now()}`;
    $("videoPreviewBox").innerHTML = `<video controls autoplay playsinline src="${vUrl}"></video>`;
    const dlV = $("downloadVideoLink");
    dlV.href = job.video.url;
    dlV.setAttribute("download", job.video.filename);
    dlV.classList.remove("disabled");
    updateShareButtons(job.video.url, job.video.filename);

    if (job.audio) {
      const noteHtml = job.audio.accent_note
        ? `<div style="margin-top:6px; font-size:0.76rem; color:var(--accent2); text-align:center;">🎙️ ${job.audio.accent_note}</div>`
        : "";
      $("audioPreviewBox").innerHTML = `<audio controls src="${job.audio.url}?t=${Date.now()}"></audio>${noteHtml}`;
      const dlA = $("downloadAudioLink");
      dlA.href = job.audio.url;
      dlA.setAttribute("download", job.audio.filename);
      dlA.classList.remove("disabled");
    }

    if (job.timeline) {
      $("timelineInfo").innerHTML = job.timeline
        .map((s) => `<span class="tl-pill">مشهد ${s.index + 1}: ${s.duration.toFixed(1)}ث</span>`)
        .join("");
    }

    showToast(`تم إنتاج الإعلان الاحترافي بنجاح (${job.video.duration} ثانية) 🚀`);
    loadHistory();
  } catch (err) {
    showToast("خطأ: " + err.message);
  } finally {
    btnTop.disabled = false;
    btnBot.disabled = false;
    setTimeout(() => { pBox.style.display = "none"; }, 2200);
  }
}

$("btnLivePreview").addEventListener("click", openLivePreview);
$("btnClosePreview").addEventListener("click", () => {
  $("previewModal").style.display = "none";
  $("livePreviewFrame").srcdoc = "";
});

function updateRateLabel(v) {
  const mult = (1 + v / 100).toFixed(2);
  $("rateVal").textContent = `${v > 0 ? "+" : ""}${v}% (${mult}×)`;
}
$("voiceRate").addEventListener("input", (e) => {
  updateRateLabel(parseInt(e.target.value, 10));
});
document.querySelectorAll(".rate-preset").forEach((btn) => {
  btn.addEventListener("click", () => {
    const v = parseInt(btn.dataset.rate, 10);
    $("voiceRate").value = v;
    updateRateLabel(v);
  });
});
[
  ["sceneGapSec", "sceneGapVal", (v) => `${parseFloat(v).toFixed(2)}ث`],
  ["imgScale", "imgScaleVal", (v) => `${v}%`],
  ["textScale", "textScaleVal", (v) => `${v}%`],
  ["elementGap", "elementGapVal", (v) => `${v}px`],
  ["captionMargin", "captionMarginVal", (v) => `${v}px`],
].forEach(([id, lblId, fmt]) => {
  const el = $(id);
  if (el) el.addEventListener("input", (e) => { if ($(lblId)) $(lblId).textContent = fmt(e.target.value); });
});
if ($("templateLayout")) $("templateLayout").addEventListener("change", syncDesignIdFromSelectors);
if ($("bgPattern")) $("bgPattern").addEventListener("change", syncDesignIdFromSelectors);
if ($("btnApplyDesignId")) {
  $("btnApplyDesignId").addEventListener("click", () => applyDesignId($("designIdInput").value));
}
if ($("btnRandomDesign")) {
  $("btnRandomDesign").addEventListener("click", () => {
    const total = designCatalog.total_designs || 1600;
    const rid = Math.floor(Math.random() * total) + 1;
    applyDesignId(rid);
  });
}
document.querySelectorAll("#designCategoryTabs .chip-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    activeThemeCategory = btn.dataset.cat || "all";
    document.querySelectorAll("#designCategoryTabs .chip-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    renderThemesGrid();
  });
});

async function loadSettingsAndBrandKit() {
  try {
    const sRes = await fetch("/api/settings");
    const sData = await sRes.json();
    if (sData.gemini_api_key) $("geminiApiKey").value = sData.gemini_api_key;
    if (sData.pixabay_api_key && $("pixabayApiKey")) $("pixabayApiKey").value = sData.pixabay_api_key;
  } catch (e) {}
  try {
    const bRes = await fetch("/api/brand-kit");
    const bData = await bRes.json();
    const bk = bData.brand_kit || {};
    if (bk.store_name) $("storeName").value = bk.store_name;
    if (bk.address) $("address").value = bk.address;
    if (bk.phones) $("phones").value = bk.phones;
    if (bk.website) $("website").value = bk.website;
    if (bk.brands) $("brands").value = bk.brands;
    if (bk.template_layout) $("templateLayout").value = bk.template_layout;
    if (bk.voice) $("voiceSelect").value = bk.voice;
    if (bk.music_style) $("musicStyle").value = bk.music_style;
    if (bk.theme) {
      selectedTheme = bk.theme;
      loadThemes();
    }
  } catch (e) {}
}

async function saveBrandKit() {
  const payload = {
    store_name: $("storeName").value,
    address: $("address").value,
    phones: $("phones").value,
    website: $("website").value,
    brands: $("brands").value,
    template_layout: $("templateLayout").value,
    theme: selectedTheme,
    voice: $("voiceSelect").value,
    music_style: $("musicStyle").value,
  };
  const res = await fetch("/api/brand-kit", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if ((await res.json()).ok) showToast("تم حفظ هوية المتجر بنجاح 💾");
}

async function runAiDirector() {
  const btn = $("btnAiDirect");
  btn.disabled = true;
  btn.textContent = "⏳ جاري تحليل الفكرة / البروشور وبناء الإعلان...";
  try {
    const form = new FormData();
    form.append("prompt", $("aiDirectorPrompt").value);
    form.append("store_name", $("storeName").value);
    form.append("address", $("address").value);
    form.append("phones", $("phones").value);
    form.append("gemini_api_key", $("geminiApiKey").value);
    if ($("aiFlyerImage").files[0]) form.append("flyer_image", $("aiFlyerImage").files[0]);

    const res = await fetch("/api/ai-direct", { method: "POST", body: form });
    const data = await res.json();
    if (!data.ok) throw new Error(data.error || "فشل المخرج الذكي");
    const p = data.plan;
    if (p.template_layout) $("templateLayout").value = p.template_layout;
    if (p.cinematic_model && cinematicModels.some((m) => m.id === p.cinematic_model)) {
      selectedModel = p.cinematic_model;
      renderCinematicModels();
    }
    if (p.offer_badge && $("offerBadge")) $("offerBadge").value = p.offer_badge;
    if (p.theme) {
      selectedTheme = p.theme;
      loadThemes();
    }
    if (p.music_style) $("musicStyle").value = p.music_style;
    if (p.store_name) $("storeName").value = p.store_name;
    if (p.badge_text) $("badgeText").value = p.badge_text;
    if (p.headline) $("headline").value = p.headline;
    if (p.sub_headline) $("subHeadline").value = p.sub_headline;
    if (p.brands) $("brands").value = p.brands;
    if (p.address) $("address").value = p.address;
    if (p.phones) $("phones").value = p.phones;
    if (p.website !== undefined) $("website").value = p.website;
    if (p.service_tag) $("serviceTag").value = p.service_tag;
    if (p.cta) $("cta").value = p.cta;
    if (Array.isArray(p.pillars)) {
      p.pillars.slice(0, 3).forEach((pl, i) => {
        if ($(`p${i + 1}t`)) $(`p${i + 1}t`).value = pl.title || "";
        if ($(`p${i + 1}d`)) $(`p${i + 1}d`).value = pl.desc || "";
      });
    }
    if (Array.isArray(p.scripts)) {
      p.scripts.slice(0, 5).forEach((sc, i) => {
        if ($(`script${i}`)) $(`script${i}`).value = sc;
      });
    }
    const modeLabel = p.source === "gemini" ? "Gemini Vision" : "المخرج الذكي المحلي";
    showToast(p.warning || `✅ تم تحديث الإعلان إلى «${p.store_name || ""}» عبر ${modeLabel}`);
    $("storeName").scrollIntoView({ behavior: "smooth", block: "center" });
  } catch (err) {
    showToast("خطأ: " + err.message);
  } finally {
    btn.disabled = false;
    btn.textContent = "✨ توليد القالب والعناوين والمزايا والنصوص الصوتية تلقائياً";
  }
}

let smartMediaState = [null, null, null, null]; // each: { query, candidates, idx, cleared }
const SM_LABELS = ["مشهد 1 (الافتتاحية)", "مشهد 2 (المنتج/العرض)", "مشهد 3 (المزايا/الدفع)", "مشهد 4 (الموقع/التوصيل)"];

function getSelectedSmartMediaUrl(sceneIdx) {
  const st = smartMediaState[sceneIdx];
  if (!st || st.cleared || !st.candidates || !st.candidates.length) return "";
  return st.candidates[st.idx % st.candidates.length].image_url || "";
}

function renderSmartMediaGrid() {
  const grid = $("smartMediaGrid");
  if (!grid) return;
  if (!smartMediaState.some(Boolean)) {
    grid.style.display = "none";
    return;
  }
  grid.style.display = "grid";
  grid.innerHTML = "";
  smartMediaState.forEach((st, i) => {
    const card = document.createElement("div");
    card.className = "sm-card";
    if (!st || st.cleared || !st.candidates || !st.candidates.length) {
      card.innerHTML = `
        <div class="sm-title">${SM_LABELS[i]}</div>
        <div class="placeholder" style="height:110px; display:grid; place-items:center; font-size:0.72rem; text-align:center;">
          ${st && st.cleared ? "مُزالة (تصميم نصي)" : "لا توجد نتائج"}
        </div>
        <div class="sm-actions">
          ${st && st.candidates && st.candidates.length ? `<button type="button" class="btn btn-outline btn-sm" data-restore="${i}">إرجاع</button>` : ""}
        </div>`;
      grid.appendChild(card);
      return;
    }
    const cand = st.candidates[st.idx % st.candidates.length];
    card.innerHTML = `
      <div class="sm-title">${SM_LABELS[i]}</div>
      <img src="${cand.preview_url}" alt="scene ${i + 1}" loading="lazy" />
      <div class="sm-query" title="${st.query}">${st.query} (${(st.idx % st.candidates.length) + 1}/${st.candidates.length})</div>
      <div class="sm-actions">
        <button type="button" class="btn btn-outline btn-sm" data-swap="${i}">🔄 تبديل</button>
        <button type="button" class="btn btn-outline btn-sm" data-clear="${i}" title="إزالة">✖</button>
      </div>`;
    grid.appendChild(card);
  });
  grid.querySelectorAll("button[data-swap]").forEach((b) => {
    b.addEventListener("click", () => {
      const i = parseInt(b.dataset.swap, 10);
      smartMediaState[i].idx = (smartMediaState[i].idx + 1) % smartMediaState[i].candidates.length;
      renderSmartMediaGrid();
    });
  });
  grid.querySelectorAll("button[data-clear]").forEach((b) => {
    b.addEventListener("click", () => {
      const i = parseInt(b.dataset.clear, 10);
      smartMediaState[i].cleared = true;
      renderSmartMediaGrid();
    });
  });
  grid.querySelectorAll("button[data-restore]").forEach((b) => {
    b.addEventListener("click", () => {
      const i = parseInt(b.dataset.restore, 10);
      smartMediaState[i].cleared = false;
      renderSmartMediaGrid();
    });
  });
}

async function fetchSmartMedia() {
  const btn = $("btnSmartMedia");
  btn.disabled = true;
  btn.textContent = "⏳ جاري البحث عن صور متوافقة مع الكلام...";
  try {
    const scripts = [];
    for (let i = 0; i < 4; i++) scripts.push($(`script${i}`).value);
    const res = await fetch("/api/smart-media/suggest", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        scene_scripts: scripts,
        headline: $("headline").value,
        store_name: $("storeName").value,
        aspect: $("aspect").value,
        mode: $("smartMediaMode").value,
        gemini_api_key: $("geminiApiKey").value,
        pixabay_api_key: $("pixabayApiKey") ? $("pixabayApiKey").value : "",
      }),
    });
    const data = await res.json();
    if (!data.ok) throw new Error(data.error || "تعذر جلب الصور");
    smartMediaState = (data.scenes || []).map((sc) => ({
      query: sc.query,
      candidates: sc.candidates || [],
      idx: 0,
      cleared: !(sc.candidates && sc.candidates.length),
    }));
    renderSmartMediaGrid();
    showToast(`تم جلب صور ذكية لكل مشهد عبر ${data.source === "gemini+pixabay" ? "Gemini + Pixabay" : "Pixabay"} ✨`);
  } catch (err) {
    showToast("خطأ: " + err.message);
  } finally {
    btn.disabled = false;
    btn.textContent = "✨ جلب صور متوافقة مع الكلام تلقائياً";
  }
}

if ($("btnSmartMedia")) $("btnSmartMedia").addEventListener("click", fetchSmartMedia);
if ($("btnSavePixabay")) {
  $("btnSavePixabay").addEventListener("click", async () => {
    const res = await fetch("/api/settings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pixabay_api_key: $("pixabayApiKey").value.trim() }),
    });
    if ((await res.json()).ok) showToast("تم حفظ مفتاح Pixabay المجاني بنجاح ✅");
  });
}

async function previewSelectedVoice() {
  const btn = $("btnPreviewVoice");
  const out = $("voicePreviewResult");
  if (!btn || !out) return;
  btn.disabled = true;
  btn.textContent = "⏳ جاري توليد عينة الصوت...";
  try {
    const rv = parseInt($("voiceRate").value, 10);
    const rateStr = (rv >= 0 ? "+" : "") + rv + "%";
    const sampleText = ($("script0").value || "").trim() || "أهلاً بكم، نوفر لكم أحدث الأجهزة الكهربائية والمنزلية مع الضمان.";
    const res = await fetch("/api/preview-voice", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        text: sampleText,
        voice: $("voiceSelect").value,
        rate: rateStr,
        voice_style: $("voiceStyle") ? $("voiceStyle").value : "natural_ad",
        gemini_api_key: $("geminiApiKey").value,
      }),
    });
    const data = await res.json();
    if (!data.ok) throw new Error(data.error || "تعذرت تجربة الصوت");
    const note = data.accent_note ? `<div style="font-size:0.76rem; color:var(--accent2); margin-top:4px;">🎙️ ${data.accent_note} (${data.duration.toFixed(1)}ث)</div>` : "";
    out.innerHTML = `<audio controls autoplay style="width:100%;" src="${data.url}?t=${Date.now()}"></audio>${note}`;
    showToast("تم تشغيل عينة الصوت بنجاح 🎧");
  } catch (err) {
    showToast("خطأ: " + err.message);
  } finally {
    btn.disabled = false;
    btn.textContent = "🎧 تجربة الصوت قبل المونتاج";
  }
}
if ($("btnPreviewVoice")) $("btnPreviewVoice").addEventListener("click", previewSelectedVoice);

// --- Commercial Script Polisher (Iraqi Dialect / Broadcast Fusha) ---
async function polishScriptsAI() {
  const btn = $("btnPolishScripts");
  if (!btn) return;
  btn.disabled = true;
  const origTxt = btn.textContent;
  btn.textContent = "⏳ جاري تحسين الصياغة الإعلانية...";
  try {
    const scripts = [];
    for (let i = 0; i < 5; i++) scripts.push($(`script${i}`).value);
    const res = await fetch("/api/polish-script", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        scene_scripts: scripts,
        store_name: $("storeName").value,
        headline: $("headline").value,
        sub_headline: $("subHeadline").value,
        offer_badge: $("offerBadge") ? $("offerBadge").value : "",
        pillars: [
          { title: $("p1t").value, desc: $("p1d").value },
          { title: $("p2t").value, desc: $("p2d").value },
          { title: $("p3t").value, desc: $("p3d").value },
        ],
        address: $("address").value,
        cta: $("cta").value,
        dialect: $("scriptDialect") ? $("scriptDialect").value : "iraqi_ad",
        gemini_api_key: $("geminiApiKey").value,
      }),
    });
    const data = await res.json();
    if (!data.ok) throw new Error(data.error || "تعذر تحسين النص");
    (data.scripts || []).slice(0, 5).forEach((s, i) => {
      if ($(`script${i}`)) $(`script${i}`).value = s;
    });
    showToast(`تم صقل النصوص الإعلانية (${data.dialect === "iraqi_ad" ? "عراقي جذاب" : "فصحى فخمة"} — ${data.source}) 🪄`);
  } catch (err) {
    showToast("خطأ: " + err.message);
  } finally {
    btn.disabled = false;
    btn.textContent = origTxt;
  }
}
if ($("btnPolishScripts")) $("btnPolishScripts").addEventListener("click", polishScriptsAI);

// --- Direct Browser Mic Voiceover Recorder (auto-mastered on backend!) ---
let recordedVoiceBlob = null;
let mediaRecorder = null;
let recChunks = [];
let recSeconds = 0;
let recInterval = null;

function _fmtSec(s) {
  const m = String(Math.floor(s / 60)).padStart(2, "0");
  const ss = String(s % 60).padStart(2, "0");
  return `${m}:${ss}`;
}

if ($("btnRecordVoice")) {
  $("btnRecordVoice").addEventListener("click", async () => {
    const btn = $("btnRecordVoice");
    const timerEl = $("recTimer");
    const clrBtn = $("btnClearRecordedVoice");
    const prevEl = $("recordedVoicePreview");
    if (mediaRecorder && mediaRecorder.state === "recording") {
      mediaRecorder.stop();
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      recChunks = [];
      mediaRecorder = new MediaRecorder(stream);
      mediaRecorder.ondataavailable = (ev) => {
        if (ev.data && ev.data.size > 0) recChunks.push(ev.data);
      };
      mediaRecorder.onstop = () => {
        clearInterval(recInterval);
        stream.getTracks().forEach((tr) => tr.stop());
        recordedVoiceBlob = new Blob(recChunks, { type: "audio/webm" });
        prevEl.src = URL.createObjectURL(recordedVoiceBlob);
        prevEl.style.display = "block";
        clrBtn.style.display = "inline-flex";
        btn.textContent = "🔴 إعادة التسجيل";
        btn.classList.remove("recording");
        showToast("تم حفظ تسجيلك الصوتي — سيُعالج بماستر إذاعي PRO تلقائياً 🎙️");
      };
      mediaRecorder.start();
      recSeconds = 0;
      timerEl.textContent = "00:00";
      timerEl.style.display = "inline";
      btn.textContent = "⏹ إيقاف التسجيل";
      btn.classList.add("recording");
      recInterval = setInterval(() => {
        recSeconds += 1;
        timerEl.textContent = _fmtSec(recSeconds);
      }, 1000);
    } catch (e) {
      showToast("تعذر الوصول للميكروفون — يمكنك رفع ملف صوتي جاهز بدلاً منه");
    }
  });
}

if ($("btnClearRecordedVoice")) {
  $("btnClearRecordedVoice").addEventListener("click", () => {
    recordedVoiceBlob = null;
    if ($("recordedVoicePreview")) {
      $("recordedVoicePreview").src = "";
      $("recordedVoicePreview").style.display = "none";
    }
    if ($("recTimer")) $("recTimer").style.display = "none";
    $("btnClearRecordedVoice").style.display = "none";
    if ($("btnRecordVoice")) $("btnRecordVoice").textContent = "🔴 تسجيل صوتي";
    if ($("voiceFile")) $("voiceFile").value = "";
    showToast("تم مسح التسجيل الخاص والعودة للصوت المختار");
  });
}

$("btnSaveGemini").addEventListener("click", async () => {
  const res = await fetch("/api/settings", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ gemini_api_key: $("geminiApiKey").value.trim() }),
  });
  if ((await res.json()).ok) showToast("تم حفظ مفتاح Gemini بنجاح ✅");
});

$("btnSaveBrandKit").addEventListener("click", saveBrandKit);
$("btnAiDirect").addEventListener("click", runAiDirector);

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/static/sw.js").catch(() => {});
}

$("btnAutoScripts").addEventListener("click", autoBuildScripts);
$("btnProduceStudio").addEventListener("click", produceStudioVideo);
$("btnProduceStudioBottom").addEventListener("click", produceStudioVideo);

if ($("btnRandomModel")) {
  $("btnRandomModel").addEventListener("click", () => {
    if (!cinematicModels.length) return;
    const m = cinematicModels[Math.floor(Math.random() * cinematicModels.length)];
    selectedModel = m.id;
    if (m.theme_fallback) selectedTheme = m.theme_fallback;
    if (m.layout_fallback && $("templateLayout")) $("templateLayout").value = m.layout_fallback;
    renderCinematicModels();
    showToast(`تم اختيار نموذج عشوائي ${m.num}: ${m.name_ar} 🎲`);
  });
}
document.querySelectorAll("#modelMoodTabs .chip-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    activeModelMood = btn.dataset.mood || "all";
    document.querySelectorAll("#modelMoodTabs .chip-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    renderCinematicModels();
  });
});

loadCinematicModels();
loadThemes();
loadVoices().then(loadSettingsAndBrandKit);
loadHistory();
