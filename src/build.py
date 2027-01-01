#!/usr/bin/env python3
"""Build ghostlight.cold.fyi - The Ghost Light, a cited guide to theater superstition, stage fires and backstage safety.

    python3 build.py            # writes the site to OUT
    STRICT=1 python3 build.py   # also fails on [[GAP:]] markers or unknown footnote keys

Inputs (R = the report folder):
  R/parts/NN-slug.md     one section each, starting "## Title"; footnotes as [^key]
  R/frag/*-sources.tsv   key <TAB> Publisher: Title <TAB> URL
  R/frag/*-glossary.json, *-timeline.json, *-faq.json, *-resources.json
  R/frag/*-superstitions.json, *-fires.json, *-ghosts.json (see DATASETS for fields)
  R/quiz.json, R/seo.json, R/gaps.json, R/corrections.json (optional)
Outputs: hub, one page per section, /all/, /superstitions/, /stage-fires/, /theater-ghosts/, /about/, /timeline/, /glossary/, /sources/, /corrections/, 404,
sitemap.xml, robots.txt, llms.txt, CNAME, favicon, and JSON copies of every dataset (AX).
"""
import glob, html, json, math, os, re, sys, datetime
import markdown
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meta_pixel  # noqa: E402
import about_note  # noqa: E402
META_PIXEL = "2368576097306858"  # cold.fyi Deep Dives pixel; footer note links thirdpolararch.com/privacy

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.environ.get("GHOSTLIGHT_REPORT", "src/content")
OUT = os.environ.get("GHOSTLIGHT_OUT", ".")
DOMAIN = "ghostlight.cold.fyi"
SITE = f"https://{DOMAIN}"
NAME = "The Ghost Light"
NO = 41
PUBLISHED = "2026-12-24"
STRICT = os.environ.get("STRICT") == "1"
E = lambda s: html.escape(str(s), quote=True)


def J(p, default=None):
    p = os.path.join(R, p)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default


# ------------------------------------------------------------ sources
src, clash = {}, []
for f in sorted(glob.glob(f"{R}/frag/*-sources.tsv")):
    for ln in open(f, encoding="utf-8"):
        parts = ln.rstrip("\n").split("\t")
        if len(parts) < 3 or not parts[0].strip():
            continue
        k, t, u = parts[0].strip(), parts[1].strip(), parts[2].strip()
        if k in src and src[k][1] != u:
            clash.append(k)
        src.setdefault(k, (t, u))


def jl(pattern):
    out = []
    for f in sorted(glob.glob(f"{R}/frag/{pattern}")):
        try:
            out += json.load(open(f, encoding="utf-8"))
        except Exception as ex:
            sys.exit(f"bad json {f}: {ex}")
    return out


glossary = sorted({g["term"].lower(): g for g in jl("*-glossary.json")}.values(), key=lambda g: g["term"].lower())
timeline = sorted(jl("*-timeline.json"), key=lambda t: str(t.get("date", "")))
resources = jl("*-resources.json")
DATASETS = [
    {"key": "superstitions", "glob": "*-superstitions.json", "slug": "superstitions", "title": "Theater superstitions around the world, and which ones hold up",
     "desc": "{n} things performers say, do, wear or refuse, each with where it comes from and how good the evidence is.",
     "kick": "Before you go on", "head": "{n} superstitions", "note": "Documented means the custom is on record, not that it works.", "chip": "verdict",
     "name": "name", "sub": ["kind", "year"], "cols": [("Evidence", "verdict"), ("Where", "where"), ("Notes", "detail")], "ph": "Whistling, Italy, green...", "more": ("rules", "the chapter on what you never do")},
    {"key": "fires", "glob": "*-fires.json", "slug": "stage-fires", "title": "Theater and nightclub fires, 1613 to now",
     "desc": "{n} documented fires in theaters, cinemas, circuses and clubs, with the cause and the count where a source gives one.",
     "kick": "The record", "head": "{n} fires", "note": "Counts differ between sources. A blank means the source gave none.", "chip": "kind",
     "name": "name", "sub": ["year", "place"], "cols": [("Cause", "kind"), ("Deaths", "deaths"), ("Notes", "detail")], "ph": "Vienna, gas, 1903...", "more": ("fires", "the chapter on why theaters burned")},
    {"key": "ghosts", "glob": "*-ghosts.json", "slug": "theater-ghosts", "title": "Haunted theaters and who is said to haunt them",
     "desc": "{n} theater ghosts, sorted by whether the person ever existed.",
     "kick": "House seats", "head": "{n} ghosts", "note": "Real person means the person is on record. The haunting is still a story.", "chip": "kind",
     "name": "name", "sub": ["venue", "place"], "cols": [("Who", "kind"), ("Year", "year"), ("Notes", "detail")], "ph": "Broadway, Melbourne, Olive...", "more": ("ghosts", "the chapter on haunted theaters")},
]
LABELS = {"superstitions": "superstitions", "fires": "fires", "ghosts": "ghosts"}
for d in DATASETS:
    d["rows"] = jl(d["glob"])
PARTS = {}
for d in DATASETS:
    d["rows"] = jl(d["glob"])
    _yk = "year"
    d["rows"] = [{k: v for k, v in r.items() if str(v).strip().lower() != "not stated"} for r in d["rows"]]
    d["rows"] = sorted(d["rows"], key=lambda r: str(r.get(_yk) or "9999"))
