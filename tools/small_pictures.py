"""Make the light pictures of a map page from its map.png (needs Pillow).

    python tools/small_pictures.py maps/2026-12-24-spring-rain

small.jpg: the whole map sheet, for the page and the lists. card.jpg: only the map, square, for the home page.
"""
import sys
from pathlib import Path

from PIL import Image

folder = Path(sys.argv[1])
sheet = Image.open(folder / "map.png").convert("RGB")
w, h = sheet.size
sheet.resize((1080, round(1080 * h / w)), Image.LANCZOS).save(folder / "small.jpg", quality=86, optimize=True)
# The map window of the shared template: 5% margins, about 70% of the height.
left, top, side = round(w * .055), round(h * .044), round(h * .69)
sheet.crop((left, top, left + side, top + side)).resize((480, 480), Image.LANCZOS).save(folder / "card.jpg", quality=84, optimize=True)
