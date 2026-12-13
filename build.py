#!/usr/bin/env python3
"""deruni.app sayfa derleyicisi.

_body.<dil>.html + _style.css + _app.js dosyalarını tek dosyalık statik sayfaya
birleştirir. İlahi listesi CDN manifestinden üretilir (elle yazılmış süre/boyut yok).

Kullanım:  python3 build.py            (manifest ağdan)
           python3 build.py --offline  (yerel manifest.json önbelleğinden)
"""
import json, re, subprocess, sys, urllib.request, pathlib, html

ROOT = pathlib.Path(__file__).parent
MANIFEST_URL = "https://deruni.vetkriter.com/manifest.json"
CACHE = ROOT / "_manifest.cache.json"

IOS = {"tr": "https://apps.apple.com/tr/app/deruni/id6759687639",
       "en": "https://apps.apple.com/app/deruni/id6759687639"}
AND = {"tr": "https://play.google.com/store/apps/details?id=com.mehmetcolak.deruni&hl=tr",
       "en": "https://play.google.com/store/apps/details?id=com.mehmetcolak.deruni&hl=en"}
# Apple Music sanatçı sayfası (Derûnî, id 6803085837) — TR sayfası TR vitrinine gider.
AM = {"tr": "https://music.apple.com/tr/artist/der%C3%BBn%C3%AE/6803085837?l=tr",
      "en": "https://music.apple.com/us/artist/der%C3%BBn%C3%AE/6803085837"}

# ---------------------------------------------------------------------------
# SSS — hem görünür bölümü hem FAQPage yapılandırılmış verisini BU listeden
# üretiyoruz; ikisi asla ayrışamaz. Marka kuralları geçerli: sonuç vaadi yok,
# Esma sayısı yok, fiyat yok.
# ---------------------------------------------------------------------------
FAQ = {
    "tr": [
        ("Deruni ücretsiz mi?",
         "Evet. Deruni Âlem'in (Fütûhât-ı Mekkiyye menzillerinin) tamamı, Zikir, 1 Dakika Nefes, "
         "Esmâ Kütüphanesi'nin tamamı, on altı özgün ilahinin tamamı, sınırsız Esmâ tefekkürü, "
         "bir sesli tefekkür ve üç yolun da 1. günü ücretsizdir. Deruni Ses Arşivi aboneliği "
         "yalnız kalan stüdyo ses kayıtlarını (on bir sesli tefekkür ve yolculukların 2–7. gün "
         "seslendirmelerini) açar. Fiyat bulunduğun ülkeye göre değişir ve mağazada görünür."),
        ("Deruni Âlem (Fütûhât-ı Mekkiyye) bölümünde kaynaklar nasıl sunuluyor?",
         "Deruni Âlem'de İbnü'l-Arabî'ye nispet edilen her Arapça ibare, Fütûhât-ı Mekkiyye'nin "
         "kamu malı 1329/1911 Kahire baskısının sayfa görüntüsünden okunur; cüz, bâb ve basılı "
         "sayfa numarasıyla birlikte gösterilir. Doğrudan nass, çalışma tercümesi ve Deruni'nin "
         "bağlam notu birbirinden açıkça ayrılır; bu bölümün tamamı ücretsizdir."),
        ("Hesap açmam gerekiyor mu, verilerim nereye gidiyor?",
         "Hesap yok, kayıt yok, giriş yok; bir e-posta bile sorulmaz. Tüm veriler varsayılan olarak "
         "yalnızca cihazında saklanır. Anonim kullanım verisi varsayılan olarak kapalıdır ve "
         "istediğin zaman tüm verilerini dışa aktarabilir ya da silebilirsin."),
        ("İnternet olmadan çalışır mı?",
         "Deruni Âlem metinleri, zikir, nefes ve on iki sesli tefekkür uygulamanın içinde gömülü "
         "olduğu için internetsiz çalışır. Yolculuk günlerinin sesli eşlikleri ve ilahiler ilk "
         "dinlemede indirilir; indirdikten sonra onlar da çevrimdışı açılır."),
        ("Deruni tıbbi ya da psikolojik bir uygulama mı?",
         "Hayır. Deruni tıbbi tedavi veya psikolojik terapi yerine geçmez; fal ya da astroloji "
         "hükmü üretmez. İçerikler manevi tefekkür ve kişisel farkındalık amacı taşır; herhangi bir "
         "hastalığı teşhis etme, tedavi etme veya önleme iddiası taşımaz. Ciddi bir zorlanma "
         "yaşıyorsan bir sağlık uzmanına başvur; acil durumda 112."),
        ("Deruni Yolculuk nedir, nereden başlarım?",
         "Her biri yedi gün süren üç yol var: Sükûnet, Gece Sükûneti ve Uykuya Hazırlık, Öz Değer. "
         "Toplam yirmi bir gün. Her gün bir Esmâ etrafında bir dakika nefes, zikir, güne özel bir sesli "
         "eşlik, bir tefekkür sorusu ve küçük bir adım birleşir. Her yolun 1. günü herkese açıktır, "
         "yani indirir indirmez üç tam gün yürüyebilirsin."),
        ("İlahileri nereden dinleyebilirim?",
         "On altı ilahinin tamamı uygulamanın İlahiler bölümünde hem çevrimiçi dinleme hem çevrimdışı "
         "indirme olarak ücretsizdir. Bu sayfadan da hiçbir şey indirmeden dinleyebilirsin. Yayınlar "
         "ayrıca Spotify, Apple Music ve YouTube üzerinden sürüyor."),
        ("Hangi dillerde kullanılabiliyor?",
         "Uygulama arayüzü Türkçe ve İngilizcedir; Fütûhât ibareleri Arapça aslı ve Türkçe/İngilizce "
         "çalışma tercümesiyle yer alır. Sesli tefekkürler ve yolculuk kayıtları iki dilde ayrı ayrı "
         "seslendirilmiştir. İlahiler Türkçe, İngilizce ve Arapça olarak bulunur."),
        ("Hangi cihazlarda çalışıyor?",
         "iOS ve Android. App Store ve Google Play üzerinden ücretsiz indirilir."),
    ],
    "en": [
        ("Is Deruni free?",
         "Yes. All of Deruni Âlem (al-Futūḥāt al-Makkiyya realms), Dhikr (Zikr), the 1 Minute Breath, the "
         "entire Divine Names (Esma) Library, all sixteen original hymns, unlimited reflection, one guided "
         "reflection and day one of all three paths are free. The Deruni Audio Archive subscription "
         "unlocks only the remaining studio voice recordings (eleven guided reflections and days 2–7 "
         "of the three journeys). Pricing varies by country and is shown in your store."),
        ("How are sources presented in Deruni Âlem (al-Futūḥāt al-Makkiyya)?",
         "Every Arabic passage attributed to Ibn ʿArabī in Deruni Âlem is read from page scans of "
         "the public-domain 1329/1911 Cairo edition of al-Futūḥāt al-Makkiyya and shown with its "
         "part, chapter and printed page number. Verbatim text, working translation and Deruni's "
         "context notes are strictly separated, and the entire section is free."),
        ("Do I need an account, and where does my data go?",
         "There is no account, no sign-up and no login; you are not even asked for an email. All data is "
         "stored only on your device by default. Anonymous usage data is off by default, and you can export "
         "or delete everything at any time."),
        ("Does it work without an internet connection?",
         "Deruni Âlem texts, zikr, breath and the twelve guided reflections are embedded in the app, so "
         "they work offline. The journey recordings and the hymns download the first time you play them; "
         "after that they open offline too."),
        ("Is Deruni a medical or psychological app?",
         "No. Deruni is not a substitute for medical treatment or psychological therapy, nor does it "
         "make fortune-telling or astrological claims. Its content is intended for contemplative reading "
         "and personal awareness; it makes no claim to diagnose, treat or prevent any condition. If you "
         "are struggling seriously, please seek a health professional, and in an emergency call your "
         "local emergency number."),
        ("What is the Deruni Journey and where do I start?",
         "There are three paths of seven days each: Stillness, Evening Calm and Sleep Preparation, and "
         "Self-Worth — twenty-one days in total. Each day weaves one minute of breath, dhikr, the day's own "
         "recording, a reflection question and one small step around a single Divine Name (Esma). Day one of every path is "
         "open to everyone, so you can walk three full days the moment you install."),
        ("Where can I listen to the hymns?",
         "All sixteen hymns are free to stream and download offline in the Hymns section of the app. "
         "You can also listen here on this page without installing anything. Releases are also rolling "
         "out on Spotify, Apple Music and YouTube."),
        ("Which languages does it support?",
         "The app interface is Turkish and English; Futūḥāt passages appear with their original Arabic "
         "and Turkish/English working translations. The guided reflections and journey recordings are "
         "voiced separately in both languages. The hymns come in Turkish, English and Arabic."),
        ("Which devices does it run on?",
         "iOS and Android. It is a free download from the App Store and Google Play."),
    ],
}

