"""Original garment artwork for the sample catalogue.

Every sample product image is drawn by this module as SVG and rasterised with headless
Chromium, so the repository ships no third-party photography. All drawings share one
900 x 1200 coordinate system, which also lets the landing page dress its mannequin.

Shapes are absolute-coordinate paths. The `cloth` filter turns each flat shape into fabric:
a height map (rounded edges + directional folds) is lit from the upper left.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

W, H, CX = 900, 1200, 450
NUM = re.compile(r"-?\d+(?:\.\d+)?")


def mirror(path: str) -> str:
    """Reflect an absolute path around the garment's centre line."""
    index = -1

    def flip(match: re.Match[str]) -> str:
        nonlocal index
        index += 1
        value = float(match.group())
        return f"{W - value:g}" if index % 2 == 0 else f"{value:g}"

    return NUM.sub(flip, path)


def sym(start: tuple[float, float], *segments: tuple[float, ...]) -> str:
    """Close a half outline (listed top to bottom on the right side) by mirroring it."""
    points = [start]
    out = [f"M{start[0]},{start[1]}"]
    for seg in segments:
        out.append(("L" if len(seg) == 2 else "C") + " ".join(f"{v:g}" for v in seg))
        points.append((seg[-2], seg[-1]))
    for i in range(len(segments) - 1, -1, -1):
        seg, (ex, ey) = segments[i], points[i]
        if len(seg) == 2:
            out.append(f"L{W - ex:g} {ey:g}")
        else:
            x1, y1, x2, y2, *_ = seg
            out.append(f"C{W - x2:g} {y2:g} {W - x1:g} {y1:g} {W - ex:g} {ey:g}")
    return " ".join(out) + "Z"


def shade(hex_colour: str, amount: float) -> str:
    """Lighten (amount > 0) or darken (amount < 0) a hex colour."""
    rgb = [int(hex_colour[i : i + 2], 16) for i in (1, 3, 5)]
    target = 255 if amount > 0 else 0
    return "#" + "".join(f"{round(c + (target - c) * abs(amount)):02x}" for c in rgb)


def is_dark(hex_colour: str) -> bool:
    r, g, b = (int(hex_colour[i : i + 2], 16) for i in (1, 3, 5))
    return 0.299 * r + 0.587 * g + 0.114 * b < 120


@dataclass
class Canvas:
    colour: str
    accent: str = "#f3efe6"
    pattern: str | None = None
    seed: int = 1
    folds: str = "0.0075 0.0022"
    depth: float = 26
    parts: list[str] = field(default_factory=list)
    defs: list[str] = field(default_factory=list)
    count: int = 0

    @property
    def stitch(self) -> str:
        return shade(self.colour, 0.35 if is_dark(self.colour) else -0.3)

    def part(
        self,
        path: str,
        colour: str | None = None,
        pattern: bool = True,
        inside: str = "",
        filt: str = "cloth",
        rotate: float = 0,
    ) -> None:
        """Add one piece of fabric. `inside` is markup clipped to the piece."""
        self.count += 1
        pid = f"p{self.count}"
        fill = colour or self.colour
        self.defs.append(f'<clipPath id="{pid}"><path d="{path}"/></clipPath>')
        overlay = ""
        if pattern and self.pattern:
            overlay = (
                f'<rect x="-500" y="-300" width="1900" height="1900" fill="url(#pat)" '
                f'transform="rotate({rotate} {CX} 300)"/>'
            )
        self.parts.append(
            f'<g filter="url(#{filt})"><path d="{path}" fill="{fill}"/>'
            f'<g clip-path="url(#{pid})">{overlay}{inside}</g></g>'
        )

    def line(self, path: str, dash: str = "7 5", width: float = 2, colour: str | None = None,
             opacity: float = 0.75) -> None:
        self.parts.append(
            f'<path d="{path}" fill="none" stroke="{colour or self.stitch}" stroke-width="{width}" '
            f'stroke-dasharray="{dash}" stroke-linecap="round" opacity="{opacity}"/>'
        )

    def crease(self, path: str, width: float = 3, opacity: float = 0.35) -> None:
        self.parts.append(
            f'<path d="{path}" fill="none" stroke="{shade(self.colour, -0.65)}" stroke-width="{width}" '
            f'stroke-linecap="round" opacity="{opacity}" filter="url(#soft)"/>'
        )

    def button(self, x: float, y: float, colour: str = "#efe9dc", r: float = 7) -> None:
        self.parts.append(
            f'<circle cx="{x}" cy="{y + 1.5}" r="{r + .6}" fill="#000" opacity=".28"/>'
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="{colour}"/>'
            f'<circle cx="{x}" cy="{y}" r="{r * .62}" fill="none" stroke="#000" stroke-opacity=".22"/>'
            f'<circle cx="{x - 1.8}" cy="{y}" r="1" fill="#0008"/><circle cx="{x + 1.8}" cy="{y}" r="1" fill="#0008"/>'
        )

    def svg(self) -> str:
        return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
<defs>{self._filters()}{self._pattern()}{''.join(self.defs)}</defs>
<g filter="url(#drop)">{''.join(self.parts)}</g></svg>"""

    def _filters(self) -> str:
        dark = is_dark(self.colour)
        gain, bias = (1.06, 0.05) if dark else (1.05, 0.02)
        region = 'x="-10%" y="-10%" width="120%" height="120%" color-interpolation-filters="sRGB"'

        def cloth(fid: str, freq: str, depth: float, blur: float, seed: int) -> str:
            return f"""<filter id="{fid}" {region}>
