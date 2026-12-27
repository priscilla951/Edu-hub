import json, re
from pathlib import Path
from bs4 import BeautifulSoup, Tag

INPUT_DIR, OUTPUT_DIR = Path("notes"), Path("notes_fixed")
BASE_URL, SITE_NAME = "https://eduhubnotes.com/notes", "EduHub Notes"
PAGE_RE = re.compile(r"^(Page\s*\d+(\s*(of|/)\s*\d+)?|Section\s*[—–-]\s*Page\s*\d+)$", re.I)
HDR_RE = re.compile(r"^(LESSON\s+\d+\s*:.*|\d+\s+[A-Z][A-Z0-9\s,&-]{5,}|[A-Z][A-Z0-9\s,&-]{5,}\s+\d+)$")
TOPIC_RE = re.compile(r"^[-•]?\s*(\d{1,2})\s+([A-Z][^\n]{3,80}?)(?:\s+\d{1,3})?$")
GRAPH_RE = re.compile(r"\b(graph below|pictured below|shown in the graph)\b", re.I)
BOILER_RE = re.compile(r"(converted from (pdf|text|pdftotext)|extracted (from|via) (pdf|text)|auto-?generated (note|article|summary)|machine[- ]extracted|raw text (version|view)|this (page|article|note) was (automatically )?(converted|generated))", re.I)
BULLET_RE = re.compile(r"^([A-Z][A-Za-z0-9 ,/&()-]{2,45}):\s+(.+)$")
END_PUNCT = (".", "!", "?", ":", ";", '"', "'", "”", ")")
TYPOS = {"ceteris paribusall": "ceteris paribus — all", "how the act separately": "how they act separately", "increase is the price": "increase in the price", "decrease is the price": "decrease in the price", "Pokeman cards": "Pokémon cards"}

def fix_text(t: str) -> str:
    for k, v in TYPOS.items(): t = t.replace(k, v)
    return re.sub(r"\bPerspectiveive\b", "Perspective", re.sub(r"\s{2,}", " ", re.sub(r"\s+([,.;:!?])", r"\1", t))).strip()

def sub_qd(html: str) -> str:
    parts, in_s = re.split(r"(<[^>]+>)", html), False
    for i, p in enumerate(parts):
        if p.startswith("<"):
            lo = p.lower()
            in_s = True if lo.startswith("<script") else (False if lo.startswith("</script") else in_s)
        elif not in_s:
            parts[i] = re.sub(r"\bQd\b", "Q<sub>d</sub>", p)
    return "".join(parts)