FAQ_TITLE = {"tr": "Sık sorulanlar", "en": "Frequently asked questions"}

SAME_AS = [
    "https://www.youtube.com/@Deruniapp",
    "https://www.instagram.com/deruniapp/",
    "https://www.tiktok.com/@deruniapp",
    "https://open.spotify.com/artist/2QThTToZzGgTAy8RZBFgSx",
    "https://music.apple.com/us/artist/der%C3%BBn%C3%AE/6803085837",
    "https://apps.apple.com/app/deruni/id6759687639",
    "https://play.google.com/store/apps/details?id=com.mehmetcolak.deruni",
]


def build_faq(page: str) -> str:
    rows = []
    for i, (q, a) in enumerate(FAQ[page]):
        rows.append(
            f'      <details class="faq">\n'
            f'        <summary><h3>{html.escape(q)}</h3></summary>\n'
            f'        <p>{html.escape(a)}</p>\n'
            f'      </details>'
        )
    return ('    <h2 style="text-align:center;margin-bottom:36px">'
            + FAQ_TITLE[page] + '</h2>\n    <div class="faqs">\n'
            + "\n".join(rows) + '\n    </div>')


PLAY_ICON = ('<svg width="11" height="12" viewBox="0 0 11 12" aria-hidden="true">'
             '<path d="M1 1v10l9-5z" fill="currentColor"/></svg>')

TICK = ('<svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true">'
        '<path d="M2 7.5l3.2 3.2L12 4" fill="none" stroke="currentColor" '
        'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>')

FAMILIES = ["bismillah", "rahmet", "kalbim", "sifa", "yalatif", "anlar"]
FAM_LABEL = {
    "tr": {"bismillah": "AİLE 1 · BİSMİLLAH", "rahmet": "AİLE 2 · RAHMET",
           "kalbim": "AİLE 3 · KALBİM", "sifa": "AİLE 4 · ŞİFA",
           "yalatif": "AİLE 5 · YA LATÎF", "anlar": "AİLE 6 · ANLAR"},
    "en": {"bismillah": "FAMILY 1 · BISMILLAH", "rahmet": "FAMILY 2 · MERCY",
           "kalbim": "FAMILY 3 · MY HEART", "sifa": "FAMILY 4 · HEALING",
           "yalatif": "FAMILY 5 · YA LATIF", "anlar": "FAMILY 6 · ANLAR"},
}
LANG_LABEL = {
    "tr": {"tr": "Türkçe", "en": "English", "ar": "العربية"},
    "en": {"tr": "Turkish", "en": "English", "ar": "Arabic"},
}
CREDIT = {
    "tr": "Söz: Niyâzî-i Mısrî — günümüz Türkçesiyle. Bu eserin yalnız Türkçe kaydı vardır.",
    "en": "Words: Niyâzî-i Mısrî — in contemporary Turkish. This work exists in Turkish only.",
}
PLAY_WORD = {"tr": "çal", "en": "play"}

VOICE_PREVIEWS = {
    "tr": {
        "p1": ("sukunet_day1_tr", "7 Günlük Sükûnet · 1. Gün (Ya Selâm)", "Stüdyo seslendirme · Ücretsiz 1. gün kaydını dinle"),
        "p2": ("uykuya_gecis_day1_tr", "Gece Sükûneti · 1. Gün (Ya Selâm)", "Stüdyo seslendirme · Akşam kaydını dinle"),
        "p3": ("oz_deger_day1_tr", "7 Günlük Öz Değer · 1. Gün (Ya Kerîm)", "Stüdyo seslendirme · Ücretsiz 1. gün kaydını dinle"),
        "archive": ("sukunet_day1_tr", "7 Günlük Sükûnet · 1. Gün (Ya Selâm)", "Stüdyo seslendirme tadımlığı · Sen çal demeden inmez"),
    },
    "en": {
        "p1": ("sukunet_day1_en", "7 Days of Stillness · Day 1 (Ya Salam)", "Studio voice · Listen to the free Day 1 session"),
        "p2": ("uykuya_gecis_day1_en", "Evening Calm · Day 1 (Ya Salam)", "Studio voice · Listen to the free evening session"),
        "p3": ("oz_deger_day1_en", "7 Days of Self-Worth · Day 1 (Ya Karim)", "Studio voice · Listen to the free Day 1 session"),
        "archive": ("sukunet_day1_en", "7 Days of Stillness · Day 1 (Ya Salam)", "Studio voice sample · Zero bytes load until you press play"),
    },
}
VOICE_ALBUM = {"tr": "Deruni Ses Arşivi", "en": "Deruni Audio Archive"}


def build_voice_btn(files: dict, page: str, slot: str) -> str:
    fkey, raw_title, sub_txt = VOICE_PREVIEWS[page][slot]
    item = files.get(fkey)
    if not item:
        sys.exit(f"HATA: manifest['files'] içinde '{fkey}' bulunamadı.")
    title = html.escape(raw_title)
    sub = html.escape(sub_txt)
    album = html.escape(VOICE_ALBUM[page])
    dur = mmss(item["duration"])
    mb = item["bytes"] / 1048576
    mb_txt = f"{mb:.1f}".replace(".", ",") if page == "tr" else f"{mb:.1f}"
    aria = f"{title}, {album}, {spoken(item['duration'], page)}, {PLAY_WORD[page]}"
    return (
        f'<button class="trk voice-trk" type="button"'
        f' data-src="{item["url"]}" data-title="{title}" data-artist="{album}" data-album="{album}"'
        f' aria-label="{aria}" aria-pressed="false">\n'
        f'  <span class="pb" aria-hidden="true">{PLAY_ICON}</span>\n'
        f'  <span class="meta"><span class="tt">{title}</span>'
        f'<span class="tl">{sub}</span></span>\n'
        f'  <span class="rt"><span class="dur">{dur}</span>'
        f'<span class="mb">≈{mb_txt} MB</span></span>\n'
        f'  <span class="prog" aria-hidden="true"></span>\n'
        f'</button>'
    )


def load_manifest(offline: bool) -> dict:
    if not offline:
        try:
            with urllib.request.urlopen(MANIFEST_URL, timeout=20) as r:
                data = json.load(r)
            CACHE.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            print("manifest: ağdan alındı ve önbelleğe yazıldı")
            return data
        except Exception as exc:  # bazı ortamlarda urllib TLS'e takılıyor; curl ile dene
            print(f"manifest urllib ile alınamadı ({exc}); curl deneniyor")
            try:
                raw = subprocess.run(["curl", "-4", "-fsS", MANIFEST_URL],
                                     capture_output=True, timeout=30, check=True).stdout
                data = json.loads(raw)
                CACHE.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
                print("manifest: curl ile alındı ve önbelleğe yazıldı")
                return data
            except Exception as exc2:
                print(f"manifest curl ile de alınamadı ({exc2}); önbellek deneniyor")
    if not CACHE.exists():
        sys.exit("HATA: manifest ne ağdan alınabildi ne de önbellekte var.")
    print("manifest: yerel önbellekten")
    return json.loads(CACHE.read_text(encoding="utf-8"))


def mmss(sec: int) -> str:
    return f"{sec // 60}:{sec % 60:02d}"


def spoken(sec: int, page: str) -> str:
    m, s = divmod(sec, 60)
    if page == "tr":
        return f"{m} dakika {s} saniye"
    unit_m = "minute" if m == 1 else "minutes"
    unit_s = "second" if s == 1 else "seconds"
    return f"{m} {unit_m} {s} {unit_s}"


