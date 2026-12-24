"""The eight dogs of the home page, one for each tool, built from a few measures."""
from markupsafe import Markup

INK, MID, PALE, WHITE, SPOT = "#14181b", "#2f8ba4", "#b9dccb", "#f3ead0", "#ef4b2b"

# length, leg, depth, neck, coat, patch, ear, tail, snout
DOGS = [
    dict(l=92, h=44, d=40, n=26, coat=INK, patch=WHITE, ear="flop", tail="plume", s=24),   # collie
    dict(l=112, h=20, d=32, n=16, coat=MID, patch=INK, ear="long", tail="thin", s=32),     # dachshund
    dict(l=86, h=42, d=36, n=24, coat=WHITE, patch=PALE, ear="point", tail="curl", s=20),  # shiba
    dict(l=94, h=62, d=32, n=36, coat=PALE, patch=WHITE, ear="back", tail="thin", s=32),   # greyhound
    dict(l=82, h=34, d=42, n=20, coat=MID, patch=PALE, ear="point", tail="stub", s=20, beard=1),  # schnauzer
    dict(l=100, h=22, d=36, n=20, coat=PALE, patch=WHITE, ear="point", tail="stub", s=20), # corgi
    dict(l=98, h=50, d=42, n=28, coat=INK, patch=MID, ear="flop", tail="thin", s=26),      # labrador
    dict(l=88, h=40, d=42, n=26, coat=WHITE, patch=INK, ear="flop", tail="plume", s=22),   # spaniel
]
def dog(b):
    """One dog facing right, paws on y=0. Returns the drawing, its collar and its width."""
    L, h, d, n, c = b["l"], b["h"], b["d"], b["n"], b["coat"]
    far = {INK: "#33383b", MID: "#15597f", PALE: "#8cc0ab", WHITE: PALE}[c]
    w = 9 if h > 30 else 11
    top = -h - d
    leg = lambda pts, col: (f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="{w}" '
                            'stroke-linecap="round" stroke-linejoin="round"/>')
    hind = lambda x, s: f"{x},{-h-6} {x+7},{-h*.55:.0f} {x-6+s},{-h*.3:.0f} {x-4+s},-4 {x+3+s},-4"
    fore = lambda x, s: f"{x},{-h-6} {x+s*.4:.0f},{-h*.5:.0f} {x+s},-4 {x+s+6},-4"
    hx, hy = L + n * .75, top - n                       # centre of the skull
    r = 15
    o = [leg(hind(L * .2, 12), far), leg(fore(L * .8, -9), far)]
    tx, ty = 4, top + d * .3
    o.append({
        "plume": f'<path d="M{tx},{ty}C-18,{ty+2} -34,{ty-12} -40,{ty-34}C-24,{ty-34} -6,{ty-22} {tx+8},{ty-8}Z" fill="{c}"/>',
        "thin": f'<path d="M{tx+2},{ty}C-14,{ty} -24,{ty-10} -30,{ty-28}" fill="none" stroke="{c}" stroke-width="6" stroke-linecap="round"/>',
        "curl": f'<path d="M{tx+4},{ty}C-12,{ty-10} -10,{ty-36} 10,{ty-34}C24,{ty-32} 20,{ty-16} 10,{ty-18}" fill="none" stroke="{c}" stroke-width="10" stroke-linecap="round"/>',
        "stub": f'<path d="M{tx+3},{ty}L-7,{ty-14}" stroke="{c}" stroke-width="9" stroke-linecap="round"/>',
    }[b["tail"]])
    o.append(f'<path d="M0,{top+d*.5:.0f}C0,{top-2} {L*.2:.0f},{top-2} {L*.42:.0f},{top+3}C{L*.65:.0f},{top+5} {L*.75:.0f},{top-3} '
             f'{L*.92:.0f},{top-4}C{L*1.12:.0f},{top+2} {L*1.1:.0f},{-h-d*.2:.0f} {L*.92:.0f},{-h}C{L*.7:.0f},{-h+3} {L*.5:.0f},{-h-d*.18:.0f} '
             f'{L*.3:.0f},{-h-2}C0,{-h+6} 0,{-h-d*.2:.0f} 0,{top+d*.5:.0f}Z" fill="{c}"/>')
    o += [leg(hind(L * .13, -8), c), leg(fore(L * .9, 9), c)]
    o.append(f'<path d="M{L*.7:.0f},{top+4}L{hx-13:.0f},{hy-2:.0f}L{hx+7:.0f},{hy+10:.0f}L{L*1.05:.0f},{top+d*.45:.0f}Z" fill="{c}" stroke="{c}" stroke-width="6" stroke-linejoin="round"/>')
    o.append(f'<path d="M{L*1.03:.0f},{top+d*.2:.0f}C{L*1.1:.0f},{top+d*.6:.0f} {L*.98:.0f},{-h-4} {L*.86:.0f},{-h-1}C{L*.9:.0f},{top+d*.7:.0f} {L*.94:.0f},{top+d*.4:.0f} {L*1.03:.0f},{top+d*.2:.0f}Z" fill="{b["patch"]}"/>')
    s = b["s"]
    o.append(f'<circle cx="{hx}" cy="{hy}" r="{r}" fill="{c}"/>'
             f'<path d="M{hx+4},{hy-9}C{hx+12},{hy-6} {hx+r+s-6},{hy-3} {hx+r+s-3},{hy+1}C{hx+r+s},{hy+9} {hx+r+s-8},{hy+11} {hx+8},{hy+13}Z" fill="{c}"/>')
    if b.get("beard"):
        o.append(f'<path d="M{hx+10},{hy+4}L{hx+r+s-4},{hy+5}L{hx+r+s-6},{hy+20}L{hx+22},{hy+15}L{hx+18},{hy+24}L{hx+12},{hy+15}Z" fill="{b["patch"]}"/>')
    dark = c in (INK, MID)
    o.append(f'<circle cx="{hx+r+s-4}" cy="{hy+1}" r="4" fill="{WHITE if c == INK else INK}"/>'
             f'<circle cx="{hx+7}" cy="{hy-4}" r="2.4" fill="{WHITE if dark else INK}"/>')
    e = b["patch"] if c != b["patch"] and b["ear"] in ("flop", "long") else far
    o.append({
        "flop": f'<path d="M{hx-10},{hy-12}C{hx-22},{hy-6} {hx-20},{hy+12} {hx-12},{hy+14}C{hx-4},{hy+10} {hx-2},{hy-6} {hx-10},{hy-12}Z" fill="{e}"/>',
        "long": f'<path d="M{hx-8},{hy-11}C{hx-22},{hy} {hx-22},{hy+20} {hx-12},{hy+24}C{hx-2},{hy+20} {hx},{hy-2} {hx-8},{hy-11}Z" fill="{e}"/>',
        "point": f'<path d="M{hx-13},{hy-6}L{hx-11},{hy-30}L{hx+4},{hy-13}Z" fill="{c}"/><path d="M{hx-9},{hy-12}L{hx-8.5},{hy-23}L{hx-1},{hy-14}Z" fill="{far}"/>',
        "back": f'<path d="M{hx-6},{hy-12}L{hx-26},{hy-8}L{hx-10},{hy+2}Z" fill="{far}"/>',
    }[b["ear"]])
    cx, cy = (L * .88 + hx) / 2, (top + 4 + hy) / 2 + 4
    o.append(f'<path d="M{cx-12:.0f},{cy-6:.0f}L{cx+10:.0f},{cy+10:.0f}" stroke="{SPOT if c == INK else INK}" stroke-width="5" stroke-linecap="round"/>')
    return "".join(o), (cx, cy), hx + r + s


def dog_svg(i):
    """Dog number i, ready for the page."""
    return Markup(f'<svg viewBox="-46 -152 226 160" aria-hidden="true">{dog(DOGS[i % len(DOGS)])[0]}</svg>')
