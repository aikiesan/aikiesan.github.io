"""Refresh the Essencial strip: titles, DOIs, count and small images of published maps.

    python tools/import_essencial.py path/to/essencial-geo [YYYY-MM-DD]
"""
import json
import sys
from datetime import date
from pathlib import Path

import yaml
from PIL import Image

HUB = Path(__file__).parent.parent
src = Path(sys.argv[1])
today = sys.argv[2] if len(sys.argv) > 2 else date.today().isoformat()


def front(path):
    return yaml.safe_load(path.read_text().split("\n---")[0].lstrip("-"))


maps = []
for readme in src.glob("mapas/*/README.md"):
    m = front(readme)
    if m.get("rascunho") or str(m["data"]) > today:
        continue
    maps.append({"number": m["numero"], "date": str(m["data"]), "slug": readme.parent.name,
                 "doi": m.get("doi"), "title": front(readme.with_name("README.en.md"))["titulo"]})
maps.sort(key=lambda m: (m["date"], m["number"]), reverse=True)
for m in maps[:6]:
    im = Image.open(src / "mapas" / m["slug"] / "mapa_preview.en.png").convert("RGB")
    im.thumbnail((900, 900))
    im.save(HUB / f"static/img/{m['number']}.jpg", quality=82)
    square = im.crop((24, 50, 612, 638))            # the map alone, without its text column
    square.paste(im.getpixel((490, 600)), (498, 466, 588, 588))      # sea over the small locator
    square.save(HUB / f"static/img/{m['number']}-map.jpg", quality=88)
(HUB / "content/essencial.json").write_text(json.dumps(
    {"count": len(maps), "with_doi": sum(bool(m["doi"]) for m in maps), "latest": maps[:6]},
    ensure_ascii=False, indent=1))
print(len(maps), "published;", [m["number"] for m in maps[:6]])
