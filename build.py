"""Writes the site's twelve language pages and sitemap.xml from one template.

Run from this folder, after changing a text, the template or the pictures: `python build.py`; commit what it
wrote (GitHub Pages serves the files as they are). Standard library only.

- src/index.template.html: the page. `{{key}}` is a text of the language's file; `{{@name}}` is filled in here
  (the language row, the hreflang alternates, the picture box, the page's own address and language).
- src/text/<code>.txt: one language's texts, a line `key = value` each; inline HTML is allowed, and `{where}`, `{guide}`,
  `{features}`, `{calculator}`, `{ccv4}`, `{disclaimer}`, `{providers}`, `{roleplay}` and `{issues}` become their links. en.txt is the golden file: every
  other language is translated from it, and the build stops when a file lacks one of its keys or has one more.
- Writes index.html (English) and <code>/index.html for every other language, each page's links absolute
  ("/style.css"), so the pages work only served from the site's root (GitHub Pages, or `python -m http.server`).
- The picture box shows a slide only where screenshots/<name>.webp exists, in SLIDES' order; the first loads
  at once, the rest lazily. A new slide needs its picture, its name in SLIDES and a caption `slide_<name>`.
- A text whose heading and paragraph are both empty (`key =`) leaves its section out of that language's page.
- Every home page carries the Organization and the WebSite as structured data (JSON-LD); the hand-written articles
  (ARTICLES) get their Article stamped in here, roleplay-models.html its own from tools/roleplay_models.py.
- sitemap.xml gives each page the day it last changed (lastmod): today while the file differs from its last commit,
  else that commit's day. `python build.py sitemap` writes only the sitemap (the daily job, after renewing a page).
- Writes providers.html (English only) from src/providers.json, which cardwave-next's tools/provider_page.py
  writes from the app's own provider list: the online services in columns, the local servers apart.
- Writes card-writing-guide.html (English only) from src/card-writing-guide.html, the guide's body that cardwave-next's
  `tools/card_guide.py landing <this folder>` writes (run it after a guide edit, before publishing), in the site's
  head, header (with the articles' Discord and GitHub links) and footer, with its Article data; a missing fragment
  stops the build before any page is written.
- The other English-only pages (ccv4, calculator, disclaimer, where to find characters, all features) are not written here; their
  stylesheet link, and roleplay-models.html's, is renewed here (stamp_pages).
- style.css and the pictures are linked as `/<path>?v=<hash of the file>` (asset()): a browser holding an older copy
  (http.server and GitHub Pages let it keep one for hours) must not pair the old style with a new page, which
  showed every slide at once with bare buttons.
"""

import hashlib
import html
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = "https://cardwave.cc"
REPO = "https://github.com/elana-voss/cardwave"

# code (folder and text file), hreflang and html lang, og:locale, the language's own name; the row's order.
LANGS = [
    ("en", "en", "en_US", "English"),
    ("de", "de", "de_DE", "Deutsch"),
    ("ru", "ru", "ru_RU", "Русский"),
    ("pt-br", "pt-BR", "pt_BR", "Português (Brasil)"),
    ("es", "es", "es_ES", "Español"),
    ("ja", "ja", "ja_JP", "日本語"),
    ("zh-cn", "zh-CN", "zh_CN", "简体中文"),
    ("zh-tw", "zh-TW", "zh_TW", "繁體中文"),
    ("ko", "ko", "ko_KR", "한국어"),
    ("hi", "hi", "hi_IN", "हिन्दी"),
    ("vi", "vi", "vi_VN", "Tiếng Việt"),
    ("id", "id", "id_ID", "Bahasa Indonesia"),
]

# The English-only pages in the sitemap: page, how often it changes, priority.
OTHER_PAGES = [
    ("providers.html", "monthly", "0.7"),
    ("roleplay-models.html", "daily", "0.7"),
    ("ccv4.html", "monthly", "0.7"),
    ("where-to-find-characters.html", "monthly", "0.7"),
    ("card-writing-guide.html", "monthly", "0.7"),
    ("all-features.html", "monthly", "0.7"),
    ("chat-turn-budget-calculator.html", "monthly", "0.7"),
    ("disclaimer.html", "yearly", "0.3"),
]

SLIDES = ["chat", "library", "card", "companion", "lorebook", "chat-dark", "chat-outrun", "chat-retrowave", "chat-neonwave-light"]

LINKS = {
    "where": "/where-to-find-characters.html",
    "guide": "/card-writing-guide.html",
    "features": "/all-features.html",
    "calculator": "/chat-turn-budget-calculator.html",
    "ccv4": "/ccv4.html",
    "disclaimer": "/disclaimer.html",
    "providers": "/providers.html",
    "roleplay": "/roleplay-models.html",
    "issues": REPO + "/issues",
}