<feTurbulence type="fractalNoise" baseFrequency="{freq}" numOctaves="2" seed="{seed}" result="n"/>
<feTurbulence type="fractalNoise" baseFrequency="0.006 0.005" numOctaves="1" seed="{seed + 3}" result="wob"/>
<feDisplacementMap in="SourceGraphic" in2="wob" scale="15" xChannelSelector="R" yChannelSelector="G" result="src"/>
<feColorMatrix in="n" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1.5 0.6 0 0 -0.45" result="na"/>
<feGaussianBlur in="src" stdDeviation="{blur}" result="b"/>
<feComposite in="b" in2="na" operator="arithmetic" k1="0.1" k2="0.62" k3="0.5" result="h"/>
<feDiffuseLighting in="h" surfaceScale="{depth}" diffuseConstant="1.12" lighting-color="#fff" result="lit">
<feDistantLight azimuth="236" elevation="58"/></feDiffuseLighting>
<feGaussianBlur in="lit" stdDeviation="2.4" result="lit"/>
<feTurbulence type="fractalNoise" baseFrequency="0.8 0.6" numOctaves="1" seed="4" result="g"/>
<feColorMatrix in="g" type="matrix" values="0.13 0 0 0 0.915  0.13 0 0 0 0.915  0.13 0 0 0 0.915  0 0 0 0 1" result="grain"/>
<feComposite in="src" in2="lit" operator="arithmetic" k1="{gain}" k2="{bias}" result="c1"/>
<feComposite in="c1" in2="grain" operator="arithmetic" k1="1.03" result="c2"/>
<feComposite in="c2" in2="src" operator="in"/></filter>"""

        return (
            cloth("cloth", self.folds, self.depth, 13, self.seed)
            + cloth("trim", "0.012 0.012", 9, 5, self.seed + 7)
            + '<filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="2.4"/></filter>'
            + '<filter id="drop" x="-10%" y="-10%" width="120%" height="125%"><feDropShadow dx="6" dy="16" '
              'stdDeviation="15" flood-color="#141a33" flood-opacity=".26"/></filter>'
        )

    def _pattern(self) -> str:
        a, c = self.accent, self.colour
        d = shade(c, -0.35)
        defs = {
            "breton": (60, 44, f'<rect width="60" height="17" fill="{a}"/>'),
            "wide-stripe": (60, 120, f'<rect width="60" height="60" fill="{a}"/>'),
            "pinstripe": (26, 26, f'<rect width="3" height="26" fill="{a}" opacity=".8"/>'),
            "stripe-v": (44, 44, f'<rect width="15" height="44" fill="{a}" opacity=".85"/>'),
            "gingham": (44, 44, f'<rect width="22" height="44" fill="{a}" opacity=".5"/>'
                                f'<rect width="44" height="22" fill="{a}" opacity=".5"/>'),
            "plaid": (120, 120, f'<rect width="46" height="120" fill="{a}" opacity=".5"/>'
                                f'<rect width="120" height="46" fill="{a}" opacity=".5"/>'
                                f'<rect x="78" width="5" height="120" fill="#fff" opacity=".5"/>'
                                f'<rect y="78" width="120" height="5" fill="#fff" opacity=".5"/>'),
            "dots": (46, 46, f'<circle cx="12" cy="12" r="5" fill="{a}"/><circle cx="35" cy="35" r="5" fill="{a}"/>'),
            "bandhani": (54, 54, "".join(
                f'<circle cx="{x}" cy="{y}" r="4.2" fill="none" stroke="{a}" stroke-width="2.4"/>'
                for x, y in ((27, 8), (46, 27), (27, 46), (8, 27)))
                + f'<circle cx="27" cy="27" r="3" fill="{a}"/>'),
            "buti": (92, 92, "".join(
                f'<g transform="translate({x} {y})"><path d="M0-19C10-9 10 5 0 13C-10 5-10-9 0-19Z" fill="{a}"/>'
                f'<path d="M0-9C4-4 4 3 0 7C-4 3-4-4 0-9Z" fill="{c}"/>'
                f'<path d="M0 13V24M0 19L-7 14M0 19L7 14" stroke="{a}" stroke-width="2.2" fill="none"/></g>'
                for x, y in ((23, 27), (69, 73)))),
            "floral": (130, 130, "".join(
                f'<g transform="translate({x} {y}) rotate({r}) scale({s})">'
                + "".join(f'<ellipse cy="-13" rx="7.5" ry="12" fill="{a}" transform="rotate({k})"/>' for k in range(0, 360, 72))
                + f'<circle r="5" fill="{d}"/><path d="M14 14C26 14 32 24 32 34C20 34 14 26 14 14Z" fill="{d}" opacity=".75"/></g>'
                for x, y, r, s in ((32, 34, 0, 1), (98, 92, 40, .85), (102, 24, 80, .5), (28, 98, 20, .5)))),
            "ikat": (80, 96, f'<path d="M40 4L70 48L40 92L10 48Z" fill="{a}" opacity=".9"/>'
                             f'<path d="M40 24L56 48L40 72L24 48Z" fill="{c}"/>'
                             f'<path d="M40 38L47 48L40 58L33 48Z" fill="{a}"/>'),
            "denim": (7, 7, f'<path d="M-1 8L8-1" stroke="{shade(c, .32)}" stroke-width="1.3" opacity=".6"/>'),
            "rib": (13, 13, f'<rect width="4.5" height="13" fill="{d}" opacity=".42"/>'),
        }
        if not self.pattern:
            return ""
        w, h, body = defs[self.pattern]
        return f'<pattern id="pat" width="{w}" height="{h}" patternUnits="userSpaceOnUse">{body}</pattern>'


# --------------------------------------------------------------------------- shared pieces


def neck_back(c: Canvas, depth: float = 248, half: float = 88, top: float = 205, colour: str | None = None) -> None:
    """The inside of the back neck, visible through the front neckline."""
    inner = shade(colour or c.colour, -0.34)
    c.part(sym((CX, top + 14), (CX + half * .55, top + 14, CX + half * .85, top + 6, CX + half, top - 2),
               (CX + half * .8, depth), (CX, depth + 14)), colour=inner, pattern=False, filt="trim")
    c.parts.append(f'<rect x="{CX - 23}" y="{top + 21}" width="46" height="19" rx="1.5" fill="#f4f1ea"/>'
                   f'<rect x="{CX - 14}" y="{top + 29}" width="28" height="3" fill="#1d2a5e"/>')


def sleeves(c: Canvas, length: str, wide: float = 0, cuff: str | None = None, colour: str | None = None,
            ribbed: bool = True) -> None:
    if length == "none":
        return
    if length == "short":
        path = f"M628 240C700 262 748 372 {792 + wide} 508C758 534 712 548 {668 + wide / 2} 550C660 500 652 460 648 420Z"
        hem = f"M{782 + wide} 492C750 515 706 528 {668 + wide / 2} 531"
    elif length == "elbow":
        path = f"M628 240C704 262 750 400 {796 + wide} 640C764 660 716 668 {676 + wide / 2} 667C670 560 656 480 648 420Z"
        hem = f"M{792 + wide} 620C756 641 712 649 {674 + wide / 2} 648"
    else:
        path = (f"M628 240C716 262 748 420 {776 + wide} 610C790 730 802 850 {806 + wide} 942"
                f"C782 954 750 957 {726 + wide} 953C716 840 700 720 {684 + wide / 2} 610C668 530 654 470 648 420Z")
        hem = f"M{804 + wide} 922C780 933 752 936 {726 + wide} 932"
    for p, h, rot in ((path, hem, -14), (mirror(path), mirror(hem), 14)):
        c.part(p, colour=colour, rotate=rot)
        if not cuff:
            c.line(h)
    if cuff and length == "long":
        band = (f"M{808 + wide} 918C782 930 752 933 {722 + wide} 929L{727 + wide} 992"
                f"C752 997 780 995 {803 + wide} 985Z")
        for p in (band, mirror(band)):
            c.part(p, colour=cuff, pattern=False, filt="trim", inside=ribs(cuff) if ribbed else "")


def ribs(colour: str) -> str:
    return "".join(f'<rect x="{x}" y="0" width="3" height="1200" fill="{shade(colour, -.4)}" opacity=".35"/>'
                   for x in range(0, 900, 9))


def torso(neck_y: float, neck_x: float, hem: float, waist: float, hem_w: float, shoulder: float = 214,
          neck_top: float = 203, v: bool = False, hem_curve: float = 14) -> str:
    x = CX + neck_x
    neck = (CX + neck_x * .45, neck_y - 42, x - 6, neck_top + 40, x, neck_top) if v else \
           (CX + neck_x * .66, neck_y, x - 6, neck_top + 34, x, neck_top)
    return sym((CX, neck_y), neck, (CX + shoulder, 252),
               (CX + shoulder - 14, 310, CX + shoulder - 16, 372, CX + shoulder - 8, 436),
               (CX + waist, 600, CX + waist + 2, 760, CX + hem_w, hem),
               (CX + hem_w * .65, hem + hem_curve, CX + hem_w * .3, hem + hem_curve + 3, CX, hem + hem_curve + 3))


def neck_band(c: Canvas, neck_y: float, neck_x: float, colour: str, width: float = 15, v: bool = False,
              top: float = 203) -> None:
    x = CX + neck_x
    if v:
        d = f"M{x} {top}C{x - 6} {top + 40} {CX + neck_x * .45} {neck_y - 42} {CX} {neck_y}"
    else:
        d = f"M{x} {top}C{x - 6} {top + 34} {CX + neck_x * .66} {neck_y} {CX} {neck_y}"
    for p in (d, mirror(d)):
        c.parts.append(f'<path d="{p}" fill="none" stroke="{colour}" stroke-width="{width}" filter="url(#trim)"/>')


# --------------------------------------------------------------------------- garments


def tee(c: Canvas, sleeve="short", neck="crew", fit="regular", graphic=None, back=False, panel=None, contrast=None,
        hem=985, pocket=False):
    waist, hem_w, wide = {"regular": (198, 208, 0), "oversized": (222, 226, 26), "slim": (164, 186, -14)}[fit]
    neck_y, neck_x, v = {"crew": (262, 86, False), "v": (352, 82, True), "scoop": (330, 108, False),
                         "polo": (262, 80, False), "boat": (236, 128, False)}[neck]
    if back:
        neck_y, v = 226, False
    trim = contrast or shade(c.colour, -0.1)
    sleeves(c, sleeve, wide, colour=contrast)
    if not back:
        neck_back(c, neck_y, half=neck_x)
    inside = ""
    if panel:
        side = "M640 420C600 560 604 780 640 1010L760 1010L760 420Z"
        inside += f'<path d="{side}" fill="{panel}"/><path d="{mirror(side)}" fill="{panel}"/>'
    if graphic and not back:
        inside += graphic
    c.part(torso(neck_y, neck_x, hem, waist, hem_w, v=v), inside=inside)
    c.line(f"M{CX - hem_w + 5} {hem - 22}C{CX - 120} {hem - 4} {CX + 120} {hem - 4} {CX + hem_w - 5} {hem - 22}")
    c.crease("M654 252C641 310 640 372 646 436", 3, .4)
    c.crease(mirror("M654 252C641 310 640 372 646 436"), 3, .4)
    if neck == "polo" and not back:
        c.part("M432 250L468 250L468 420L432 420Z", colour=trim, pattern=False, filt="trim")
        for y in (300, 345, 390):
            c.button(CX, y)
        collar(c, trim)
    elif neck == "polo":
        c.part("M352 212C400 188 500 188 548 212L556 252C500 232 400 232 344 252Z", colour=trim, pattern=False, filt="trim")
    else:
        neck_band(c, neck_y, neck_x, trim, 17 if neck != "boat" else 9, v)
    if pocket and not back:
        c.part("M512 410L606 410L606 500L559 522L512 500Z", filt="trim")
        c.line("M517 424L601 424")


def collar(c: Canvas, colour: str, spread: float = 0, pattern: bool = False) -> None:
    leaf = f"M{CX} 252C{CX + 34} 238 {CX + 66} 212 {CX + 76} 184C{CX + 98} 196 {CX + 112} 216 {CX + 120} 240L{CX + 74 + spread} 318Z"
    for p in (leaf, mirror(leaf)):
        c.part(p, colour=colour, pattern=pattern, filt="trim")
        c.line(p, width=1.6, opacity=.4)


def shirt(c: Canvas, sleeve="long", fit="regular", back=False, pockets=1, camp=False, hem=1000):
    waist, hem_w = {"regular": (196, 206), "slim": (166, 188), "boxy": (214, 218)}[fit]
    sleeves(c, sleeve, cuff=None if sleeve != "long" else c.colour, ribbed=False)
    if not back:
        neck_back(c, half=80)
    body = sym((CX, 262 if not back else 220), (CX + 40, 256 if not back else 220, CX + 70, 230 if not back else 214, CX + 80, 203), (CX + 214, 252),
               (CX + 200, 310, CX + 198, 372, CX + 206, 436),
               (CX + waist, 600, CX + waist, 760, CX + hem_w, hem - 55),
               (CX + hem_w - 12, hem + 10, CX + 90, hem + 42, CX, hem + 42))
    c.part(body)
    c.crease("M654 252C641 310 640 372 646 436", 3, .42)
    c.crease(mirror("M654 252C641 310 640 372 646 436"), 3, .42)
    if back:
        c.line("M246 330C380 350 520 350 654 330", "none", 2.5)
        c.crease(f"M{CX - 14} 345L{CX - 16} 1020", 3, .3)
        c.crease(f"M{CX + 14} 345L{CX + 16} 1020", 3, .3)
        c.part("M358 214C405 186 495 186 542 214L560 262C500 236 400 236 340 262Z", filt="trim")
        return
    c.part(f"M{CX - 20} 262L{CX + 20} 262L{CX + 20} {hem + 41}L{CX - 20} {hem + 41}Z", filt="trim")
    c.line(f"M{CX - 15} 280V{hem + 34}".replace("V", f"L{CX - 15} "), width=1.5)
    c.line(f"M{CX + 15} 280L{CX + 15} {hem + 34}", width=1.5)
    for y in range(312 if not camp else 390, hem, 104):
        c.button(CX, y)
    for side in range(pockets):
        p = "M518 412L614 412L614 508L566 530L518 508Z"
        c.part(p if side == 0 else mirror(p), filt="trim")
        c.line("M523 430L609 430" if side == 0 else mirror("M523 430L609 430"))
    if camp:
        lapel = f"M{CX} 368C{CX + 30} 310 {CX + 66} 240 {CX + 74} 188C{CX + 100} 200 {CX + 116} 220 {CX + 124} 246L{CX + 96} 300L{CX + 112} 322Z"
        for p in (lapel, mirror(lapel)):
            c.part(p, filt="trim")
    else:
        collar(c, c.colour, pattern=bool(c.pattern))


def hoodie(c: Canvas, zip_front=False, back=False, crop=0):
    hem = 940 - crop
    rib = shade(c.colour, -0.08)
    sleeves(c, "long", 10, cuff=rib)
    hood = sym((CX, 118), (CX + 92, 118, CX + 138, 170, CX + 132, 262), (CX + 96, 330), (CX, 340))
    c.part(hood)
    if not back:
        c.part(sym((CX, 158), (CX + 62, 158, CX + 92, 204, CX + 84, 268), (CX + 50, 316), (CX, 330)),
               colour=shade(c.colour, -0.42), pattern=False, filt="trim")
    c.part(torso(322 if not back else 292, 104, hem, 212, 208, shoulder=218, neck_top=222))
    band = sym((CX, hem - 4), (CX + 212, hem - 14), (CX + 200, hem + 58), (CX, hem + 72))
    c.part(band, colour=rib, pattern=False, filt="trim", inside=ribs(rib))
    c.crease("M656 256C643 310 642 372 648 436", 3, .42)
    c.crease(mirror("M656 256C643 310 642 372 648 436"), 3, .42)
    if back:
        return
    front = sym((CX, 354), (CX + 46, 346, CX + 100, 300, CX + 124, 226), (CX + 92, 214), (CX + 74, 280, CX + 34, 318, CX, 326))
    c.part(front, filt="trim")
    if zip_front:
        c.parts.append(f'<path d="M{CX} 338L{CX} {hem + 66}" stroke="{shade(c.colour, -.5)}" stroke-width="15"/>'
                       f'<path d="M{CX} 338L{CX} {hem + 66}" stroke="#d3d6de" stroke-width="7" stroke-dasharray="3 3"/>'
                       f'<rect x="{CX - 5}" y="352" width="10" height="34" rx="4" fill="#c9ccd4"/>')
        pocket = f"M{CX + 34} {hem - 40}L{CX + 40} {hem - 190}L{CX + 104} {hem - 190}L{CX + 164} {hem - 96}L{CX + 164} {hem - 40}Z"
        for p in (pocket, mirror(pocket)):
            c.part(p, filt="trim")
            c.line(p, width=1.6)
    else:
        pocket = sym((CX, hem - 200), (CX + 106, hem - 200), (CX + 166, hem - 100), (CX + 166, hem - 32), (CX, hem - 28))
        c.part(pocket, filt="trim")
        c.line(pocket, width=1.8)
        for x, bend in ((CX - 34, -10), (CX + 34, 12)):
            c.parts.append(f'<path d="M{x} 336C{x + bend} 400 {x + bend} 450 {x + bend / 2} 505" stroke="#000" opacity=".22" '
                           f'stroke-width="9" fill="none" stroke-linecap="round" transform="translate(3 4)"/>'
                           f'<path d="M{x} 336C{x + bend} 400 {x + bend} 450 {x + bend / 2} 505" stroke="{c.accent}" '
                           f'stroke-width="7" fill="none" stroke-linecap="round"/>')


def bomber(c: Canvas, back=False, crop=0, stripe=None):
    hem, rib = 910 - crop, stripe or shade(c.colour, -0.22)
    sleeves(c, "long", 6, cuff=rib)
    if not back:
        neck_back(c, half=78)
    c.part(torso(272 if not back else 226, 86, hem, 212, 204, shoulder=216))
    band = sym((CX, hem + 2), (CX + 208, hem - 12), (CX + 196, hem + 58), (CX, hem + 72))
    c.part(band, colour=rib, pattern=False, filt="trim", inside=ribs(rib))
    c.crease("M656 254C643 310 642 372 648 436", 3, .45)
    c.crease(mirror("M656 254C643 310 642 372 648 436"), 3, .45)
    if back:
        c.part("M356 214C405 190 495 190 544 214L552 256C500 236 400 236 348 256Z", colour=rib, pattern=False, filt="trim", inside=ribs(rib))
        return
    stand = f"M{CX} 306L{CX} 262C{CX + 38} 250 {CX + 68} 222 {CX + 78} 186L{CX + 104} 210C{CX + 96} 262 {CX + 52} 300 {CX} 306Z"
    for p in (stand, mirror(stand)):
        c.part(p, colour=rib, pattern=False, filt="trim", inside=ribs(rib))
    c.parts.append(f'<path d="M{CX} 284L{CX} {hem + 70}" stroke="{shade(c.colour, -.55)}" stroke-width="17"/>'
                   f'<path d="M{CX} 284L{CX} {hem + 70}" stroke="#d8c48a" stroke-width="6" stroke-dasharray="3 3"/>'
                   f'<rect x="{CX - 5}" y="300" width="10" height="36" rx="4" fill="#d8c48a"/>')
    for p in ("M560 690L622 800", mirror("M560 690L622 800")):
        c.parts.append(f'<path d="{p}" stroke="{shade(c.colour, -.6)}" stroke-width="13" stroke-linecap="round" opacity=".75"/>')
        c.line(p, "none", 3, shade(c.colour, .25))


def trucker(c: Canvas, back=False, crop=0):
    hem = 900 - crop
    sleeves(c, "long", 4, cuff=shade(c.colour, -.06), ribbed=False)
    if not back:
        neck_back(c, half=80)
    c.part(torso(262 if not back else 224, 80, hem, 196, 196, shoulder=214))
    c.part(sym((CX, hem - 6), (CX + 200, hem - 20), (CX + 196, hem + 40), (CX, hem + 54)), filt="trim")
    c.line(f"M{CX - 194} {hem - 6}C{CX - 60} {hem + 10} {CX + 60} {hem + 10} {CX + 194} {hem - 6}", colour="#d9a34a")
    c.crease("M654 254C641 310 640 372 646 436", 3, .5)
    c.crease(mirror("M654 254C641 310 640 372 646 436"), 3, .5)
    gold = "#dba650"
    c.line("M248 402C380 416 520 416 652 402", "8 4", 2.4, gold)
    if back:
        for p in (f"M560 408L528 {hem - 20}", mirror(f"M560 408L528 {hem - 20}")):
            c.line(p, "8 4", 2.4, gold)
        c.part("M358 214C405 186 495 186 542 214L560 262C500 236 400 236 340 262Z", filt="trim")
        return
    for p in (f"M590 520L548 {hem - 14}", f"M520 520L506 {hem - 10}"):
        c.line(p, "8 4", 2.4, gold)
        c.line(mirror(p), "8 4", 2.4, gold)
    flap = "M494 404L618 400L618 446L556 474L494 448Z"
    for p in (flap, mirror(flap)):
        c.part(p, filt="trim")
        c.line(p, "8 4", 2, gold)
    c.button(556, 452, "#c79a55", 8); c.button(344, 452, "#c79a55", 8)
    c.part(f"M{CX - 22} 262L{CX + 22} 262L{CX + 22} {hem + 53}L{CX - 22} {hem + 53}Z", filt="trim")
    c.line(f"M{CX + 17} 280L{CX + 17} {hem + 40}", "8 4", 2, gold)
    for y in range(330, hem + 40, 112):
        c.button(CX, y, "#c79a55", 9)
    collar(c, c.colour, 8, pattern=True)


def blazer(c: Canvas, back=False, women=False):
    hem = 990 if not women else 950
    waist = 176 if not women else 150
    sleeves(c, "long", -4)
    if not back:
        c.part(sym((CX, 230), (CX + 84, 200), (CX + 60, 420), (CX, 620)), colour="#f2f1ee", pattern=False)
        half = (f"M{CX + 84} 200L{CX + 216} 250C{CX + 202} 310 {CX + 200} 372 {CX + 208} 436C{CX + waist} 600 {CX + waist + 6} 760 {CX + 204} {hem}"
                f"C{CX + 150} {hem + 16} {CX + 70} {hem + 22} {CX + 34} {hem - 4}C{CX + 6} {hem - 60} {CX - 16} 800 {CX - 22} 640L{CX - 8} 560Z")
        c.part(mirror(half)); c.part(half)
        lapel = f"M{CX + 80} 186C{CX + 104} 196 {CX + 122} 216 {CX + 130} 244L{CX + 118} 330L{CX + 160} 356L{CX + 128} 430L{CX - 12} 640C{CX + 30} 500 {CX + 66} 330 {CX + 80} 186Z"
        for p in (mirror(lapel), lapel):
            c.part(p, filt="trim", rotate=-20)
        c.line(f"M{CX + 118} 330L{CX + 76} 356", "none", 2.4, shade(c.colour, -.6))
        c.line(mirror(f"M{CX + 118} 330L{CX + 76} 356"), "none", 2.4, shade(c.colour, -.6))
        c.button(CX - 2, 668, shade(c.colour, -.55), 11); c.button(CX + 8, 752, shade(c.colour, -.55), 11)
        flap = f"M{CX + 70} 770L{CX + 176} 760L{CX + 178} 800L{CX + 72} 812Z"
        for p in (flap, mirror(flap)):
            c.part(p, filt="trim")
        c.part(f"M{CX + 92} 470L{CX + 164} 458L{CX + 166} 476L{CX + 94} 490Z", filt="trim")
    else:
        c.part(torso(220, 84, hem, waist, 204, shoulder=216))
        c.crease(f"M{CX} 232L{CX} {hem + 10}", 3, .5)
        c.part("M358 214C405 186 495 186 542 214L560 262C500 236 400 236 340 262Z", filt="trim")
    c.crease("M656 254C643 310 642 372 648 436", 3, .5)
    c.crease(mirror("M656 254C643 310 642 372 648 436"), 3, .5)


def bottoms(c: Canvas, kind="jeans", back=False, stripe=None):
    hip, knee, ankle, end, rise = {
        "jeans": (176, 146, 132, 1100, 470), "slim": (166, 124, 104, 1090, 465), "wide": (178, 190, 214, 1100, 470),
        "chino": (174, 140, 118, 1090, 470), "jogger": (178, 144, 100, 1060, 480), "tights": (150, 104, 74, 1070, 440),
        "shorts": (186, 0, 214, 640, 440), "palazzo": (176, 214, 262, 1090, 460),
    }[kind]
    top, wb = 150, 118 if kind == "tights" else 134
    if kind == "shorts":
        leg = f"M{CX} {top}L{CX + wb} {top - 6}C{CX + 168} 280 {CX + hip} 420 {CX + ankle} {end}C{CX + 150} {end + 16} {CX + 70} {end + 18} {CX + 16} {end + 10}L{CX} {rise}Z"
    else:
        inner = 16 if ankle < 150 else 6
        leg = (f"M{CX} {top}L{CX + wb} {top - 6}C{CX + hip} 260 {CX + hip + 10} 400 {CX + hip + 4} 520"
               f"C{CX + knee + 22} 740 {CX + ankle + 34} 900 {CX + ankle + 20} {end}"
               f"C{CX + ankle - 20} {end + 13} {CX + inner + 40} {end + 14} {CX + inner + 14} {end + 8}"
               f"C{CX + inner + 4} 900 {CX + inner} 700 {CX} {rise}Z")
    if not back:
        c.part(sym((CX, top + 4), (CX + wb - 8, top - 4), (CX + wb - 10, top + 40), (CX, top + 46)),
               colour=shade(c.colour, -.4), pattern=False, filt="trim")
    c.parts.append('<g>')
    stripe_mark = ""
    if stripe:
        stripe_mark = (f'<path d="M{CX + wb - 12} {top - 6}C{CX + hip - 14} 260 {CX + hip - 6} 400 {CX + hip - 12} 520'
                       f'C{CX + knee + 6} 740 {CX + ankle + 16} 900 {CX + ankle + 3} {end + 10}" stroke="{stripe}" stroke-width="13" fill="none"/>')
    c.part(leg, inside=stripe_mark)
    c.part(mirror(leg), inside=stripe_mark and re.sub(r'd="([^"]+)"', lambda m: f'd="{mirror(m.group(1))}"', stripe_mark))
    c.parts.append('</g>')
    c.crease(f"M{CX} {top + 40}C{CX + 3} 300 {CX + 1} 400 {CX} {rise}", 3.4, .55)
    denim = kind in ("jeans", "slim", "wide") and c.pattern == "denim"
    thread = "#dba650" if denim else c.stitch
    if kind in ("jogger", "tights", "shorts", "palazzo"):
        band = sym((CX, top + 2), (CX + wb + 1, top - 8), (CX + wb + 9, top + 40), (CX, top + 50))
        c.part(band, filt="trim", pattern=False, colour=shade(c.colour, -.06), inside=ribs(c.colour) if kind != "tights" else "")
        if kind in ("jogger", "shorts") and not back:
            for x, e in ((CX - 12, 300), (CX + 14, 320)):
                c.parts.append(f'<path d="M{x} {top + 26}C{x - 6} 230 {x + 8} 260 {x + 2} {e}" stroke="{c.accent}" stroke-width="6" fill="none" stroke-linecap="round"/>')
        if kind == "jogger":
            cuff = f"M{CX + ankle + 24} {end - 14}C{CX + 90} {end + 2} {CX + 60} {end + 2} {CX + 24} {end - 4}L{CX + 30} {end + 48}C{CX + 60} {end + 54} {CX + 90} {end + 52} {CX + ankle + 12} {end + 42}Z"
            for p in (cuff, mirror(cuff)):
                c.part(p, filt="trim", pattern=False, colour=shade(c.colour, -.06), inside=ribs(c.colour))
        else:
            hem = f"M{CX + ankle + (0 if kind == 'shorts' else 18)} {end - 20}C{CX + ankle * .7} {end - 5} {CX + 60} {end - 4} {CX + 24} {end - 10}"
            c.line(hem); c.line(mirror(hem))
        if kind in ("jogger", "shorts"):
            for p in (f"M{CX + wb - 6} {top + 60}L{CX + hip - 12} {top + 190}",):
                for q in (p, mirror(p)):
                    c.crease(q, 4, .5)
        return
    band = sym((CX, top + 2), (CX + wb + 1, top - 8), (CX + wb + 7, top + 38), (CX, top + 48))
    c.part(band, filt="trim")
    c.line(f"M{CX - wb - 4} {top + 32}C{CX - 50} {top + 43} {CX + 50} {top + 43} {CX + wb + 4} {top + 32}", "8 4", 2.2, thread)
    for x, dy in ((CX - 92, 4), (CX + 92, 4), (CX - 40, 9), (CX + 40, 9)):
        if back or abs(x - CX) > 50:
            c.part(f"M{x - 7} {top - 9 + dy}L{x + 7} {top - 9 + dy}L{x + 7} {top + 42 + dy}L{x - 7} {top + 42 + dy}Z", filt="trim")
    hem = f"M{CX + ankle + 20} {end - 22}C{CX + ankle * .8} {end - 8} {CX + 70} {end - 7} {CX + 30} {end - 13}"
    c.line(hem, "8 4", 2.2, thread); c.line(mirror(hem), "8 4", 2.2, thread)
    if back:
        pocket = f"M{CX + 40} 268L{CX + 138} 262L{CX + 140} 366L{CX + 92} 392L{CX + 42} 370Z"
        for p in (pocket, mirror(pocket)):
            c.part(p, filt="trim"); c.line(p, "8 4", 2.2, thread)
        c.line(f"M{CX - 158} 232C{CX - 80} 252 {CX - 30} 262 {CX} 274C{CX + 30} 262 {CX + 80} 252 {CX + 158} 232", "8 4", 2.2, thread)
        return
    pocket = f"M{CX + 58} {top + 46}C{CX + 66} 236 {CX + 110} 262 {CX + 158} 262" if denim else f"M{CX + 104} {top + 42}L{CX + 150} 296"
    for p in (pocket, mirror(pocket)):
        c.crease(p, 5, .5); c.line(p, "8 4", 2.2, thread)
    c.line(f"M{CX + 32} {top + 48}C{CX + 36} 280 {CX + 34} 350 {CX + 4} 384", "8 4", 2.2, thread)
    c.button(CX, top + 23, "#c79a55" if denim else shade(c.colour, -.4), 9)
    if not denim:
        for x in (CX + 96, CX - 96):
            c.crease(f"M{x} 300C{x} 600 {x - 2} 800 {x - (x - CX) * .1} {end - 20}", 3, .3)


def border_inside(y: float, h: float, colour: str, line: str) -> str:
    """A woven border drawn across a hem; clipped by the garment outline."""
    motif = "".join(f'<path d="M{x} {y + h - 13}L{x + 13} {y + 15}L{x + 26} {y + h - 13}Z" fill="{line}"/>' for x in range(60, 860, 30))
    return (f'<g transform="translate(0 0)"><rect x="0" y="{y}" width="900" height="{h}" fill="{colour}"/>'
            f'<rect x="0" y="{y + 5}" width="900" height="4" fill="{line}"/>{motif}'
            f'<rect x="0" y="{y + h - 8}" width="900" height="4" fill="{line}"/></g>')


def kurta(c: Canvas, back=False, women=False, sleeve="long", border=None, yoke=False, length=1090):
    waist, hem_w = (152, 240) if women else (192, 222)
    sleeves(c, sleeve, -8 if women else 0)
    if not back:
        neck_back(c, 300 if women else 248, half=70)
    inside = border_inside(length - 78, 74, border, c.accent) if border else ""
    neck_y = 224 if back else (300 if women else 236)
    c.part(torso(neck_y, 74, length, waist, hem_w, v=women and not back, hem_curve=10), inside=inside)
    c.crease("M654 252C641 310 640 372 646 436", 3, .42)
    c.crease(mirror("M654 252C641 310 640 372 646 436"), 3, .42)
    slit = f"M{CX + hem_w - 26} 800C{CX + hem_w - 14} 900 {CX + hem_w - 10} 1000 {CX + hem_w - 8} {length}"
    if not women:
        for p in (slit, mirror(slit)):
            c.crease(p, 3, .35)
    if back:
        c.line(f"M{CX - 200} 318C{CX - 80} 334 {CX + 80} 334 {CX + 200} 318", "none", 2, opacity=.45)
        return
    trim = border or shade(c.colour, -.12)
    if women:
        neck_band(c, neck_y, 74, c.accent if border or yoke else trim, 14, True)
        end = 520
        c.part(f"M{CX - 13} 296L{CX + 13} 296L{CX + 13} {end}L{CX - 13} {end}Z", colour=trim, pattern=False, filt="trim")
    else:
        end = 560
        c.part(f"M{CX - 24} 240L{CX + 24} 240L{CX + 24} {end}L{CX} {end + 24}L{CX - 24} {end}Z", colour=trim, pattern=False, filt="trim")
        c.line(f"M{CX - 18} 262L{CX - 18} {end}L{CX} {end + 15}L{CX + 18} {end}L{CX + 18} 262", width=1.8)
        stand = f"M{CX + 3} 262C{CX + 36} 250 {CX + 62} 226 {CX + 72} 184L{CX + 92} 206C{CX + 84} 250 {CX + 44} 288 {CX + 3} 294Z"
        for p in (stand, mirror(stand)):
            c.part(p, colour=trim, pattern=False, filt="trim")
    if yoke:
        for r, w in ((0, 3), (13, 2)):
            y = f"M{CX + 92 + r} 214C{CX + 100 + r} 330 {CX + 64 + r} 430 {CX} {end + 26 + r}"
            c.line(y, "2 8", w + 3, c.accent, 1); c.line(mirror(y), "2 8", w + 3, c.accent, 1)
    for y in range(318 if women else 312, end - 10, 58):
        c.button(CX, y, c.accent, 7)


def dress(c: Canvas, style="flare", back=False, sleeve="none", belt=None, tiers=False):
    hem, hem_w = {"flare": (960, 330), "maxi": (1110, 290), "shift": (900, 214), "shirt": (960, 250)}[style]
    if style == "shift":
        sleeves(c, sleeve, -10)
        if not back:
            neck_back(c, half=100)
        c.part(torso(228 if back else 262, 104, hem, 176, 214))
        neck_band(c, 228 if back else 262, 104, shade(c.colour, -.12), 9)
        c.crease("M654 252C641 310 640 372 646 436", 3, .4); c.crease(mirror("M654 252C641 310 640 372 646 436"), 3, .4)
        c.line(f"M{CX - 206} {hem - 20}C{CX - 80} {hem - 3} {CX + 80} {hem - 3} {CX + 206} {hem - 20}")
        return
    armless = sleeve == "none"
    sleeves(c, sleeve, -16)
    if not back:
        neck_back(c, 330, half=92 if not armless else 100, top=205)
    skirt = sym((CX, 560), (CX + 136, 552), (CX + 176, 680, CX + hem_w - 50, 840, CX + hem_w, hem - 26),
                (CX + hem_w * .7, hem + 14, CX + hem_w * .35, hem + 26, CX, hem + 26))
    c.part(skirt)
    for k in (.2, .48, .76):
        top_x, low = CX + 136 * k, CX + hem_w * k
        d = f"M{top_x} 580C{top_x + 14} 700 {low - 14} 850 {low} {hem + 4}"
        c.crease(d, 5, .3); c.crease(mirror(d), 5, .3)
    if tiers:
        for y, w in ((720, .58), (hem - 120, .86)):
            t = f"M{CX - hem_w * w} {y}C{CX - 100} {y + 22} {CX + 100} {y + 22} {CX + hem_w * w} {y}"
            c.crease(t, 7, .45); c.line(t, "3 6", 3)
    neck_y = 232 if back else 330
    if armless:
        bodice = sym((CX, neck_y), (CX + 60, neck_y - 8, CX + 92, 270, CX + 96, 200), (CX + 146, 214),
                     (CX + 140, 300, CX + 146, 360, CX + 184, 420), (CX + 160, 480, CX + 140, 520, CX + 138, 572), (CX, 584))
    else:
        bodice = sym((CX, neck_y), (CX + 40, neck_y - 30, CX + 82, 260, CX + 90, 203), (CX + 212, 252),
                     (CX + 198, 310, CX + 196, 372, CX + 200, 430), (CX + 168, 480, CX + 142, 520, CX + 138, 572), (CX, 584))
    c.part(bodice)
    if not armless:
        c.crease("M652 252C639 310 640 372 644 430", 3, .4); c.crease(mirror("M652 252C639 310 640 372 644 430"), 3, .4)
    if not back:
        for p in (f"M{CX + 62} 560C{CX + 66} 500 {CX + 72} 460 {CX + 84} 430",):
            c.crease(p, 3, .3); c.crease(mirror(p), 3, .3)
    sash = belt or shade(c.colour, -.12)
    c.part(sym((CX, 552), (CX + 142, 544), (CX + 144, 584), (CX, 594)), colour=sash, pattern=False, filt="trim")
    if style == "shirt" and not back:
        c.part(f"M{CX - 18} 300L{CX + 18} 300L{CX + 18} {hem + 24}L{CX - 18} {hem + 24}Z", filt="trim")
        for y in list(range(350, 540, 62)) + list(range(630, hem, 74)):
            c.button(CX, y)
        collar(c, c.colour, 6, pattern=bool(c.pattern))
    elif belt and not back:
        for p in (f"M{CX + 40} 590C{CX + 52} 660 {CX + 46} 720 {CX + 60} 780L{CX + 38} 786C{CX + 28} 720 {CX + 34} 660 {CX + 24} 590Z",
                  f"M{CX + 22} 590C{CX + 18} 650 {CX + 2} 700 {CX + 4} 740L{CX - 18} 736C{CX - 16} 690 {CX + 2} 640 {CX + 6} 590Z"):
            c.part(p, colour=belt, pattern=False, filt="trim")
        c.part(f"M{CX + 6} 550L{CX + 48} 548L{CX + 50} 596L{CX + 6} 598Z", colour=belt, pattern=False, filt="trim")


def skirt(c: Canvas, back=False, style="pleated"):
    top, hem, hw = 190, (980 if style == "pleated" else 760), (290 if style == "pleated" else 190)
    c.part(sym((CX, top + 20), (CX + 130, top + 10), (CX + 170, 400, CX + hw - 30, 700, CX + hw, hem),
               (CX + hw * .66, hem + 24, CX + hw * .3, hem + 32, CX, hem + 32)))
    if style == "pleated":
        for i in range(-7, 8):
            c.crease(f"M{CX + i * 17} {top + 60}C{CX + i * 22} 480 {CX + i * 33} 740 {CX + i * 38} {hem + 24 - abs(i) * 2.4}", 5, .42)
    else:
        c.line(f"M{CX - hw + 6} {hem - 14}C{CX - 60} {hem + 10} {CX + 60} {hem + 10} {CX + hw - 6} {hem - 14}")
        if not back:
            c.crease(f"M{CX + 60} {top + 60}C{CX + 70} 460 {CX + 66} 640 {CX + 62} {hem + 28}", 4, .5)
    c.part(sym((CX, top + 6), (CX + 131, top - 4), (CX + 138, top + 52), (CX, top + 62)), filt="trim", pattern=False, colour=shade(c.colour, -.08))


def saree(c: Canvas, back=False, border="#c99a2e", blouse=None):
    """Draped saree: fitted blouse, pleated skirt and a pallu crossing to the left shoulder."""
    blouse = blouse or border
    gold = c.accent
    for p in ("M598 236C660 252 690 320 716 420C688 440 660 448 634 448C622 400 612 360 604 330Z",):
        for q in (p, mirror(p)):
            c.part(q, colour=blouse, pattern=False)
    c.part(sym((CX, 316 if not back else 280), (CX + 60, 310, CX + 88, 260, CX + 94, 206), (CX + 176, 238),
               (CX + 160, 320, CX + 160, 380, CX + 170, 420), (CX + 150, 470, CX + 132, 490, CX + 130, 520), (CX, 530)),
           colour=blouse, pattern=False)
    hem = 1110
    lower = sym((CX, 520), (CX + 132, 514), (CX + 186, 620, CX + 200, 900, CX + 214, hem - 10),
                (CX + 140, hem + 16, CX + 60, hem + 20, CX, hem + 20))
    c.part(lower, inside=border_inside(hem - 84, 110, border, gold))
    for i, x in enumerate(range(-70, 60, 21)):
        c.crease(f"M{CX - 10 + x * .45} 540C{CX + x * .7} 720 {CX + x} 900 {CX + x * 1.25} {hem + 12}", 5, .5)
    if back:
        pallu = "M300 220C340 214 380 216 412 226C470 420 560 640 640 900L520 930C440 700 350 480 300 220Z"
    else:
        pallu = "M586 512C600 560 610 610 604 652C520 610 420 560 322 545C300 430 296 320 296 226C326 206 372 204 408 214C420 330 480 440 586 512Z"
    c.part(pallu)
    if not back:
        for k in range(1, 5):
            c.crease(f"M{312 + k * 19} 220C{318 + k * 20} {330 + k * 6} {360 + k * 26} {440 + k * 14} {600} {640 - k * 26}", 4, .38)
        for d, col, w in (("M296 226C296 320 300 430 322 545C420 560 520 610 604 652", border, 40), ("M300 226C301 320 306 430 330 530C424 546 522 596 604 634", gold, 4)):
            c.parts.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linejoin="round" filter="url(#trim)"/>')
        tail = "M296 228C268 250 250 330 246 470C244 620 250 760 258 880L330 884C322 760 318 640 322 545C304 440 300 320 296 228Z"
        c.parts.insert(0, "")
        c.part(tail, inside=border_inside(806, 90, border, gold))


def top(c: Canvas, style="peplum", back=False, sleeve="short"):
    if style == "cami":
        for x in (CX + 84, CX - 84):
            c.parts.append(f'<path d="M{x} 300L{x + (6 if x > CX else -6)} 176" stroke="{c.colour}" stroke-width="13" filter="url(#trim)"/>')
        c.part(sym((CX, 340 if not back else 330), (CX + 40, 330, CX + 70, 306, CX + 88, 290), (CX + 120, 320, CX + 140, 370, CX + 170, 400),
                   (CX + 150, 560, CX + 166, 700, CX + 196, 850), (CX + 110, 874, CX + 40, 876, CX, 876)))
        for p in (f"M{CX + 40} 346C{CX + 34} 500 {CX + 50} 700 {CX + 56} 866", f"M{CX + 96} 330C{CX + 80} 500 {CX + 110} 700 {CX + 128} 860"):
            c.crease(p, 5, .28); c.crease(mirror(p), 5, .28)
        return
    if style == "peplum":
        sleeves(c, sleeve, -18)
        if not back:
            neck_back(c, 318, half=92)
        c.part(sym((CX, 600), (CX + 140, 592), (CX + 180, 660, CX + 226, 740, CX + 244, 800), (CX + 150, 838, CX + 60, 846, CX, 846)))
        for k in (.25, .55, .8):
            d = f"M{CX + 140 * k} 612C{CX + 170 * k} 700 {CX + 220 * k} 770 {CX + 244 * k} 834"
            c.crease(d, 5, .35); c.crease(mirror(d), 5, .35)
        ny = 230 if back else 318
        c.part(sym((CX, ny), (CX + 56, ny, CX + 84, 254, CX + 92, 203), (CX + 208, 252), (CX + 194, 310, CX + 192, 372, CX + 196, 430),
                   (CX + 166, 500, CX + 144, 560, CX + 142, 612), (CX, 622)))
        neck_band(c, ny, 92, shade(c.colour, -.14), 10)
    else:  # wrap blouse
        sleeves(c, sleeve, -10)
        if not back:
            neck_back(c, 400, half=88)
        c.part(torso(230 if back else 400, 88, 860, 158, 188, v=not back))
        if not back:
            c.crease(f"M{CX + 84} 212C{CX + 70} 330 {CX} 440 {CX - 150} 600", 5, .5)
            for dy in (40, 84):
                c.crease(f"M{CX - 150} {600 + dy * .6}C{CX - 40} {560 + dy} {CX + 60} {520 + dy} {CX + 150} {470 + dy}", 4, .26)
            for p in (f"M{CX - 152} 590C{CX - 176} 660 {CX - 170} 730 {CX - 182} 800L{CX - 158} 806C{CX - 146} 730 {CX - 146} 660 {CX - 132} 600Z",):
                c.part(p, filt="trim")
        neck_band(c, 230 if back else 400, 88, shade(c.colour, -.14), 9, not back)
    c.crease("M650 252C637 310 636 372 642 430", 3, .4); c.crease(mirror("M650 252C637 310 636 372 642 430"), 3, .4)


def mannequin() -> str:
    """A linen tailor's form on a stand, used by the landing-page fitting room."""
    c = Canvas("#e9e3d6", seed=3, folds="0.004 0.003", depth=30)
    c.parts.append('<path d="M450 960L450 1130" stroke="#3a2f2a" stroke-width="20"/><ellipse cx="450" cy="1142" rx="140" ry="20" fill="#3a2f2a"/>'
                   '<ellipse cx="450" cy="1136" rx="140" ry="18" fill="#54453d"/>')
    c.part(sym((CX, 112), (CX + 40, 112, CX + 44, 126, CX + 44, 150), (CX + 44, 200, CX + 80, 212, CX + 176, 240),
               (CX + 198, 262, CX + 190, 330, CX + 178, 400), (CX + 168, 480, CX + 130, 540, CX + 132, 610),
               (CX + 138, 720, CX + 186, 780, CX + 180, 900), (CX + 172, 960, CX + 90, 976, CX, 976)), pattern=False)
    c.parts.append('<ellipse cx="450" cy="112" rx="42" ry="12" fill="#54453d"/><circle cx="450" cy="98" r="11" fill="#54453d"/>')
    c.crease("M450 130L450 970", 2, .5)
    for y, w in ((400, 178), (610, 132), (830, 184)):
        c.line(f"M{CX - w} {y}C{CX - 60} {y + 18} {CX + 60} {y + 18} {CX + w} {y}", "none", 1.8, "#a4977f", .7)
    return c.svg()


GARMENTS = {f.__name__: f for f in (tee, shirt, hoodie, bomber, trucker, blazer, bottoms, kurta, dress, skirt, saree, top)}


def draw(garment: str, colour: str, back: bool = False, accent: str = "#f3efe6", pattern: str | None = None,
         seed: int = 1, **options) -> str:
    folds = {"bottoms": "0.011 0.0024", "saree": "0.014 0.0018", "skirt": "0.012 0.0018", "dress": "0.009 0.0022"}
    canvas = Canvas(colour, accent, pattern, seed, folds.get(garment, "0.0065 0.0035"))
    GARMENTS[garment](canvas, back=back, **options)
    return canvas.svg()
