import glob
import html
import json
import os
import re

NOTES_DIR = "notes"
MARKER = 'id="note-summary"'
JSON_PATH = "pdfs.json"

meta_by_slug = {}
if os.path.exists(JSON_PATH):
    try:
        with open(JSON_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        entries = data if isinstance(data, list) else data.get("notes", [])
        for item in entries:
            if isinstance(item, dict):
                slug = str(item.get("slug") or item.get("id") or "").strip()
                if slug:
                    meta_by_slug[slug] = item
    except Exception:
        pass

def extract_title(content, filename):
    m = re.search(r"<title>(.*?)</title>", content, re.S | re.I)
    if m:
        raw = re.sub(r"<[^>]+>", "", m.group(1))
        raw = html.unescape(raw).split("|")[0].split("-")[0].strip()
        if raw:
            return raw
    base = os.path.splitext(filename)[0]
    base = re.sub(r"-[0-9a-f]{6,}$", "", base)
    return base.replace("-", " ").strip().title()

def build_five_sentences(title, subject):
    s1 = f"This study page provides quick access to the {title} PDF notes for revision and exam preparation."
    s2 = f"It is organized under {subject} so students can confirm the topic before downloading the full document."
    s3 = "Key definitions, core concepts, and structured examples are easier to review when paired with the original file."
    s4 = "Use this summary to check whether the handout matches your current syllabus, lecture, or assignment scope."
    s5 = "Download the PDF below to read offline, annotate important sections, and share the link with classmates."
    return " ".join([s1, s2, s3, s4, s5])

updated = 0
skipped = 0

for path in sorted(glob.glob(os.path.join(NOTES_DIR, "*.html"))):
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()

    if MARKER in content:
        skipped += 1
        continue

    fname = os.path.basename(path)
    slug = os.path.splitext(fname)[0]
    info = meta_by_slug.get(slug, {})
    title = html.escape(str(info.get("title") or extract_title(content, fname)))
    subject = html.escape(str(info.get("subject") or info.get("category") or "general coursework"))

    summary_text = html.escape(build_five_sentences(title, subject))
    block = (
        f'\n<section id="note-summary" class="note-summary">\n'
        f'  <h2>Overview</h2>\n'
        f'  <p>{summary_text}</p>\n'
        f'</section>\n'
    )

    if re.search(r'(?i)</main>', content):
        new_content = re.sub(r'(?i)</main>', block + r'</main>', content, count=1)
    elif re.search(r'(?i)</body>', content):
        new_content = re.sub(r'(?i)</body>', block + r'</body>', content, count=1)
    else:
        new_content = content + block

    with open(path, "w", encoding="utf-8") as f:
        f.write(new_content)
    updated += 1

print(f"Updated: {updated}, Skipped (already had summary): {skipped}")