# The publisher of every page, as structured data names it.
ORGANIZATION = {"@type": "Organization", "@id": SITE + "/#organization", "name": "Cardwave", "url": SITE + "/",
                "logo": SITE + "/logo_icon.png", "sameAs": [REPO, "https://discord.gg/C62KZVg6J"]}

# The hand-written articles and the day each was first published.
ARTICLES = {"ccv4.html": "2026-07-11", "where-to-find-characters.html": "2026-07-01",
            "card-writing-guide.html": "2026-12-11"}

ARROW = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="{}" /></svg>'
LEFT, RIGHT = "M15 5l-7 7 7 7", "M9 5l7 7-7 7"

# The picture box's behaviour: arrows, arrow keys and dots move by one slide; a swipe scrolls (CSS snaps it);
# the dots and the caption follow the scroll. Smooth only where the reader has not asked for less motion.
SCRIPT = """  <script>
    (function () {
      var box = document.querySelector(".shots"); if (!box) return;
      var track = box.querySelector(".shots-track"), slides = track.children;
      var dots = box.querySelectorAll(".shots-dots button"), caption = box.querySelector(".shots-caption");
      var still = window.matchMedia("(prefers-reduced-motion: reduce)");
      function at() { return Math.round(track.scrollLeft / track.clientWidth); }
      function go(i) {
        i = (i + slides.length) % slides.length;
        track.scrollTo({ left: i * track.clientWidth, behavior: still.matches ? "auto" : "smooth" });
      }
      function show() {
        var i = at();
        dots.forEach(function (d, j) { d.setAttribute("aria-current", j === i ? "true" : "false"); });
        caption.textContent = slides[i].alt;
      }
      box.querySelector(".shots-prev").onclick = function () { go(at() - 1); };
      box.querySelector(".shots-next").onclick = function () { go(at() + 1); };
      dots.forEach(function (d, j) { d.onclick = function () { go(j); }; });
      track.addEventListener("keydown", function (e) {
        if (e.key === "ArrowLeft" || e.key === "ArrowRight") { e.preventDefault(); go(at() + (e.key === "ArrowLeft" ? -1 : 1)); }
      });
      track.addEventListener("scroll", show, { passive: true });
    })();
  </script>"""


def asset(name):
    """The address of a file of the site with its content's hash, so a changed file is never taken from a cache.
    Line ends count as "\n": Windows checks text out with "\r\n", GitHub (and so the site) with "\n", and both must
    stamp the same hash. Pictures are hashed as they are."""
    data = (ROOT / name).read_bytes()
    if name.endswith((".css", ".js")):
        data = data.replace(b"\r\n", b"\n")
    digest = hashlib.sha256(data).hexdigest()[:10]
    return f"/{name}?v={digest}"


STYLE_LINK = re.compile(r'<link\s+rel="stylesheet"\s+href="/?style\.css(\?v=\w+)?"\s*/>')  # an editor may wrap it
STAMPED = ["ccv4.html", "chat-turn-budget-calculator.html", "disclaimer.html", "where-to-find-characters.html",
           "roleplay-models.html", "all-features.html"]


def json_ld(data):
    """Structured data for search engines, as one block for a page's head."""
    text = json.dumps({"@context": "https://schema.org", **data}, ensure_ascii=False).replace("</", "<\\/")
    return f'  <script type="application/ld+json">{text}</script>'


def article(name, headline, description, published, modified=None):
    """The structured data of an article of the site: what it is, when it appeared (and changed), who publishes it."""
    data = {"@type": "Article", "headline": headline, "description": description, "url": f"{SITE}/{name}",
            "mainEntityOfPage": f"{SITE}/{name}", "image": SITE + "/landing_desktop.jpg", "datePublished": published}
    if modified:
        data["dateModified"] = modified
    return json_ld({**data, "author": ORGANIZATION, "publisher": ORGANIZATION})


def article_schema(name):
    """A hand-written article's structured data, from its own title and description."""
    text = (ROOT / name).read_text(encoding="utf-8")
    title = re.search(r"<title>(.*?)</title>", text, re.S).group(1)
    description = re.search(r'<meta name="description"\s+content="(.*?)"', text, re.S).group(1)
    return article(name, html.unescape(title), html.unescape(" ".join(description.split())), ARTICLES[name])


LD_BLOCK = re.compile(r'[ \t]*<script\s+type="application/ld\+json">.*?</script>\r?\n', re.S)  # an editor may wrap it


