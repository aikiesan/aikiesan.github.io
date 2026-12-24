"""Build the site.

    python build.py                    site with drafts, into dist/ (for looking at)
    python build.py --release          only finished maps; stops if a placeholder is left
    python build.py --preview x.html   every page in one file, to share privately

A new week needs one new folder in maps/ with metadata.json and the map's files.
Text between [[double brackets]] is a placeholder and is shown marked on the page.
"""
import argparse
import base64
import json
import re
import shutil
import sys
from datetime import date, datetime, timezone
from email.utils import format_datetime
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markupsafe import Markup, escape
from PIL import Image

import art
import findable

ROOT = Path(__file__).parent
TODO = re.compile(r"\[\[(.+?)\]\]")
LICENCES = {"creativecommons.org/licenses/by/4.0": "CC BY 4.0", "opendatacommons.org/licenses/odbl": "ODbL",
            "opensource.org/licenses/MIT": "MIT", "gnu.org/licenses/gpl-3.0": "GPL-3.0"}
PAGES = {"home": "", "news": "news/", "maps": "maps/", "publications": "publications/", "data": "data/", "cv": "cv/", "atlas": "atlas/"}


def read(name):
    return yaml.safe_load((ROOT / "content" / f"{name}.yml").read_text())


def mark(text):
    """Escape text and show [[placeholders]] as marked blanks."""
    return Markup(TODO.sub(r'<mark title="Still to fill in">\1</mark>', str(escape(text))))


# What each file of the weekly package holds, for a metadata.json that does not say.
FILE_NOTES = {"map.png": "Still map", "map.mp4": "Animation", "data.csv": "The values drawn on the map",
              "data.gpkg": "The same values as map layers", "streets.gpkg": "Today's streets, an OpenStreetMap extract"}


def day(d, text=None):
    d = date.fromisoformat(str(d))
    return text or f"{d.day} {d:%B %Y}"


def without_todo(x):
    """Drop every value that still holds a placeholder: search engines must not read it."""
    if isinstance(x, dict):
        x = {k: without_todo(v) for k, v in x.items()}
        return {k: v for k, v in x.items() if v not in (None, [], {})}
    if isinstance(x, list):
        return [v for v in map(without_todo, x) if v not in (None, [], {})]
    return None if isinstance(x, str) and TODO.search(x) else x


def script_json(x):
    return Markup(json.dumps(x, ensure_ascii=False, indent=1).replace("<", "\\u003c"))


def size(path):
    n = path.stat().st_size
    return f"{n / 1e6:.1f} MB" if n >= 1e6 else f"{max(1, round(n / 1e3))} kB"


def years(coverage):
    """1985/2025 reads "1985 to 2025"; a span inside one year reads as that year."""
    ends = [re.sub(r"^(\d{4})-\d\d(-\d\d)?$", r"\1", x) for x in coverage.split("/")]
    return " to ".join(dict.fromkeys(ends))


