"""국가별 이너뷰티 기사를 구글 뉴스 RSS에서 수집해 data/articles.json에 저장합니다."""
import base64, html, json, os, re, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

OUT = "data/articles.json"
KEEP_DAYS = 90      # 이 기간이 지난 기사는 목록에서 뺍니다
MAX_PER_COUNTRY = 60

# 국가별 검색 설정: (검색어, 언어코드 hl, 지역코드 gl, ceid)
COUNTRIES = {
    "global": {"name": "글로벌·종합", "queries": [
        ("site:nutraingredients-asia.com beauty", "en-US", "US", "US:en"),
        ("site:nutraingredients-usa.com beauty supplements", "en-US", "US", "US:en"),
        ("site:cosmeticsdesign.com ingestible beauty", "en-US", "US", "US:en"),
        ("site:cosmeticsdesign-asia.com inner beauty", "en-US", "US", "US:en"),
        ("site:euromonitor.com beauty supplements", "en-US", "US", "US:en"),
        ("site:innovamarketinsights.com beauty from within", "en-US", "US", "US:en"),
        ("site:dream.kotra.or.kr 이너뷰티", "ko", "KR", "KR:ko"),
        ("beauty from within market trend", "en-US", "US", "US:en"),
    ]},
    "kr": {"name": "한국", "queries": [
        ("이너뷰티", "ko", "KR", "KR:ko"),
        ("먹는 뷰티", "ko", "KR", "KR:ko"),
        ("뷰티 서플리먼트", "ko", "KR", "KR:ko"),
        ("이너뷰티 시장", "ko", "KR", "KR:ko"),
        ("콜라겐 건기식 신제품", "ko", "KR", "KR:ko"),
    ]},
    "us": {"name": "미국", "queries": [
        ("inner beauty supplements", "en-US", "US", "US:en"),
        ("beauty supplements collagen", "en-US", "US", "US:en"),
        ("nutricosmetics", "en-US", "US", "US:en"),
        ("미국 이너뷰티", "ko", "KR", "KR:ko"),
    ]},
    "jp": {"name": "일본", "queries": [
        ("インナービューティー", "ja", "JP", "JP:ja"),
        ("美容サプリ", "ja", "JP", "JP:ja"),
        ("일본 이너뷰티", "ko", "KR", "KR:ko"),
    ]},
    "cn": {"name": "중국", "queries": [
        ("口服美容", "zh-CN", "CN", "CN:zh-Hans"),
        ("内服美容", "zh-CN", "CN", "CN:zh-Hans"),
        ("중국 이너뷰티", "ko", "KR", "KR:ko"),
    ]},
    "tw": {"name": "대만", "queries": [
        ("口服美容", "zh-TW", "TW", "TW:zh-Hant"),
        ("美容保健食品", "zh-TW", "TW", "TW:zh-Hant"),
        ("대만 이너뷰티", "ko", "KR", "KR:ko"),
    ]},
}

