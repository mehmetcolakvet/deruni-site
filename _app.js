(function(){
  "use strict";
  var L = document.documentElement.lang === "en" ? "en" : "tr";
  var T = L === "en"
    ? {
        inhale:"In", hold:"Hold", exhale:"Out", begin:"Begin", stop:"Stop",
        play:"play", pause:"pause", err:"Could not load right now.", of:"of",
        copied:"Copied with citation ✓", copyFail:"Copy failed",
        cardSaved:"9:16 card ready ✓", cardShared:"Shared ✓", cardFail:"Could not create card",
        author:"Muḥyī al-Dīn Ibn ʿArabī",
        invite:"Full text & context in the Deruni app · deruni.app"
      }
    : {
        inhale:"Al", hold:"Tut", exhale:"Ver", begin:"Başlat", stop:"Durdur",
        play:"çal", pause:"duraklat", err:"Şu an yüklenemedi.", of:"/",
        copied:"Künyeyle kopyalandı ✓", copyFail:"Kopyalanamadı",
        cardSaved:"9:16 kart indirildi ✓", cardShared:"Paylaşıldı ✓", cardFail:"Kart üretilemedi",
        author:"Muhyiddin İbnü’l-Arabî",
        invite:"Detaylar Deruni uygulamasındadır · deruni.app"
      };

  /* ---- 1. Yayınlanmış #tr / #en bağlantıları (YouTube kanalı, TikTok açıklamaları) ----
     Aynı belgede hash değişimi sayfayı yeniden yüklemez; bu yüzden hashchange de dinlenir. */
  var routeHash = function(){
    if (L === "tr" && location.hash === "#en") {
      var p = location.pathname || "/";
      location.replace(p === "/" ? "/en/" : "/en" + p);
      return true;
    }
    if (L === "en" && location.hash === "#tr") {
      var p2 = (location.pathname || "/en/").replace(/^\/en(?=\/|$)/, "") || "/";
      location.replace(p2);
      return true;
    }
    return false;
  };
  window.addEventListener("hashchange", routeHash);
  if (routeHash()) return;

  var $ = function(s,r){ return (r||document).querySelector(s); };
  var $$ = function(s,r){ return Array.prototype.slice.call((r||document).querySelectorAll(s)); };
  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---- 2. Bölüm girişi ---- */
  var rv = $$(".rv");
  if (reduce || !("IntersectionObserver" in window)) {
    rv.forEach(function(e){ e.classList.add("vis"); });
    $$(".path").forEach(function(e){ e.classList.add("vis"); });
  } else {
    var ioFired = false;
    var io = new IntersectionObserver(function(es){
      es.forEach(function(en){ if(en.isIntersecting){ ioFired = true; en.target.classList.add("vis"); io.unobserve(en.target); } });
    }, {threshold:0, rootMargin:"0px 0px -8% 0px"});
    rv.forEach(function(e){ io.observe(e); });
    /* Emniyet ağı: gözlemci hiç ateşlemediyse sayfa boş kalmasın. Ateşlediyse dokunma. */
    setTimeout(function(){
      if (ioFired) return;
      rv.forEach(function(e){ e.classList.add("vis"); });
      $$(".path").forEach(function(e){ e.classList.add("vis"); });
    }, 2500);
    var io2 = new IntersectionObserver(function(es){
      es.forEach(function(en){ if(en.isIntersecting){ en.target.classList.add("vis"); io2.unobserve(en.target); } });
    }, {threshold:0, rootMargin:"0px 0px -8% 0px"});
    $$(".path").forEach(function(e){ io2.observe(e); });
  }

  /* ---- 3. Nefes: 4 sn al · 2 sn tut · 4 sn ver, 60 saniye ---- */
  var ring = $("#ring"), phase = $("#phase"), count = $("#count"), bBtn = $("#bBtn"), bDone = $("#bDone");
  if (ring && bBtn) {
    var timer = null, left = 60, running = false;
    var setPhase = function(sec){
      var p = (60 - sec) % 10;
      phase.textContent = p < 4 ? T.inhale : (p < 6 ? T.hold : T.exhale);
    };
    var fmt = function(s){ return Math.floor(s / 60) + ":" + ("0" + (s % 60)).slice(-2); };
    var stop = function(fin){
      running = false; clearInterval(timer); timer = null;
      ring.classList.remove("run"); bBtn.textContent = T.begin;
      phase.textContent = "1:00"; count.textContent = "";
      if (fin) { bDone.hidden = false; }
    };
    bBtn.addEventListener("click", function(){
      if (running) { stop(false); return; }
      running = true; left = 60; bDone.hidden = true;
      bBtn.textContent = T.stop;
      if (!reduce) ring.classList.add("run");
      setPhase(left); count.textContent = fmt(left);
      timer = setInterval(function(){
        left--;
        if (left <= 0) { stop(true); return; }
        setPhase(left); count.textContent = fmt(left);
      }, 1000);
    });
    window.addEventListener("pagehide", function(){ if (running) stop(false); });
  }

  /* ---- 3b. Deruni Âlem 7 menzil tadımlık seçki + 9:16 kart paylaşımı + derin bağlantı rotası ---- */
  var aTabs = $$(".alem-tab");
  var aPanels = $$(".alem-panel");
  var selectRealm = function(slug, moveFocus, scrollInto){
    if (!aTabs.length) return;
    var found = false;
    aTabs.forEach(function(t){ if (t.dataset.realm === slug) found = true; });
    if (!found) slug = aTabs[0].dataset.realm;
    aTabs.forEach(function(t){
      var on = t.dataset.realm === slug;
      t.setAttribute("aria-selected", String(on));
      t.tabIndex = on ? 0 : -1;
      if (on) {
        if (moveFocus) t.focus({preventScroll:true});
        try { t.scrollIntoView({block:"nearest", inline:"nearest"}); } catch (e) {}
      }
    });
    aPanels.forEach(function(p){
      var on = p.dataset.realm === slug;
      if (on) {
        p.removeAttribute("hidden");
      } else {
        p.setAttribute("hidden", "until-found");
      }
    });
    if (scrollInto) {
      var target = $("#alem");
      if (target) target.scrollIntoView({behavior: reduce ? "auto" : "smooth", block:"start"});
    }
  };
  if (aTabs.length) {
    aTabs.forEach(function(t, i){
      t.addEventListener("click", function(){ selectRealm(t.dataset.realm, false, false); });
      t.addEventListener("keydown", function(e){
        var next = -1;
        if (e.key === "ArrowRight") next = (i + 1) % aTabs.length;
        else if (e.key === "ArrowLeft") next = (i - 1 + aTabs.length) % aTabs.length;
        else if (e.key === "Home") next = 0;
        else if (e.key === "End") next = aTabs.length - 1;
        if (next < 0) return;
        e.preventDefault();
        selectRealm(aTabs[next].dataset.realm, true, false);
      });
    });
    aPanels.forEach(function(p){
      p.addEventListener("beforematch", function(){
        selectRealm(p.dataset.realm, false, false);
      });
    });
    $$(".alem-r[data-realm-jump]").forEach(function(card){
      card.addEventListener("click", function(){
        selectRealm(card.dataset.realmJump, true, false);
        var box = $(".alem-sampler");
        if (box) box.scrollIntoView({behavior: reduce ? "auto" : "smooth", block:"nearest"});
      });
      card.addEventListener("keydown", function(e){
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          selectRealm(card.dataset.realmJump, true, false);
          var box = $(".alem-sampler");
          if (box) box.scrollIntoView({behavior: reduce ? "auto" : "smooth", block:"nearest"});
        }
      });
    });

    /* Gelen evrensel bağlantı (örn. /sorular, /ruya, /makamlar) veya #alem-<menzil> hash kontrolü */
    var pathClean = (location.pathname || "").replace(/^\/en(?=\/|$)/, "").replace(/^\/+|\/+$/g, "").split("/")[0];
    var pathMap = {
      "vasiyetler":"vasiyetler",
      "sorular":"sorular",
      "makamlar":"makamlar",
      "ruya":"ruya",
      "ibadet":"ibadet",
      "esma-hazretleri":"esma-hazretleri",
      "nefes":"nefes",
      "alem":"vasiyetler"
    };
    if (pathMap[pathClean]) {
      selectRealm(pathMap[pathClean], false, true);
    } else if (location.hash && location.hash.indexOf("#alem-") === 0) {
      selectRealm(location.hash.slice(6), false, true);
    }
  }

  /* ---- 3c. 21 Günlük Yolculuk 3 Yol Sekmesi ---- */
  var jTabs = $$(".j-tab");
  var jPanels = $$(".j-panel");
  var selectJourney = function(slug, moveFocus){
    if (!jTabs.length) return;
    jTabs.forEach(function(t){
      var on = t.dataset.jpath === slug;
      t.setAttribute("aria-selected", String(on));
      t.tabIndex = on ? 0 : -1;
      if (on && moveFocus) t.focus({preventScroll:true});
    });
    jPanels.forEach(function(p){
      if (p.dataset.jpath === slug) p.removeAttribute("hidden");
      else p.setAttribute("hidden", "until-found");
    });
  };
  if (jTabs.length) {
    jTabs.forEach(function(t, i){
      t.addEventListener("click", function(){ selectJourney(t.dataset.jpath, false); });
      t.addEventListener("keydown", function(e){
        var next = -1;
        if (e.key === "ArrowRight") next = (i + 1) % jTabs.length;
        else if (e.key === "ArrowLeft") next = (i - 1 + jTabs.length) % jTabs.length;
        else if (e.key === "Home") next = 0;
        else if (e.key === "End") next = jTabs.length - 1;
        if (next < 0) return;
        e.preventDefault();
        selectJourney(jTabs[next].dataset.jpath, true);
      });
    });
    jPanels.forEach(function(p){
      p.addEventListener("beforematch", function(){ selectJourney(p.dataset.jpath, false); });
    });
  }

  /* Pano ve görsel kart geri bildirim balonu (ekran okuyucu uyumlu) */
  var tipTimers = new WeakMap();
  var lastTipMsg = "";
  var showTip = function(seal, msg){
    var tip = $(".act-tip", seal);
    if (!tip) return;
    if (tipTimers.has(tip)) clearTimeout(tipTimers.get(tip));
    var out = msg === lastTipMsg ? msg + "\u00A0" : msg;
    lastTipMsg = out;
    tip.textContent = out;
    tip.classList.add("on");
    tipTimers.set(tip, setTimeout(function(){
      tip.classList.remove("on");
      tip.textContent = "";
    }, 2400));
  };

  var legacyCopy = function(txt){
    var prev = document.activeElement;
    var ta = document.createElement("textarea");
    ta.value = txt;
    ta.setAttribute("readonly", "");
    ta.style.cssText = "position:fixed;top:0;left:0;opacity:0";
    document.body.appendChild(ta);
    ta.select();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (e) {}
    document.body.removeChild(ta);
    if (prev && prev.focus) { try { prev.focus({preventScroll:true}); } catch (e) {} }
    return ok;
  };

  var extractSealData = function(seal){
    var arEl = $(".ar-nass", seal);
    var trEl = $(".tr-nass", seal);
    var ar = arEl ? arEl.textContent.trim() : "";
    var tr = trEl ? trEl.textContent.trim().replace(/^[“"]|[”"]$/g, "") : "";
    var header = seal.dataset.header || "";
    var cardCite = seal.dataset.cardCite || "";
    var id = seal.dataset.kayit || "ibare";
    return { id:id, header:header, ar:ar, tr:tr, cite:cardCite };
  };

  var wrapLines = function(ctx, text, maxW){
    var words = text.split(/\s+/).filter(Boolean);
    var lines = [], curLine = "";
    for (var i = 0; i < words.length; i++) {
      var test = curLine ? curLine + " " + words[i] : words[i];
      if (ctx.measureText(test).width > maxW && curLine) {
        lines.push(curLine);
        curLine = words[i];
      } else {
        curLine = test;
      }
    }
    if (curLine) lines.push(curLine);
    return lines;
  };

  var roundRect = function(ctx, x, y, w, h, r){
    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.arcTo(x + w, y, x + w, y + h, r);
    ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r);
    ctx.arcTo(x, y, x + w, y, r);
    ctx.closePath();
  };

  var renderShareCardBlob = function(d, cb){
    var W = 1080, H = 1920;
    var cv = document.createElement("canvas");
    cv.width = W; cv.height = H;
    var ctx = cv.getContext("2d");
    if (!ctx) { cb(null); return; }

    /* Arka plan gradyanı (mobil IbarePaylasimKarti ile birebir) */
    var bg = ctx.createLinearGradient(0, 0, 0, H);
    bg.addColorStop(0, "#14294D");
    bg.addColorStop(0.55, "#0B1629");
    bg.addColorStop(1, "#060A12");
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, W, H);

    /* İç çerçeve */
    roundRect(ctx, 54, 54, W - 108, H - 108, 60);
    ctx.fillStyle = "rgba(8, 18, 36, 0.28)";
    ctx.fill();
    ctx.lineWidth = 3;
    ctx.strokeStyle = "rgba(197, 170, 120, 0.36)";
    ctx.stroke();

    /* Zarif sekiz köşeli yıldız mührü */
    ctx.save();
    ctx.translate(W / 2, 148);
    ctx.strokeStyle = "rgba(194, 168, 120, 0.52)";
    ctx.lineWidth = 2.2;
    for (var k = 0; k < 2; k++) {
      ctx.save();
      if (k === 1) ctx.rotate(Math.PI / 4);
      ctx.strokeRect(-18, -18, 36, 36);
      ctx.restore();
    }
    ctx.restore();

    /* Üst başlık bloğu */
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    ctx.direction = "ltr";
    ctx.fillStyle = "#C2A878";
    ctx.font = "700 28px -apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif";
    var headLines = wrapLines(ctx, d.header, W - 240);
    var hy = 196;
    headLines.slice(0, 2).forEach(function(ln){
      ctx.fillText(ln, W / 2, hy);
      hy += 38;
    });

    ctx.fillStyle = "#D7C39A";
    ctx.font = "600 34px -apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif";
    ctx.fillText(T.author, W / 2, hy + 10);
    var topRuleY = hy + 72;
    ctx.fillStyle = "rgba(197, 170, 120, 0.55)";
    ctx.fillRect((W - 114) / 2, topRuleY, 114, 3);

    /* Alt künye bloğu yüksekliği */
    ctx.font = "400 27px -apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif";
    var citeLines = wrapLines(ctx, d.cite, W - 220);
    var bottomInviteY = H - 150;
    var citeBlockH = citeLines.length * 40;
    var citeStartY = bottomInviteY - 22 - citeBlockH;
    var bottomRuleY = citeStartY - 32;

    ctx.fillStyle = "rgba(197, 170, 120, 0.55)";
    ctx.fillRect((W - 114) / 2, bottomRuleY, 114, 3);

    ctx.fillStyle = "#B6C2D6";
    ctx.font = "400 27px -apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif";
    citeLines.forEach(function(ln, idx){
      ctx.fillText(ln, W / 2, citeStartY + idx * 40);
    });

    ctx.fillStyle = "#C2A878";
    ctx.font = "600 29px -apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif";
    ctx.fillText(T.invite, W / 2, bottomInviteY);

    /* Orta ibare alanı: otomatik ölçekleme */
    var availTop = topRuleY + 48;
    var availBot = bottomRuleY - 48;
    var availH = availBot - availTop;
    var maxTextW = W - 220;
    var scale = 1;
    var arSize, arLH, trSize, trLH, gapMid, arLines, trLines, totalH;

    for (var step = 0; step < 8; step++) {
      arSize = Math.round(58 * scale);
      arLH = Math.round(arSize * 1.82);
      trSize = Math.round(42 * scale);
      trLH = Math.round(trSize * 1.52);
      gapMid = Math.max(30, Math.round(52 * scale));

      ctx.direction = "rtl";
      ctx.font = "400 " + arSize + "px 'Amiri','SF Arabic','Geeza Pro','Noto Naskh Arabic','Times New Roman',serif";
      arLines = wrapLines(ctx, d.ar, maxTextW);

      ctx.direction = "ltr";
      ctx.font = "400 " + trSize + "px ui-serif,Georgia,'Times New Roman',serif";
      trLines = wrapLines(ctx, "“" + d.tr + "”", maxTextW);

      totalH = arLines.length * arLH + gapMid + trLines.length * trLH;
      if (totalH <= availH) break;
      scale *= Math.max(0.82, Math.min(0.93, Math.sqrt(availH / totalH) * 0.96));
    }

    var startY = availTop + Math.max(0, Math.floor((availH - totalH) / 2));
    ctx.direction = "rtl";
    ctx.fillStyle = "#F4EFE6";
    ctx.font = "400 " + arSize + "px 'Amiri','SF Arabic','Geeza Pro','Noto Naskh Arabic','Times New Roman',serif";
    arLines.forEach(function(ln, idx){
      ctx.fillText(ln, W / 2, startY + idx * arLH);
    });

    var trStartY = startY + arLines.length * arLH + gapMid;
    ctx.direction = "ltr";
    ctx.fillStyle = "#D7C39A";
    ctx.font = "400 " + trSize + "px ui-serif,Georgia,'Times New Roman',serif";
    trLines.forEach(function(ln, idx){
      ctx.fillText(ln, W / 2, trStartY + idx * trLH);
    });

    if (cv.toBlob) {
      cv.toBlob(function(blob){ cb(blob); }, "image/png");
    } else {
      cb(null);
    }
  };

  $$(".js-copy-cite").forEach(function(btn){
    btn.addEventListener("click", function(){
      var seal = btn.closest(".alem-seal");
      if (!seal) return;
      var d = extractSealData(seal);
      var payload = d.ar + "\n\n“" + d.tr + "”\n\n" + T.author + " · " + d.cite + "\n" + T.invite;
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(payload).then(function(){
          showTip(seal, T.copied);
        }).catch(function(){
          showTip(seal, legacyCopy(payload) ? T.copied : T.copyFail);
        });
      } else {
        showTip(seal, legacyCopy(payload) ? T.copied : T.copyFail);
      }
    });
  });

  $$(".js-share-card").forEach(function(btn){
    btn.addEventListener("click", function(){
      var seal = btn.closest(".alem-seal");
      if (!seal) return;
      var d = extractSealData(seal);
      var exportCard = function(){ renderShareCardBlob(d, function(blob){
        if (!blob) { showTip(seal, T.cardFail); return; }
        var fname = "deruni-" + d.id.toLowerCase() + ".png";
        var isTouch = window.matchMedia && window.matchMedia("(pointer: coarse)").matches;
        if (isTouch && navigator.canShare && typeof File === "function") {
          try {
            var file = new File([blob], fname, {type:"image/png"});
            if (navigator.canShare({files:[file]})) {
              navigator.share({files:[file], title:"Deruni · " + d.id}).then(function(){
                showTip(seal, T.cardShared);
              }).catch(function(err){
                if (err && err.name === "AbortError") return;
                var u = URL.createObjectURL(blob);
                var a = document.createElement("a");
                a.href = u; a.download = fname;
                document.body.appendChild(a); a.click(); document.body.removeChild(a);
                setTimeout(function(){ URL.revokeObjectURL(u); }, 4000);
                showTip(seal, T.cardSaved);
              });
              return;
            }
          } catch (e) {}
        }
        var url = URL.createObjectURL(blob);
        var link = document.createElement("a");
        link.href = url; link.download = fname;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        setTimeout(function(){ URL.revokeObjectURL(url); }, 4000);
        showTip(seal, T.cardSaved);
      }); };
      if (document.fonts && document.fonts.load) {
        document.fonts.load("400 48px 'Amiri'").then(exportCard, exportCard);
      } else {
        exportCard();
      }
    });
  });

  /* ---- 4. Dil sekmeleri (ilahiler) ---- */
  var tabs = $$(".tab");
  var showLang = function(lang){
    tabs.forEach(function(t){ t.setAttribute("aria-pressed", String(t.dataset.lang === lang)); });
    $$("[data-tlang]").forEach(function(r){ r.hidden = r.dataset.tlang !== lang; });
    $$(".fam").forEach(function(f){
      var any = $$("[data-tlang]", f).some(function(r){ return !r.hidden; });
      f.hidden = !any;
    });
  };
  if (tabs.length) {
    tabs.forEach(function(t, i){
      t.addEventListener("click", function(){ showLang(t.dataset.lang); });
      t.addEventListener("keydown", function(e){
        var d = e.key === "ArrowRight" ? 1 : (e.key === "ArrowLeft" ? -1 : 0);
        if (!d) return;
        e.preventDefault();
        var n = tabs[(i + d + tabs.length) % tabs.length];
        n.focus(); showLang(n.dataset.lang);
      });
    });
    showLang(L === "en" ? "en" : "tr");
  }

  /* ---- 5. Çalar: tek <audio>, preload=none, otomatik başlama yok ---- */
  var au = $("#p"), bar = $("#bar"), npT = $("#npT"), npTime = $("#npTime"), npBtn = $("#npBtn"), npX = $("#npX");
  var status = $("#trkStatus");
  var cur = null, gen = 0;
  var ICON_PLAY = '<svg width="11" height="12" viewBox="0 0 11 12" aria-hidden="true"><path d="M1 1v10l9-5z" fill="currentColor"/></svg>';
  var ICON_PAUSE = '<svg width="10" height="12" viewBox="0 0 10 12" aria-hidden="true"><rect x="0" y="0" width="3" height="12" fill="currentColor"/><rect x="7" y="0" width="3" height="12" fill="currentColor"/></svg>';
  var mmss = function(s){ s = Math.max(0, Math.floor(s||0)); return Math.floor(s/60) + ":" + ("0" + (s%60)).slice(-2); };

  var resetRow = function(r){
    if (!r) return;
    r.classList.remove("load");
    r.classList.remove("err");
    $(".pb", r).innerHTML = ICON_PLAY;
    $(".prog", r).style.transform = "scaleX(0)";
    r.setAttribute("aria-pressed", "false");
    var tl = $(".tl", r);                       /* hata metni dil etiketini ezmişse geri al */
    if (tl && r.dataset.tl) tl.textContent = r.dataset.tl;
  };

  if (au) {
    $$(".trk").forEach(function(r){
      $(".pb", r).innerHTML = ICON_PLAY;
      var tl0 = $(".tl", r);
      if (tl0) r.dataset.tl = tl0.textContent;   /* özgün dil etiketini sakla */
      r.addEventListener("click", function(){
        if (cur === r) {
          if (au.paused) { au.play().catch(function(){}); } else { au.pause(); }
          return;
        }
        resetRow(cur);
        cur = r;
        var my = ++gen;                          /* eskimiş play() reddini yok saymak için nesil */
        r.classList.add("load");
        resetRow(r);
        r.classList.add("load");
        au.src = r.dataset.src;
        au.play().catch(function(err){
          if (my !== gen) return;                /* kullanıcı bu arada başka satıra bastı */
          if (err && err.name === "AbortError") return;
          r.classList.remove("load");
          r.classList.add("err");
          var tl = $(".tl", r); if (tl) tl.textContent = T.err;
          if (status) status.textContent = r.dataset.title + " — " + T.err;
          cur = null;
          if (bar) { bar.classList.remove("play"); document.body.classList.remove("playing"); }
        });
        var artistName = r.dataset.artist || "Derûnî";
        var albumName = r.dataset.album || (L === "en" ? "Derûnî Hymns" : "Derûnî İlahileri");
        if (npT) npT.textContent = r.dataset.title + " · " + artistName;
        if (bar) { bar.classList.add("play"); document.body.classList.add("playing"); }
        if ("mediaSession" in navigator) {
          try {
            navigator.mediaSession.metadata = new MediaMetadata({
              title: r.dataset.title, artist: artistName, album: albumName,
              artwork: [{ src: "/assets/logo-256.webp", sizes: "256x256", type: "image/webp" }]
            });
          } catch (e) {}
        }
      });
    });

    au.addEventListener("playing", function(){
      if (!cur) return;
      cur.classList.remove("load");
      $(".pb", cur).innerHTML = ICON_PAUSE;
      cur.setAttribute("aria-pressed", "true");
      if (npBtn) { npBtn.innerHTML = ICON_PAUSE; npBtn.setAttribute("aria-pressed", "true"); }
    });
    au.addEventListener("pause", function(){
      if (cur) { $(".pb", cur).innerHTML = ICON_PLAY; cur.setAttribute("aria-pressed", "false"); }
      if (npBtn) { npBtn.innerHTML = ICON_PLAY; npBtn.setAttribute("aria-pressed", "false"); }
    });
    au.addEventListener("timeupdate", function(){
      if (!cur || !au.duration) return;
      $(".prog", cur).style.transform = "scaleX(" + (au.currentTime / au.duration) + ")";
      if (npTime) npTime.textContent = mmss(au.currentTime) + " / " + mmss(au.duration);
    });
    au.addEventListener("ended", function(){
      resetRow(cur); cur = null;
      if (bar) { bar.classList.remove("play"); if (window.syncBar) window.syncBar(); }
    });
    if (npBtn) npBtn.addEventListener("click", function(){ if (au.paused) { au.play().catch(function(){}); } else { au.pause(); } });
    if (npX) npX.addEventListener("click", function(){
      au.pause(); au.removeAttribute("src"); au.load();
      resetRow(cur); cur = null; gen++;
      /* src kaldirilinca pause olayi gelmeyebiliyor; serit dugmesini acikca sifirla */
      if (npBtn) { npBtn.innerHTML = ICON_PLAY; npBtn.setAttribute("aria-pressed", "false"); }
      if (bar) { bar.classList.remove("play"); if (window.syncBar) window.syncBar(); }
    });
    window.addEventListener("pagehide", function(){ au.pause(); });
  }

  /* ---- 6. Alt şerit (yalnızca ses çalarken görünür) ---- */
  window.syncBar = function(){
    if (!bar) return;
    document.body.classList.toggle("playing", bar.classList.contains("play"));
  };
})();