quiz = J("quiz.json", [])
seo = J("seo.json", {})
gaps = J("gaps.json", [])
corrections = J("corrections.json", [])

# ------------------------------------------------------------ parts
parts = sorted(glob.glob(f"{R}/parts/*.md"))
lede_md = open(parts[0], encoding="utf-8").read()
sections = []
for p in parts[1:]:
    md = open(p, encoding="utf-8").read()
    md = re.sub(r"^\[\[DIAGRAM-IDEA:.*?\]\]\s*$", "", md, flags=re.M)
    md = re.sub(r"^\[\^[^\]]+\]:.*$", "", md, flags=re.M)
    m = re.match(r"\s*##\s+(.+)", md)
    if not m:
        sys.exit(f"{p}: must start with '## Title'")
    slug = re.sub(r"^\d+-", "", os.path.basename(p)[:-3])
    sections.append({"slug": slug, "title": m.group(1).strip(), "md": md[m.end():].strip(), "file": os.path.basename(p)})
SLUGS = [s["slug"] for s in sections]
faq_by_slug = {}
for f in sorted(glob.glob(f"{R}/frag/*-faq.json")):
    for x in json.load(open(f, encoding="utf-8")):
        if x.get("section"):
            faq_by_slug.setdefault(x["section"], []).append(x)

# ------------------------------------------------------------ footnotes: numbered globally by first use
order, missing = {}, set()


def num(k):
    if k not in src:
        missing.add(k)
        return None
    u = src[k][1]
    if u not in order:
        order[u] = (len(order) + 1, k)
    return order[u][0]


def footnotes(md, page_refs):
    def rep(m):
        n = num(m.group(1))
        if n is None:
            return ""
        page_refs.add(n)
        return f'<sup class="fn"><a href="#src-{n}" data-n="{n}">{n}</a></sup>'
    return re.sub(r"\[\^([A-Za-z0-9_.:-]+)\]", rep, md)


MDX = markdown.Markdown(extensions=["tables", "sane_lists", "attr_list"])


def mdhtml(s):
    MDX.reset()
    return MDX.convert(s)


def heading_ids(h):
    used = set()

    def rep(m):
        lvl, txt = m.group(1), m.group(2)
        base = re.sub(r"[^a-z0-9]+", "-", re.sub(r"<[^>]+>", "", txt).lower()).strip("-")[:70] or "h"
        sid, i = base, 2
        while sid in used:
            sid, i = f"{base}-{i}", i + 1
        used.add(sid)
        return f'<h{lvl} id="{sid}">{txt}<a class="anchor" href="#{sid}" aria-label="Link to this">#</a></h{lvl}>'
    return re.sub(r"<h([34])>(.*?)</h\1>", rep, h)


SHORT_RE = re.compile(r"^\*\*The short version:\*\*\s*(.+?)\n\n", re.S)

# ------------------------------------------------------------ modules
def mod(kicker, title, intro, inner, id_=""):
    return (f'<section class="mod"{f" id={chr(34)}{id_}{chr(34)}" if id_ else ""}><div class="mod-head"><p class="kick">{E(kicker)}</p><h3>{E(title)}</h3>'
            f'{f"<p>{E(intro)}</p>" if intro else ""}</div>{inner}</section>')


def js_json(o):
    return json.dumps(o, ensure_ascii=False).replace("</", "<\\/")


def srcu(u):
    return f' <a class="s" href="{E(u)}" rel="noopener" target="_blank">source</a>' if u else ""


def _tbl(id_, cols, rows, search, placeholder, chip_attr=None, chip_vals=None):
    chips = ""
    if chip_vals:
        chips = ('<div class="chips" role="group" aria-label="Filter"><button type="button" data-k="" aria-pressed="true">All</button>'
                 + "".join(f'<button type="button" data-k="{E(v)}" aria-pressed="false">{E(v)}</button>' for v in chip_vals) + "</div>")
    return (f'<div class="tools"><label class="sr" for="{id_}-q">Search</label><input id="{id_}-q" type="search" placeholder="{E(placeholder)}" autocomplete="off">{chips}<span class="cnt" id="{id_}-cnt"></span></div>'
            f'<div class="tbl"><table class="dc"><thead><tr>' + "".join(f"<th>{E(c)}</th>" for c in cols) + f'</tr></thead><tbody id="{id_}-list">{rows}</tbody></table></div>')