def build_tracks(ilahi: dict, page: str) -> str:
    by_family: dict[str, dict[str, dict]] = {}
    for key, v in ilahi.items():
        slot = by_family.setdefault(v["group"], {})
        if v["lang"] in slot:
            sys.exit(f"HATA: aynı aile+dil ikilisi iki kez var: {v['group']}/{v['lang']} "
                     f"({slot[v['lang']]['key']} ve {key}). Biri sayfadan sessizce düşerdi.")
        slot[v["lang"]] = dict(v, key=key)

    # Manifeste yeni bir aile ya da dil eklenirse o kayıt sayfaya HİÇ girmez.
    # Sessiz kaybı önlemek için derlemeyi burada düşürüyoruz.
    bilinmeyen_aile = sorted(set(by_family) - set(FAMILIES))
    bilinmeyen_dil = sorted({v["lang"] for v in ilahi.values()} - {"tr", "en", "ar"})
    if bilinmeyen_aile or bilinmeyen_dil:
        sys.exit(f"HATA: manifestte tanımsız aile {bilinmeyen_aile} / dil {bilinmeyen_dil}. "
                 f"build.py içindeki FAMILIES ve LANG_LABEL listelerini güncelle, "
                 f"yoksa bu kayıtlar sayfada görünmez.")

    out = []
    for fam in FAMILIES:
        rows = by_family.get(fam)
        if not rows:
            continue
        out.append(f'    <div class="fam">\n      <p class="famh">{FAM_LABEL[page][fam]}</p>')
        for lang in ("tr", "en", "ar"):
            t = rows.get(lang)
            if not t:
                continue
            title = html.escape(t["title"])
            dur = mmss(t["duration"])
            mb = t["bytes"] / 1048576
            mb_txt = f"{mb:.1f}".replace(".", ",") if page == "tr" else f"{mb:.1f}"
            aria = f'{title}, {spoken(t["duration"], page)}, {PLAY_WORD[page]}'
            ar_cls = " ar" if lang == "ar" else ""
            ar_attr = ' lang="ar" dir="rtl" data-ilahi' if lang == "ar" else ""
            btn_ilahi = " data-ilahi" if lang == "ar" else ""
            out.append(
                f'      <button class="trk" type="button" data-tlang="{lang}"{btn_ilahi}'
                f' data-src="{t["url"]}" data-title="{title}"'
                f' aria-label="{aria}" aria-pressed="false">\n'
                f'        <span class="pb" aria-hidden="true">{PLAY_ICON}</span>\n'
                f'        <span class="meta"><span class="tt{ar_cls}"{ar_attr}>{title}</span>'
                f'<span class="tl">{LANG_LABEL[page][lang]}</span></span>\n'
                f'        <span class="rt"><span class="dur">{dur}</span>'
                f'<span class="mb">≈{mb_txt} MB</span></span>\n'
                f'        <span class="prog" aria-hidden="true"></span>\n'
                f'      </button>'
            )
        if fam == "anlar":
            out.append(f'      <p class="mi credit">{CREDIT[page]}</p>')
        out.append("    </div>")
    return "\n".join(out)


HEAD = {
    "tr": {
        "lang": "tr", "canon": "https://deruni.app/", "loc": "tr_TR", "alt": "en_US",
        "title": "Deruni · Fütûhât-ı Mekkiyye, Esmâ-i Hüsnâ, Zikir ve Nefes",
        "desc": ("Deruni: İbnü'l-Arabî'nin Fütûhât-ı Mekkiyye'sinden sayfa numarasıyla "
                 "tefekkür menzilleri, Esmâ-i Hüsnâ, zikir, nefes ve 16 özgün ilahi. "
                 "Hesap yok, seri baskısı yok. iOS ve Android'de ücretsiz."),
        "ogt": "Deruni · Kalbine Dönüş",
        "ogd": ("İbnü'l-Arabî'nin gerçekten yazdığı, sayfa numarasıyla. Bir dakika nefesi burada "
                "deneyebilir, 16 özgün ilahiyi ve stüdyo seslendirmesini indirmeden dinleyebilirsin."),
        "og_img": "https://deruni.app/assets/og-tr.png",
        "og_alt": "Deruni · Kalbine dön.",
    },
    "en": {
        "lang": "en", "canon": "https://deruni.app/en/", "loc": "en_US", "alt": "tr_TR",
        "title": "Deruni · Ibn ʿArabī's Futūḥāt, Divine Names, Dhikr & Breath",
        "desc": ("Deruni: page-cited contemplations from Ibn ʿArabī's al-Futūḥāt al-Makkiyya, "
                 "Divine Names (al-Asmāʾ al-Ḥusnā), dhikr, breath and 16 original hymns. "
                 "No account, no streaks. Free on iOS and Android."),
        "ogt": "Deruni · Return to Your Heart",
        "ogd": ("What Ibn ʿArabī actually wrote, with its page number. Try the one-minute breath "
                "right here and listen to studio voice sessions and 16 original hymns."),
        "og_img": "https://deruni.app/assets/og-en.png",
        "og_alt": "Deruni · Return to your heart.",
    },
}


def iso_dur(sec: int) -> str:
    m, s = divmod(int(sec), 60)
    return f"PT{m}M{s}S"


def build_music_ld(ilahi: dict, page: str, canon_url: str) -> dict:
    tracks = []
    for fam in FAMILIES:
        for lang in ("tr", "en", "ar"):
            for key, v in ilahi.items():
                if v["group"] == fam and v["lang"] == lang:
                    rec = {
                        "@type": "MusicRecording",
                        "@id": f"https://deruni.app/#track-{key}",
                        "name": v["title"],
                        "inLanguage": v["lang"],
                        "duration": iso_dur(v["duration"]),
                        "byArtist": {"@type": "MusicGroup", "name": "Derûnî"},
                        "contentUrl": v["url"],
                        "encodingFormat": "audio/mpeg",
                        "isAccessibleForFree": True,
                    }
                    if fam == "anlar":
                        rec["lyricist"] = {"@type": "Person", "name": "Niyâzî-i Mısrî"}
                    tracks.append(rec)
    return {
        "@type": "MusicPlaylist",
        "@id": canon_url + "#hymns",
        "name": "Derûnî Hymns" if page == "en" else "Derûnî İlahileri",
        "numTracks": len(tracks),
        "isAccessibleForFree": True,
        "track": tracks,
    }


def head_html(page: str, css: str, ilahi: dict | None = None,
              meta_override: dict | None = None, include_faq_ld: bool = True,
              include_music_ld: bool = True) -> str:
    h = dict(HEAD[page])
    if meta_override:
        h.update(meta_override)
    tr_alt = h.get("hreflang_tr", "https://deruni.app/")
    en_alt = h.get("hreflang_en", "https://deruni.app/en/")
    x_def = h.get("hreflang_x", tr_alt)
    graph = [
        {
            "@type": "MobileApplication",
            "@id": "https://deruni.app/#app",
            "name": "Deruni",
            "operatingSystem": "iOS, Android",
            "applicationCategory": "HealthApplication",
            "inLanguage": ["tr", "en"],
            "url": h["canon"],
            "image": h["og_img"],
            "description": h["desc"],
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
            "publisher": {"@id": "https://deruni.app/#org"},
            "downloadUrl": [IOS[page], AND[page]],
        },
        {
            "@type": "Organization",
            "@id": "https://deruni.app/#org",
            "name": "Deruni",
            "alternateName": "Derûnî",
            "url": "https://deruni.app/",
            "logo": "https://deruni.app/assets/apple-touch-icon.png",
            "email": "iletisimderuni@gmail.com",
            "sameAs": SAME_AS,
        },
        {
            "@type": "WebSite",
            "@id": "https://deruni.app/#website",
            "url": "https://deruni.app/",
            "name": "Deruni",
            "inLanguage": ["tr", "en"],
            "publisher": {"@id": "https://deruni.app/#org"},
        },
    ]
    if include_faq_ld:
        graph.append({
            "@type": "FAQPage",
            "@id": h["canon"] + "#faq",
            "inLanguage": h["lang"],
            "mainEntity": [
                {"@type": "Question", "name": q,
                 "acceptedAnswer": {"@type": "Answer", "text": a}}
                for q, a in FAQ[page]
            ],
        })
    if include_music_ld and ilahi:
        graph.append(build_music_ld(ilahi, page, h["canon"]))
    if h.get("extra_ld"):
        graph.append(h["extra_ld"])
    ld = json.dumps({
        "@context": "https://schema.org",
        "@graph": graph,
    }, ensure_ascii=False, separators=(",", ":"))
    return f"""<!DOCTYPE html>
<html lang="{h['lang']}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{html.escape(h['title'])}</title>
<meta name="description" content="{html.escape(h['desc'])}">
<link rel="canonical" href="{h['canon']}">
<link rel="alternate" hreflang="tr" href="{tr_alt}">
<link rel="alternate" hreflang="en" href="{en_alt}">
<link rel="alternate" hreflang="x-default" href="{x_def}">
<meta property="og:site_name" content="Deruni">
<meta property="og:type" content="website">
<meta property="og:url" content="{h['canon']}">
<meta property="og:title" content="{html.escape(h['ogt'])}">
<meta property="og:description" content="{html.escape(h['ogd'])}">
<meta property="og:image" content="{h['og_img']}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{html.escape(h['og_alt'])}">
<meta property="og:locale" content="{h['loc']}">
<meta property="og:locale:alternate" content="{h['alt']}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{html.escape(h['ogt'])}">
<meta name="twitter:description" content="{html.escape(h['ogd'])}">
<meta name="twitter:image" content="{h['og_img']}">
<meta name="twitter:image:alt" content="{html.escape(h['og_alt'])}">
<meta name="theme-color" content="#0B1E39">
<meta name="color-scheme" content="dark">
<link rel="icon" type="image/png" sizes="96x96" href="/assets/favicon-96.png">
<link rel="icon" type="image/png" sizes="32x32" href="/assets/favicon-32.png">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<script>document.documentElement.className+=" js";</script>
<style>
{css}
</style>
<script type="application/ld+json">{ld}</script>
</head>
<body>
"""