def clean_html(html: str, name: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    root = soup.find("article", id="article-upgrade") or soup.find("article") or soup.find("main") or soup.body
    if not root: return html
    for el in list(soup.find_all(["div", "p", "aside", "section"])):
        if el is not root and not el.find(id="article-upgrade") and len(el.get_text(" ", strip=True)) < 350 and BOILER_RE.search(el.get_text(" ", strip=True)):
            el.decompose()
    for tag in list(root.find_all(["h2", "h3", "h4", "p", "div"])):
        if tag is root: continue
        txt = tag.get_text(" ", strip=True)
        if not txt:
            if tag.name in {"p", "h3", "h4"}: tag.decompose()
        elif (len(txt) < 350 and BOILER_RE.search(txt)) or PAGE_RE.match(txt) or (tag.name == "p" and len(txt) < 70 and HDR_RE.match(txt)):
            tag.decompose()
    for p in list(root.find_all("p")):
        txt = fix_text(p.get_text(" ", strip=True))
        if not txt: p.decompose(); continue
        m = TOPIC_RE.match(txt)
        if m and len(txt.split()) <= 10:
            h2 = soup.new_tag("h2"); h2.string = m.group(2).strip(); p.replace_with(h2)
        else:
            p.string = txt
    prev = None
    for el in list(root.find_all(["p", "h2", "h3", "ul", "ol", "table"])):
        if el.parent is None: continue
        if el.name != "p": prev = None; continue
        txt = el.get_text(" ", strip=True)
        if prev and not prev.get_text(strip=True).endswith(END_PUNCT) and txt and txt[0].islower():
            prev.string = f"{prev.get_text(strip=True)} {txt}"; el.decompose(); continue
        prev = el
    for ul in root.find_all(["ul", "ol"]):
        p_li = None
        for li in list(ul.find_all("li", recursive=False)):
            txt = fix_text(li.get_text(" ", strip=True))
            if not txt or BOILER_RE.search(txt): li.decompose(); continue
            li.string = txt
            if p_li and not p_li.get_text(strip=True).endswith(END_PUNCT) and txt[0].islower():
                p_li.string = f"{p_li.get_text(strip=True)} {txt}"; li.decompose(); continue
            p_li = li
    run = []
    def flush():
        if len(run) >= 2:
            ul = soup.new_tag("ul", attrs={"class": "seo-bullets"})
            for p in run:
                t = p.get_text(" ", strip=True); m = BULLET_RE.match(t); li = soup.new_tag("li")
                if m:
                    s = soup.new_tag("strong"); s.string = f"{m.group(1).strip()}:"; li.append(s); li.append(f" {m.group(2).strip()}")
                else: li.string = t
                ul.append(li)
            run[0].insert_before(ul)
            for p in run: p.decompose()
        run.clear()
    for el in [c for c in root.children if isinstance(c, Tag)]:
        if el.name == "p" and BULLET_RE.match(el.get_text(" ", strip=True)) and len(el.get_text(" ", strip=True)) <= 260:
            run.append(el)
        else: flush()
    flush()
    if not root.find("aside", class_="key-takeaways"):
        items = [h.get_text(" ", strip=True) for h in root.find_all(["h2", "h3"]) if h.get_text(" ", strip=True).lower() not in {"key takeaways", "overview", "download original pdf"}][:4]
        if len(items) >= 2:
            box = soup.new_tag("aside", attrs={"class": "key-takeaways"}); h = soup.new_tag("h2"); h.string = "Key Takeaways"; ul = soup.new_tag("ul")
            for t in items: li = soup.new_tag("li"); li.string = t; ul.append(li)
            box.append(h); box.append(ul)
            (root.find("h1") or root).insert_after(box) if root.find("h1") else root.insert(0, box)
    head = soup.head or soup.new_tag("head")
    if not head.parent: (soup.html or soup).insert(0, head)
    h1 = root.find("h1")
    title = re.sub(rf"\s*\|\s*{re.escape(SITE_NAME)}.*$", "", h1.get_text(" ", strip=True) if h1 else name.replace("-", " ").replace(".html", "").title(), flags=re.I).strip()
    t_tag = head.find("title") or soup.new_tag("title"); t_tag.string = f"{title} | {SITE_NAME}"
    if not t_tag.parent: head.append(t_tag)
    fp = root.find("p"); desc = re.sub(r"\s+", " ", fp.get_text(" ", strip=True) if fp else title).strip()
    if len(desc) > 158: desc = desc[:155].rsplit(" ", 1)[0].rstrip(".,;:") + "..."
    md = head.find("meta", attrs={"name": re.compile(r"^description$", re.I)}) or soup.new_tag("meta", attrs={"name": "description"})
    md["content"] = desc
    if not md.parent: head.append(md)
    url = f"{BASE_URL}/{name}"
    can = head.find("link", attrs={"rel": "canonical"}) or soup.new_tag("link", attrs={"rel": "canonical"})
    can["href"] = url
    if not can.parent: head.append(can)
    for old in head.find_all("script", attrs={"type": "application/ld+json"}): old.decompose()
    ld = soup.new_tag("script", attrs={"type": "application/ld+json"})
    ld.string = json.dumps({"@context": "https://schema.org", "@type": "Article", "headline": title, "description": desc, "mainEntityOfPage": url, "publisher": {"@type": "Organization", "name": SITE_NAME}}, ensure_ascii=False)
    head.append(ld)
    pdf = soup.find("a", string=re.compile(r"Download Original PDF", re.I))
    if pdf and pdf.get("href"):
        for p in list(root.find_all("p")):
            if GRAPH_RE.search(p.get_text(" ", strip=True)):
                nxt = p.find_next_sibling()
                if nxt and "diagram-note" in (nxt.get("class") or []): continue
                note = soup.new_tag("p", attrs={"class": "diagram-note"}); note.append("Diagram omitted in text view — ")
                a = soup.new_tag("a", href=pdf.get("href")); a.string = "view it in the original PDF"; note.append(a); note.append("."); p.insert_after(note)
    return sub_qd(str(soup))


TYPOS.update({"Perpective":"Perspective","perpective":"perspective","definion":"definition","enviroment":"environment","goverment":"government","occured":"occurred","seperate":"separate","untill":"until","recieve":"receive","begining":"beginning","teh ":"the "})
BOILER_RE = __import__("re").compile(r"(converted from (pdf|text|pdftotext)|extracted (from|via) (pdf|text)|pasted (from|via) (pdf|text)|edited from (pdf|text)|auto-?generated|machine[- ]extracted|raw text (version|view))", __import__("re").I)

def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    n = 0
    for path in sorted(INPUT_DIR.glob("*.html")):
        raw = path.read_text(encoding="utf-8", errors="ignore")
        if 'id="article-upgrade"' not in raw: continue
        (OUTPUT_DIR / path.name).write_text(clean_html(raw, path.name), encoding="utf-8"); n += 1
    print(f"Done: cleaned {n} article-upgrade file(s) into {OUTPUT_DIR}/")
for _f in sorted(Path("notes_fixed").glob("*.html")):
    _t = _f.read_text(encoding="utf-8", errors="ignore")
    _t = _t.replace("Perspectiveive", "Perspective")
    _f.write_text(_t, encoding="utf-8")


if __name__ == "__main__": main()