def m_dataset(d):
    rows = d["rows"]
    if not rows:
        return ""
    chips = []
    if d["chip"]:
        for r in rows:
            v = r.get(d["chip"])
            if v and v not in chips:
                chips.append(v)
    def cell(v):
        v = str(v or "")
        if v.startswith("http"):
            host = re.sub(r"^https?://(www\.)?", "", v).split("/")[0]
            return f'<a href="{E(v)}" rel="noopener">{E(host)}</a>'
        return E(v)
    def status(v):
        c = re.sub(r"[^a-z]", "", str(v).lower().split(" ")[0])
        return f'<span class="st {c}">{E(v)}</span>' if v else ""
    body = ""
    for r in rows:
        srch = " ".join(str(r.get(k, "")) for k in [d["name"]] + d["sub"] + [c for _, c in d["cols"]]).lower()
        sub = " · ".join(E(r[k]) for k in d["sub"] if r.get(k))
        cells = "".join(f'<td data-l="{E(d["cols"][i][0])}">{status(r.get(c, "")) if c in ("status", "kind", "verdict") else cell(r.get(c, ""))}{srcu(r.get("source_url")) if i == len(d["cols"]) - 1 else ""}</td>' for i, (_, c) in enumerate(d["cols"]))
        body += f'<tr data-k="{E(r.get(d["chip"], "")) if d["chip"] else ""}" data-s="{E(srch)}"><td class="nm">{E(r.get(d["name"], ""))}' + (f'<br><span class="ex">{sub}</span>{srcu(r.get("origin_url")).replace(">source<", ">origin<")}' if sub else "") + f"</td>{cells}</tr>"
    head_cols = [d["head"].split(" ", 1)[1].capitalize().split(" ")[0]] if False else [""]
    first = {"superstitions": "Superstition", "fires": "Fire", "ghosts": "Ghost"}[d["key"]]
    return mod(d["kick"], d["head"].format(n=len(rows)), d["note"], _tbl(d["key"][:2], [first] + [h for h, _ in d["cols"]], body, True, d["ph"], "k" if chips else None, chips), d["key"])


def m_timeline():
    eras = []
    for t in timeline:
        if t.get("era") and t["era"] not in eras:
            eras.append(t["era"])
    items = "".join(f'<li data-era="{E(t.get("era", ""))}"><span class="d">{E(t["date"])}</span><b>{E(t["label"])}</b> {E(t.get("detail", ""))}{srcu(t.get("source_url"))}</li>' for t in timeline)
    seg = '<div class="chips" role="group" aria-label="Era"><button type="button" data-era="" aria-pressed="true">All</button>' + "".join(f'<button type="button" data-era="{E(x)}" aria-pressed="false">{E(x)}</button>' for x in eras) + "</div>"
    return mod("Timeline", f"{len(timeline)} dates", "", seg + f'<ol class="tl" id="tl-list">{items}</ol>', "timeline")


def m_glossary():
    items = "".join(f'<li id="term-{E(re.sub(r"[^a-z0-9]+", "-", g["term"].lower()).strip("-"))}" data-s="{E((g["term"] + " " + g.get("definition", "")).lower())}"><dfn>{E(g["term"])}</dfn> {E(g.get("definition", ""))}'
                    + (f' <a class="s" href="/{E(g["section"])}/">read more</a>' if g.get("section") in SLUGS else "") + "</li>" for g in glossary)
    return mod("Glossary", f"{len(glossary)} terms of art", "", f'<div class="tools"><label class="sr" for="gl-q">Search the glossary</label><input id="gl-q" type="search" placeholder="Batten, tag, the iron..." autocomplete="off"></div><ul class="gl" id="gl-list">{items}</ul>', "glossary")


def m_resources():
    items = "".join(f'<li><a href="{E(r["url"])}" rel="noopener" target="_blank">{E(r["title"])}</a> - {E(r.get("why", ""))}</li>' for r in resources)
    return mod("Further", "Where to go next", "", f'<ul class="res">{items}</ul>', "resources")


def m_quiz():
    if not quiz:
        return ""
    return mod("Test yourself", f"{len(quiz)} questions", "", f'<div id="quiz"></div><script type="application/json" id="quiz-data">{js_json(quiz)}</script>', "quiz")


def m_gaps():
    items = "".join(f"<li>{E(g)}</li>" for g in gaps) or "<li>None listed.</li>"
    return mod("Still unconfirmed", f"{len(gaps)} open questions", "Know the answer? hello@thirdpolararch.com", f"<ul>{items}</ul>", "gaps")


MODULES = {**{d["key"]: (lambda d=d: m_dataset(d)) for d in DATASETS}, "timeline": m_timeline, "glossary": m_glossary, "resources": m_resources, "quiz": m_quiz, "gaps": m_gaps}


def modules(h):
    def rep(m):
        k = m.group(1).strip().lower()
        if k not in MODULES:
            sys.exit(f"unknown module {k}")
        return MODULES[k]()
    h = re.sub(r"<p>\[\[MODULE:([A-Za-z]+)\]\]</p>", rep, h)
    return re.sub(r"\[\[MODULE:([A-Za-z]+)\]\]", rep, h)


# ------------------------------------------------------------ render sections
gap_left = []
for s in sections:
    refs = set()
    md = s["md"]
    m = SHORT_RE.match(md + "\n\n")
    s["short"] = re.sub(r"\[\^[^\]]+\]", "", m.group(1)).strip() if m else ""
    for g in re.findall(r"\[\[GAP:(.*?)\]\]", md):
        gap_left.append((s["slug"], g))
    md = re.sub(r"^\[\[GAP:.*?\]\]\s*$", "", md, flags=re.M)
    md = footnotes(md, refs)
    h = mdhtml(md)
    h = h.replace("<p><strong>The short version:</strong>", '<p class="short"><strong>The short version:</strong>', 1)
    h = heading_ids(h)
    h = modules(h)
    s["html"], s["refs"] = h, sorted(refs)
    s["words"] = len(re.sub(r"<[^>]+>", " ", h).split())
    s["mins"] = max(1, round(s["words"] / 230))
    s["h3"] = re.findall(r'<h3 id="([^"]+)">(.*?)<a class="anchor"', h)