def load_map(folder, base):
    meta = json.loads((folder / "metadata.json").read_text())
    w = meta.pop("weekly_map", None)
    if w is None:
        sys.exit(f"{folder.name}/metadata.json: the 'weekly_map' block is missing (copy it from examples/metadata.json)")
    for key in ("name", "description", "datePublished", "identifier", "license", "citation", "distribution"):
        if key not in meta:
            sys.exit(f"{folder.name}/metadata.json: '{key}' is missing")
    slug = folder.name
    doi = meta["identifier"].removeprefix("https://doi.org/")
    has = lambda n: bool(n) and (folder / n).exists()
    files, dist = [], []
    for f in meta["distribution"]:
        local = has(f["name"])
        f = {"description": FILE_NOTES.get(f["name"], ""), "license": meta["license"], **f}
        url = f.get("contentUrl") or (f"{base}maps/{slug}/{f['name']}" if local else None)
        if url:                                   # a file that cannot be downloaded is not announced
            dist.append({**f, "contentUrl": url})
        lic = next((v for k, v in LICENCES.items() if k in f["license"]), f["license"])
        files.append({**f, "licence": lic, "local": local, "href": f.get("contentUrl"),
                      "size": f.get("contentSize") or (size(folder / f["name"]) if local else "")})
    page = f"{base}maps/{slug}/"
    ld = {**meta, "@id": page, "url": page, "distribution": dist}
    if not TODO.search(doi):
        ld |= {"identifier": f"https://doi.org/{doi}", "sameAs": f"https://doi.org/{doi}"}
    ld = without_todo(ld)
    author = meta["creator"]["name"]
    bibtex = (f"@misc{{cerejo{meta['datePublished'][:4]}map{w['number']},\n  author    = {{Cerejo, Lucas Nakamura}},\n"
              f"  title     = {{{meta['name']}}},\n  year      = {{{meta['datePublished'][:4]}}},\n"
              f"  publisher = {{Zenodo}},\n  doi       = {{{doi}}},\n  note      = {{Map and data set}}\n}}")
    return {**w, "slug": slug, "folder": folder, "title": meta["name"],
            "date": slug[:10],                    # the day it comes out, from the folder name; the data may be out earlier
            "published": meta["datePublished"], "small": "small.jpg" if has("small.jpg") else w.get("still"),
            "card": "card.jpg" if has("card.jpg") else w.get("still"), "doi": doi,
            "doi_ready": not TODO.search(doi), "author": author, "citation": meta["citation"], "bibtex": bibtex,
            "files": files, "ld": ld, "still_ready": has(w.get("still")), "video_ready": has(w.get("video")),
            "coverage": years(meta.get("temporalCoverage", "")), "place_name": meta["spatialCoverage"]["name"],
            "draft": w["status"] != "final"}


