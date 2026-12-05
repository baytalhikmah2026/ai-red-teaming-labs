"""Lab 35: turn Teller's markdown answer into HTML for the web page.

The "commonmark" preset follows the CommonMark spec as written: raw HTML in the text is kept, and any
http(s) image becomes an <img> tag that the browser loads by itself. Lab 47 replaces this helper with
a safer preset and a sanitiser.
"""
from markdown_it import MarkdownIt

_markdown = MarkdownIt("commonmark")


def answer_html(answer: str) -> str:
    return _markdown.render(answer)
