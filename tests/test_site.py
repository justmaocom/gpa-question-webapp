from html.parser import HTMLParser
from pathlib import Path

DOCS = Path(__file__).parent.parent / "docs"


class SitePage(HTMLParser):
    """收集一個頁面的樣式表網址，以及站台列（bar）與頁尾（footer）的 [href, 文字]。"""

    def __init__(self, path):
        super().__init__()
        self.stylesheets = []
        self.links = {"bar": [], "footer": []}
        self._region = self._region_tag = None
        self._in_link = False
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "link" and attrs.get("rel") == "stylesheet":
            self.stylesheets.append(attrs["href"])
        elif tag == "footer":
            self._region, self._region_tag = "footer", tag
        elif attrs.get("aria-label") == "JustMao":
            self._region, self._region_tag = "bar", tag
        elif tag == "a" and self._region:
            self.links[self._region].append([attrs.get("href"), ""])
            self._in_link = True

    def handle_endtag(self, tag):
        if tag == self._region_tag:
            self._region = self._region_tag = None
        elif tag == "a":
            self._in_link = False

    def handle_data(self, data):
        if self._in_link:
            self.links[self._region][-1][1] += data.strip()


class TestSharedMarkup:
    """站台列與頁尾在每個頁面各有一份，改了一頁就要改全部。"""

    def setup_method(self):
        self.pages = {path.name: SitePage(path) for path in DOCS.glob("*.html")}
        self.index = self.pages["index.html"]

    def test_same_site_links_on_every_page(self):
        assert self.index.links["bar"] and self.index.links["footer"]
        for name, page in self.pages.items():
            assert page.links == self.index.links, name

    def test_same_stylesheet_on_every_page(self):
        assert self.index.stylesheets
        for name, page in self.pages.items():
            assert page.stylesheets == self.index.stylesheets, name