lede_refs = set()
lede_md = footnotes(re.sub(r"^#\s+.*\n", "", lede_md, count=1), lede_refs)
lede_html = modules(mdhtml(lede_md))
home_lede = lede_html.replace('href="#src-', 'href="/sources/#src-')  # the front page has no source list of its own
if missing:
    msg = "unknown footnote keys: " + ", ".join(sorted(missing))
    if STRICT:
        sys.exit(msg)
    print("WARN", msg)
if gap_left and STRICT:
    sys.exit("GAP markers left: " + "; ".join(f"{a}: {b}" for a, b in gap_left))
nsrc = {n: (k, src[k]) for u, (n, k) in order.items()}
WORDS = sum(s["words"] for s in sections) + len(re.sub(r"<[^>]+>", " ", lede_html).split())

# ------------------------------------------------------------ shell
CSS = open(os.path.join(HERE, "style.css"), encoding="utf-8").read()
JS = open(os.path.join(HERE, "app.js"), encoding="utf-8").read()
FONTS = [('Big Shoulders Stencil', 900, 'normal', 'big-shoulders-stencil-display-latin-900-normal'), ('Courier Prime', 400, 'normal', 'courier-prime-latin-400-normal'), ('Courier Prime', 700, 'normal', 'courier-prime-latin-700-normal'), ('Libre Caslon Text', 400, 'normal', 'libre-caslon-text-latin-400-normal'), ('Libre Caslon Text', 400, 'italic', 'libre-caslon-text-latin-400-italic'), ('Libre Caslon Text', 700, 'normal', 'libre-caslon-text-latin-700-normal')]
FONT_CSS = "".join(f"@font-face{{font-family:'{f}';font-style:{st};font-weight:{w};font-display:swap;src:url(/fonts/{fn}.woff2) format('woff2')}}" for f, w, st, fn in FONTS)
STAMP = datetime.date.fromisoformat(os.environ.get("GHOSTLIGHT_UPDATED", PUBLISHED))
UPDATED = STAMP.strftime("%B %Y")


DB_PADS = [(d["slug"], d["key"], {"superstitions": "Superstitions, rated", "fires": "Theater fires", "ghosts": "Theater ghosts"}[d["key"]]) for d in DATASETS] + [("timeline", "Dates", "Timeline and quiz"), ("glossary", "Terms", "Glossary"), ("all", "All", "Everything on one page")]

def hero():
    return ""


def head(title, desc, path, ld=None, robots="index, follow, max-image-preview:large"):
    canon = SITE + path
    lds = "".join(f'<script type="application/ld+json">{js_json(x)}</script>' for x in (ld or []))
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{E(title)}</title><meta name="description" content="{E(desc)}"><link rel="canonical" href="{canon}"><meta name="robots" content="{robots}">
<meta name="theme-color" content="#060a24"><meta property="og:type" content="article"><meta property="og:site_name" content="cold.fyi">
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{canon}">
<meta property="og:image" content="{SITE}/og.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/apple-touch-icon.png"><link rel="alternate" type="text/plain" href="/llms.txt" title="llms.txt">
<link rel="preload" href="/fonts/big-shoulders-stencil-display-latin-900-normal.woff2" as="font" type="font/woff2" crossorigin><link rel="preload" href="/fonts/libre-caslon-text-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<script>try{{var t=localStorage.getItem('ghostlight-theme');if(t)document.documentElement.dataset.theme=t}}catch(e){{}}</script>
{lds}<style>{FONT_CSS}{CSS}</style></head><body><a class="skip" href="#main">Skip to the text</a><div class="progress" id="progress" aria-hidden="true"></div>
<header class="mast"><span><a href="https://cold.fyi">cold.fyi</a><span class="sep">/</span><a href="/" class="nm">{NAME}</a></span><button class="theme-btn" id="theme-btn" type="button">Work lights</button></header>
"""


SISTERS = [("mascot", "The Mascot", "who is in the suit"), ("drivein", "The Drive-In", "how drive-in theaters work"), ("trailer", "The Trailer", "how movie trailers work"), ("slot", "The Slot", "how slot machines work"), ("playerpiano", "The Player Piano", "how player pianos work"), ("encore", "The Encore", "why bands leave and come back"), ("claw", "The Claw", "how claw machines work"), ("photobooth", "The Photo Booth", "how photo booths work"), ("jukebox", "The Jukebox", "who owned the jukebox and who got paid"), ("multiplex", "The Multiplex", "how movies get made and shown"), ("animatronic", "The Animatronic", "who built the robots and why they stopped"), ("organ", "The Organ", "who plays the music at a ballgame"), ("announcer", "The Announcer", "the voices of trains, airports and clocks"), ("ringtone", "The Ringtone", "how a phone got its noise"), ("deepdive", "Deepdive", "every deep dive in one pool"), ("click", "The Click", "how music, film and shows keep time"), ("horn", "The Horn", "how horns work and what they mean"), ("mirrorball", "The Mirror Ball", "how mirror balls work"), ("banned", "Banned in Boston", "strange Massachusetts laws, checked"), ("laugh", "The Laugh", "how laugh tracks and audiences work"), ("countdown", "The Countdown", "why we count backward"), ("jingle", "The Jingle", "how radio jingles work"), ("truck", "The Truck", "how ice cream truck music works"), ("testcard", "The Test Card", "what TV showed when nothing was on"), ("chime", "The Chime", "how short sounds work"), ("library", "The Library", "how library music works"), ("hold", "The Hold", "how hold music works"), ("mic", "The Mic", "how microphones work"), ("fog", "The Fog", "how stage fog and haze work"), ("alarm", "The Alarm", "how cities raise the alarm"), ("rider", "The Rider", "what's really in an artist rider"), ("screen", "The Screen", "how screens and show visuals work"), ("tape", "The Tape", "how magnetic tape works"), ("neon", "The Neon", "how signs light up the world"), ("merch", "The Merch", "the band t-shirt economy"), ("split", "The Split", "how a song gets paid"), ("flyer", "The Flyer", "gig posters and party flyers"), ("stack", "The Stack", "how sound systems work"), ("run", "The Run", "how touring works"), ("exit", "The Exit", "the American highway exit and the strip mall"), ("finale", "The Finale", "how fireworks work"), ("beam", "The Beam", "how lasers work"), ("noise", "The Noise", "every sound in a city"), ("wristband", "The Wristband", "how music festivals work"), ("showfile", "The Show File", "how a dance music show is made"), ("flip", "The Flip", "how sampling works"), ("groove", "The Groove", "how a vinyl record is made"), ("radiowheel", "The Radio Wheel", "every GTA radio station, song and talk show"), ("polo", "Polo", "how Coachella works"), ("lastcall", "Last Call", "how nightlife works"),

           ("tickets", "The Ticket", "how a concert ticket gets from artist to fan"), ("airwaves", "The Airwaves", "every radio signal over a city"),
           ("streetcode", "Street Code", "every mark on the street"), ("works", "How a City Works", "the systems under every street"),
           ("penamnesty", "The Pens Went Away", "pharma swag")]


def foot():
    sis = "".join(f'<li><a href="https://{h}.cold.fyi/">{E(n)}</a> <span>- {E(d)}</span></li>' for h, n, d in SISTERS)
    return f"""<footer class="foot"><div class="foot-in"><p class="k">More deep dives from cold.fyi</p><ul class="sis">{sis}</ul>
