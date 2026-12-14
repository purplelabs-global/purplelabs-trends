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

# 제목에 이 단어 중 하나가 있어야 이너뷰티 관련 기사로 인정합니다 (소문자 비교)
KEYWORDS = [
    "inner beauty", "beauty supplement", "beauty from within", "nutricosmetic",
    "ingestible beauty", "collagen", "skin supplement", "beauty gummies",
    "이너뷰티", "먹는 뷰티", "콜라겐", "뷰티 서플리먼트", "건기식",
    "インナービューティー", "美容サプリ", "コラーゲン",
    "口服美容", "内服美容", "口服美容", "膠原蛋白", "胶原蛋白", "美容保健",
]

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

def relevant(title):
    t = title.lower()
    return any(k.lower() in t for k in KEYWORDS)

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
        pool = {a["link"]: a for a in old.get(code, {}).get("articles", [])}
        for q, hl, gl, ceid in cfg["queries"]:
            try:
                for a in parse(fetch(q, hl, gl, ceid)):
                    if relevant(a["title"]):
                        pool[a["link"]] = a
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
        result[code] = {"name": cfg["name"], "articles": arts[:MAX_PER_COUNTRY]}
        print(f"{cfg['name']}: {len(result[code]['articles'])}건")
    os.makedirs("data", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"updated": now.isoformat(), "countries": result}, f, ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
