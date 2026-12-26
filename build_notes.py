import hashlib, html, json, os, re

with open("pdfs.json", "r", encoding="utf-8") as f:
    items = json.load(f)

os.makedirs("notes", exist_ok=True)

def slugify(t):
    return re.sub(r"[^a-zA-Z0-9]+", "-", t.strip().lower()).strip("-") or "note"

links = []
for i, item in enumerate(items, start=1):
    title = item.get("title", f"Note {i}").strip()
    cat_raw = item.get("category", "notes").strip()
    cat = cat_raw.replace("-", " ").title()
    url = item.get("url", "").strip()
    kb = round(item.get("sizeBytes", 0) / 1024, 1)
    updated = item.get("updatedAt", "")
    key = item.get("relativePath") or url or f"{i}-{title}"
    short_hash = hashlib.md5(key.encode("utf-8")).hexdigest()[:6]
    slug = f"{slugify(title)[:55]}-{short_hash}"
    filename = f"{slug}.html"
    path = os.path.join("notes", filename)

    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)} | EduHub Notes</title><meta name="description" content="{html.escape(title)} - {html.escape(cat)} PDF study notes."><link rel="canonical" href="https://eduhubnotes.com/notes/{filename}"><style>body{{font-family:system-ui,sans-serif;margin:0;background:#f8fafc;color:#0f172a}}.wrap{{max-width:760px;margin:0 auto;padding:24px 16px}}.card{{background:#fff;border:1px solid #e2e8f0;border-radius:12px;padding:22px}}.tag{{display:inline-block;background:#eff6ff;color:#1d4ed8;padding:4px 10px;border-radius:999px;font-size:.85rem}}.btn{{display:inline-block;margin-top:14px;background:#1d4ed8;color:#fff;padding:12px 18px;border-radius:8px;text-decoration:none;font-weight:600}}.meta{{color:#64748b;font-size:.9rem;margin-top:16px}}</style></head><body><div class="wrap"><p><a href="/">Back to catalog</a> · <a href="/notes/">All notes</a></p><main class="card"><span class="tag">{html.escape(cat)}</span><h1>{html.escape(title)}</h1><p>Study document available on EduHub Notes.</p><a class="btn" href="{html.escape(url)}" target="_blank" rel="noopener">Open / Download PDF</a><p class="meta">Size: {kb} KB | Updated: {html.escape(updated)}</p></main></div></body></html>"""
    with open(path, "w", encoding="utf-8") as out:
        out.write(page)
    links.append(f'<li><a href="{filename}">{html.escape(title)}</a> <span>({html.escape(cat)})</span></li>')

index_html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>All Study Notes | EduHub Notes</title><link rel="canonical" href="https://eduhubnotes.com/notes/"><style>body{{font-family:system-ui,sans-serif;margin:0;background:#f8fafc;color:#0f172a}}.wrap{{max-width:860px;margin:0 auto;padding:24px 16px}}li{{margin:8px 0}}span{{color:#64748b;font-size:.9rem}}</style></head><body><div class="wrap"><p><a href="/">Back to catalog</a></p><h1>All Study Notes ({len(links)})</h1><ul>{"".join(links)}</ul></div></body></html>"""
with open(os.path.join("notes", "index.html"), "w", encoding="utf-8") as out:
    out.write(index_html)

print(f"Built {len(links)} note pages + notes/index.html")


import glob
import xml.etree.ElementTree as ET

ns = "http://www.sitemaps.org/schemas/sitemap/0.9"
ET.register_namespace("", ns)
tree = ET.parse("sitemap.xml")
root = tree.getroot()
kept = [u for u in list(root) if "/notes/" not in (u.findtext(f"{{{ns}}}loc") or "")]
root[:] = kept
urls = ["https://eduhubnotes.com/notes/"] + [
    "https://eduhubnotes.com/" + p.replace("\\", "/")
    for p in sorted(glob.glob("notes/*.html"))
    if not p.endswith("/index.html")
]
for loc in urls:
    u = ET.SubElement(root, f"{{{ns}}}url")
    ET.SubElement(u, f"{{{ns}}}loc").text = loc
tree.write("sitemap.xml", encoding="utf-8", xml_declaration=True)
print(f"Synced {len(urls)} /notes/ URLs in sitemap.xml")
