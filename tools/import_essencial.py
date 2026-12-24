"""Bring the published maps of the Essencial atlas into this site: texts, DOIs, links and light pictures.

    python tools/import_essencial.py path/to/essencial-geo [YYYY-MM-DD]

Only finished maps dated today or earlier, with a DOI, are read. The data files stay where they are:
each page links to them and to the Zenodo record. Run it again when a new map is out there.
"""
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path

import yaml
from PIL import Image

HUB = Path(__file__).parent.parent
SITE = "https://aikiesan.github.io/essencial-geo"
THEMES = {"divisao-territorial": "State base maps", "uso-do-solo": "Land and farming", "censo-renda": "People and homes",
          "altimetria-relevo": "Relief", "hidrografia": "Water", "biomas": "Nature", "energia": "Energy and biomass",
          "infraestrutura-dxf": "Infrastructure"}
UNITS = {"municípios": "municipalities", "milhões de m³": "million m³", "milhões de UA": "million livestock units",
         "mil km": "thousand km", "milhões": "million", "por habitante": "per person",
         "milhões de hectares": "million hectares", "mil hectares": "thousand hectares"}
AREAS = {
    "Brasil": "Brazil", "Distrito Federal (DF)": "Federal District (DF)",
    "Região Metropolitana de Campinas (SP)": "Campinas Metropolitan Region (SP)",
    "Município de Campinas (SP)": "Campinas (SP)",
    "Vale do Paraíba e Serra da Mantiqueira, entre Taubaté e Queluz (SP), com partes de Minas Gerais e do Rio de Janeiro":
        "Paraíba Valley and Mantiqueira range (SP, MG, RJ)",
    "Baixada Santista, Serra do Mar e planalto paulistano, entre Mongaguá, Bertioga e São Paulo (SP)":
        "Santos lowlands and Serra do Mar (SP)",
    "Centro do estado de São Paulo, entre Jaú, São Carlos, Piracicaba e Botucatu (SP)": "Centre of São Paulo state (SP)",
    "Concentrações urbanas de São Paulo e de Santos (SP)": "São Paulo and Santos urban areas (SP)",
    "Grande São Paulo e Baixada Santista (SP)": "Greater São Paulo and Santos lowlands (SP)",
}


def front(path):
    return yaml.safe_load(path.read_text().split("\n---")[0].lstrip("-"))


def area(text):
    state = re.fullmatch(r"Estado d[aeo] (.+)", text)
    return f"{state[1]} state".replace(") state", ")") if state and "(" not in text else state[1] if state else AREAS[text]


def number(v):
    return f"{v:,}" if isinstance(v, (int, float)) else str(v)


def collections(src):
    """English titles of the collections, from the atlas's own settings file."""
    text = (src / "src/site.config.ts").read_text().split("export const COLECOES")[1]
    return dict(re.findall(r"^  '?([\w-]+)'?: \{.*?en: \{\s*titulo: '([^']+)'", text, re.S | re.M))


def pictures(job):
    source, slug = job
    im = Image.open(source).convert("RGB")
    im.resize((1400, round(1400 * im.height / im.width)), Image.LANCZOS).save(
        HUB / f"static/atlas/{slug}.jpg", quality=80, optimize=True, progressive=True)
    im.thumbnail((480, 480), Image.LANCZOS)
    im.save(HUB / f"static/atlas/{slug}-small.jpg", quality=78, optimize=True)


def main():
    src = Path(sys.argv[1])
    today = sys.argv[2] if len(sys.argv) > 2 else date.today().isoformat()
    names, maps, jobs, total = collections(src), [], [], 0
    (HUB / "static/atlas").mkdir(exist_ok=True)
    for readme in src.glob("mapas/*/README.md"):
        m = front(readme)
        if m.get("rascunho") or str(m["data"]) > today:
            continue
        total += 1
        if not m.get("doi"):
            continue
        en, slug = front(readme.with_name("README.en.md")), readme.parent.name
        link = lambda f: f.get("url_en") or f.get("url") or f"{SITE}/mapas/{slug}/{f.get('arquivo_en') or f['arquivo']}"
        maps.append({
            "number": m["numero"], "slug": slug, "date": str(m["data"]), "doi": m.get("doi"), "version": m["versao"],
            "title": en["titulo"], "subtitle": en["subtitulo"], "title_pt": m["titulo"], "subtitle_pt": m["subtitulo"],
            "text": en["contexto"].strip(), "text_pt": m["contexto"].strip(), "alt": en["imagem_alt"],
            "method": en["metodo"], "area": area(m["recorte"]), "theme": THEMES[m["categoria"]],
            "collection": names[m["colecao"]], "tags": [t.replace("-", " ") for t in m["tags"]], "crs": m["crs"], "page": f"{SITE}/en/maps/{slug}/",
            "years": sorted({int(y) for s in m["fontes"] for y in re.findall(r"\b(?:19|20)\d\d\b", str(s.get("ano", "")))}),
            "figures": [{"what": i["rotulo_en"], "value": number(i["valor"]),
                         "unit": i.get("unidade_en") or UNITS.get(i.get("unidade"), i.get("unidade") or ""),
                         "note": i.get("nota_en", "")} for i in m["indicadores"] if i["tipo"] == "numero"],
            "sources": [{"name": s.get("nome_en") or s["nome"], "url": s.get("url", "")} for s in m["fontes"]],
            "layers": [{"name": c["nome"], "text": c["descricao_en"]} for c in m["camadas"]],
            "files": [{"format": f["formato"], "text": f["rotulo_en"], "size": f["tamanho"].replace(",", "."),
                       "url": link(f)} for f in m["downloads"]],
        })
        jobs.append((readme.with_name("mapa_preview.en.png"), slug))
    maps.sort(key=lambda m: (m["date"], m["number"]), reverse=True)
    with ProcessPoolExecutor() as pool:
        list(pool.map(pictures, jobs))
    for m in maps[:3]:                                  # the map alone, for the home page
        im = Image.open(src / "mapas" / m["slug"] / "mapa_preview.en.png").convert("RGB")
        im.thumbnail((900, 900))
        square = im.crop((24, 50, 612, 638))
        square.paste(im.getpixel((490, 600)), (498, 466, 588, 588))      # sea over the small locator
        square.save(HUB / f"static/img/{m['number']}-map.jpg", quality=88)
    (HUB / "content/atlas.json").write_text(json.dumps({"total": total, "maps": maps}, ensure_ascii=False, indent=1) + "\n")
    print(total, "published,", len(maps), "with a DOI and brought here")


if __name__ == "__main__":
    main()