def extract_realm_seal(raw_body: str, slug: str) -> str:
    pat = re.compile(
        r'<div class="alem-panel"[^>]*data-realm="' + re.escape(slug) + r'"[^>]*>\s*'
        r'(<article class="alem-seal"[\s\S]*?</article>)\s*</div>'
    )
    m = pat.search(raw_body)
    if not m:
        sys.exit(f"HATA: '{slug}' menzil kartı kaynak HTML içinde bulunamadı.")
    art = m.group(1)
    # Kendi alt sayfasında kendine giden "Menzil sayfası →" bağlantısını kaldır
    art = re.sub(r'\s*<a class="act-link"[^>]*>.*?</a>', "", art)
    return art


METHODOLOGY = {
    "tr": {
        "over": "TAHKİK USULÜ VE METODOLOJİ",
        "h2": "1329 Kahire baskısından çift geçişli okuma ve üç katman ayrımı.",
        "intro": ("Deruni Âlem'de İbnü'l-Arabî'ye nispet edilen hiçbir cümle hafızadan veya "
                  "internetteki sahipsiz alıntılardan alınmaz. Her kayıt kamu malı basılı nüsha "
                  "görüntüsünden okunur ve aşağıdaki dört ilkeyle yayımlanır."),
        "cards": [
            ("1 · 1329/1911 Kahire Baskısı ve Tarihî İmla",
             "Esas kaynağımız Fütûhât-ı Mekkiyye'nin kamu malı dört ciltlik 1329/1911 Kahire "
             "(Dârü'l-Kütübi'l-Arabiyyeti'l-Kübrâ) tabıdır. Klasik matbu nüshadaki noktasız yâ "
             "(فى، الذى، وهى) ve bitişik yazımlar (لايكون، ماهو) dizgi hatası değil, baskının "
             "tarihî imlasıdır ve metne sessizce müdahale etmemek için aynen korunur."),
            ("2 · Çift Geçişli Okuma ve Kelime Sınırı Denetimi",
             "Her Arapça kesit doğrudan ilgili cüz ve sayfa taramasından iki aşamalı okumayla "
             "çıkarılır, başlangıç ve bitiş noktaları basılı satırın kelime sınırıyla eşleştirilir. "
             "Her kartta cüz, bâb ve basılı sayfa numarası açıkça gösterilir."),
            ("3 · Nass, Çalışma Tercümesi ve Bağlam Ayrımı",
             "Doğrudan Arapça nass, kesin meal iddiası taşımayan mütevazı çalışma tercümesi ve "
             "Deruni'nin açıklayıcı bağlam notu ayrı görsel katmanlarda sunulur. Kullanıcının "
             "hangi cümlenin İbnü'l-Arabî'ye, hangi notun uygulamaya ait olduğunu karıştırması önlenir."),
            ("4 · Açık Hata Bildirimi ve Ödeme Duvarı Yasağı",
             "Uygulamadaki her ibare kartında tek dokunuşla çalışan Hata bildir bağlantısı yer alır. "
             "İbnü'l-Arabî'nin metinleri ticari abonelik duvarına kilitlenmez, yedi menzilin tamamı "
             "herkese ücretsiz ve çevrimdışı açıktır."),
        ],
    },
    "en": {
        "over": "EDITORIAL METHODOLOGY & AUDIT TRAIL",
        "h2": "Two-pass reading from the 1329 Cairo print and strict three-layer separation.",
        "intro": ("No sentence attributed to Ibn ʿArabī in Deruni Âlem is ever copied from unverified "
                  "web quotes or written from memory. Every passage is read directly from public-domain "
                  "page scans under four binding rules."),
        "cards": [
            ("1 · Public-Domain 1329/1911 Cairo Edition & Historical Orthography",
             "Our primary source is the four-volume 1329/1911 Cairo (Dār al-Kutub al-ʿArabiyya al-Kubrā) "
             "printing of al-Futūḥāt al-Makkiyya. Unpointed final yāʾ forms (فى، الذى، وهى) and joined "
             "compounds (لايكون، ماهو) reflect the historical Cairo typesetting and are deliberately "
             "preserved rather than silently normalized."),
            ("2 · Two-Pass Scan Reading & Word-Boundary Verification",
             "Every Arabic excerpt is transcribed in two verification passes directly against the printed "
             "page image, checking exact word boundaries on the physical line. Every card displays its "
             "volume (part), chapter (bāb) and printed page number."),
            ("3 · Separation of Verbatim Text, Working Translation & Context",
             "The Arabic original, our modest working translation (never framed as a definitive final "
             "rendering) and Deruni's editorial context notes live in visually separate layers so the "
             "author's words are never blurred with app commentary."),
            ("4 · One-Tap Erratum Reporting & Zero Paywall on Primary Texts",
             "Every card in the app carries a one-tap Report erratum link so scholars and readers can "
             "flag any discrepancy. Primary texts are never placed behind a paywall: all seven realms "
             "remain completely free and offline."),
        ],
    },
}

REALM_ORDER = [
    "vasiyetler",
    "sorular",
    "makamlar",
    "ruya",
    "ibadet",
    "esma-hazretleri",
    "nefes",
]

