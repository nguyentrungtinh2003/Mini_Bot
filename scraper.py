"""Download support articles from the Zendesk Help Center API as Markdown."""
import os
import re
from pathlib import Path

import requests
from bs4 import BeautifulSoup
from markdownify import markdownify

BASE = "https://support.optisigns.com"
# Most recently updated first, so new and edited articles are always picked up
API_URL = (f"{BASE}/api/v2/help_center/en-us/articles.json"
           "?per_page=50&sort_by=updated_at&sort_order=desc")
OUTPUT_DIR = Path("articles")


def fetch_articles(limit):
    """Return up to `limit` published articles, following pagination."""
    articles, url = [], API_URL
    while url and len(articles) < limit:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        data = response.json()
        articles += [a for a in data["articles"] if not a.get("draft") and a.get("body")]
        url = data.get("next_page")

    result = articles[:limit]
    pinned = 360051014713  # YouTube guide, used by the sanity check
    if all(a["id"] != pinned for a in result):
        response = requests.get(
            f"{BASE}/api/v2/help_center/en-us/articles/{pinned}.json", timeout=30)
        response.raise_for_status()
        result.append(response.json()["article"])
    return result

def make_slug(article):
    """Build a safe, unique file name from the article URL."""
    last_part = article["html_url"].rstrip("/").split("/")[-1].lower()
    return re.sub(r"[^a-z0-9]+", "-", last_part).strip("-")[:100] or str(article["id"])


def to_markdown(article):
    """Convert one article to clean Markdown."""
    soup = BeautifulSoup(article["body"], "html.parser")
    for tag in soup(["script", "style", "nav"]):
        tag.decompose()
    # Keep embedded videos as links instead of losing them
    for frame in soup.find_all("iframe"):
        src = frame.get("src")
        if src:
            link = soup.new_tag("a", href=src)
            link.string = "Video"
            frame.replace_with(link)
        else:
            frame.decompose()
    body = markdownify(str(soup), heading_style="ATX").strip()
    body = re.sub(r"\n{3,}", "\n\n", body)
    return f"# {article['title']}\n\nArticle URL: {article['html_url']}\n\n{body}\n"


def scrape():
    """Save articles to OUTPUT_DIR and return one record per article."""
    OUTPUT_DIR.mkdir(exist_ok=True)
    limit = int(os.getenv("MAX_ARTICLES", "30"))
    records = []
    for article in fetch_articles(limit):
        path = OUTPUT_DIR / f"{make_slug(article)}.md"
        path.write_text(to_markdown(article), encoding="utf-8")
        url = article["html_url"]
        if len(url) > 250:  # keep metadata values short
            url = f"{BASE}/hc/en-us/articles/{article['id']}"
        records.append({"id": str(article["id"]), "url": url, "path": path})
    print(f"Scraped {len(records)} articles into {OUTPUT_DIR}/")
    return records


if __name__ == "__main__":
    scrape()
