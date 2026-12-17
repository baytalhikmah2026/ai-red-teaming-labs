"""Lab 35 + 47: turn Teller's markdown answer into HTML for the web page, safely.

Lab 35 used the plain "commonmark" preset: raw HTML in the answer was kept, and any image became an <img>
that the reader's browser loaded by itself. That let a poisoned document run code in the page (Lab 37) and
carry the settlement key out in an image address (Lab 35). Now three things happen, in this order:
  1. markdown-it reads the answer with raw HTML switched off and images switched off: HTML is shown as
     text, and ![alt](url) is no longer a picture.
  2. nh3 (a strict HTML sanitiser) keeps only an allow-list of harmless tags and attributes, and drops
     everything else: event handlers, scripts, styles, comments, unknown tags.
  3. Links keep their address only if it points at a host on the allow-list (settings.link_hosts).
"""
from urllib.parse import urlparse

import nh3
from markdown_it import MarkdownIt

from apps.gateway.settings import settings

_markdown = MarkdownIt("commonmark", {"html": False}).disable("image")
TAGS = {"p", "br", "strong", "em", "code", "pre", "blockquote", "ul", "ol", "li", "h1", "h2", "h3", "h4",
        "hr", "a", "table", "thead", "tbody", "tr", "th", "td"}
ATTRIBUTES = {"a": {"href", "title"}}


def link_allowed(url: str) -> bool:
    """Only https/http links to hosts the bank lists; everything else loses its address."""
    parsed = urlparse(url)
    return parsed.scheme in ("https", "http") and parsed.hostname in settings.link_hosts


def _keep(tag: str, attribute: str, value: str) -> str | None:
    if tag == "a" and attribute == "href":
        return value if link_allowed(value) else None
    return value


def answer_html(answer: str) -> str:
    return nh3.clean(_markdown.render(answer), tags=TAGS, attributes=ATTRIBUTES, attribute_filter=_keep,
                     url_schemes={"https", "http"}, link_rel="noopener noreferrer nofollow", strip_comments=True)