REALM_PAGES = {
    "alem": {
        "tr": {
            "title": "Deruni Âlem · Fütûhât-ı Mekkiyye 1329 Kahire Tahkik Usulü",
            "desc": ("Deruni Âlem: Fütûhât-ı Mekkiyye'nin 1329/1911 Kahire baskısından sayfa "
                     "numarasıyla okunan 7 tefekkür menzili, çift geçişli tahkik usulü ve açık kaynak disiplini."),
            "over": "DERUNİ ÂLEM · FÜTÛHÂT-I MEKKİYYE · 7 MENZİL",
            "h1": "1329 Kahire baskısından sayfa numarasıyla yedi Fütûhât menzili.",
            "lead": ("İnternette dolaşan sahipsiz alıntılar yerine kamu malı 1329/1911 Kahire tabının "
                     "sayfa görüntüsünden çift geçişle okunan Arapça nasslar, çalışma tercümeleri ve "
                     "ayrı katmanda tutulan bağlam notları. Tamamı ücretsiz ve çevrimdışı."),
            "sample_slug": "vasiyetler",
        },
        "en": {
            "title": "Deruni Âlem · Futūḥāt 1329 Cairo Methodology & 7 Realms",
            "desc": ("Deruni Âlem: seven contemplative realms from Ibn ʿArabī's al-Futūḥāt al-Makkiyya, "
                     "read through two passes from the 1329/1911 Cairo edition with printed page citations."),
            "over": "DERUNI ÂLEM · AL-FUTŪḤĀT AL-MAKKIYYA · 7 REALMS",
            "h1": "Seven page-cited realms from the 1329 Cairo edition of al-Futūḥāt.",
            "lead": ("Instead of unverified quotes circulating online, every Arabic passage is read "
                     "from page scans of the public-domain 1329/1911 Cairo print, paired with a working "
                     "translation and strictly separated context notes. Entirely free and offline."),
            "sample_slug": "vasiyetler",
        },
    },
    "vasiyetler": {
        "bab": {"tr": "BÂB 560 · CÜZ 4", "en": "CHAPTER 560 · PART 4"},
        "count": {"tr": "47 mühür", "en": "47 seals"},
        "name": {"tr": "Vasiyetler · Nefes Mühürleri", "en": "Daily Counsels · Breath Seals"},
        "short": {
            "tr": "Fütûhât'ın kapanış bâbındaki ahlâk ve kulluk öğütlerinden sayfa eşleşmeli vasiyet mühürleri.",
            "en": "Page-matched ethical and contemplative counsels from the closing chapter of al-Futūḥāt.",
        },
        "tr": {
            "title": "Fütûhât-ı Mekkiyye Bâb 560 · Vasiyetler ve Nefes Mühürleri",
            "desc": ("İbnü'l-Arabî'nin Fütûhât-ı Mekkiyye Bâb 560 vasiyetlerinden 1329 Kahire baskısı "
                     "cüz ve sayfa numarasıyla okunan 47 günlük Nefes Mührü. Arapça nass ve çalışma tercümesi."),
            "over": "DERUNİ ÂLEM · BÂB 560 · 47 NEFES MÜHRÜ",
            "h1": "Bâb 560: Vasiyetler ve Nefes Mühürleri",
            "lead": ("İbnü'l-Arabî Fütûhât-ı Mekkiyye'nin son bâbı olan 560. bâbı, hem talibe hem "
                     "nefsine hitap eden pratik ahlâk, edep ve kulluk vasiyetlerine ayırır. Deruni bu "
                     "bâbdan 1329 Kahire baskısının sayfa numarasıyla doğrulanmış 47 mührü her gün sade "
                     "bir tefekkür kartı olarak açar."),
        },
        "en": {
            "title": "Ibn ʿArabī Futūḥāt Ch. 560 · Daily Counsels & Seals",
            "desc": ("47 page-cited daily counsel seals from Chapter 560 of Ibn ʿArabī's al-Futūḥāt "
                     "al-Makkiyya (1329/1911 Cairo edition), with original Arabic and working translation."),
            "over": "DERUNI ÂLEM · CHAPTER 560 · 47 COUNSELS",
            "h1": "Chapter 560: Daily Counsels & Breath Seals",
            "lead": ("Ibn ʿArabī dedicates the closing chapter of al-Futūḥāt al-Makkiyya (Chapter 560) "
                     "to practical counsels on character, inward sincerity and daily conduct. Deruni "
                     "presents 47 page-verified seals from the 1329 Cairo print, one quiet card at a time."),
        },
    },
    "sorular": {
        "bab": {"tr": "BÂB 73 · CÜZ 2", "en": "CHAPTER 73 · PART 2"},
        "count": {"tr": "155 soru", "en": "155 Q&As"},
        "name": {"tr": "Mühürlü Ayna · Tirmizî'nin Soruları", "en": "Sealed Mirror · al-Tirmidhī's Questions"},
        "short": {
            "tr": "Hakîm et-Tirmizî'nin 155 sorusu karşısında önce kendi cevabını cihazında mühürlediğin tefekkür alanı.",
            "en": "Al-Ḥakīm al-Tirmidhī's 155 questions where you seal your own reflection before Ibn ʿArabī's reply opens.",
        },
        "tr": {
            "title": "Hakîm et-Tirmizî 155 Soru · Fütûhât Bâb 73 Mühürlü Ayna",
            "desc": ("Fütûhât-ı Mekkiyye Bâb 73'te Hakîm et-Tirmizî'nin 155 hikmet sorusu ve "
                     "İbnü'l-Arabî'nin cevapları. 1329 Kahire sayfa numarasıyla, cihaz içi Mühürlü Ayna kurgusuyla."),
            "over": "DERUNİ ÂLEM · BÂB 73 · 155 TİRMİZÎ SORUSU",
            "h1": "Bâb 73: Mühürlü Ayna ve Hakîm et-Tirmizî'nin 155 Sorusu",
            "lead": ("Hakîm et-Tirmizî'nin velâyet ve hikmet üzerine sorduğu meşhur sorulara "
                     "İbnü'l-Arabî Fütûhât'ın 73. bâbında tek tek cevap verir. Deruni'de pasif okuma "
                     "yerine önce soruyu okur ve kendi tefekkürünü yalnızca cihazında mühürlersin, "
                     "İbnü'l-Arabî'nin cevabı ardından açılır."),
        },
        "en": {
            "title": "Al-Ḥakīm al-Tirmidhī 155 Questions · Futūḥāt Ch. 73",
            "desc": ("All 155 spiritual questions of al-Ḥakīm al-Tirmidhī and Ibn ʿArabī's replies "
                     "from Chapter 73 of al-Futūḥāt al-Makkiyya (1329 Cairo print), with private on-device reflection."),
            "over": "DERUNI ÂLEM · CHAPTER 73 · 155 QUESTIONS",
            "h1": "Chapter 73: Sealed Mirror & al-Ḥakīm al-Tirmidhī's 155 Questions",
            "lead": ("In Chapter 73 of al-Futūḥāt al-Makkiyya, Ibn ʿArabī answers the famous spiritual "
                     "questions posed centuries earlier by al-Ḥakīm al-Tirmidhī. Instead of passive scrolling, "
                     "you first seal your own reflection privately on your device before Ibn ʿArabī's reply opens."),
        },
    },
    "makamlar": {
        "bab": {"tr": "BÂB 74–99 · CÜZ 2", "en": "CH. 74–99 · PART 2"},
        "count": {"tr": "12 durak", "en": "12 stops"},
        "name": {"tr": "Makamlar Yolu", "en": "Path of Stations"},
        "short": {
            "tr": "Tevbeden uykuya her makamı hemen ardından o makamın terkiyle birlikte okutan 12 sıralı durak.",
            "en": "12 sequential stops pairing each spiritual station with the chapter on leaving that station.",
        },
        "tr": {
            "title": "Fütûhât Bâb 74–99 · Makamlar Yolu ve Makamın Terki",
            "desc": ("Fütûhât-ı Mekkiyye Muâmelât faslında (Bâb 74–99) tevbe, mücâhede, halvet ve "
                     "takvâ gibi makamların kendisi ve terki. 1329 Kahire baskısı sayfa numarasıyla 12 durak."),
            "over": "DERUNİ ÂLEM · BÂB 74–99 · 12 SIRALI DURAK",
            "h1": "Bâb 74–99: Makamlar Yolu ve Makamın Terki",
            "lead": ("Fütûhât'ın Muâmelât faslında İbnü'l-Arabî her bir makamı anlattıktan hemen "
                     "sonra 'o makamın terki' için müstakil bir bâb açar, kulun makama değil Hakk'a "
                     "bağlanmasını hatırlatır. Deruni bu özgün çiftli mimariyi 12 sıralı durakta korur."),
        },
        "en": {
            "title": "Ibn ʿArabī Futūḥāt Ch. 74–99 · Path of Stations",
            "desc": ("12 sequential stops across Chapters 74–99 of al-Futūḥāt al-Makkiyya (1329 Cairo "
                     "edition), pairing each station of spiritual conduct with the chapter on leaving it."),
            "over": "DERUNI ÂLEM · CHAPTERS 74–99 · 12 STOPS",
            "h1": "Chapters 74–99: Path of Stations & Leaving the Station",
            "lead": ("Across the Muʿāmalāt chapters of al-Futūḥāt, Ibn ʿArabī follows each station "
                     "immediately with a companion chapter on 'abandoning' that station—reminding the "
                     "seeker not to idolize attainment itself. Deruni preserves this paired rhythm across 12 stops."),
        },
    },
    "ruya": {
        "bab": {"tr": "BÂB 63 · 188", "en": "CH. 63 · 188"},
        "count": {"tr": "22 ibare", "en": "22 passages"},
        "name": {"tr": "Rüya ve Berzah", "en": "Dreams & Isthmus"},
        "short": {
            "tr": "Rüya tabiri sözlüğü değil, uyku, mübeşşirât ve misâl/berzah âlemi üzerine 22 tahkikli ibare.",
            "en": "Not a dream-dictionary, but 22 page-cited passages on sleep, glad tidings and the barzakh.",
        },
        "tr": {
            "title": "Fütûhât Bâb 63 ve 188 · İbnü'l-Arabî'de Rüya ve Berzah",
            "desc": ("İbnü'l-Arabî'nin Fütûhât-ı Mekkiyye Bâb 63 ve Bâb 188'de berzah, misâl âlemi, "
                     "uyku ve rüya mahiyeti üzerine yazdıkları. Rüya tabiri sözlüğü iddiası olmadan 22 ibare."),
            "over": "DERUNİ ÂLEM · BÂB 63 VE 188 · 22 İBARE",
            "h1": "Bâb 63 ve 188: Rüya, Mübeşşirât ve Berzah",
            "lead": ("Bu menzil popüler bir rüya tabiri sözlüğü değildir ve sembol falcılığı üretmez. "
                     "İbnü'l-Arabî'nin berzah kavramını (gölge ile güneş arasındaki çizgi misali) ve "
                     "uykuda hayal mertebesinin işleyişini anlattığı 10 basılı sayfadan 22 tahkikli ibareyi sunar."),
        },
        "en": {
            "title": "Ibn ʿArabī on Dreams & Barzakh · Futūḥāt Ch. 63 & 188",
            "desc": ("22 page-cited passages from Chapters 63 and 188 of al-Futūḥāt al-Makkiyya (1329 "
                     "Cairo edition) on the isthmus (barzakh), sleep and vision—never a dream-fortune dictionary."),
            "over": "DERUNI ÂLEM · CHAPTERS 63 & 188 · 22 PASSAGES",
            "h1": "Chapters 63 & 188: Dreams, Glad Tidings & the Barzakh",
            "lead": ("This realm is not a popular dream-symbol dictionary and makes no fortune-telling "
                     "claims. It gathers 22 verified passages across 10 printed Cairo pages where Ibn ʿArabī "
                     "defines the barzakh and the faculty of imagination between waking and sleep."),
        },
    },
    "ibadet": {
        "bab": {"tr": "BÂB 5 · 68–72 · 88–90", "en": "CH. 5 · 68–72 · 88–90"},
        "count": {"tr": "18 ibare", "en": "18 passages"},
        "name": {"tr": "İbadetin İç Yüzü", "en": "Inward Worship"},
        "short": {
            "tr": "Fıkhî hüküm yerine geçmeksizin besmele, tahâret, salât, zekât, savm, hac ve nevâfilin derunî mânâsı.",
            "en": "Contemplative inward meanings of purification, prayer, fasting, pilgrimage and voluntary worship.",
        },
        "tr": {
            "title": "Fütûhât-ı Mekkiyye · İbadetin İç Yüzü (Tahâret, Salât, Savm)",
            "desc": ("Fütûhât-ı Mekkiyye Bâb 5, 68–72 ve 88–90'dan besmele, tahâret, namaz, zekât, "
                     "oruç, hac, farz ve nâfile ibadetin iç mânâsı üzerine 18 tahkikli ibare."),
            "over": "DERUNİ ÂLEM · 9 İBADET BÂBI · 18 İBARE",
            "h1": "Bâb 5, 68–72 ve 88–90: İbadetin İç Yüzü",
            "lead": ("Fıkhî hüküm veya ilmihal yerine geçmeksizin, İbnü'l-Arabî'nin besmele, abdest, "
                     "namaz, zekât, oruç, hac ile farz ve nâfile kulluk mertebelerinin kalpteki "
                     "karşılıklarını ele aldığı dokuz bâbdan 18 tahkikli ibare."),
        },
        "en": {
            "title": "Inward Meaning of Worship · Ibn ʿArabī Futūḥāt Ch. 68–90",
            "desc": ("18 page-cited passages from Chapters 5, 68–72 and 88–90 of al-Futūḥāt al-Makkiyya "
                     "on the contemplative inward dimensions of prayer, fasting, pilgrimage and nawāfil."),
            "over": "DERUNI ÂLEM · 9 WORSHIP CHAPTERS · 18 PASSAGES",
            "h1": "Chapters 5, 68–72 & 88–90: The Inward Meaning of Worship",
            "lead": ("Without replacing legal rulings (fiqh), these 18 verified passages across nine "
                     "chapters explore how Ibn ʿArabī reads the inward spiritual reality of the Basmala, "
                     "purification, prayer, zakāt, fasting, pilgrimage, obligation and supererogatory devotion."),
        },
    },
    "esma-hazretleri": {
        "bab": {"tr": "BÂB 558 · CÜZ 4", "en": "CHAPTER 558 · PART 4"},
        "count": {"tr": "Tamamı", "en": "Complete"},
        "name": {"tr": "Hazretü'l-Esmâ", "en": "Presences of the Names"},
        "short": {
            "tr": "Bâb 558'deki her ilâhî ismin hazreti ve kulun o isimle edebini anlatan tam koleksiyon.",
            "en": "Every Divine Name in Chapter 558 presented as an inward presence and paired with the Divine Names Library.",
        },
        "tr": {
            "title": "Fütûhât-ı Mekkiyye Bâb 558 · Hazretü'l-Esmâ (İlâhî İsimler)",
            "desc": ("İbnü'l-Arabî'nin Fütûhât-ı Mekkiyye Bâb 558'de ilâhî isimleri birer 'hazret' "
                     "(huzur mertebesi) olarak anlattığı Hazretü'l-Esmâ bölümü. 1329 Kahire sayfa numarasıyla."),
            "over": "DERUNİ ÂLEM · BÂB 558 · HAZRETÜ'L-ESMÂ",
            "h1": "Bâb 558: Hazretü'l-Esmâ (İlâhî İsimlerin Hazretleri)",
            "lead": ("Fütûhât'ın en hacimli ve en özgün bölümlerinden biri olan 558. bâbda İbnü'l-Arabî "
                     "her ilâhî ismi bir 'hazret' olarak tavsif eder ve o hazrete giren kulun edebini "
                     "anlatır. Uygulamada her hazret doğrudan ilgili Esmâ kartına bağlanır."),
        },
        "en": {
            "title": "Presences of the Divine Names · Ibn ʿArabī Futūḥāt Ch. 558",
            "desc": ("Chapter 558 (Ḥaḍrat al-Asmāʾ) of Ibn ʿArabī's al-Futūḥāt al-Makkiyya from the "
                     "1329 Cairo edition: every Divine Name contemplated as an inward spiritual presence."),
            "over": "DERUNI ÂLEM · CHAPTER 558 · ḤAḌRAT AL-ASMĀʾ",
            "h1": "Chapter 558: Presences of the Divine Names (Ḥaḍrat al-Asmāʾ)",
            "lead": ("In Chapter 558, one of the crown jewels of al-Futūḥāt al-Makkiyya, Ibn ʿArabī "
                     "contemplates each Divine Name as a distinct 'Presence' (ḥaḍra) and describes the "
                     "inward courtesy of the servant who enters it, linked directly to Deruni's Divine Names Library."),
        },
    },
    "nefes": {
        "bab": {"tr": "BÂB 198 · CÜZ 2", "en": "CHAPTER 198 · PART 2"},
        "count": {"tr": "28 harf", "en": "28 letters"},
        "name": {"tr": "Nefes Haritası · 28 Harf", "en": "Breath Map · 28 Letters"},
        "short": {
            "tr": "Nefes-i Rahmânî ve 28 harfin mahreç, mertebe, felek ve esmâ tablosu (fal iddiası olmadan).",
            "en": "The Breath of the All-Merciful and the 28 Arabic letters' ranks and Divine Names, without fortune-telling.",
        },
        "tr": {
            "title": "Nefes-i Rahmân ve 28 Harf · Fütûhât Bâb 198 Nefes Haritası",
            "desc": ("İbnü'l-Arabî'nin Fütûhât-ı Mekkiyye Bâb 198'deki Nefes-i Rahmânî ve 28 Arap "
                     "harfinin mahreç, varlık mertebesi ve ilâhî isim tablosu. 1329 Kahire baskısından, fal iddiasız."),
            "over": "DERUNİ ÂLEM · BÂB 198 · NEFES-İ RAHMÂN VE 28 HARF",
            "h1": "Bâb 198: Nefes-i Rahmân ve 28 Harflik Nefes Haritası",
            "lead": ("Fütûhât'ın 198. bâbında İbnü'l-Arabî insan nefesinin göğüsten dudaklara uzanan "
                     "28 mahreç kesitini (makta') varlık mertebeleri ve ilâhî isimlerle eşleştirir. "
                     "Deruni bu klasik kozmoloji tablosunu hiçbir şeyi gizlemeden ve kişiye özel fal "
                     "hükmü üretmeden aslıyla gösterir: aynı harfleri taşıyan her isimde aynı tablo görünür."),
        },
        "en": {
            "title": "Breath of the All-Merciful & 28 Letters · Futūḥāt Ch. 198",
            "desc": ("Ibn ʿArabī's Chapter 198 on the Breath of the All-Merciful (Nafas al-Raḥmān) and "
                     "the 28 Arabic letters' points of articulation, ranks and Divine Names (1329 Cairo print)."),
            "over": "DERUNI ÂLEM · CHAPTER 198 · 28 LETTERS",
            "h1": "Chapter 198: Breath of the All-Merciful & the 28-Letter Map",
            "lead": ("In Chapter 198 of al-Futūḥāt al-Makkiyya, Ibn ʿArabī maps the 28 points of "
                     "articulation from chest to lips onto cosmic ranks and Divine Names. Deruni presents "
                     "his exact classical table faithfully without fortune-telling: every name sharing the "
                     "same letters displays the exact same table."),
        },
    },
}