def stamp_pages():
    """The pages not written here link the current style.css; the hand-written articles carry their structured data."""
    link = f'<link rel="stylesheet" href="{asset("style.css")}" />'
    for name in STAMPED:
        path = ROOT / name
        text = path.read_text(encoding="utf-8")
        new, count = STYLE_LINK.subn(link, text)
        if count != 1:
            sys.exit(f"{name}: expected one stylesheet link, found {count}")
        if name in ARTICLES:
            new = LD_BLOCK.sub("", new).replace("</head>", article_schema(name) + "\n</head>", 1)
        if new != text:
            path.write_bytes(new.encode("utf-8"))


def read_texts(code):
    """The texts of one language, as written in its file."""
    texts = {}
    for number, line in enumerate((ROOT / "src" / "text" / f"{code}.txt").read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        key, sep, value = line.partition(" =")
        if not sep:
            sys.exit(f"src/text/{code}.txt:{number}: not `key = value`")
        texts[key.strip()] = value.strip()
    return texts


def check_keys(all_texts):
    """Every language has exactly English's keys."""
    golden = set(all_texts["en"])
    wrong = []
    for code, texts in all_texts.items():
        missing, extra = golden - set(texts), set(texts) - golden
        if missing or extra:
            wrong.append(f"{code}: missing {sorted(missing)}, not in English {sorted(extra)}")
    if wrong:
        sys.exit("src/text: keys differ from en.txt\n" + "\n".join(wrong))


def page_url(code):
    return "/" if code == "en" else f"/{code}/"


def alternates():
    lines = [f'  <link rel="alternate" hreflang="{hl}" href="{SITE}{page_url(code)}" />' for code, hl, _, _ in LANGS]
    lines.append(f'  <link rel="alternate" hreflang="x-default" href="{SITE}/" />')
    return "\n".join(lines)


def lang_row(current):
    items = []
    for code, hl, _, name in LANGS:
        if code == current:
            items.append(f'    <span lang="{hl}" aria-current="page">{name}</span>')
        else:
            items.append(f'    <a lang="{hl}" href="{page_url(code)}">{name}</a>')
    return " ·\n".join(items)


def shots(texts):
    """The picture box, of the slides whose picture exists; empty without any."""
    names = [name for name in SLIDES if (ROOT / "screenshots" / f"{name}.webp").exists()]
    if not names:
        return ""
    key = lambda name: "slide_" + name.replace("-", "_")
    imgs = []
    for i, name in enumerate(names):
        alt = html.escape(texts[key(name)], quote=True)
        lazy = "" if i == 0 else ' loading="lazy"'
        imgs.append(f'        <img src="{asset(f"screenshots/{name}.webp")}" width="1440" height="900" alt="{alt}"{lazy} />')
    dots = []
    for i, _ in enumerate(names):
        label = html.escape(texts["shot_dot"].replace("{n}", str(i + 1)), quote=True)
        dots.append(f'      <button type="button" aria-label="{label}" aria-current="{"true" if i == 0 else "false"}"></button>')
    single = " single" if len(names) == 1 else ""
    return "\n".join([
        f'  <figure class="shots{single}" aria-label="{html.escape(texts["shots_label"], quote=True)}">',
        '    <div class="shots-box">',
        '      <div class="shots-track" tabindex="0">',
        *imgs,
        '      </div>',
        f'      <button type="button" class="shots-prev" aria-label="{html.escape(texts["shot_prev"], quote=True)}">{ARROW.format(LEFT)}</button>',
        f'      <button type="button" class="shots-next" aria-label="{html.escape(texts["shot_next"], quote=True)}">{ARROW.format(RIGHT)}</button>',
        '    </div>',
        '    <div class="shots-dots">',
        *dots,
        '    </div>',
        f'    <figcaption class="shots-caption">{html.escape(texts[key(names[0])])}</figcaption>',
        '  </figure>',
        SCRIPT,
    ])


def render(template, code, hl, locale, texts):
    own = {
        "@lang": hl, "@url": SITE + page_url(code), "@locale": locale, "@home": page_url(code),
        "@alternates": alternates(), "@langs": lang_row(code), "@shots": shots(texts),
        "@style": asset("style.css"),
        "@schema": json_ld({"@graph": [ORGANIZATION, {"@type": "WebSite", "@id": SITE + "/#website", "name": "Cardwave",
                                                      "url": SITE + "/", "publisher": {"@id": ORGANIZATION["@id"]}}]}),
    }

    def fill(match):
        key = match.group(1)
        if key in own:
            return own[key]
        if key not in texts:
            sys.exit(f"src/index.template.html: no text `{key}` in en.txt")
        return re.sub(r"\{(\w+)\}", lambda m: LINKS.get(m.group(1), m.group(0)), texts[key])

    out = re.sub(r"\{\{(@?\w+)\}\}", fill, template)
    if "{{" in out:
        sys.exit("src/index.template.html: a placeholder was left unfilled")
    return out.replace("  <h2></h2>\n  <p></p>\n\n", "")


# The head and header, and the footer, of the pages written here but the home pages; `schema` (with its line end),
# and `social` (the header's Discord and GitHub links, SOCIAL, the guide's page only) may be empty.
PAGE_HEAD = """<!doctype html>
<html lang="en">

<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title}</title>
  <meta name="description" content="{description}" />
  <link rel="canonical" href="{url}" />
  <meta property="og:type" content="website" />
  <meta property="og:site_name" content="Cardwave" />
  <meta property="og:url" content="{url}" />
  <meta property="og:title" content="{title}" />
  <meta property="og:description" content="{description}" />
  <meta property="og:image" content="https://cardwave.cc/landing_desktop.jpg" />
  <meta property="og:image:width" content="1440" />
  <meta property="og:image:height" content="900" />
  <meta property="og:locale" content="en_US" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{title}" />
  <meta name="twitter:description" content="{description}" />
  <meta name="twitter:image" content="https://cardwave.cc/landing_desktop.jpg" />
  <link rel="icon" href="/logo_icon.png" />
  <link rel="preload" href="/fonts/geist-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin />
  <link rel="stylesheet" href="{style}" />
  <script src="https://analytics.ahrefs.com/analytics.js" data-key="Vyii1vivGp5eoVeTLVRAwA" async></script>
{schema}</head>

<body>

  <header>
    <h1><a href="/"><img src="/logo_icon.png" alt="" /> Cardwave</a></h1>
{social}  </header>
"""
# The article pages' Discord and GitHub links (as where-to-find-characters.html's), for PAGE_HEAD's `social`.
SOCIAL = '''    <span class="social">
      <a class="gh" href="https://discord.gg/C62KZVg6J" target="_blank" rel="noopener noreferrer" aria-label="Discord">
        <svg width="28" height="28" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
          <path
            d="M20.317 4.37a19.79 19.79 0 0 0-4.885-1.515.074.074 0 0 0-.079.037c-.211.375-.445.865-.608 1.25a18.27 18.27 0 0 0-5.487 0 12.64 12.64 0 0 0-.617-1.25.077.077 0 0 0-.079-.037A19.74 19.74 0 0 0 3.677 4.37a.07.07 0 0 0-.032.028C.533 9.046-.32 13.58.099 18.058a.082.082 0 0 0 .031.056 19.9 19.9 0 0 0 5.993 3.03.078.078 0 0 0 .084-.028c.462-.63.873-1.295 1.226-1.994a.076.076 0 0 0-.042-.106 13.1 13.1 0 0 1-1.872-.892.077.077 0 0 1-.008-.128c.126-.094.252-.192.372-.291a.074.074 0 0 1 .078-.01c3.928 1.793 8.18 1.793 12.062 0a.074.074 0 0 1 .078.009c.12.099.246.198.373.292a.077.077 0 0 1-.006.128 12.3 12.3 0 0 1-1.873.891.077.077 0 0 0-.041.107c.36.698.772 1.363 1.225 1.993a.076.076 0 0 0 .084.028 19.84 19.84 0 0 0 6.002-3.03.077.077 0 0 0 .032-.054c.5-5.177-.838-9.674-3.549-13.66a.061.061 0 0 0-.031-.029ZM8.02 15.331c-1.183 0-2.157-1.086-2.157-2.419 0-1.333.956-2.419 2.157-2.419 1.21 0 2.176 1.095 2.157 2.42 0 1.332-.956 2.418-2.157 2.418Zm7.975 0c-1.183 0-2.157-1.086-2.157-2.419 0-1.333.955-2.419 2.157-2.419 1.21 0 2.176 1.095 2.157 2.42 0 1.332-.946 2.418-2.157 2.418Z" />
        </svg>
      </a>
      <a class="gh" href="https://github.com/elana-voss/cardwave" target="_blank" rel="noopener noreferrer"
        aria-label="GitHub">
        <svg width="28" height="28" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true">
          <path
            d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z" />
        </svg>
      </a>
    </span>
'''
PAGE_FOOT = '  <hr />\n  <footer>Cardwave © 2026. <a href="/">Home</a></footer>\n\n</body>\n\n</html>\n'


def providers_page():
    """providers.html: every online provider the app knows by its key, linked to its site; the local servers apart."""
    data = json.loads((ROOT / "src" / "providers.json").read_text(encoding="utf-8"))
    online = sorted((p for p in data if not p["local"]), key=lambda p: p["name"].casefold())
    local = sorted((p for p in data if p["local"]), key=lambda p: p["name"].casefold())

    def item(p):
        name = html.escape(p["name"])
        if not p["url"]:
            return f"    <li>{name}</li>"
        url = html.escape(p["url"], quote=True)
        return f'    <li><a href="{url}" target="_blank" rel="noopener noreferrer">{name}</a></li>'

    title = "AI providers Cardwave supports"
    description = (f"The {len(online)} AI services Cardwave knows by their API key, from OpenAI, Anthropic and Google "
                   "to OpenRouter, and the local servers it works with.")
    return "\n".join([
        PAGE_HEAD.format(title=title, description=description, url=SITE + "/providers.html",
                         style=asset("style.css"), schema="", social=""),
        f'  <p class="page-title"><strong>{title}</strong></p>',
        f"  <p>Paste an API key from any of these {len(online)} services and Cardwave knows whose it is. "
        "Any other OpenAI-compatible server works too, by its address.</p>",
        '  <ul class="providers">',
        *[item(p) for p in online],
        "  </ul>",
        "",
        "  <h2>On your own computer</h2>",
        "  <p>Cardwave runs GGUF models itself, and it also works with these local servers.</p>",
        '  <ul class="providers">',
        *[item(p) for p in local],
        "  </ul>",
        "",
        PAGE_FOOT,
    ])


GUIDE = "card-writing-guide.html"


def guide_page():
    """card-writing-guide.html: the fragment cardwave-next's guide tool writes into src/, in the site's head, header
    and footer."""
    source = ROOT / "src" / GUIDE
    if not source.is_file():
        sys.exit(f"src/{GUIDE}: missing; the guide's tool writes it (card_guide.py landing)")
    title = "How to write a character card"
    description = ("How to write a character card for AI roleplay: its fields, the character's voice, the first "
                   "message, examples and length, rule by rule.")
    schema = article(GUIDE, title, description, ARTICLES[GUIDE]) + "\n"
    head = PAGE_HEAD.format(title=title, description=description, url=f"{SITE}/{GUIDE}", style=asset("style.css"),
                            schema=schema, social=SOCIAL)
    body = source.read_text(encoding="utf-8")  # text mode reads a Windows checkout's line ends as "\n"
    return f"{head}\n{body}\n{PAGE_FOOT}"


def lastmod(name):
    """The day a page last changed: today while it differs from its last commit, else that commit's day."""
    def git(*args):
        return subprocess.run(["git", *args, "--", name], cwd=ROOT, capture_output=True, text=True,
                              check=True).stdout.strip()
    return date.today().isoformat() if git("status", "--porcelain") else git("log", "-1", "--format=%cs")


def sitemap():
    pages = [(page_url(code), "index.html" if code == "en" else f"{code}/index.html", "monthly",
              "1.0" if code == "en" else "0.8") for code, _, _, _ in LANGS]
    pages += [("/" + page, page, freq, priority) for page, freq, priority in OTHER_PAGES]
    urls = [f"  <url>\n    <loc>{SITE}{url}</loc>\n    <lastmod>{lastmod(name)}</lastmod>\n"
            f"    <changefreq>{freq}</changefreq>\n    <priority>{priority}</priority>\n  </url>"
            for url, name, freq, priority in pages]
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n")


def main():
    if sys.argv[1:] == ["sitemap"]:
        (ROOT / "sitemap.xml").write_text(sitemap(), encoding="utf-8", newline="\n")
        return
    guide = guide_page()  # first: a missing fragment stops the build before any page is written
    template = (ROOT / "src" / "index.template.html").read_text(encoding="utf-8")
    all_texts = {code: read_texts(code) for code, _, _, _ in LANGS}
    check_keys(all_texts)
    for code, hl, locale, _ in LANGS:
        target = ROOT / "index.html" if code == "en" else ROOT / code / "index.html"
        target.parent.mkdir(exist_ok=True)
        target.write_text(render(template, code, hl, locale, all_texts[code]), encoding="utf-8", newline="\n")
    (ROOT / "providers.html").write_text(providers_page(), encoding="utf-8", newline="\n")
    (ROOT / GUIDE).write_text(guide, encoding="utf-8", newline="\n")
    (ROOT / "sitemap.xml").write_text(sitemap(), encoding="utf-8", newline="\n")
    stamp_pages()
    print(f"wrote {len(LANGS)} pages, providers.html, {GUIDE} and sitemap.xml")


if __name__ == "__main__":
    main()
