"""국가별 이너뷰티 기사를 구글 뉴스 RSS에서 수집해 data/articles.json에 저장합니다."""
import json, os, re, urllib.parse, urllib.request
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
    if country != "global" and lang == "ko" and not any(w in title for w in KO_COUNTRY_WORDS.get(country, [])): return False
    if country != "global" and lang == "en" and any(w in (t + " ") for w in OTHER_COUNTRIES_EN): return False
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
        if source and title.endswith(" - " + source):
            title = title[: -len(" - " + source)].strip()
        try:
            dt = parsedate_to_datetime(it.findtext("pubDate"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
        except Exception:
            continue
        if title and link.startswith("http"):
            items.append({"title": title, "link": link, "source": source,
                          "date": dt.astimezone(timezone.utc).isoformat()})
    return items

# ───────── 이미지 · 번역 (실패해도 수집은 계속됩니다) ─────────
MAX_ENRICH = 30   # 한 번 실행할 때 이미지를 찾아볼 기사 수 (새 기사부터)
DEEPL_KEY = os.environ.get("DEEPL_API_KEY", "").strip()

def real_url(link):
    """구글 뉴스 링크를 실제 기사 주소로 바꿉니다."""
    try:
        from googlenewsdecoder import gnewsdecoder
        r = gnewsdecoder(link, interval=1)
        if r.get("status"):
            return r["decoded_url"]
    except Exception:
        pass
    return None

def og_image(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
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

def enrich_images(arts):
    done = 0
    for a in arts:
        if "image" in a or done >= MAX_ENRICH:
            continue
        done += 1
        a["image"] = ""
        try:
            u = real_url(a["link"])
            if u:
                a["image"] = og_image(u)
        except Exception:
            pass

def translate_titles(arts):
    """DEEPL_API_KEY가 있을 때만 한국어가 아닌 제목을 한국어로 번역합니다."""
    if not DEEPL_KEY:
        return
    todo = [a for a in arts if "title_ko" not in a and lang_of(a["title"]) != "ko"]
    host = "api-free.deepl.com" if DEEPL_KEY.endswith(":fx") else "api.deepl.com"
    for i in range(0, len(todo), 40):
        chunk = todo[i:i + 40]
        try:
            body = urllib.parse.urlencode([("text", a["title"]) for a in chunk] + [("target_lang", "KO")]).encode()
            req = urllib.request.Request(f"https://{host}/v2/translate", data=body,
                headers={"Authorization": f"DeepL-Auth-Key {DEEPL_KEY}"})
            with urllib.request.urlopen(req, timeout=30) as r:
                out = json.load(r)["translations"]
            for a, t in zip(chunk, out):
                a["title_ko"] = t["text"]
        except Exception as e:
            print(f"[경고] 번역 실패: {e}")
            break

def main():
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=KEEP_DAYS)
    old = {}
    if os.path.exists(OUT):
        try:
            old = json.load(open(OUT, encoding="utf-8")).get("countries", {})
        except Exception:
            old = {}
    result = {}
    for code, cfg in COUNTRIES.items():
        pool = {a["link"]: a for a in old.get(code, {}).get("articles", [])
                if relevant(a["title"], a.get("source", ""), code)}
        for q, hl, gl, ceid in cfg["queries"]:
            try:
                for a in parse(fetch(q, hl, gl, ceid)):
                    if relevant(a["title"], a.get("source", ""), code):
                        pool.setdefault(a["link"], a)
            except Exception as e:
                print(f"[경고] {cfg['name']} '{q}' 수집 실패: {e}")
        seen_titles, arts = set(), []
        for a in sorted(pool.values(), key=lambda x: x["date"], reverse=True):
            if datetime.fromisoformat(a["date"]) < cutoff:
                continue
            key = re.sub(r"\W+", "", a["title"].lower())
            if key in seen_titles:
                continue
            seen_titles.add(key)
            arts.append(a)
        arts = arts[:MAX_PER_COUNTRY]
        enrich_images(arts)
        translate_titles(arts)
        result[code] = {"name": cfg["name"], "articles": arts}
        print(f"{cfg['name']}: {len(result[code]['articles'])}건")
    os.makedirs("data", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"updated": now.isoformat(), "countries": result}, f, ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