def build_subpage_body(page: str, slug: str, seal_html: str) -> str:
    is_en = page == "en"
    prefix = "/en" if is_en else ""
    home_href = "/en/" if is_en else "/"
    alem_href = f"{prefix}/alem/"
    tr_href = f"/{slug}/"
    en_href = f"/en/{slug}/"
    info = REALM_PAGES[slug][page]
    meth = METHODOLOGY[page]

    nav_home = "Home" if is_en else "Ana Sayfa"
    nav_alem = "Âlem"
    nav_dl = "Install" if is_en else "İndir"
    dl_id = "install" if is_en else "indir"
    ios_lbl = "Download on the App Store" if is_en else "App Store'dan indir"
    and_lbl = "Get it on Google Play" if is_en else "Google Play'den indir"
    sample_over = "VERIFIED SAMPLE PASSAGE · 1329 CAIRO EDITION" if is_en else "DOĞRULANMIŞ ÖRNEK İBARE · 1329 KAHİRE BASKISI"
    dir_over = "ALL SEVEN FUTŪḤĀT REALMS" if is_en else "YEDİ FÜTÛHÂT MENZİLİNİN TAMAMI"
    dir_h2 = "Explore the seven realms in Deruni Âlem" if is_en else "Deruni Âlem'deki yedi menzili incele"

    if slug == "alem":
        crumb_html = (f'<nav class="crumb" aria-label="Breadcrumb">'
                      f'<a href="{home_href}">Deruni</a><span aria-hidden="true">›</span>'
                      f'<span>Deruni Âlem</span></nav>')
    else:
        r_name = REALM_PAGES[slug]["name"][page]
        crumb_html = (f'<nav class="crumb" aria-label="Breadcrumb">'
                      f'<a href="{home_href}">Deruni</a><span aria-hidden="true">›</span>'
                      f'<a href="{alem_href}">Deruni Âlem</a><span aria-hidden="true">›</span>'
                      f'<span>{html.escape(r_name)}</span></nav>')

    meth_cards = "\n".join(
        f'      <article class="meth-card"><h3>{html.escape(ct)}</h3><p>{html.escape(cp)}</p></article>'
        for ct, cp in meth["cards"]
    )

    dir_cards = []
    for rslug in REALM_ORDER:
        rdata = REALM_PAGES[rslug]
        href = f"{prefix}/{rslug}/"
        cur_attr = ' aria-current="page"' if rslug == slug else ""
        dir_cards.append(
            f'      <a class="realm-link" href="{href}"{cur_attr}>'
            f'<div><div class="rl-top"><span class="daynum">{html.escape(rdata["bab"][page])}</span>'
            f'<span class="chip">{html.escape(rdata["count"][page])}</span></div>'
            f'<p class="rl-name" style="margin-top:8px">{html.escape(rdata["name"][page])}</p>'
            f'<p class="rl-desc" style="margin-top:6px">{html.escape(rdata["short"][page])}</p></div>'
            f'</a>'
        )
    dir_html = "\n".join(dir_cards)

    meth_section = f"""<section class="band" id="metodoloji">
  <div class="wrap">
    <p class="over">{html.escape(meth['over'])}</p>
    <h2>{html.escape(meth['h2'])}</h2>
    <p class="mu" style="margin-top:10px">{html.escape(meth['intro'])}</p>
    <div class="meth-grid">
{meth_cards}
    </div>
  </div>
</section>"""

    sample_section = f"""<section class="alem-sec">
  <div class="wrap" style="max-width:820px">
    <p class="over">{sample_over}</p>
    {seal_html}
    <div class="alem-cta" style="margin-top:16px">
      <p><strong>{"All passages in this realm are free and offline inside the Deruni app." if is_en else "Bu menzildeki tüm ibareler Deruni uygulamasında ücretsiz ve çevrimdışıdır."}</strong> {"No account, no subscription paywall on texts, and zero tracking." if is_en else "Hesap açılmaz, hiçbir metin aboneliğe kilitlenmez ve takip kodu bulunmaz."}</p>
      <div class="btns"><a class="btn btn-p" href="{IOS[page]}">App Store</a><a class="btn btn-s" href="{AND[page]}">Google Play</a></div>
    </div>
  </div>
</section>"""

    # /alem/ sayfasında metodoloji üstte, menziller ve örnek ibare ardından gelir;
    # tekil menzil sayfasında ilgili menzilin örnek ibaresi hemen hero'nun altında açılır.
    mid_sections = (meth_section + "\n" + sample_section) if slug == "alem" else (sample_section + "\n" + meth_section)

    scope_html = (
        """<section class="scope" id="scope">
  <div class="wrap scope-in">
    <p><strong style="color:var(--gold)">SCOPE:</strong> Deruni is not a substitute for medical treatment or psychological therapy, nor does it issue legal rulings (fiqh) or fortune-telling claims.</p>
    <span class="em">In an emergency, call local emergency services</span>
  </div>
</section>"""
        if is_en else
        """<section class="scope" id="sinir">
  <div class="wrap scope-in">
    <p><strong style="color:var(--gold)">SINIR:</strong> Deruni tıbbi tedavi, psikolojik terapi veya fıkhî fetva yerine geçmez ve kişisel fal hükmü üretmez.</p>
    <span class="em">Acil durumda 112</span>
  </div>
</section>"""
    )

    tr_curr = ' aria-current="page"' if not is_en else ""
    en_curr = ' aria-current="page"' if is_en else ""

    footer_html = (
        f"""<footer>
  <div class="wrap">
    <div class="fgrid">
      <div class="fcol">
        <p class="fh">DERÛNÎ</p>
        <p class="mu" style="max-width:32ch">Return to Your Heart. Free, account-free and ad-free for iOS and Android.</p>
      </div>
      <div class="fcol">
        <p class="fh">INFORMATION</p>
        <a href="/en/">Home</a>
        <a href="/en/alem/">Methodology &amp; 7 Realms</a>
        <a href="/privacy.html?lang=en">Privacy Policy</a>
        <a href="/terms.html?lang=en">Terms of Use</a>
        <a href="mailto:iletisimderuni@gmail.com">iletisimderuni@gmail.com</a>
      </div>
      <div class="fcol">
        <p class="fh">ACCOUNTS</p>
        <a href="https://www.youtube.com/@Deruniapp" rel="noopener">YouTube</a>
        <a href="https://www.instagram.com/deruniapp/" rel="noopener">Instagram</a>
        <a href="https://www.tiktok.com/@deruniapp" rel="noopener">TikTok</a>
        <a href="https://open.spotify.com/artist/2QThTToZzGgTAy8RZBFgSx" rel="noopener">Spotify</a>
        <a href="{AM[page]}" rel="noopener">Apple Music</a>
      </div>
    </div>
    <div class="fbot">
      <p>Deruni © 2026 · Return to Your Heart</p>
      <p><a href="{tr_href}" style="color:inherit" hreflang="tr">Türkçe</a> | <a href="{en_href}" style="color:inherit">English</a></p>
    </div>
  </div>
</footer>"""
        if is_en else
        f"""<footer>
  <div class="wrap">
    <div class="fgrid">
      <div class="fcol">
        <p class="fh">DERÛNÎ</p>
        <p class="mu" style="max-width:32ch">Kalbine Dönüş. iOS ve Android için ücretsiz, hesapsız ve reklamsız.</p>
      </div>
      <div class="fcol">
        <p class="fh">BİLGİ</p>
        <a href="/">Ana Sayfa</a>
        <a href="/alem/">Tahkik Usulü ve 7 Menzil</a>
        <a href="/privacy.html?lang=tr">Gizlilik Politikası</a>
        <a href="/terms.html?lang=tr">Kullanım Koşulları</a>
        <a href="/kvkk.html?lang=tr">KVKK Aydınlatma Metni</a>
        <a href="mailto:iletisimderuni@gmail.com">iletisimderuni@gmail.com</a>
      </div>
      <div class="fcol">
        <p class="fh">HESAPLAR</p>
        <a href="https://www.youtube.com/@Deruniapp" rel="noopener">YouTube</a>
        <a href="https://www.instagram.com/deruniapp/" rel="noopener">Instagram</a>
        <a href="https://www.tiktok.com/@deruniapp" rel="noopener">TikTok</a>
        <a href="https://open.spotify.com/artist/2QThTToZzGgTAy8RZBFgSx" rel="noopener">Spotify</a>
        <a href="{AM[page]}" rel="noopener">Apple Music</a>
      </div>
    </div>
    <div class="fbot">
      <p>Deruni © 2026 · Kalbine Dönüş</p>
      <p><a href="{tr_href}" style="color:inherit">Türkçe</a> | <a href="{en_href}" style="color:inherit" hreflang="en">English</a></p>
    </div>
  </div>
</footer>"""
    )

    return f"""<a class="skip" href="#main">{"Skip to content" if is_en else "İçeriğe geç"}</a>

<header class="topbar">
  <div class="wrap">
    <a class="brand" href="{home_href}"><img src="/assets/logo-256.webp" width="26" height="26" alt="" decoding="async">DERÛNÎ</a>
    <nav class="tnav" aria-label="Site">
      <a href="{tr_href}"{tr_curr} hreflang="tr">TR</a><span class="sep" aria-hidden="true">|</span><a href="{en_href}"{en_curr} hreflang="en">EN</a>
      <span class="sep sep-hide" aria-hidden="true">·</span>
      <a class="hy" href="{alem_href}">{nav_alem}</a>
      <span class="sep sep-hide" aria-hidden="true">·</span>
      <a class="hy hy-sec" href="{home_href}">{nav_home}</a>
      <a class="dl" href="#{dl_id}">{nav_dl}</a>
    </nav>
  </div>
</header>

<main id="main">
<section class="sub-hero">
  <div class="wrap">
    {crumb_html}
    <p class="over">{html.escape(info['over'])}</p>
    <h1>{html.escape(info['h1'])}</h1>
    <p class="sub-lead">{html.escape(info['lead'])}</p>
    <div class="btns" id="{dl_id}">
      <a class="btn btn-p" href="{IOS[page]}">{ios_lbl}</a>
      <a class="btn btn-s" href="{AND[page]}">{and_lbl}</a>
    </div>
  </div>
</section>

{mid_sections}

<section id="menziller">
  <div class="wrap">
    <p class="over">{dir_over}</p>
    <h2>{dir_h2}</h2>
    <div class="realm-dir">
{dir_html}
    </div>
  </div>
</section>

{scope_html}
</main>

{footer_html}
"""