<p>made with &lt;3 in boston · <a href="https://thirdpolararch.com">Third Polar Arch</a> · Not affiliated with any theater, company, union or person named here.
<a href="/corrections/">Corrections</a> · <a href="/sources/">All {len(nsrc)} sources</a> · <a href="/llms.txt">llms.txt</a> · <a href="mailto:hello@thirdpolararch.com?subject=ghostlight.cold.fyi">hello@thirdpolararch.com</a></p></div></footer>
<script>{JS}</script></body></html>
"""


def crumbs(items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i, "name": n, "item": SITE + p} for i, (n, p) in enumerate(items, 1)]}


def faq_ld(qas):
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q["q"], "acceptedAnswer": {"@type": "Answer", "text": q["a"]}} for q in qas]}


def article_ld(title, desc, path):
    return {"@context": "https://schema.org", "@type": "Article", "headline": title, "description": desc, "url": SITE + path, "inLanguage": "en",
            "datePublished": PUBLISHED, "dateModified": STAMP.isoformat(), "image": SITE + "/og.png",
            "author": {"@type": "Organization", "name": "Third Polar Arch", "url": "https://thirdpolararch.com"},
            "publisher": {"@type": "Organization", "name": "Third Polar Arch", "url": "https://thirdpolararch.com"},
            "isPartOf": {"@type": "CreativeWork", "name": f"{NAME}: why theaters are afraid of the dark", "url": SITE + "/"}}


def _fnc(t):
    return re.sub(r'</sup>(\s*)<sup class="fn">(?!<span class="fc")', lambda m: '</sup>' + m.group(1) + '<sup class="fn"><span class="fc" aria-hidden="true">,</span>', t)


def write(rel, text):
    p = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(p) or OUT, exist_ok=True)
    if str(rel).endswith(".html"):
        text = _fnc(about_note.inject(meta_pixel.inject(text, META_PIXEL)[0], "ghostlight"))
    open(p, "w", encoding="utf-8").write(text)


def refs_list(nums, title="Sources for this chapter"):
    if not nums:
        return ""
    li = "".join(f'<li id="src-{n}" value="{n}"><a href="{E(nsrc[n][1][1])}" rel="noopener" target="_blank">{E(nsrc[n][1][0])}</a></li>' for n in nums)
    return f'<section class="refs"><h2>{E(title)}</h2><ol>{li}</ol></section>'


def tracklist(active=None):
    items = "".join((f'<li class="part"><span>{E(PARTS[s["slug"]])}</span></li>' if s["slug"] in PARTS else "") + f'<li><a href="/{s["slug"]}/"{" aria-current=page class=on" if s["slug"] == active else ""}><span class="tn">{i:02d}</span><span class="tt">{E(s["title"])}</span><span class="td">{s["mins"]} min</span></a></li>' for i, s in enumerate(sections, 1))
    db = "".join(f'<li><a href="/{slug}/"><span class="tn">DB</span><span class="tt">{E(title)}</span><span class="td"></span></a></li>' for slug, lab, title in DB_PADS)
    return f'<nav class="tracks" aria-label="Sections"><p class="sl">Contents</p><ol>{items}{db}</ol></nav>'


# ------------------------------------------------------------ pages
def section_page(i, s):
    prev_s = sections[i - 1] if i else None
    next_s = sections[i + 1] if i + 1 < len(sections) else None
    qas = faq_by_slug.get(s["slug"], [])[:6]
    qa_html = ('<section class="qa"><h2>Quick answers</h2><dl>' + "".join(f'<dt>{E(q["q"])}</dt><dd>{E(q["a"])}</dd>' for q in qas) + "</dl></section>") if qas else ""
    toc = ("<nav class=\"intoc\" aria-label=\"On this page\"><p class=\"k\">In this chapter</p><ol>" + "".join(f'<li><a href="#{a}">{re.sub(r"<[^>]+>", "", t)}</a></li>' for a, t in s["h3"]) + "</ol></nav>") if len(s["h3"]) > 3 else ""
    pn = ('<nav class="pn">' + (f'<a href="/{prev_s["slug"]}/"><span>Previous</span>{E(prev_s["title"])}</a>' if prev_s else '<span></span>')
          + (f'<a class="nx" href="/{next_s["slug"]}/"><span>Next</span>{E(next_s["title"])}</a>' if next_s else '<a class="nx" href="/"><span>Back to</span>The front page</a>') + "</nav>")
    desc = s["short"][:300] or f"{s['title']} - from {NAME}, a cited guide to theater superstition and stage safety."
    ld = [article_ld(s["title"], desc, f"/{s['slug']}/"), crumbs([(NAME, "/"), (s["title"], f"/{s['slug']}/")])] + ([faq_ld(qas)] if qas else [])
    body = f"""<div class="layout">{tracklist(s['slug'])}<main class="col" id="main">
