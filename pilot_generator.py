import html, json, os, re

with open("pdfs.json", "r", encoding="utf-8") as f:
    items = json.load(f)

os.makedirs("notes", exist_ok=True)

def slugify(t):
    return re.sub(r"[^a-zA-Z0-9]+", "-", t.strip().lower()).strip("-") or "note"

for i, item in enumerate(items[:10], start=1):
    title = item.get("title", f"Note {i}").strip()
    cat = item.get("category", "notes").replace("-", " ").title()
    url = item.get("url", "").strip()
    kb = round(item.get("sizeBytes", 0) / 1024, 1)
    updated = item.get("updatedAt", "")
    path = f"notes/{i:02d}-{slugify(title)[:60]}.html"
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)} | EduHub Notes</title><style>body{{font-family:system-ui,sans-serif;margin:0;background:#f8fafc;color:#0f172a}}.wrap{{max-width:760px;margin:0 auto;padding:24px 16px}}.card{{background:#fff;border:1px solid #e2e8f0;border-radius:12px;padding:22px}}.btn{{display:inline-block;margin-top:14px;background:#1d4ed8;color:#fff;padding:12px 18px;border-radius:8px;text-decoration:none;font-weight:600}}</style></head><body><div class="wrap"><p><a href="/">Back to catalog</a></p><main class="card"><p>{html.escape(cat)}</p><h1>{html.escape(title)}</h1><a class="btn" href="{html.escape(url)}" target="_blank" rel="noopener">Open / Download PDF</a><p>Size: {kb} KB | Updated: {html.escape(updated)}</p></main></div></body></html>"""
    with open(path, "w", encoding="utf-8") as out:
        out.write(page)

print("Created 10 pilot pages in notes/")

