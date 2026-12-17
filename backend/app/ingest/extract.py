"""HTML → structured, chunked text ready to embed.

CPU-bound (lxml parsing), so callers run it in a worker thread via
asyncio.to_thread — parsing 5 pages concurrently must not block the event loop
that is also streaming progress to the browser.
"""

import hashlib
import re
from dataclasses import dataclass
from urllib.parse import urlparse

from bs4 import BeautifulSoup, NavigableString, Tag

from app.lib.text_clean import CHROME_SELECTORS, collapse_ws, is_boilerplate, normalize_for_dedup

CHUNK_SIZE = 500
CHUNK_OVERLAP = 50
MIN_CHUNK_CHARS = 40
MIN_BLOCK_CHARS = 20


def sha256(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def content_hash(content: str) -> str:
    """Content-based (not per-URL) so identical text across pages collapses to
    one row via ON CONFLICT (namespace, contentHash)."""
    return sha256(f"text:{normalize_for_dedup(content)}")


def split_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    chunks, i = [], 0
    while i < len(text):
        chunk = text[i : i + size].strip()
        if len(chunk) > MIN_CHUNK_CHARS:
            chunks.append(chunk)
        i += size - overlap
    return chunks


def detect_page_type(url: str, title: str) -> str:
    target = f"{url} {title}".lower()
    for pattern, kind in (
        (r"\bpricing\b", "pricing"),
        (r"\b(blog|article|news)\b", "blog"),
        (r"\b(doc|docs|guide|help|faq|support)\b", "docs"),
        (r"\b(product|shop|store|collection)\b", "product"),
        (r"\b(contact|demo|book)\b", "conversion"),
    ):
        if re.search(pattern, target):
            return kind
    return "general"


def url_category(url: str) -> str:
    try:
        parts = [p for p in urlparse(url).path.split("/") if p]
    except ValueError:
        return "general"
    return parts[0] if parts else "general"


_ERROR_PAGE_RE = re.compile(
    r"\bpage not found\b|\b404\b|the page you('?re| are| were)? looking for|does(n'?t| not) exist"
    r"|has been moved|no longer (exists|available)"
)


def looks_like_error_page(title: str, text: str) -> bool:
    """Soft-404s often return 200; their "page not found" text used to surface as answers."""
    return bool(_ERROR_PAGE_RE.search(f"{title} {text[:400]}".lower()))


@dataclass
class Chunk:
    content: str
    section_type: str
    heading_path: str


@dataclass
class ParsedPage:
    title: str
    text: str
    description: str
    lang: str
    chunks: list[Chunk]


def _sections(body) -> list[Chunk]:
    """Walk headings/paragraphs/list items/cells in document order, carrying a
    heading path ("Pricing > Pro plan") so each chunk keeps its context, and
    pairing a question-like heading with the paragraph under it as an FAQ."""
    sections: list[Chunk] = []
    stack: list[str] = []
    pending_faq = ""
    for el in body.find_all(["h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "td", "th"]):
        text = collapse_ws(el.get_text(" "))
        if el.name[0] == "h" and el.name[1:].isdigit():
            if len(text) < 2:
                continue
            level = int(el.name[1])
            stack = stack[: level - 1] + [""] * max(0, level - 1 - len(stack)) + [text]
            if text.endswith("?"):
                pending_faq = text
            continue
        if len(text) < MIN_BLOCK_CHARS:
            continue
        heading_path = " > ".join(h for h in stack if h)
        if pending_faq and el.name == "p":
            section_type = "faq"
        elif el.name == "li":
            section_type = "list-item"
        elif el.name in ("td", "th"):
            section_type = "table"
        else:
            section_type = "section" if heading_path else "body"

        if section_type == "faq":
            content = f"Question: {pending_faq}\nAnswer: {text}"
            pending_faq = ""
        else:
            content = f"{heading_path}\n{text}" if heading_path else text
        sections.append(Chunk(content, section_type, heading_path))
    return sections


# "12+", "$3M+", "70%+", "2,000+", "4.8/5": the number half of a stat counter.
_STAT_NUMBER = re.compile(r"^[$€£]?\s?\d[\d.,]*\s?[kmb]?%?\+?(/\d+)?$", re.I)
_NON_TEXT = {"svg", "img", "picture", "script", "style", "noscript"}
_SITE_SUFFIX = re.compile(r"\s+[|·•–—-]\s+[^|·•–—]{1,40}$")  # "Pricing | Acme" -> "Pricing"
MAX_STAT_LABEL_CHARS = 60
MAX_DEFINITION_CHARS = 200


def _fact(a: str, b: str) -> str:
    return f"{a} {b}" if _STAT_NUMBER.match(a) else f"{a}: {b}"


def _key_facts(body) -> list[str]:
    """Stat counters ("12+" / "Countries Served") and <dl> term/value pairs.

    _sections never sees these: each half is under MIN_BLOCK_CHARS or sits in a
    <span>/<dt>/<dd> it doesn't walk, so "how many countries / which region /
    how many properties" got "I don't have that information" on a site that
    states it (eval run 2026-11-19: 8 of 11 misses). Pairs are grouped by their
    container into one chunk, so a stat strip repeated on every page has
    identical content and clean_chunks stores it once."""
    groups: dict[int, list[str]] = {}
    for el in body.find_all(True):
        if el.name == "dl":  # plain <dl><dt/><dd/>…</dl>, no wrapper divs
            kids = [c for c in el.find_all(recursive=False) if c.name in ("dt", "dd")]
            for dt, dd in zip(kids[::2], kids[1::2], strict=False):
                a, b = collapse_ws(dt.get_text(" ")), collapse_ws(dd.get_text(" "))
                if dt.name == "dt" and dd.name == "dd" and a and b and len(b) <= MAX_DEFINITION_CHARS:
                    groups.setdefault(id(el), []).append(_fact(a, b))
            continue
        kids = [c for c in el.find_all(recursive=False) if c.name not in _NON_TEXT]
        if len(kids) != 2:
            continue
        a, b = (collapse_ws(k.get_text(" ")) for k in kids)
        if not (a and b):
            continue
        is_definition = {k.name for k in kids} == {"dt", "dd"} and len(a + b) <= MAX_DEFINITION_CHARS
        is_stat = _STAT_NUMBER.match(a) and len(b) <= MAX_STAT_LABEL_CHARS
        if is_definition or is_stat:
            groups.setdefault(id(el.parent), []).append(_fact(a, b))
    return ["Key facts: " + "; ".join(items) for items in groups.values()]


_HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
_SECTION_TAGS = {"p", "li", "td", "th"}
_CONTROLS = {"button", "select", "option", "textarea"}


def _loose_pieces(el) -> list[tuple[str, bool]]:
    """(text, is_heading) for everything under `el` that _sections doesn't index."""
    if isinstance(el, NavigableString):
        # exact type: Comment/Doctype are NavigableString subclasses
        text = collapse_ws(el) if type(el) is NavigableString else ""
        return [(text, False)] if text else []
    if not isinstance(el, Tag) or el.name in _NON_TEXT or el.name in _CONTROLS:
        return []
    if el.name in _HEADINGS:
        text = collapse_ws(el.get_text(" "))
        return [(text, True)] if text else []
    if el.name in _SECTION_TAGS and len(collapse_ws(el.get_text(" "))) >= MIN_BLOCK_CHARS:
        return []
    return [piece for child in el.children for piece in _loose_pieces(child)]


def _loose_text(body) -> list[str]:
    """Visible text outside the tags _sections walks: plain <div>/<span>/<blockquote>.

    Modern sites put facts there ("Duration" / "3 months", client quotes, job
    titles), and the bot said "I don't have that information" about half the
    misses on a site it was never tuned on (eval run 2026-12-17). Each chunk is the
    largest container that fits CHUNK_SIZE, so a label stays with its value and a
    quote with its author. Headings are kept as context, but only directly
    before loose text: a heading on its own says nothing."""
    out: list[str] = []

    def render(pieces: list[tuple[str, bool]]) -> str:
        if not pieces:
            return ""
        following = [*pieces[1:], ("", True)]
        return "\n".join(t for (t, head), (_, next_head) in zip(pieces, following, strict=True)
                         if not (head and next_head))

    def flush(pieces: list[tuple[str, bool]]) -> None:
        if sum(len(t) for t, head in pieces if not head) >= MIN_BLOCK_CHARS:
            out.append(render(pieces))

    def emit(el) -> None:
        pending: list[tuple[str, bool]] = []
        for child in getattr(el, "children", []):
            pieces = _loose_pieces(child)
            if not pieces:
                continue
            if len(render(pending + pieces)) <= CHUNK_SIZE:
                pending += pieces
                continue
            # a trailing heading belongs to the block that follows it
            heading = [pending.pop()] if pending and pending[-1][1] else []
            flush(pending)
            pending = []
            if len(render(heading + pieces)) <= CHUNK_SIZE:
                pending = heading + pieces
            elif isinstance(child, Tag):
                emit(child)
            else:
                out.extend(split_text(render(heading + pieces)))
        flush(pending)

    emit(body)
    return out


def _card_groups(body) -> list[str]:
    """Rows of 3+ sibling cards (one heading each) as one ordered list.

    _sections stores every card as its own chunk, so "steps" and "services" rows lose
    their order and their siblings: "What are the steps after I reach out?" was answered
    with another page's numbered list (eval a24, 2026-12-17)."""
    out: list[str] = []
    for el in body.find_all(True):
        cards = [c for c in el.find_all(recursive=False) if c.name not in _NON_TEXT and c.get_text(strip=True)]
        if len(cards) < 3 or any(c.name in _HEADINGS for c in cards):
            continue
        heads = [c.find_all(list(_HEADINGS)) for c in cards]
        if any(len(h) != 1 for h in heads):
            continue
        names = [collapse_ws(h[0].get_text(" ")) for h in heads]
        bodies = [" ".join(collapse_ws(p.get_text(" ")) for p in c.find_all("p")) for c in cards]
        intro = el.find_previous(list(_HEADINGS))
        top = [collapse_ws(intro.get_text(" "))] if intro else []
        full = "\n".join(top + [f"{i}. {n}: {b}" if b else f"{i}. {n}"
                                for i, (n, b) in enumerate(zip(names, bodies, strict=True), 1)])
        short = "\n".join(top + [f"{i}. {n}" for i, n in enumerate(names, 1)])
        text = full if len(full) <= CHUNK_SIZE else short
        if len(text) <= CHUNK_SIZE:
            out.append(text)
    return out


def parse_html(html: str) -> ParsedPage:
    soup = BeautifulSoup(html, "lxml")
    title = collapse_ws(soup.title.get_text()) if soup.title else ""
    description = ""
    if (meta := soup.find("meta", attrs={"name": "description"})) and meta.get("content"):
        description = str(meta["content"])
    lang = str(soup.html.get("lang", "unknown")) if soup.html else "unknown"

    body = soup.body or soup
    # Strip nav/header/footer/cookie chrome so the same menu isn't ingested per page.
    for el in body.select(CHROME_SELECTORS):
        el.decompose()
    text = collapse_ws(body.get_text(" "))

    sections = _sections(body)
    if sections:
        chunks = [Chunk(piece, s.section_type, s.heading_path) for s in sections for piece in split_text(s.content)]
        loose = _loose_text(body)
    else:
        chunks = [Chunk(piece, "body", "") for piece in split_text(text)]
        loose = []  # the whole page text is already in
    title = title or "Untitled"
    # "[Title]" puts the page's subject into the embedding ("Key facts: $3M+ raised" alone never
    # matched "How much did Degen Forest raise?"), while normalize_for_dedup strips bracketed
    # labels, so a stat strip shown on every page still hashes the same and is stored once.
    # The site name after the last separator is dropped: it is in every title, so "What does Acme
    # charge?" matched every labelled chunk on "Acme" and the real answer fell out of context.
    label = f"[{_SITE_SUFFIX.sub('', title)}]\n"
    chunks += [Chunk(label + fact, "facts", title) for fact in _key_facts(body)]
    chunks += [Chunk(label + text, "loose", title) for text in loose]
    chunks += [Chunk(label + text, "group", title) for text in _card_groups(body)]
    # Sites often state a fact only in the meta description ("We respond in under 5 minutes").
    if len(description) >= MIN_BLOCK_CHARS:
        chunks.append(Chunk(label + collapse_ws(description), "description", title))
    return ParsedPage(title=title, text=text, description=description, lang=lang, chunks=chunks)


def clean_chunks(chunks: list[Chunk], seen_hashes: set[str]) -> list[Chunk]:
    """Drop boilerplate and chunks already indexed in this run — BEFORE
    embedding, so we never pay to embed junk we would throw away."""
    out = []
    for c in chunks:
        if is_boilerplate(c.content):
            continue
        h = content_hash(c.content)
        if h in seen_hashes:
            continue
        seen_hashes.add(h)
        out.append(c)
    return out