def load_atlas():
    """Maps of Essencial, brought in by tools/import_essencial.py."""
    maps = json.loads((ROOT / "content/atlas.json").read_text())["maps"]
    for m in maps:
        with Image.open(ROOT / f"static/atlas/{m['slug']}.jpg") as im:
            m["height"], m["small_height"] = im.height, round(480 * im.height / im.width)
        m["picture"] = next(f["url"] for f in m["files"] if f["format"] == "png")
        m |= findable.cite_atlas(m)
    for m in maps:
        same = [n for n in maps if n["collection"] == m["collection"]]
        i = same.index(m)
        m["near"] = (same[i + 1:] + same[:i])[:6]
    return maps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--release", action="store_true")
    ap.add_argument("--preview", type=Path)
    ap.add_argument("--out", type=Path, default=ROOT / "dist")
    a = ap.parse_args()
    site = yaml.safe_load((ROOT / "site.yml").read_text())
    base = site["base_url"].rstrip("/") + "/"
    one = bool(a.preview)

    maps = [load_map(p.parent, base) for p in sorted((ROOT / "maps").glob("*/metadata.json"), reverse=True)]
    if a.release:
        maps = [m for m in maps if not m["draft"] and m["date"] <= date.today().isoformat()]
    taken = {m["title"] for m in maps}
    planned = [p | {"date": str(p["date"])} for p in read("planned") if p["title"] not in taken] if site["show_planned"] else []
    news = [yaml.safe_load(p.read_text()) for p in (ROOT / "content/news").glob("*.yml")]
    for n in news:
        n |= {"date": str(n["date"]), "map": None, "id": "", "draft": False}
    news += [{"date": m["date"], "title": m["title"], "text": f"{m['sentence']} {m['finding']}", "map": m,
              "draft": m["draft"]} for m in maps]      # every Tuesday map is that week's news
    news.sort(key=lambda n: n["date"], reverse=True)
    if a.release:
        news = [n for n in news if n["date"] <= date.today().isoformat()]
    brazil = json.loads((ROOT / "content/brazil.json").read_text())
    unknown = {m["place"] for m in maps + planned} - set(brazil["places"]) - {"Brazil"}
    if unknown:
        sys.exit(f"Add these places to tools/geo.py: {', '.join(sorted(unknown))}")

    atlas = load_atlas()
    plates = {m["slug"] for m in atlas}

    def context(where):
        """Links that work at the root, in a subfolder and in the one-file preview."""
        up = "../" * where.count("/")
        def url(page):
            key = page if page in PAGES else None
            if one:
                return f"#{key or page}"
            return (up + (PAGES[key] if key else f"atlas/{page}/" if page in plates else f"maps/{page}/")) or "./"
        def img(name):
            if one:
                return "data:image/jpeg;base64," + base64.b64encode((ROOT / "static/img" / name).read_bytes()).decode()
            return f"{up}img/{name}"
        return dict(url=url, img=img, up=up)

    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=True, undefined=StrictUndefined,
                      trim_blocks=True, lstrip_blocks=True)
    env.filters |= {"mark": mark, "day": day}
    shared = dict(site=site, home=read("home"), publications=read("publications"), data=read("data"), cv=read("cv"),
                  maps=maps, planned=planned, news=news, brazil=brazil, one=one, base=base, release=a.release,
                  atlas=atlas, art=art, site_citation=f"Cerejo, L. N. ({date.today().year}). Maps and open data of Brazil. {base}",
                  css=Markup((ROOT / "static/theme.css").read_text() + (ROOT / "static/style.css").read_text()),
                  js=Markup((ROOT / "static/site.js").read_text()))
    titles = {"home": site["title"], "news": "News", "maps": "Maps of Brazil", "publications": "Publications",
              "data": "Data and code", "cv": "CV", "atlas": "Essencial, an atlas of Brazil"}
    jobs = [(k, PAGES[k], f"{k}.html", titles[k], None) for k in PAGES]
    jobs += [(m["slug"], f"maps/{m['slug']}/", "map.html", m["title"], m) for m in maps]

    if one:
        ctx = shared | context("") | {"release": False}
        parts = [(key, env.get_template(t).render(ctx | {"m": m, "a": None, "key": key})) for key, _, t, _, m in jobs if key != "atlas"]
        a.preview.write_text(env.get_template("preview.html").render(ctx | {"parts": [(k, Markup(p)) for k, p in parts]}))
        print("preview:", a.preview, f"{a.preview.stat().st_size / 1e6:.2f} MB")
        return

    if a.out.exists():
        shutil.rmtree(a.out)
    shutil.copytree(ROOT / "static/img", a.out / "img")
    if shared["cv"]["pdf"]:
        shutil.copy(ROOT / "static" / shared["cv"]["pdf"], a.out)
    shutil.copytree(ROOT / "static/atlas", a.out / "atlas/img")
    for proof in (ROOT / "static").glob("google*.html"):      # Search Console checks these files: keep them
        shutil.copy(proof, a.out)
    finished = [m for m in maps if not m["draft"]]
    datasets = [m["ld"] for m in finished] + [findable.atlas_dataset(site, m, base) for m in atlas]
    of_atlas = dict(zip((m["slug"] for m in atlas), datasets[len(finished):]))
    jobs += [(m["slug"], f"atlas/{m['slug']}/", "plate.html", f"{m['title']}, map of {m['area']}", m) for m in atlas]

    def structured(key, where, m, title):
        """The page's schema.org data."""
        top = (site["name"], "")
        if key == "home":
            return findable.graph({"@type": "ProfilePage", "url": base, "mainEntity": findable.person(site)},
                                  {"@type": "WebSite", "name": site["name"], "url": base})
        if key in of_atlas:
            return findable.graph(of_atlas[key], findable.crumbs(base, top, ("Maps", "maps/"), ("Essencial", "atlas/"), (m["title"], where)),
                                  findable.picture(site, f"{base}atlas/img/{key}.jpg", base + where, m["alt"]))
        if m:
            film = m["video_ready"] and {
                "@type": "VideoObject", "name": m["title"], "description": m["sentence"], "uploadDate": m["date"] + "T09:00:00-03:00",
                "thumbnailUrl": f"{base}{where}{m['small']}", "contentUrl": f"{base}{where}{m['video']}"}
            return findable.graph({k: v for k, v in m["ld"].items() if k != "@context"},
                                  findable.crumbs(base, top, ("Maps", "maps/"), (m["title"], where)),
                                  m["still_ready"] and findable.picture(site, f"{base}{where}{m['still']}", base + where, m["alt"]), film)
        trail = findable.crumbs(base, top, *([("Maps", "maps/")] if key == "atlas" else []), (title, where))
        if key == "publications":
            return findable.graph(trail, *[findable.article(site, i, g["group"]) for g in shared["publications"] for i in g["items"]])
        if key == "data":
            return findable.graph(trail, {k: v for k, v in findable.catalogue(site, base, []).items() if k not in ("@context", "dataset")}
                                  | {"description": site["summaries"]["data"]})
        return findable.graph(trail)

    left = []
    for key, where, template, title, m in jobs:
        plate = m if key in plates else None
        m = None if plate else m
        summary = (findable.short(plate["text"]) if plate else findable.short(f"{m['sentence']} {m['finding']}") if m
                   else site["summaries"].get(key, site["description"]))
        share = (f"atlas/img/{key}.jpg" if plate else f"maps/{key}/{m['small']}" if m and m["still_ready"]
                 else "img/hero.jpg" if key in ("maps", "atlas", "data") else "img/portrait.jpg")
        # An Essencial map has its main page in the atlas: one address for search engines, no copies.
        ctx = shared | context(where) | dict(m=m, a=plate, key=key, title=title, canonical=plate["page"] if plate else base + where,
                                             summary=summary, share=base + share,
                                             ld=script_json(findable.clean(structured(key, where, plate or m, title))))
        body = Markup(env.get_template(template).render(ctx))
        html = env.get_template("base.html").render(ctx | {"body": body})
        left += [f"{where or 'home'}: {t}" for t in re.findall(r"<mark[^>]*>(.+?)</mark>", html)]
        dest = a.out / where / "index.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(html)
        if m:
            for f in m["files"]:
                if f["local"] and not f["href"]:
                    shutil.copy(m["folder"] / f["name"], dest.parent)
            for name in {m["small"], m["card"]}:
                if name and (m["folder"] / name).exists():
                    shutil.copy(m["folder"] / name, dest.parent)
            (dest.parent / "metadata.json").write_text(json.dumps(m["ld"], ensure_ascii=False, indent=2))
    items = "".join(
        f"<item><title>{escape(n['title'])}</title><link>{base}{('maps/' + n['map']['slug'] + '/') if n['map'] else 'news/'}</link>"
        f"<guid isPermaLink=\"false\">{n['date']}-{escape(n['title'])}</guid><description>{escape(n['text'])}</description><pubDate>"
        f"{format_datetime(datetime.fromisoformat(n['date']).replace(hour=12, tzinfo=timezone.utc))}</pubDate></item>"
        for n in news if not n["draft"])
    (a.out / "rss.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{escape(site["name"])}: news</title>'
                                   f'<link>{base}news/</link><description>{escape(site["description"])}</description>{items}</channel></rss>')
    latest = max([m["date"] for m in finished] + [m["date"] for m in atlas])
    pages = [(base + PAGES[k], latest if k in ("home", "news", "maps", "data") else None, []) for k in PAGES]
    pages += [(f"{base}maps/{m['slug']}/", m["date"], [f"{base}maps/{m['slug']}/{m['still']}"] if m["still_ready"] else []) for m in finished]
    findable.write(a.out, site, base, finished, atlas, findable.clean(datasets), pages)
    (a.out / ".nojekyll").touch()
    if site["domain"]:
        (a.out / "CNAME").write_text(site["domain"] + "\n")
    print(f"{len(jobs)} pages in {a.out}")
    if left:
        print("Still to fill in:\n  " + "\n  ".join(dict.fromkeys(left)))
        if a.release:
            shutil.rmtree(a.out)
            sys.exit("Not ready to publish: fill in the blanks above.")


main()