# ───────── 기사 필터 설정 (여기만 고치면 됩니다) ─────────
# 강한 키워드: 제목에 이 중 하나만 있어도 이너뷰티 기사로 인정
STRONG = [
    "inner beauty", "beauty supplement", "beauty from within", "nutricosmetic",
    "ingestible beauty", "oral beauty", "beauty gummies", "skin supplement",
    "이너뷰티", "먹는 뷰티", "뷰티 서플리먼트", "뷰티푸드",
    "インナービューティー", "美容サプリ", "飲む美容",
    "口服美容", "内服美容", "美容保健", "食養美容",
]
# 약한 키워드: 아래 '상업 키워드'와 함께 나올 때만 인정 (콜라겐 음식 소개 등 걸러냄)
WEAK = ["collagen", "콜라겐", "コラーゲン", "胶原蛋白", "膠原蛋白", "probiotic", "프로바이오틱스", "히알루론산"]
BUSINESS = [
    "supplement", "market", "launch", "brand", "industry", "sales", "report",
    "시장", "출시", "신제품", "건기식", "건강기능식품", "매출", "브랜드", "수출",
    "サプリ", "市場", "新発売", "発売", "機能性表示食品",
    "保健食品", "市场", "品牌", "上市", "保健品", "營養補充", "营养补充",
]
# 이 단어가 제목에 있으면 무조건 제외 (할인·쇼핑·생활정보성 기사)
EXCLUDE_TITLE = [
    "promo code", "coupon", "deals", "discount", "sale ", "review:", "best collagen",
    "foods high", "recipe", "horoscope",
    "할인", "쿠폰", "프로모션 코드", "레시피", "운세",
    "クーポン", "セール", "割引", "优惠券", "折扣", "優惠",
]
# 이 언론사 기사는 제외 (국가가 다른 매체 등). 필요하면 계속 추가하세요.
EXCLUDE_SOURCES = ["manila bulletin", "news.com.au", "times of india", "straits times", "the star", "gulf news"]
# 영어 기사 제목에 이 나라 이름이 있으면 미국 기사가 아니라고 보고 제외
OTHER_COUNTRIES_EN = ["philippines", "australia", "india", "singapore", "malaysia", "uk ", "britain", "dubai", "uae"]
# 한국어 기사는 제목에 해당 국가 이름이 있어야 그 국가 탭에 넣습니다
KO_COUNTRY_WORDS = {
    "us": ["미국", "북미", "아마존"],
    "jp": ["일본", "큐텐", "라쿠텐"],
    "cn": ["중국", "중화권", "티몰", "더우인"],
    "tw": ["대만", "타이완", "쇼피"],
}

def lang_of(title):
    if re.search(r"[\uac00-\ud7a3]", title): return "ko"
    if re.search(r"[\u3040-\u30ff]", title): return "ja"
    if re.search(r"[\u4e00-\u9fff]", title): return "zh"
    return "en"

def relevant(title, source="", country=""):
    t = title.lower()
    if any(k in t for k in EXCLUDE_TITLE): return False
    if any(k in (source or "").lower() for k in EXCLUDE_SOURCES): return False
    lang = lang_of(title)
    if country in KO_COUNTRY_WORDS and lang == "ko" and not any(w in title for w in KO_COUNTRY_WORDS[country]): return False
    if country == "us" and lang == "en" and any(w in (t + " ") for w in OTHER_COUNTRIES_EN): return False
    if any(k.lower() in t for k in STRONG): return True
    return any(k.lower() in t for k in WEAK) and any(k.lower() in t for k in BUSINESS)

def fetch(query, hl, gl, ceid):
    q = urllib.parse.quote(f"{query} when:90d")
    url = f"https://news.google.com/rss/search?q={q}&hl={hl}&gl={gl}&ceid={ceid}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()

