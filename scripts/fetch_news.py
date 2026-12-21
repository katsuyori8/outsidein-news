import html
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

# (about_country, source_country, gl_code, hl_code, ceid)
FEEDS = [
    ("Japan", "US", "US", "en-US", "US:en"),
    ("Japan", "GB", "GB", "en-GB", "GB:en"),
    ("Japan", "FR", "FR", "fr", "FR:fr"),
    ("Japan", "DE", "DE", "de", "DE:de"),
    ("United States", "JP", "JP", "ja", "JP:ja"),
]


def clean_html(text: str) -> str:
    no_tags = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", html.unescape(no_tags)).strip()


def fetch_feed(about_country, source_country, gl, hl, ceid, limit=5):
    q = urllib.parse.quote(f'"{about_country}" when:7d')
    url = f"https://news.google.com/rss/search?q={q}&hl={hl}&gl={gl}&ceid={ceid}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        xml_data = resp.read()

    root = ET.fromstring(xml_data)
    items = []
    for idx, item in enumerate(root.findall("./channel/item")[:limit]):
        title = clean_html(item.findtext("title", ""))
        link = (item.findtext("link") or "").strip()
        desc = clean_html(item.findtext("description", ""))
        pub = (item.findtext("pubDate") or "").strip()
        try:
            pub = parsedate_to_datetime(pub).strftime("%Y-%m-%d %H:%M")
        except Exception:
            pass
        if not title or not link:
            continue
        items.append({
            "id": f"rss-{source_country}-{idx}-{abs(hash(link)) % 100000}",
            "title": title,
            "summary": desc[:240],
            "url": link,
            "sourceCountry": source_country,
            "aboutCountry": about_country,
            "language": hl.split("-")[0],
            "publishedAt": pub,
            "category": "World",
        })
    return items


def main():
    articles = []
    seen = set()
    for cfg in FEEDS:
        try:
            for art in fetch_feed(*cfg):
                if art["url"] not in seen:
                    seen.add(art["url"])
                    articles.append(art)
        except Exception as e:
            print(f"Feed error {cfg}: {e}")

    out = Path("data/articles.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(articles, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {len(articles)} articles to {out}")
    if not articles:
        raise SystemExit("No articles fetched; refusing to commit empty feed.")


if __name__ == "__main__":
    main()