<p class="readmeta"><span class="tn">{i + 1:02d}</span> · about {s['mins']} min · updated {UPDATED}</p>
<h1>{E(s['title'])}</h1>
{toc}
<article>{s['html']}</article>
{qa_html}
<p class="fix"><a href="mailto:hello@thirdpolararch.com?subject=ghostlight.cold.fyi%20-%20{E(s['slug'])}">Spot a mistake? Tell us.</a></p>
{pn}
{refs_list(s['refs'])}
</main></div>"""
    write(f"{s['slug']}/index.html", head(f"{s['title']} | {NAME}", desc, f"/{s['slug']}/", ld) + body + foot())


LAMP = '<svg viewBox="0 0 80 300" aria-hidden="true"><path d="M40 78V280" stroke="#8d93b8" stroke-width="5"/><path d="M8 296 40 268l32 28" fill="none" stroke="#8d93b8" stroke-width="6" stroke-linejoin="round"/><rect x="31" y="66" width="18" height="16" rx="2" fill="#5a608a"/><circle cx="40" cy="42" r="19" fill="#fff6cf"/><path d="M35 62v-9l-4-7 5 3 4-5 4 5 5-3-4 7v9" fill="none" stroke="#c98a1a" stroke-width="1.6"/><g fill="none" stroke="#3b4170" stroke-width="2.4"><ellipse cx="40" cy="42" rx="27" ry="31"/><ellipse cx="40" cy="42" rx="11" ry="31"/><path d="M14 34h52M14 51h52M40 11v62"/></g></svg>'
# things lying around on the stage: (id, chapter, left %, top %, label, svg)
_SC = 'text-anchor="middle" font-family="Big Shoulders Stencil,Impact,sans-serif" font-weight="900" font-size="25" fill="#fff"'
PROPS = [
    ("bag", "rigging", 47, 0, "Sandbag", '<svg viewBox="0 0 60 260"><path d="M30 0v170" stroke="#c9b98d" stroke-width="4"/><path d="M18 172h24l10 60q-22 22-44 0z" fill="#b7a273" stroke="#6d5f3c" stroke-width="3"/><path d="M16 178h28" stroke="#6d5f3c" stroke-width="4"/></svg>'),
    ("iron", "curtain", 87, 0, "The iron", f'<svg viewBox="0 0 120 150"><path d="M4 0h112v124H4z" fill="#a3283a"/><path d="M4 124h112v14H4z" fill="#d9dcee"/><text x="60" y="66" {_SC}>SAFETY</text><text x="60" y="94" {_SC}>CURTAIN</text></svg>'),
    ("feather", "rules", 33, 78, "Peacock feather", '<svg viewBox="0 0 150 50"><path d="M4 40Q70 34 112 22" stroke="#7fb06a" stroke-width="4" fill="none"/><path d="M78 30Q96-2 146 12 140 44 96 40z" fill="#2f8f6b"/><ellipse cx="118" cy="22" rx="16" ry="11" fill="#d9a441"/><ellipse cx="120" cy="22" rx="10" ry="7" fill="#1f49c9"/><ellipse cx="123" cy="22" rx="5" ry="4" fill="#0c1238"/></svg>'),
    ("trap", "rigging", 60, 87, "Star trap", '<svg viewBox="0 0 150 56"><ellipse cx="75" cy="28" rx="72" ry="25" fill="#03040f" stroke="#d8ff3e" stroke-width="3" stroke-dasharray="10 7"/><path d="M75 28 20 14M75 28 58 4M75 28 104 5M75 28 136 18M75 28 126 44M75 28 82 53M75 28 34 48" stroke="#6c5637" stroke-width="5"/></svg>'),
    ("seat", "ghosts", 90, 76, "Reserved", '<svg viewBox="0 0 90 96"><rect x="14" y="4" width="62" height="54" rx="14" fill="#a42a3a"/><rect x="8" y="50" width="74" height="22" rx="7" fill="#7e1d2b"/><path d="M16 72v20M74 72v20" stroke="#8d93b8" stroke-width="6"/><rect x="26" y="18" width="38" height="18" fill="#f4f4ff"/><text x="45" y="32" text-anchor="middle" font-family="Courier Prime,monospace" font-weight="700" font-size="13" fill="#111">B14</text></svg>'),
    ("gas", "gaslight", 8, 80, "Gas footlight", '<svg viewBox="0 0 70 90"><path d="M35 86V46" stroke="#b98d3c" stroke-width="7"/><path d="M12 86h46" stroke="#b98d3c" stroke-width="8"/><path d="M35 46Q12 30 35 4 58 30 35 46z" fill="#ffb52e"/><path d="M35 44Q26 34 35 20 44 34 35 44z" fill="#5fa8ff"/></svg>'),
]


def props():
    return "".join(f'<a class="prop p-{i}" href="/{c}/" style="left:{x}%;top:{y}%">{svg.replace("<svg ", "<svg aria-hidden=true ")}<span>{E(l)}</span></a>' for i, c, x, y, l, svg in PROPS)


def about():
    simple("/about/", "About this site", f"What {NAME} is, how it is sourced, and what to check before relying on it.", about_note.about_html(NAME, "ghostlight"), [crumbs([(NAME, "/"), ("About this site", "/about/")])])


def hub():
    t = seo.get("title", f"{NAME}: why theaters are afraid of the dark")
    d = seo.get("description", "")
    stats = (f'<p class="stats"><b>{WORDS:,}</b> words · <b>{len(sections)}</b> sections · <b>{len(nsrc)}</b> sources' + "".join(f' · <b>{len(d["rows"])}</b> {LABELS[d["key"]]}' for d in DATASETS if d["rows"]) + f' · updated {UPDATED}</p>')
    ld = [{"@context": "https://schema.org", "@type": "WebSite", "name": NAME, "url": SITE + "/", "description": d, "inLanguage": "en",
           "publisher": {"@type": "Organization", "name": "Third Polar Arch", "url": "https://thirdpolararch.com"}},
          article_ld(t, d, "/")] + ([faq_ld(seo["faq"])] if seo.get("faq") else [])
    paths = seo.get("paths", [])
    ph = ""
    if paths:
        ph = '<section class="paths"><h2>Where to start</h2><div class="pgrid">' + "".join(
            f'<div class="path"><p class="k">{E(p["who"])}</p><b>{E(p["title"])}</b><p>{E(p["blurb"])}</p>' + " ".join(f'<a href="/{x}/">{E(next((s["title"] for s in sections if s["slug"] == x), x))}</a>' for x in p["slugs"]) + "</div>" for p in paths) + "</div></section>"
    body = f"""<main id="main" class="hub">
