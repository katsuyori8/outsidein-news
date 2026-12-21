import json
import os
import urllib.parse
import urllib.request
from pathlib import Path

API_KEY = os.environ["NEWS_API_KEY"]

# Define the country pairs you want to populate: (about_country, source_country, language)
PAIRS = [
    ("Japan", "us", "en"),
    ("Japan", "gb", "en"),
    ("Japan", "fr", "fr"),
    ("Japan", "de", "de"),
    ("United States", "jp", "ja"),
]

BASE_URL = "https://api.worldnewsapi.com/search-news"


def fetch_pair(about_country: str, source_country: str, language: str, number: int = 5):
    params = urllib.parse.urlencode({
        "entities": f"LOC:{about_country}",
        "source-country": source_country,
        "language": language,
        "sort": "publish-time",
        "sort-direction": "DESC",
        "number": number,
    })
    url = f"{BASE_URL}?{params}"
    req = urllib.request.Request(url, headers={"x-api-key": API_KEY})

    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    articles = []
    for item in data.get("news", []):
        articles.append({
            "id": str(item.get("id")),
            "title": item.get("title", ""),
            "summary": (item.get("summary") or item.get("text", "")[:220]).strip(),
            "url": item.get("url", ""),
            "image": item.get("image"),
            "sourceCountry": source_country.upper(),
            "aboutCountry": about_country,
            "language": language,
            "publishedAt": item.get("publish_date", ""),
            "category": item.get("category") or "World",
        })
    return articles


def main():
    all_articles = []
    seen_urls = set()

    for about_country, source_country, language in PAIRS:
        try:
            items = fetch_pair(about_country, source_country, language)
            for item in items:
                if item["url"] and item["url"] not in seen_urls:
                    seen_urls.add(item["url"])
                    all_articles.append(item)
        except Exception as e:
            print(f"Failed for {about_country} <- {source_country}: {e}")

    out_path = Path("data/articles.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(all_articles, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Saved {len(all_articles)} articles to {out_path}")


if __name__ == "__main__":
    main()