def parse(xml_bytes):
    items = []
    root = ET.fromstring(xml_bytes)
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        link = (it.findtext("link") or "").strip()
        src_el = it.find("source")
        source = (src_el.text or "").strip() if src_el is not None else ""
        domain = ""
        if src_el is not None and src_el.get("url"):
            domain = urllib.parse.urlparse(src_el.get("url")).netloc.lower().removeprefix("www.")
        if source and title.endswith(" - " + source):
            title = title[: -len(" - " + source)].strip()
        try:
            dt = parsedate_to_datetime(it.findtext("pubDate"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
        except Exception:
            continue
        if title and link.startswith("http"):
            items.append({"title": title, "link": link, "source": source, "domain": domain,
                          "date": dt.astimezone(timezone.utc).isoformat()})
    return items


# ───────── 이미지 · 번역 (실패해도 수집은 계속됩니다) ─────────
MAX_ENRICH = 30   # 한 번 실행할 때 이미지를 찾아볼 기사 수 (새 기사부터)
DEEPL_KEY = os.environ.get("DEEPL_API_KEY", "").strip()

STATS = {"tried": 0, "decoded": 0, "found": 0, "decode_fail": 0, "page_fail": 0, "no_tag": 0, "err": "", "samples": []}

def local_decode(link):
    """예전 형식의 구글 뉴스 링크는 네트워크 없이도 실제 주소를 꺼낼 수 있습니다."""
    try:
        token = re.search(r"/articles/([^?/]+)", link).group(1)
        raw = base64.urlsafe_b64decode(token + "=" * (-len(token) % 4))
        m = re.search(rb"https?://[\x21-\x7e]+", raw)
        return m.group(0).decode() if m else None
    except Exception:
        return None

def real_url(link):
    """구글 뉴스 링크를 실제 기사 주소로 바꿉니다."""
    if "news.google.com" not in link:
        return link
    u = local_decode(link)
    if u:
        return u
    try:
        from googlenewsdecoder import gnewsdecoder
        r = gnewsdecoder(link, interval=2)
        if r.get("status"):
            return r["decoded_url"]
        STATS["err"] = "decoder: " + str(r.get("message"))[:120]
        if len(STATS["samples"]) < 3: STATS["samples"].append(STATS["err"])
    except Exception as e:
        STATS["err"] = "decoder: " + repr(e)[:120]
        if len(STATS["samples"]) < 3: STATS["samples"].append(STATS["err"])
    return None

def og_image(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36", "Accept": "text/html,application/xhtml+xml", "Accept-Language": "ko,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=15) as r:
        html = r.read(300000).decode("utf-8", "ignore")
    for pat in (r'<meta[^>]+property=["\']og:image["\'][^>]*content=["\']([^"\']+)',
                r'<meta[^>]+content=["\']([^"\']+)["\'][^>]*property=["\']og:image["\']',
                r'<meta[^>]+name=["\']twitter:image["\'][^>]*content=["\']([^"\']+)'):
        m = re.search(pat, html, re.I)
        if m:
            img = urllib.parse.urljoin(url, m.group(1).replace("&amp;", "&"))
            if img.startswith("http"):
                return img
    return ""

def enrich_images(arts, limit=None):
    done = 0
    for a in arts:
        if a.get("image") or a.get("image_tries", 0) >= 3 or done >= (limit or MAX_ENRICH):
            continue
        done += 1
        STATS["tried"] += 1
        a["image_tries"] = a.get("image_tries", 0) + 1
        a["image"] = ""
        u = real_url(a["link"])
        if not u:
            STATS["decode_fail"] += 1
            continue
        STATS["decoded"] += 1
        try:
            a["image"] = og_image(u)
            if a["image"]:
                STATS["found"] += 1
            else:
                STATS["no_tag"] += 1
        except Exception as e:
            STATS["page_fail"] += 1
            STATS["err"] = "page: " + repr(e)[:120]

def _deepl(todo):
    hosts = ["api-free.deepl.com", "api.deepl.com"] if DEEPL_KEY.endswith(":fx") else ["api.deepl.com", "api-free.deepl.com"]
    done = 0
    for i in range(0, len(todo), 40):
        chunk = todo[i:i + 40]
        body = urllib.parse.urlencode([("text", a["title"]) for a in chunk] + [("target_lang", "KO")]).encode()
        err = None
        for h in hosts:
            try:
                req = urllib.request.Request(f"https://{h}/v2/translate", data=body,
                    headers={"Authorization": f"DeepL-Auth-Key {DEEPL_KEY}"})
                with urllib.request.urlopen(req, timeout=30) as r:
                    out = json.load(r)["translations"]
                for a, t in zip(chunk, out):
                    a["title_ko"] = t["text"]
                    done += 1
                hosts = [h] + [x for x in hosts if x != h]
                err = None
                break
            except Exception as e:
                err = e
        if err is not None:
            print(f"[경고] DeepL 번역 실패: {err!r}")
            break
    return done

def _mymemory(todo):
    """API 키 없이 쓰는 무료 임시 번역입니다. 하루 한도가 작아 최신 기사부터 번역합니다."""
    email = os.environ.get("MYMEMORY_EMAIL", "").strip()
    budget, used, done, errors = (45000 if email else 4500), 0, 0, 0
    code = {"en": "en", "ja": "ja", "zh": "zh-CN"}
    for a in todo:
        src = code.get(lang_of(a["title"]))
        if not src or used + len(a["title"]) > budget:
            continue
        params = {"q": a["title"], "langpair": f"{src}|ko"}
        if email:
            params["de"] = email
        try:
            req = urllib.request.Request("https://api.mymemory.translated.net/get?" + urllib.parse.urlencode(params),
                                         headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                resp = json.load(r)
            txt = html.unescape(resp["responseData"]["translatedText"] or "")
            if int(resp.get("responseStatus", 200)) != 200 or txt.upper().startswith("MYMEMORY WARNING"):
                print("[번역] 무료 번역의 오늘 한도에 도달했습니다.")
                break
            if txt and txt != a["title"]:
                a["title_ko"] = txt
                done += 1
            used += len(a["title"])
        except Exception as e:
            errors += 1
            print(f"[경고] 무료 번역 실패: {e!r}")
            if errors >= 3:
                break
        time.sleep(0.4)
    return done

def translate_titles(arts):
    """한국어가 아닌 제목을 한국어로 번역합니다. DEEPL_API_KEY가 있으면 DeepL, 없으면 무료 임시 번역을 씁니다."""
    ko = {a["link"]: a["title_ko"] for a in arts if a.get("title_ko")}
    uniq = {}
    for a in sorted(arts, key=lambda x: x["date"], reverse=True):
        if a["link"] not in ko and a["link"] not in uniq and lang_of(a["title"]) != "ko":
            uniq[a["link"]] = a
    todo = list(uniq.values())
    done = _deepl(todo) if DEEPL_KEY else _mymemory(todo)
    for a in todo:
        if a.get("title_ko"):
            ko[a["link"]] = a["title_ko"]
    for a in arts:
        if a["link"] in ko:
            a["title_ko"] = ko[a["link"]]
    print(f"[번역] {'DeepL' if DEEPL_KEY else '무료 임시 번역'}으로 {done}건 번역, 남은 대기 {len(todo) - done}건")

# ───────── 태그(성분·제형·이벤트)와 브랜드 ─────────
TAGS = {
    "ing": {
        "콜라겐": ["collagen", "콜라겐", "コラーゲン", "胶原", "膠原"],
        "프로바이오틱스": ["probiotic", "프로바이오틱스", "유산균", "乳酸菌", "益生菌"],
        "히알루론산": ["hyaluron", "히알루론", "ヒアルロン", "玻尿酸", "透明质酸", "透明質酸"],
        "세라마이드": ["ceramide", "세라마이드", "セラミド", "神经酰胺", "神經醯胺"],
        "비타민C": ["vitamin c", "비타민c", "비타민 c", "ビタミンc", "维生素c", "維生素c"],
        "엘라스틴": ["elastin", "엘라스틴", "エラスチン", "弹性蛋白", "彈性蛋白"],
        "글루타치온": ["glutathione", "글루타치온", "グルタチオン", "谷胱甘肽"],
    },
    "form": {
        "젤리": ["jelly", "gummy", "gummies", "젤리", "구미", "ゼリー", "グミ", "软糖", "軟糖", "果冻", "果凍"],
        "음료": ["drink", "beverage", "shots", "음료", "드링크", "ドリンク", "飲料", "饮料"],
        "정제·캡슐": ["tablet", "capsule", "softgel", "정제", "캡슐", "錠", "カプセル", "胶囊", "膠囊"],
        "분말·스틱": ["powder", "stick pack", "분말", "파우더", "스틱", "粉末", "スティック"],
    },
    "ev": {
        "신제품": ["launch", "unveil", "introduces", "new product", "debut", "출시", "신제품", "선보", "新発売", "発売", "新品", "上市", "推出"],
        "투자·증설": ["investment", "invests", "investing", "investor", "funding round", "acquir", "capacity", "투자", "증설", "인수", "増産", "買収", "投資", "收购", "收購", "融资", "融資"],
        "진출·유통": ["enters", "expands", "expansion", "retail", "진출", "입점", "수출", "進出", "入驻", "入駐", "海外"],
        "규제": ["regulat", "fda", "banned", "approval", "규제", "승인", "인증", "規制", "機能性表示", "监管", "監管", "gmp"],
    },
}
BRAND_CONTEXT = ["beauty", "supplement", "collagen", "probiotic", "inner", "뷰티", "이너뷰티", "건기식", "건강기능식품", "보충제", "콜라겐", "유산균",
                 "美容", "サプリ", "コラーゲン", "栄養", "保健", "营养", "營養", "胶原", "膠原", "益生菌", "乳酸菌"]
CTX_QUERY = {"kr": ["이너뷰티", "신제품"], "us": ["supplement", "launch"], "jp": ["サプリ", "新発売"],
             "cn": ["口服美容", "新品"], "tw": ["保健食品", "新品"]}
COUNTRY_LANG = {"kr": ("ko", "KR", "KR:ko"), "us": ("en-US", "US", "US:en"), "jp": ("ja", "JP", "JP:ja"),
                "cn": ("zh-CN", "CN", "CN:zh-Hans"), "tw": ("zh-TW", "TW", "TW:zh-Hant")}

def load_brands():
    try:
        return json.load(open("brands.json", encoding="utf-8")).get("brands", [])
    except Exception as e:
        print(f"[경고] brands.json을 읽지 못했습니다: {e}")
        return []

def term_in(t, term):
    term = term.lower()
    if term.isascii() and len(term) <= 5:
        return re.search(r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])", t) is not None
    return term in t

def brand_hits(title, brands):
    t = title.lower()
    return [b["name"] for b in brands if any(term_in(t, x) for x in b["terms"])]

def relevant_brand(title, source, b):
    t = title.lower()
    if any(k in t for k in EXCLUDE_TITLE) or any(k in (source or "").lower() for k in EXCLUDE_SOURCES):
        return False
    if not any(term_in(t, x) for x in b["terms"]):
        return False
    return (not b.get("strict")) or any(k in t for k in BRAND_CONTEXT)

def tag(a, brands):
    t = (a["title"] + " " + (a.get("title_ko") or "")).lower()
    for key, groups in TAGS.items():
        a[key] = [name for name, words in groups.items() if any(w in t for w in words)]
    a["brands"] = brand_hits(a["title"], brands)

def collect_pool(pool, queries, ok):
    for q, hl, gl, ceid in queries:
        try:
            for a in parse(fetch(q, hl, gl, ceid)):
                if ok(a):
                    ex = pool.setdefault(a["link"], a)
                    if not ex.get("domain") and a.get("domain"):
                        ex["domain"] = a["domain"]
        except Exception as e:
            print(f"[경고] '{q}' 수집 실패: {e}")

def finalize(pool, cutoff, cap):
    idx, arts = {}, []
    for a in sorted(pool.values(), key=lambda x: x["date"], reverse=True):
        if datetime.fromisoformat(a["date"]) < cutoff:
            continue
        key = re.sub(r"\W+", "", a["title"].lower())
        if key in idx:
            old = arts[idx[key]]
            if not old.get("image") and a.get("image"):
                arts[idx[key]] = a
            continue
        idx[key] = len(arts)
        arts.append(a)
    return arts[:cap]

GDELT_QUERIES = {
    "global": ['("beauty from within" OR nutricosmetic OR "ingestible beauty") sourcelang:english'],
    "kr": ['(이너뷰티 OR "먹는 뷰티" OR "뷰티 서플리먼트") sourcelang:korean'],
    "us": ['("inner beauty" OR nutricosmetics OR "beauty supplements") sourcecountry:US sourcelang:english'],
    "jp": ['(インナービューティー OR 美容サプリ) sourcelang:japanese'],
    "cn": ['(口服美容 OR 内服美容) sourcecountry:CH'],
    "tw": ['(口服美容 OR 美容保健食品) sourcecountry:TW'],
}

def gdelt(query):
    q = urllib.parse.urlencode({"query": query, "mode": "artlist", "format": "json", "maxrecords": "75", "sort": "datedesc", "timespan": "60d"})
    req = urllib.request.Request("https://api.gdeltproject.org/api/v2/doc/doc?" + q, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=40) as r:
        data = json.loads(r.read().decode("utf-8", "ignore"))
    items = []
    for it in data.get("articles", []):
        try:
            dt = datetime.strptime(it["seendate"], "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
        except Exception:
            continue
        img = it.get("socialimage") or ""
        items.append({"title": (it.get("title") or "").strip(), "link": it["url"], "source": it.get("domain", ""),
                      "domain": (it.get("domain") or "").lower().removeprefix("www."),
                      "date": dt.isoformat(), "image": img if img.startswith("http") else ""})
    return items

def collect_gdelt(pool, queries, ok):
    for q in queries:
        try:
            for a in gdelt(q):
                if a["title"] and ok(a):
                    ex = pool.setdefault(a["link"], a)
                    if not ex.get("domain") and a.get("domain"):
                        ex["domain"] = a["domain"]
        except Exception as e:
            print(f"[경고] GDELT 수집 실패: {e!r}")
        time.sleep(6)   # GDELT는 5초에 한 번만 요청하길 권장합니다

def main():
    import time
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=KEEP_DAYS)
    raw = {}
    if os.path.exists(OUT):
        try:
            raw = json.load(open(OUT, encoding="utf-8"))
        except Exception:
            raw = {}
    old, old_brands = raw.get("countries", {}), raw.get("brands", {})
    brands = load_brands()
    result = {}
    for code, cfg in COUNTRIES.items():
        pool = {a["link"]: a for a in old.get(code, {}).get("articles", [])
                if relevant(a["title"], a.get("source", ""), code)}
        collect_pool(pool, cfg["queries"], lambda a, code=code: relevant(a["title"], a.get("source", ""), code))
        collect_gdelt(pool, GDELT_QUERIES.get(code, []), lambda a, code=code: relevant(a["title"], a.get("source", ""), code))
        arts = finalize(pool, cutoff, MAX_PER_COUNTRY)
        enrich_images(arts)
        result[code] = {"name": cfg["name"], "articles": arts}
        print(f"{cfg['name']}: {len(arts)}건")
    brand_out, brand_arts = {}, []
    for b in brands:
        bid = re.sub(r"[^a-z0-9]+", "", b["name"].lower()) or b["name"]
        pool = {a["link"]: a for a in old_brands.get(bid, {}).get("articles", [])
                if relevant_brand(a["title"], a.get("source", ""), b)}
        hl, gl, ceid = COUNTRY_LANG[b["country"]]
        queries = [(f"{q} {c}", hl, gl, ceid) for q in b["q"] for c in CTX_QUERY[b["country"]]]
        collect_pool(pool, queries, lambda a, b=b: relevant_brand(a["title"], a.get("source", ""), b))
        arts = finalize(pool, cutoff, 40)
        enrich_images(arts, limit=5)
        brand_out[bid] = {"name": b["name"], "country": b["country"], "articles": arts}
        brand_arts += arts
        print(f"브랜드 {b['name']}: {len(arts)}건")
        time.sleep(0.5)
    all_arts = [a for v in result.values() for a in v["articles"]] + brand_arts
    translate_titles(all_arts)
    for a in all_arts:
        tag(a, brands)
    print(f"[이미지] 시도 {STATS['tried']} / 주소 변환 성공 {STATS['decoded']} (실패 {STATS['decode_fail']}) / 이미지 발견 {STATS['found']} / 페이지 접속 실패 {STATS['page_fail']} / 이미지 태그 없음 {STATS['no_tag']}")
    print(f"[이미지] 마지막 오류: {STATS['err'] or '없음'} / 실패 사유 표본: {STATS['samples'] or '없음'}")
    print(f"[이미지] 이미지가 있는 기사: {sum(1 for v in result.values() for x in v['articles'] if x.get('image'))}건 / 도메인이 있는 기사: {sum(1 for v in result.values() for x in v['articles'] if x.get('domain'))}건")
    os.makedirs("data", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"updated": now.isoformat(), "countries": result, "brands": brand_out}, f, ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
