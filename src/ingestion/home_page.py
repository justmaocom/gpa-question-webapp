"""Writes the question bank's categories and counts into the static home page.

They are in the HTML itself so that crawlers that do not run JavaScript can read them.
"""
import re
from collections import Counter
from html import escape
from textwrap import indent


def fill_home_page(page: str, data: dict) -> str:
    """Return `page` (index.html) with its generated blocks filled in from `data` (questions.json)."""
    counts = Counter((q["category_id"], q["question_type"]) for q in data["questions"])
    intro = (
        f'<p class="intro">題目來自工程會公開題庫，共 {len(data["questions"]):,} 題，'
        f'分成 {len(data["categories"])} 個類別，有是非題和選擇題。</p>'
    )
    cards = "\n".join(
        f"""\
<div class="cat-card" data-id="{c["id"]}">
    <div class="cat-card-left">
        <span class="check"></span>
        <span class="name">{escape(c["name"])}</span>
    </div>
    <div class="count-group">
        <span class="count">是非 {counts[c["id"], "tf"]}</span>
        <span class="count">選擇 {counts[c["id"], "mc"]}</span>
    </div>
</div>"""
        for c in data["categories"]
    )
    return _fill(_fill(page, "intro", intro), "categories", cards)


def _fill(page: str, name: str, content: str) -> str:
    """Replace what is between the `export:<name>` markers, indented like the markers."""
    start, end = f"<!-- export:{name} -->", f"<!-- /export:{name} -->"
    match = re.search(rf"^( *){start}\n.*?^ *{end}$", page, re.M | re.S)
    if not match:
        raise ValueError(f"The home page has no {start} ... {end} block")
    block = indent(f"{start}\n{content}\n{end}", match[1])
    return page[: match.start()] + block + page[match.end() :]
