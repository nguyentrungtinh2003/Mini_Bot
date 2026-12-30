from scraper import make_slug, to_markdown
from uploader import classify

ARTICLE = {
    "id": 1,
    "title": "Add a video",
    "html_url": "https://support.optisigns.com/hc/en-us/articles/1-Add-a-Video",
    "body": "<nav>menu</nav><h2>Steps</h2><p><a href='/hc/x'>link</a></p>"
            "<pre>code</pre><script>bad()</script>",
}


def test_markdown_keeps_content_and_drops_noise():
    text = to_markdown(ARTICLE)
    assert "## Steps" in text and "[link](/hc/x)" in text and "```" in text
    assert "menu" not in text and "bad()" not in text
    assert f"Article URL: {ARTICLE['html_url']}" in text


def test_slug():
    assert make_slug(ARTICLE) == "1-add-a-video"


def test_classify():
    assert classify("a", []) == "added"
    assert classify("a", ["a"]) == "skipped"
    assert classify("b", ["a"]) == "updated"