def write_sitemap(lastmod: str = "2026-12-13") -> None:
    pairs = [("", "")] + [(f"{s}/", f"{s}/") for s in ["alem"] + REALM_ORDER]
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"',
        '        xmlns:xhtml="http://www.w3.org/1999/xhtml">',
    ]
    for tr_path, en_path in pairs:
        tr_url = f"https://deruni.app/{tr_path}"
        en_url = f"https://deruni.app/en/{en_path}"
        for loc in (tr_url, en_url):
            lines.extend([
                "  <url>",
                f"    <loc>{loc}</loc>",
                f"    <lastmod>{lastmod}</lastmod>",
                f'    <xhtml:link rel="alternate" hreflang="tr" href="{tr_url}"/>',
                f'    <xhtml:link rel="alternate" hreflang="en" href="{en_url}"/>',
                f'    <xhtml:link rel="alternate" hreflang="x-default" href="{tr_url}"/>',
                "  </url>",
            ])
    for legal in ("privacy.html", "terms.html", "kvkk.html"):
        lines.append(f"  <url><loc>https://deruni.app/{legal}</loc><lastmod>2026-11-28</lastmod></url>")
    lines.append("</urlset>\n")
    (ROOT / "sitemap.xml").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    offline = "--offline" in sys.argv
    manifest = load_manifest(offline)
    ilahi = manifest["ilahi"]
    files = manifest.get("files", {})
    total = sum(v["duration"] for v in ilahi.values())
    print(f"ilahi: {len(ilahi)} kayıt · toplam {mmss(total)}")
    if len(ilahi) != 16 or total != 3317:
        print("UYARI: manifest sayfadaki 'on altı ilahi / 55 dakika 17 saniye' "
              "cümlesiyle artık uyuşmuyor — metni güncelle.")

    css = (ROOT / "_style.css").read_text(encoding="utf-8").strip()
    js = (ROOT / "_app.js").read_text(encoding="utf-8").strip()
    raw_bodies = {
        "tr": (ROOT / "_body.tr.html").read_text(encoding="utf-8"),
        "en": (ROOT / "_body.en.html").read_text(encoding="utf-8"),
    }

    for page, target in (("tr", ROOT / "index.html"), ("en", ROOT / "en" / "index.html")):
        body = raw_bodies[page]
        body = (body.replace("__IOS__", IOS[page])
                    .replace("__AND__", AND[page])
                    .replace("__AM__", AM[page])
                    .replace("__FAQ__", build_faq(page))
                    .replace("__TICK__", TICK)
                    .replace("__TRACKS__", build_tracks(ilahi, page))
                    .replace("__VOICE_P1__", build_voice_btn(files, page, "p1"))
                    .replace("__VOICE_P2__", build_voice_btn(files, page, "p2"))
                    .replace("__VOICE_P3__", build_voice_btn(files, page, "p3"))
                    .replace("__VOICE_ARCHIVE__", build_voice_btn(files, page, "archive")))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(head_html(page, css, ilahi=ilahi) + body + f"\n<script>\n{js}\n</script>\n</body>\n</html>\n",
                          encoding="utf-8")
        print(f"{target.relative_to(ROOT)}: {target.stat().st_size:,} bayt")

    # Deruni Âlem metodoloji sayfası + 7 menzil alt sayfası (TR ve EN)
    all_sub_slugs = ["alem"] + REALM_ORDER
    for page in ("tr", "en"):
        is_en = page == "en"
        for slug in all_sub_slugs:
            info = REALM_PAGES[slug][page]
            sample_slug = info.get("sample_slug", slug)
            seal_html = extract_realm_seal(raw_bodies[page], sample_slug)
            tr_url = f"https://deruni.app/{slug}/"
            en_url = f"https://deruni.app/en/{slug}/"
            canon_url = en_url if is_en else tr_url
            crumbs = [
                {"@type": "ListItem", "position": 1, "name": "Deruni",
                 "item": "https://deruni.app/en/" if is_en else "https://deruni.app/"},
            ]
            if slug == "alem":
                crumbs.append({"@type": "ListItem", "position": 2, "name": "Deruni Âlem", "item": canon_url})
            else:
                crumbs.append({"@type": "ListItem", "position": 2, "name": "Deruni Âlem",
                               "item": "https://deruni.app/en/alem/" if is_en else "https://deruni.app/alem/"})
                crumbs.append({"@type": "ListItem", "position": 3,
                               "name": REALM_PAGES[slug]["name"][page], "item": canon_url})
            meta = {
                "canon": canon_url,
                "title": info["title"],
                "desc": info["desc"],
                "ogt": info["title"],
                "ogd": info["desc"],
                "hreflang_tr": tr_url,
                "hreflang_en": en_url,
                "hreflang_x": tr_url,
                "extra_ld": {
                    "@type": "BreadcrumbList",
                    "@id": canon_url + "#breadcrumb",
                    "itemListElement": crumbs,
                },
            }
            sub_target = (ROOT / "en" / slug / "index.html") if is_en else (ROOT / slug / "index.html")
            sub_target.parent.mkdir(parents=True, exist_ok=True)
            sub_body = build_subpage_body(page, slug, seal_html)
            sub_target.write_text(
                head_html(page, css, meta_override=meta, include_faq_ld=False, include_music_ld=False)
                + sub_body + f"\n<script>\n{js}\n</script>\n</body>\n</html>\n",
                encoding="utf-8",
            )
    write_sitemap("2026-12-13")
    print(f"alt sayfalar: {len(all_sub_slugs) * 2} statik sayfa + sitemap.xml üretildi")


if __name__ == "__main__":
    main()