<section class="stage" id="stage" aria-label="An empty stage with one light on">
<div class="wall" aria-hidden="true"></div><div class="floor" aria-hidden="true"><i class="x a"></i><i class="x b"></i><i class="x c"></i><i class="x d"></i></div>
<div class="sign"><p class="kicker">cold.fyi deep dive No. {NO}</p><h1 class="title"><span>The</span> <span>Ghost</span> <span>Light</span></h1></div>
{props()}
<div class="dark" aria-hidden="true"></div>
<button type="button" class="lamp" id="lamp" aria-label="Ghost light. Drag it, or move it with the arrow keys.">{LAMP}</button>
<div class="said" id="said" role="status"></div>
</section>
<section class="intro"><div><p class="dek">Everyone has gone home and one bulb is still on. Why it's there, what you can't say near it, and how many people died before theaters got safe.</p>
<div class="cta"><a class="primary" href="/{sections[0]['slug']}/">Start reading</a><a href="/superstitions/">Check a superstition</a><button type="button" id="mac">Say &quot;Macbeth&quot;</button></div></div>{stats}</section>
<section class="lede col">{home_lede}</section>
<section class="back">{tracklist()}</section>
{ph}
</main>"""
    write("index.html", head(t, d, "/", ld) + body + foot())


def all_page():
    allh = "".join(f'<section id="{s["slug"]}" class="allsec"><p class="readmeta">Chapter {i + 1:02d}</p><h1>{E(s["title"])}</h1>{s["html"]}</section>' for i, s in enumerate(sections))
    refs = refs_list(sorted(nsrc), "Every source")
    write("all/index.html", head(f"Everything on one page | {NAME}", "The whole guide to theater superstition, fire and backstage safety on one page, with every source.", "/all/") +
          f'<div class="layout">{tracklist()}<main class="col" id="main"><h1>Everything on one page</h1><div class="lede">{lede_html}</div>{allh}{refs}</main></div>' + foot())


def simple(path, title, desc, inner, ld=None, wide=False):
    write(path.strip("/") + "/index.html" if path != "/404.html" else "404.html",
          head(f"{title} | {NAME}", desc, path, ld, "noindex" if path == "/404.html" else "index, follow, max-image-preview:large") +
          f'<div class="layout">{tracklist()}<main class="col{" wide" if wide else ""}" id="main"><h1>{E(title)}</h1>{inner}</main></div>' + foot())


def main():
    os.makedirs(OUT, exist_ok=True)
    for i, s in enumerate(sections):
        section_page(i, s)
    hub()
    all_page()
    def ds(name, desc, path, file):
        return [{"@context": "https://schema.org", "@type": "Dataset", "name": name, "description": desc, "url": SITE + path, "license": "https://creativecommons.org/licenses/by/4.0/", "isAccessibleForFree": True,
                 "creator": {"@type": "Organization", "name": "Third Polar Arch"}, "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": SITE + file}]},
                crumbs([(NAME, "/"), (name, path)])]
    for d in DATASETS:
        if d["rows"]:
            simple(f"/{d['slug']}/", d["title"], d["desc"].format(n=len(d["rows"])), m_dataset(d) + f'<p>The story behind it is in <a href="/{d["more"][0]}/">{E(d["more"][1])}</a>.</p>',
                   ds(d["title"].split(":")[0], d["desc"].format(n=len(d["rows"])), f"/{d['slug']}/", f"/{d['key']}.json"), True)
    simple("/glossary/", "Theater glossary", f"{len(glossary)} backstage words in plain English: the iron, the half, batten, tag, limelight and more.", m_glossary(), [crumbs([(NAME, "/"), ("Glossary", "/glossary/")])], True)
    simple("/timeline/", "Theater fire and superstition timeline", f"{len(timeline)} dates, from early playhouses to the reopening of Broadway, plus a quiz and where to read more.", m_timeline() + m_quiz() + m_resources(), [crumbs([(NAME, "/"), ("Timeline", "/timeline/")])], True)
    simple("/sources/", "Every source", "Every source behind the guide, numbered.", refs_list(sorted(nsrc), f"{len(nsrc)} sources"))
    cl = "".join(f"<li><b>{E(c['date'])}</b> · <a href=\"/{E(c['section'])}/\">{E(c['section'])}</a>: {E(c['what'])}</li>" for c in corrections) or "<li>None yet.</li>"
    simple("/corrections/", "Corrections and updates", "Every correction to a fact, dated.", f'<p>Every fix to a fact, dated. To report one: <a href="mailto:hello@thirdpolararch.com?subject=ghostlight.cold.fyi%20correction">hello@thirdpolararch.com</a>.</p><ul>{cl}</ul>')
    about()
    simple("/404.html", "This page is dark", "Page not found.", '<p>No show here tonight. <a href="/">Back to the front page</a>.</p>')
    # data
    write("sections.json", json.dumps([{"n": i + 1, "slug": s["slug"], "title": s["title"], "short": s["short"], "url": f"{SITE}/{s['slug']}/", "words": s["words"], "sources": s["refs"]} for i, s in enumerate(sections)], indent=1, ensure_ascii=False))
    write("sources.json", json.dumps([{"n": n, "key": k, "title": t, "url": u} for n, (k, (t, u)) in sorted(nsrc.items())], indent=1, ensure_ascii=False))
    for nm, data in [(d["key"] + ".json", d["rows"]) for d in DATASETS]:
        write(nm, json.dumps(data, indent=1, ensure_ascii=False))
    write("glossary.json", json.dumps(glossary, indent=1, ensure_ascii=False))
    write("timeline.json", json.dumps(timeline, indent=1, ensure_ascii=False))
    urls = ["/", "/all/"] + [f"/{d['slug']}/" for d in DATASETS if d["rows"]] + ["/timeline/", "/glossary/", "/sources/", "/corrections/", "/about/"] + [f"/{s['slug']}/" for s in sections]
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"<url><loc>{SITE}{u}</loc><lastmod>{STAMP.isoformat()}</lastmod></url>\n" for u in urls) + "</urlset>\n")
    write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
    llms = [f"# {seo.get('title', NAME)}", "", f"> {seo.get('description', '')}", "",
            f"An independent cited guide, {WORDS:,} words, {len(nsrc)} sources, updated {UPDATED}. Not affiliated with any theater, company or union. General information, not safety or legal advice: {SITE}/about/", "", "## Sections"]
    llms += [f"- [{s['title']}]({SITE}/{s['slug']}/): {s['short']}" for s in sections]
    llms += ["", "## Tools and data", *[f"- {d['title']}: {SITE}/{d['slug']}/ (data {SITE}/{d['key']}.json)" for d in DATASETS if d["rows"]],
             f"- {SITE}/sections.json, {SITE}/sources.json, {SITE}/timeline.json", f"- Everything on one page: {SITE}/all/", "",
             "## Sister guides"] + [f"- https://{h}.cold.fyi/ - {n}: {d}" for h, n, d in SISTERS]
    write("llms.txt", "\n".join(llms) + "\n")
    write("CNAME", DOMAIN + "\n")
    write(".nojekyll", "")
    write("favicon.svg", '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" fill="#060a24"/><circle cx="32" cy="24" r="21" fill="#ffd866" opacity=".25"/><path d="M32 34v22M20 60l12-9 12 9" stroke="#b9bfe6" stroke-width="4" fill="none"/><circle cx="32" cy="24" r="11" fill="#fff3bf"/></svg>')
    os.makedirs(f"{OUT}/fonts", exist_ok=True)
    for f in glob.glob(f"{HERE}/fonts/*.woff2"):
        open(f"{OUT}/fonts/{os.path.basename(f)}", "wb").write(open(f, "rb").read())
    print(f"built: {WORDS:,} words, {len(sections)} sections, {len(nsrc)} refs, {len(glossary)} terms, {", ".join(f"{len(d['rows'])} {d['key']}" for d in DATASETS)}, {len(timeline)} dates"
          + (f", {len(gap_left)} GAP left" if gap_left else "") + (f", clashes {clash}" if clash else ""))


main()
