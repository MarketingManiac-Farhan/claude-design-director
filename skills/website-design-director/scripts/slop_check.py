#!/usr/bin/env python3
"""slop_check.py: offline check of a page or a design spec for the look of AI-made websites.

Usage:
  python3 slop_check.py page.html [more.html ...]
  python3 slop_check.py --spec design-spec.json
  python3 slop_check.py page.html --spec design-spec.json --strict
  python3 slop_check.py page.html --json

Reads HTML (inline <style>, style="" attributes, local stylesheets it links or @imports)
and/or the design spec JSON described in references/spec-format.md.
Standard library only, Python 3.8 or newer. It is a heuristic reader of CSS, not a browser:
it does not run JavaScript, apply media queries, compute specificity or look inside
::before and ::after. See the README for what it can and cannot see.

Levels: FAIL (a documented tell; fix it or record an exception), WARN (often a tell;
judge by the brief), INFO (an exception recorded in the spec).
Exit codes: 0 no FAIL (and no WARN with --strict), 2 findings, 1 error.
"""
import argparse
import colorsys
import json
import math
import os
import re
import sys
from html.parser import HTMLParser
from urllib.parse import unquote_plus

# ---------------------------------------------------------------- word lists
# Sources for each list are in references/ai-tells.md.
OVERUSED = {  # family root -> accepted suffixes (matched with spaces, dashes and underscores removed)
    "inter": ["", "var", "variable", "display", "tight"],
    "roboto": ["", "flex"],
    "arial": ["", "mt"],
    "geist": ["", "sans", "variable"],
    "plus jakarta sans": ["", "variable"],
    "space grotesk": ["", "variable"],
    "fraunces": ["", "variable"],
}
OVERUSED_KEYS = set()
for _root, _sufs in OVERUSED.items():
    for _suf in _sufs:
        OVERUSED_KEYS.add((_root + _suf).replace(" ", ""))
SYSTEM_STACK = {"system-ui", "-apple-system", "blinkmacsystemfont", "ui-sans-serif", "sans-serif", "segoe ui"}
BUZZWORDS = [
    "unlock", "unleash", "elevate", "supercharge", "seamless", "seamlessly", "revolutionize",
    "revolutionise", "game-changer", "game changer", "cutting-edge", "next-level",
    "empower", "leverage", "skyrocket", "effortlessly", "transform your",
    "to the next level", "in today's fast-paced", "look no further", "harness the power",
    "unlock the power", "delve", "world-class", "best-in-class", "all-in-one",
]
FONT_HOSTS = ("fonts.googleapis.com", "fonts.bunny.net", "api.fontshare.com", "use.typekit.net")
EM = "\u2014"
MIDDOT = "\u00b7"
ARROWS = ("\u2192", "->", "\u2197")

HEADINGS = {"h1", "h2", "h3"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
        "source", "track", "wbr", "param"}
SKIP_TEXT = {"script", "style", "noscript", "template", "svg", "code", "pre", "kbd", "samp", "math"}
INHERITED = {"font-family", "color", "letter-spacing", "text-transform", "font-size"}
BLOCKISH = {"div", "section", "article", "aside", "li", "details", "figure", "blockquote", "header",
            "footer", "fieldset", "form", "main", "dl", "ul", "ol", "dialog"}
NOT_BOX = {"th", "td", "tr", "table", "thead", "tbody", "tfoot", "hr", "a", "span", "input", "button",
           "label", "img", "select", "textarea", "nav", "summary", "code", "pre", "kbd", "abbr"}
CLOSES_P = {"address", "article", "aside", "blockquote", "details", "div", "dl", "fieldset", "figcaption",
            "figure", "footer", "form", "h1", "h2", "h3", "h4", "h5", "h6", "header", "hr", "main", "nav",
            "ol", "p", "pre", "section", "table", "ul"}
STATE_CLASSES = re.compile(r"\b(active|current|selected|is-active|is-current|is-selected)\b")

# ---------------------------------------------------------------- colours
_NAMED = (
    "aliceblue f0f8ff antiquewhite faebd7 aqua 00ffff aquamarine 7fffd4 azure f0ffff beige f5f5dc bisque ffe4c4 "
    "black 000000 blanchedalmond ffebcd blue 0000ff blueviolet 8a2be2 brown a52a2a burlywood deb887 "
    "cadetblue 5f9ea0 chartreuse 7fff00 chocolate d2691e coral ff7f50 cornflowerblue 6495ed cornsilk fff8dc "
    "crimson dc143c cyan 00ffff darkblue 00008b darkcyan 008b8b darkgoldenrod b8860b darkgray a9a9a9 "
    "darkgreen 006400 darkgrey a9a9a9 darkkhaki bdb76b darkmagenta 8b008b darkolivegreen 556b2f "
    "darkorange ff8c00 darkorchid 9932cc darkred 8b0000 darksalmon e9967a darkseagreen 8fbc8f "
    "darkslateblue 483d8b darkslategray 2f4f4f darkslategrey 2f4f4f darkturquoise 00ced1 darkviolet 9400d3 "
    "deeppink ff1493 deepskyblue 00bfff dimgray 696969 dimgrey 696969 dodgerblue 1e90ff firebrick b22222 "
    "floralwhite fffaf0 forestgreen 228b22 fuchsia ff00ff gainsboro dcdcdc ghostwhite f8f8ff gold ffd700 "
    "goldenrod daa520 gray 808080 green 008000 greenyellow adff2f grey 808080 honeydew f0fff0 hotpink ff69b4 "
    "indianred cd5c5c indigo 4b0082 ivory fffff0 khaki f0e68c lavender e6e6fa lavenderblush fff0f5 "
    "lawngreen 7cfc00 lemonchiffon fffacd lightblue add8e6 lightcoral f08080 lightcyan e0ffff "
    "lightgoldenrodyellow fafad2 lightgray d3d3d3 lightgreen 90ee90 lightgrey d3d3d3 lightpink ffb6c1 "
    "lightsalmon ffa07a lightseagreen 20b2aa lightskyblue 87cefa lightslategray 778899 lightslategrey 778899 "
    "lightsteelblue b0c4de lightyellow ffffe0 lime 00ff00 limegreen 32cd32 linen faf0e6 magenta ff00ff "
    "maroon 800000 mediumaquamarine 66cdaa mediumblue 0000cd mediumorchid ba55d3 mediumpurple 9370db "
    "mediumseagreen 3cb371 mediumslateblue 7b68ee mediumspringgreen 00fa9a mediumturquoise 48d1cc "
    "mediumvioletred c71585 midnightblue 191970 mintcream f5fffa mistyrose ffe4e1 moccasin ffe4b5 "
    "navajowhite ffdead navy 000080 oldlace fdf5e6 olive 808000 olivedrab 6b8e23 orange ffa500 "
    "orangered ff4500 orchid da70d6 palegoldenrod eee8aa palegreen 98fb98 paleturquoise afeeee "
    "palevioletred db7093 papayawhip ffefd5 peachpuff ffdab9 peru cd853f pink ffc0cb plum dda0dd "
    "powderblue b0e0e6 purple 800080 rebeccapurple 663399 red ff0000 rosybrown bc8f8f royalblue 4169e1 "
    "saddlebrown 8b4513 salmon fa8072 sandybrown f4a460 seagreen 2e8b57 seashell fff5ee sienna a0522d "
    "silver c0c0c0 skyblue 87ceeb slateblue 6a5acd slategray 708090 slategrey 708090 snow fffafa "
    "springgreen 00ff7f steelblue 4682b4 tan d2b48c teal 008080 thistle d8bfd8 tomato ff6347 "
    "turquoise 40e0d0 violet ee82ee wheat f5deb3 white ffffff whitesmoke f5f5f5 yellow ffff00 "
    "yellowgreen 9acd32").split()
NAMED = dict((_NAMED[i], tuple(int(_NAMED[i + 1][j:j + 2], 16) for j in (0, 2, 4))) for i in range(0, len(_NAMED), 2))
COLOR_RE = re.compile(
    r"#[0-9a-fA-F]{3,8}\b|(?:rgba?|hsla?|oklch|oklab|lch|lab)\([^()]*\)|(?<![\w-])(?:"
    + "|".join(sorted(NAMED, key=len, reverse=True)) + r")(?![\w-])", re.I)


def _num(tok, pct_scale=1.0):
    tok = tok.strip().lower()
    if tok in ("none", ""):
        return 0.0
    if tok.endswith("%"):
        return float(tok[:-1]) / 100 * pct_scale
    if tok.endswith("deg"):
        return float(tok[:-3])
    if tok.endswith("turn"):
        return float(tok[:-4]) * 360
    if tok.endswith("rad"):
        return math.degrees(float(tok[:-3]))
    return float(tok)


def _gamma(v):
    v = max(0.0, min(1.0, v))
    return 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055


def _oklab_to_rgb(L, a, b):
    l_ = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    r = 4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_
    g = -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_
    bb = -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_
    return tuple(_gamma(x) * 255 for x in (r, g, bb))


def _lab_to_rgb(L, a, b):
    fy = (L + 16) / 116.0
    fx, fz = fy + a / 500.0, fy - b / 200.0

    def finv(t):
        return t ** 3 if t ** 3 > 0.008856 else (t - 16 / 116.0) / 7.787
    x, y, z = 0.96422 * finv(fx), 1.0 * finv(fy), 0.82521 * finv(fz)  # D50 white
    # Bradford D50 -> D65, then XYZ -> linear sRGB
    x, y, z = (0.9555766 * x - 0.0230393 * y + 0.0631636 * z,
               -0.0282895 * x + 1.0099416 * y + 0.0210077 * z,
               0.0122982 * x - 0.0204830 * y + 1.3299098 * z)
    r = 3.2404542 * x - 1.5371385 * y - 0.4985314 * z
    g = -0.9692660 * x + 1.8760108 * y + 0.0415560 * z
    bb = 0.0556434 * x - 0.2040259 * y + 1.0572252 * z
    return tuple(_gamma(v) * 255 for v in (r, g, bb))


def parse_color(tok):
    """Return (r, g, b, alpha) for one colour token, or None."""
    t = tok.strip().lower()
    if t in NAMED:
        return NAMED[t] + (1.0,)
    if t == "transparent":
        return (0, 0, 0, 0.0)
    if t.startswith("#"):
        h = t[1:]
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h)
        if len(h) not in (6, 8):
            return None
        try:
            return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16),
                    int(h[6:8], 16) / 255 if len(h) == 8 else 1.0)
        except ValueError:
            return None
    m = re.match(r"(rgba?|hsla?|oklch|oklab|lch|lab)\((.*)\)$", t)
    if not m:
        return None
    fn = m.group(1)
    parts = [p for p in re.split(r"[\s,/]+", m.group(2).strip()) if p]
    if len(parts) < 3 or any(p.startswith(("var", "calc", "from")) for p in parts):
        return None
    try:
        a = _num(parts[3]) if len(parts) >= 4 else 1.0
        if fn.startswith("rgb"):
            r, g, b = (_num(p, 255) for p in parts[:3])
            return (r, g, b, a)
        if fn.startswith("hsl"):
            hue = _num(parts[0])
            s = _num(parts[1], 100) / 100 if parts[1].endswith("%") else _num(parts[1]) / 100
            lig = _num(parts[2], 100) / 100 if parts[2].endswith("%") else _num(parts[2]) / 100
            r, g, b = colorsys.hls_to_rgb((hue % 360) / 360, lig, s)
            return (r * 255, g * 255, b * 255, a)
        if fn in ("oklab", "oklch"):
            L = _num(parts[0], 1.0)
            if fn == "oklab":
                aa, bb = _num(parts[1], 0.4), _num(parts[2], 0.4)
            else:
                C, h = _num(parts[1], 0.4), _num(parts[2])
                aa, bb = C * math.cos(math.radians(h)), C * math.sin(math.radians(h))
            return _oklab_to_rgb(L, aa, bb) + (a,)
        L = _num(parts[0], 100)
        if fn == "lab":
            aa, bb = _num(parts[1], 125), _num(parts[2], 125)
        else:
            C, h = _num(parts[1], 150), _num(parts[2])
            aa, bb = C * math.cos(math.radians(h)), C * math.sin(math.radians(h))
        return _lab_to_rgb(L, aa, bb) + (a,)
    except (ValueError, ZeroDivisionError, OverflowError):
        return None


def strip_urls(value):
    return re.sub(r"url\((?:[^()'\"]|'[^']*'|\"[^\"]*\")*\)", " ", value or "", flags=re.I)


def colors_in(value):
    out = []
    for m in COLOR_RE.finditer(strip_urls(value)):
        c = parse_color(m.group(0))
        if c is not None:
            out.append((m.group(0), c))
    return out


def hsl(rgba):
    """(hue 0-360, saturation 0-100, lightness 0-100)."""
    r, g, b = (max(0.0, min(255.0, float(v))) / 255 for v in rgba[:3])
    h, lig, s = colorsys.rgb_to_hls(r, g, b)
    return (h * 360, s * 100, lig * 100)


def is_violet(c):
    h, s, lig = hsl(c)
    return 250 <= h <= 300 and s >= 35 and 25 <= lig <= 80 and c[3] > 0.15


def is_cyan(c):
    h, s, lig = hsl(c)
    return 170 <= h <= 200 and s >= 60 and lig >= 45 and c[3] > 0.15


def is_dark(c):
    return hsl(c)[2] <= 15 and c[3] > 0.5


def is_cream(c):
    h, s, lig = hsl(c)
    return 25 <= h <= 55 and 15 <= s <= 70 and 88 <= lig <= 97 and c[3] > 0.5


def is_clay(c):
    h, s, lig = hsl(c)
    return 8 <= h <= 26 and 45 <= s <= 80 and 50 <= lig <= 70


def is_acid(c):
    h, s, lig = hsl(c)
    return (65 <= h <= 110 and s >= 70 and lig >= 45) or ((h <= 15 or h >= 350) and s >= 75 and 40 <= lig <= 65)


def is_saturated(c, floor=30):
    h, s, lig = hsl(c)
    return s >= floor and 12 <= lig <= 92 and c[3] > 0.1


def opaque(c):
    return c is not None and c[3] > 0.2


def hexify(c):
    return "#%02x%02x%02x" % tuple(int(round(max(0, min(255, v)))) for v in c[:3])


def luminance(c):
    def ch(v):
        v = max(0.0, min(255.0, float(v))) / 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(c[0]) + 0.7152 * ch(c[1]) + 0.0722 * ch(c[2])


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


# ---------------------------------------------------------------- lengths
def to_px(value, base=16.0):
    if not value:
        return None
    v = value.strip().lower()
    m = re.match(r"(?:clamp|min|max)\((.*)\)$", v)
    if m:
        vals = [x for x in (to_px(p, base) for p in m.group(1).split(",")) if x is not None]
        return min(vals) if vals else None
    m = re.match(r"(-?[\d.]+)(px|rem|em|pt|%)?$", v)
    if not m:
        return None
    try:
        n = float(m.group(1))
    except ValueError:
        return None
    unit = m.group(2) or "px"
    return {"px": n, "rem": n * 16, "em": n * base, "pt": n * 4 / 3, "%": n * base / 100}[unit]


def tracking_em(value, font_px):
    m = re.match(r"(-?[\d.]+)(em|px|rem)?$", (value or "").strip().lower())
    if not m:
        return 0.0
    n = float(m.group(1))
    unit = m.group(2) or "px"
    if unit == "em":
        return n
    return (n * 16 if unit == "rem" else n) / (font_px or 16)


def first_radius(style):
    v = (style.get("border-radius") or "").strip().lower()
    if not v:
        return 0.0
    tok = v.split()[0].split("/")[0]
    if tok.endswith("%"):
        try:
            return 1000.0 if float(tok[:-1]) >= 50 else float(tok[:-1])
        except ValueError:
            return 0.0
    return to_px(tok) or 0.0


# ---------------------------------------------------------------- CSS reading
class Rule(object):
    __slots__ = ("selector", "decls", "where", "index")

    def __init__(self, selector, decls, where, index):
        self.selector, self.decls, self.where, self.index = selector, decls, where, index


MASK = {"{": "\ue000", "}": "\ue001", ";": "\ue002"}
UNMASK = dict((v, k) for k, v in MASK.items())


def mask_strings(css):
    def m(match):
        return "".join(MASK.get(ch, ch) for ch in match.group(0))
    return re.sub(r"\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'|url\((?:[^()'\"]|\([^()]*\))*\)", m, css, flags=re.I)


def unmask(text):
    return "".join(UNMASK.get(ch, ch) for ch in text)


def strip_comments(css):
    return re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), css, flags=re.S)


def parse_decls(block):
    decls = []
    for part in re.split(r";(?![^(]*\))", block):
        if ":" not in part:
            continue
        k, v = part.split(":", 1)
        k = k.strip()
        if not k.startswith("--"):
            k = k.lower()
        v = unmask(re.sub(r"\s*!important\s*$", "", v.strip(), flags=re.I))
        if k and v:
            decls.append((k, v))
    return decls


def join_selectors(parents, child):
    out = []
    for c in [x.strip() for x in child.split(",") if x.strip()]:
        for p in (parents or [""]):
            if "&" in c:
                out.append(c.replace("&", p).strip())
            else:
                out.append((p + " " + c).strip())
    return out


class Sheet(object):
    """Collects rules, keyframes, font links and unread stylesheets for one page."""

    def __init__(self, base_dir):
        self.base_dir = base_dir
        self.rules, self.keyframes = [], {}
        self.font_links, self.unread, self.loaded = [], [], set()

    def add_link(self, href, origin):
        href = href.strip()
        low = href.lower()
        if any(h in low for h in FONT_HOSTS):
            self.font_links.append(href)
            return
        if re.match(r"^(https?:)?//", low) or low.startswith("data:"):
            self.unread.append((href, origin))
            return
        path = None
        clean = href.split("?")[0].split("#")[0]
        if clean.startswith("/"):
            d = self.base_dir
            for _ in range(6):
                cand = os.path.join(d, clean.lstrip("/"))
                if os.path.isfile(cand):
                    path = cand
                    break
                parent = os.path.dirname(d)
                if parent == d:
                    break
                d = parent
        else:
            cand = os.path.join(self.base_dir, clean)
            path = cand if os.path.isfile(cand) else None
        if not path:
            self.unread.append((href, origin))
            return
        real = os.path.realpath(path)
        if real in self.loaded:
            return
        self.loaded.add(real)
        with open(path, encoding="utf-8-sig", errors="replace") as fh:
            self.parse(fh.read(), os.path.basename(path), 1, os.path.dirname(path))

    def parse(self, css, origin, first_line=1, base_dir=None):
        css = mask_strings(strip_comments(css))
        old_base = self.base_dir
        if base_dir:
            self.base_dir = base_dir

        def line_at(pos):
            return css.count("\n", 0, pos) + first_line

        def match_brace(ob, end):
            depth, k = 1, ob + 1
            while k < end and depth:
                ch = css[k]
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                k += 1
            return k

        def walk(start, end, parents):
            j = start
            decl_buf_start = start
            while j < end:
                # next structural character at depth 0
                semi = css.find(";", j, end)
                ob = css.find("{", j, end)
                head_end = ob if ob != -1 else end
                head = css[j:head_end].strip()
                if head.startswith("@") and semi != -1 and (ob == -1 or semi < ob):
                    stmt = css[j:semi].strip()
                    low = stmt.lower()
                    if low.startswith("@import"):
                        m = re.search(r"url\(\s*['\"]?([^'\")]+)|['\"]([^'\"]+)['\"]", stmt)
                        if m:
                            self.add_link(unmask(m.group(1) or m.group(2)), origin)
                    j = semi + 1
                    decl_buf_start = j
                    continue
                if ob == -1:
                    if parents is not None:
                        self._decls(css[decl_buf_start:end], parents, origin, line_at(decl_buf_start))
                    break
                if parents is not None:
                    # declarations before a nested rule end at the last ';' before the '{'
                    last_semi = css.rfind(";", decl_buf_start, ob)
                    if last_semi != -1:
                        self._decls(css[decl_buf_start:last_semi], parents, origin, line_at(decl_buf_start))
                        head = css[last_semi + 1:ob].strip()
                    else:
                        head = css[decl_buf_start:ob].strip()
                k = match_brace(ob, end)
                low = head.lower()
                if low.startswith("@keyframes") or low.startswith("@-webkit-keyframes"):
                    name = head.split(None, 1)[1].strip() if " " in head else ""
                    self.keyframes[name] = css[ob + 1:k - 1]
                elif low.startswith("@media") and (re.search(r"prefers-color-scheme|forced-colors|(?<!not )\bprint\b", low)
                                                    and not re.search(r"\bscreen\b.*,", low)):
                    pass  # alternate themes and print styles are not the page the visitor sees by default
                elif low.startswith(("@media", "@supports", "@layer", "@container", "@document", "@scope")):
                    walk(ob + 1, k - 1, parents)
                elif low.startswith("@"):
                    pass  # @font-face, @page, @property and the like
                elif head:
                    sels = join_selectors(parents, head) if parents else [x.strip() for x in head.split(",") if x.strip()]
                    walk_rule(ob + 1, k - 1, sels, line_at(ob))
                j = k
                decl_buf_start = j

        def walk_rule(start, end, sels, line):
            body = css[start:end]
            if "{" not in body:
                self._add(sels, parse_decls(body), origin, line)
                return
            walk(start, end, sels)

        walk(0, len(css), None)
        self.base_dir = old_base

    def _decls(self, text, sels, origin, line):
        decls = parse_decls(text)
        if decls:
            self._add(sels, decls, origin, line)

    def _add(self, sels, decls, origin, line):
        self.rules.append(Rule(", ".join(sels), decls, "%s line %d" % (origin, line), len(self.rules)))


# ---------------------------------------------------------------- HTML reading
class Node(object):
    __slots__ = ("tag", "attrs", "parts", "parent", "line", "style", "skip", "classes", "index")

    def __init__(self, tag, attrs, parent, line):
        self.tag, self.attrs, self.parent, self.line = tag, attrs, parent, line
        self.parts, self.style = [], {}
        self.skip = tag in SKIP_TEXT or bool(parent is not None and parent.skip)
        self.classes = (attrs.get("class") or "").split()
        self.index = 0

    @property
    def children(self):
        return [p for p in self.parts if isinstance(p, Node)]

    @property
    def text(self):
        return [p for p in self.parts if not isinstance(p, Node)]

    def all_text(self):
        out, stack = [], [self]
        while stack:
            n = stack.pop()
            if isinstance(n, Node):
                if n is not self and n.tag in SKIP_TEXT:
                    continue
                stack.extend(reversed(n.parts))
            else:
                out.append(n)
        return " ".join(out).strip()


class Builder(HTMLParser):
    def __init__(self):
        HTMLParser.__init__(self, convert_charrefs=True)
        self.root = Node("#root", {}, None, 1)
        self.cur = self.root
        self.styles, self.links = [], []
        self.in_style, self.buf, self.style_line = False, [], 1

    def _close(self, tags, stops):
        n = self.cur
        while n is not self.root:
            if n.tag in tags:
                self.cur = n.parent
                return
            if n.tag in stops:
                return
            n = n.parent

    def handle_starttag(self, tag, attrs):
        a = dict((k.lower(), (v or "")) for k, v in attrs)
        if tag == "style":
            self.in_style, self.buf, self.style_line = True, [], self.getpos()[0]
            return
        if tag == "link":
            self.links.append((a, self.getpos()[0]))
        if tag in CLOSES_P:
            self._close({"p"}, {"div", "section", "article", "td", "th", "li", "body", "button", "blockquote"})
        if tag == "li":
            self._close({"li"}, {"ul", "ol", "menu"})
        elif tag in ("td", "th"):
            self._close({"td", "th"}, {"tr", "table"})
        elif tag == "tr":
            self._close({"tr"}, {"table", "thead", "tbody", "tfoot"})
        elif tag in ("dt", "dd"):
            self._close({"dt", "dd"}, {"dl"})
        elif tag == "option":
            self._close({"option"}, {"select", "datalist", "optgroup"})
        node = Node(tag, a, self.cur, self.getpos()[0])
        self.cur.parts.append(node)
        if tag not in VOID:
            self.cur = node

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID and tag != "style" and self.cur.tag == tag:
            self.cur = self.cur.parent

    def handle_endtag(self, tag):
        if tag == "style" and self.in_style:
            self.styles.append(("".join(self.buf), self.style_line))
            self.in_style = False
            return
        n = self.cur
        while n is not self.root and n.tag != tag:
            n = n.parent
        if n is not self.root:
            self.cur = n.parent

    def handle_data(self, data):
        if self.in_style:
            self.buf.append(data)
            return
        t = re.sub(r"\s+", " ", data).strip()
        if t:
            self.cur.parts.append(t)


def iter_nodes(node):
    stack = list(reversed(node.children))
    while stack:
        n = stack.pop()
        yield n
        stack.extend(reversed(n.children))


# ---------------------------------------------------------------- selectors
PSEUDO_STATE = re.compile(r":(hover|focus|active|visited|focus-visible|focus-within|checked|disabled|target|invalid|valid|placeholder-shown)\b")
PSEUDO_ELEM = re.compile(r"::?(before|after|placeholder|selection|marker|first-line|first-letter|backdrop|file-selector-button)\b")
_COMP_CACHE = {}


def parse_compound(comp):
    c = _COMP_CACHE.get(comp)
    if c is not None:
        return c
    raw = comp
    root = ":root" in comp
    comp = re.sub(r":(?:not|is|where|has|nth-[\w-]+|lang|dir)\([^)]*\)", "", comp)
    comp = re.sub(r"::?[\w-]+", "", comp)
    comp = re.sub(r"\[[^\]]*\]", "", comp)
    m = re.match(r"^([a-zA-Z][\w-]*|\*)?((?:[.#][\w-]+)*)$", comp)
    if not m:
        c = None
    else:
        tag = "html" if root and not m.group(1) else (m.group(1) or "*").lower()
        classes = [n for k, n in re.findall(r"([.#])([\w-]+)", m.group(2)) if k == "."]
        ids = [n for k, n in re.findall(r"([.#])([\w-]+)", m.group(2)) if k == "#"]
        c = (tag, classes, ids) if (tag != "*" or classes or ids or raw.strip() == "*") else None
    _COMP_CACHE[raw] = c
    return c


def compound_matches(c, node):
    tag, classes, ids = c
    if tag != "*" and tag != node.tag:
        return False
    for cl in classes:
        if cl not in node.classes:
            return False
    for i in ids:
        if node.attrs.get("id") != i:
            return False
    return True


def split_selector(sel):
    sel = sel.strip()
    if not sel or PSEUDO_STATE.search(sel) or PSEUDO_ELEM.search(sel):
        return None
    parts = [p for p in re.split(r"\s*[>+~]\s*|\s+", sel) if p]
    comps = [parse_compound(p) for p in parts]
    if not comps or any(c is None for c in comps):
        return None
    return comps


def selector_matches(comps, node):
    if not compound_matches(comps[-1], node):
        return False
    anc = node.parent
    for c in reversed(comps[:-1]):
        while anc is not None and anc.tag != "#root" and not compound_matches(c, anc):
            anc = anc.parent
        if anc is None or anc.tag == "#root":
            return False
        anc = anc.parent
    return True


# ---------------------------------------------------------------- page model
class Page(object):
    def __init__(self, path):
        self.path = path
        self.name = os.path.basename(path)
        with open(path, encoding="utf-8-sig", errors="replace") as fh:
            html = fh.read()
        b = Builder()
        b.feed(html)
        b.close()
        self.root = b.root
        sheet = Sheet(os.path.dirname(os.path.abspath(path)))
        ordered = [(line, "style", css) for css, line in b.styles] + [(line, "link", a) for a, line in b.links]
        ordered.sort(key=lambda x: x[0])
        for line, kind, item in ordered:
            if kind == "style":
                sheet.parse(item, self.name, line)
            else:
                rel = item.get("rel", "").lower()
                href = item.get("href", "")
                if href and ("stylesheet" in rel or any(h in href.lower() for h in FONT_HOSTS)) and "preconnect" not in rel:
                    sheet.add_link(href, "%s line %d" % (self.name, line))
        self.sheet = sheet
        self.rules = sheet.rules
        self.keyframes = sheet.keyframes
        self.vars = {}
        for r in self.rules:  # last declaration wins
            for k, v in r.decls:
                if k.startswith("--"):
                    self.vars[k] = v
        for n in iter_nodes(self.root):
            for k, v in parse_decls(n.attrs.get("style", "")):
                if k.startswith("--"):
                    self.vars[k] = v
        for r in self.rules:
            r.decls = [(k, self.resolve(v)) for k, v in r.decls]
        self._index_rules()
        self._compute()

    def resolve(self, value, depth=0):
        if "var(" not in value or depth > 8:
            return value

        def sub(m):
            name, fb = m.group(1).strip(), m.group(2)
            if name in self.vars:
                return self.vars[name]
            return fb.strip() if fb else ""
        new = re.sub(r"var\(\s*(--[\w-]+)\s*(?:,\s*([^()]*(?:\([^()]*\))?[^()]*))?\)", sub, value)
        return self.resolve(new, depth + 1) if new != value else new

    def _index_rules(self):
        self.by_key = {}
        for r in self.rules:
            for s in r.selector.split(","):
                comps = split_selector(s)
                if not comps:
                    continue
                tag, classes, ids = comps[-1]
                key = ("#", ids[0]) if ids else ((".", classes[0]) if classes else ("t", tag))
                self.by_key.setdefault(key, []).append((r.index, comps, r))

    def _matching(self, node):
        cands = list(self.by_key.get(("t", node.tag), [])) + list(self.by_key.get(("t", "*"), []))
        for c in node.classes:
            cands.extend(self.by_key.get((".", c), []))
        if node.attrs.get("id"):
            cands.extend(self.by_key.get(("#", node.attrs["id"]), []))
        cands.sort(key=lambda x: x[0])
        seen = set()
        for idx, comps, r in cands:
            if idx in seen:
                continue
            if selector_matches(comps, node):
                seen.add(idx)
                yield r

    def _compute(self):
        for n in iter_nodes(self.root):
            parent = n.parent.style if n.parent is not None else {}
            style = dict((k, v) for k, v in parent.items() if k in INHERITED)
            for r in self._matching(n):
                for k, v in r.decls:
                    style[k] = v
            for k, v in parse_decls(n.attrs.get("style", "")):
                style[k] = self.resolve(v)
            n.style = style

    def find(self, tag):
        for n in iter_nodes(self.root):
            if n.tag == tag:
                return n
        return None

    def page_background(self):
        for tag in ("body", "html"):
            n = self.find(tag)
            if n is None:
                continue
            for k in ("background-color", "background"):
                cs = colors_in(n.style.get(k, ""))
                if cs and opaque(cs[0][1]):
                    return cs[0][1]
        return None


# ---------------------------------------------------------------- findings
RULES = {
    "overused-font", "system-font-stack", "ai-gradient", "violet-accent", "cyan-on-dark",
    "claude-default-palette", "cream-background", "dark-acid-accent", "gradient-text", "glow",
    "radial-halo", "side-stripe", "bounce-easing", "fade-up-everywhere", "marquee",
    "same-shadow-everywhere", "one-radius-everywhere", "nested-cards", "eyebrow-label", "icon-tile",
    "arrow-suffix", "middot-meta", "numbered-markers", "em-dash", "buzzword", "mono-labels",
    "spec-missing", "glass", "pill-badge", "button-pair", "low-contrast", "stylesheet-not-read",
}
FIX = {
    "overused-font": "Pick a face from your typography research that fits the brand; record why in the rationale.",
    "system-font-stack": "Load a chosen face; keep the system stack only as the fallback after it.",
    "ai-gradient": "Drop the violet gradient. Use a flat colour from the brand palette.",
    "violet-accent": "Use an accent from the brand's own assets, or record it as an exception if the brand owns it.",
    "cyan-on-dark": "Change the dark ground or the cyan accent; pair colours from the brand, not the default dark theme.",
    "claude-default-palette": "Cream ground plus clay accent is the default Claude look. Derive the palette from brand assets.",
    "cream-background": "Check the warm off-white was chosen from research, not reached for by reflex.",
    "dark-acid-accent": "Near-black plus one acid accent is a default look. Confirm the brief asks for it.",
    "gradient-text": "Set headings and numbers in solid colour.",
    "glow": "Use neutral elevation shadows, or none.",
    "radial-halo": "Remove the coloured haze behind the section; let the surface stand on its own.",
    "side-stripe": "Replace the one-side stripe with a full hairline border, a background tint or a label.",
    "bounce-easing": "Use a smooth deceleration (for example cubic-bezier(0.22, 1, 0.36, 1)).",
    "fade-up-everywhere": "Keep one orchestrated reveal; let the other sections simply be there.",
    "marquee": "Show the logos or quotes still, or let people scroll them themselves.",
    "same-shadow-everywhere": "Vary elevation by role, or drop the shadow from most boxes.",
    "one-radius-everywhere": "Give radius a job: different radii for controls, media and containers, or none.",
    "nested-cards": "Flatten: use spacing, type and dividers inside the outer box.",
    "eyebrow-label": "Delete the tracked caps label above the heading, or work its words into the heading.",
    "icon-tile": "Set the icon in line with the heading, or drop the tile behind it.",
    "arrow-suffix": "Let the button say what happens; drop the appended arrow.",
    "middot-meta": "Write the details as a sentence or a small list.",
    "numbered-markers": "Keep 01 / 02 / 03 only if the content really is a sequence.",
    "em-dash": "Rewrite with a comma, colon or full stop.",
    "buzzword": "Use the audience's own words from your language research.",
    "mono-labels": "Use the text face for small labels unless the content is data or code.",
    "spec-missing": "Fill the spec so it can be checked.",
    "glass": "Use a solid surface from the palette; frosted glass is a default, and costs contrast and speed.",
    "pill-badge": "Drop the pill above the headline, or say the news in the headline itself.",
    "button-pair": "Keep one clear action; if a second is needed, make it a plain text link that says where it goes.",
    "low-contrast": "Darken the text or lighten the ground until the pair reaches 4.5:1 (3:1 for large text).",
    "stylesheet-not-read": "Save the stylesheet next to the page (or check it separately); this run did not see its rules.",
}


def font_root(name):
    key = re.sub(r"[\s_-]+", "", str(name).lower())
    for root, sufs in OVERUSED.items():
        if key in set((root + x).replace(" ", "") for x in sufs):
            return root
    return None


def norm_value(v):
    v = str(v).strip().lower()
    root = font_root(v)
    if root:
        return "font:" + root
    c = parse_color(v)
    return hexify(c) if c is not None and c[3] > 0 else v


class Report(object):
    def __init__(self, exceptions):
        self.items = []
        self.exceptions = exceptions or []

    def add(self, level, rule, where, detail, values=()):
        vals = set(norm_value(v) for v in (values if isinstance(values, (list, tuple, set)) else [values]) if v != "")
        for ex in self.exceptions:
            if ex["rule"] != rule:
                continue
            if "value" in ex and norm_value(ex["value"]) not in vals:
                continue
            level = "INFO"
            detail = "%s [exception: %s]" % (detail, ex["reason"])
            break
        item = {"level": level, "rule": rule, "where": where, "detail": detail, "fix": FIX.get(rule, "")}
        if item not in self.items:
            self.items.append(item)


def family_list(value):
    return [f.strip().strip("'\"") for f in (value or "").split(",") if f.strip()]


def font_from_shorthand(v):
    m = re.search(r"(?:^|\s)[\d.]+(?:px|rem|em|pt|%|vw|vh|vmin|vmax|ch|ex)(?:\s*/\s*\S+)?\s+(.+)$", v.strip(), re.I)
    return m.group(1) if m else ""


def font_verdict(fam):
    key = re.sub(r"[\s_-]+", "", fam.lower())
    if key in OVERUSED_KEYS:
        return "overused-font"
    if fam.lower() in SYSTEM_STACK:
        return "system-font-stack"
    return None


def check_family(rep, where, value):
    fams = family_list(value)
    if not fams:
        return
    fam = fams[0]
    v = font_verdict(fam)
    if v == "overused-font":
        rep.add("FAIL", v, where, "primary face is %s" % fam, fam)
    elif v == "system-font-stack":
        rep.add("FAIL", v, where, "primary face is the system stack (%s)" % fam, fam)


def font_link_families(href):
    out = []
    for m in re.finditer(r"family=([^&]+)", href):
        for part in unquote_plus(m.group(1)).split("|"):
            name = part.split(":")[0].strip()
            if name:
                out.append(name)
    return out


def side_info(style):
    """Return {side: (width_px, has_style, colour_text)} from a computed style dict."""
    def expand(v):
        toks = (v or "").split()
        if not toks:
            return {}
        t = toks + [None] * 4
        top, right = t[0], t[1] or t[0]
        bottom, left = t[2] or t[0], t[3] or right
        return {"top": top, "right": right, "bottom": bottom, "left": left}

    styles_kw = r"\b(solid|dashed|dotted|double|groove|ridge|inset|outset)\b"
    logical = {"left": "border-inline-start", "right": "border-inline-end",
               "top": "border-block-start", "bottom": "border-block-end"}
    bw, bs, bc = expand(style.get("border-width")), expand(style.get("border-style")), style.get("border-color", "")
    out = {}
    for side in ("left", "right", "top", "bottom"):
        width, kw, colour = None, False, ""
        for src in ("border-" + side + "-width", "border-" + side, logical[side] + "-width", logical[side]):
            v = style.get(src)
            if v:
                for tok in v.split():
                    px = to_px(tok)
                    if px is not None:
                        width = px
                        break
                    if tok.lower() in ("thin", "medium", "thick"):
                        width = {"thin": 1, "medium": 3, "thick": 5}[tok.lower()]
                        break
                if width is not None:
                    break
        if width is None and bw.get(side):
            width = to_px(bw[side])
        if width is None and style.get("border"):
            for tok in style["border"].split():
                if to_px(tok) is not None:
                    width = to_px(tok)
                    break
        for src in ("border-" + side + "-style", "border-" + side, logical[side] + "-style", logical[side]):
            if re.search(styles_kw, style.get(src, ""), re.I):
                kw = True
                break
            if re.search(r"\bnone\b|\bhidden\b", style.get(src, ""), re.I):
                break
        else:
            kw = bool(re.search(styles_kw, (bs.get(side) or "") + " " + style.get("border", ""), re.I))
        for src in ("border-" + side + "-color", "border-" + side, logical[side] + "-color", logical[side]):
            if colors_in(style.get(src, "")):
                colour = style[src]
                break
        if not colour:
            colour = bc or style.get("border", "") or style.get("color", "")
        out[side] = (width or 0.0, kw, colour)
    return out


def check_page(page, rep):
    name = page.name
    for href, origin in page.sheet.unread:
        rep.add("WARN", "stylesheet-not-read", origin, "stylesheet %s was not read; its rules are not checked" % href[:70])
    # fonts
    for r in page.rules:
        for k, v in r.decls:
            if k == "font-family":
                check_family(rep, "%s %s" % (r.where, r.selector[:40]), v)
            elif k == "font":
                fam = font_from_shorthand(v)
                if fam:
                    check_family(rep, "%s %s" % (r.where, r.selector[:40]), fam)
    for href in page.sheet.font_links:
        for fam in font_link_families(href):
            if font_verdict(fam) == "overused-font":
                rep.add("FAIL", "overused-font", "%s font link" % name, "loads %s" % fam, fam)

    bg = page.page_background()
    dark = bg is not None and is_dark(bg)

    colour_uses = []  # (where, prop, raw, rgba)
    shadows, radii = {}, {}
    for r in page.rules:
        where = "%s %s" % (r.where, r.selector[:50])
        props = dict(r.decls)
        state = PSEUDO_STATE.search(r.selector) or re.search(r"is-(in)?valid", r.selector)
        for k, v in r.decls:
            low = v.lower()
            cs = colors_in(v)
            if "gradient(" in low:
                vio = sorted(set(hexify(c) for _, c in cs if is_violet(c)))
                if vio:
                    rep.add("FAIL", "ai-gradient", where, "violet/purple gradient: %s" % strip_urls(v).strip()[:80], vio)
                if "radial-gradient" in low and dark and "transparent" in low and any(is_saturated(c, 40) for _, c in cs):
                    rep.add("WARN", "radial-halo", where, "coloured radial haze on a dark page")
            if k in ("color", "background", "background-color", "fill", "stroke", "outline-color") or k.startswith("border"):
                for raw, c in cs:
                    colour_uses.append((where, k, raw, c))
            if k in ("box-shadow", "text-shadow") and not state:
                for shadow in re.split(r",(?![^(]*\))", v):
                    sc = colors_in(shadow)
                    if not sc or "inset" in shadow.lower():
                        continue
                    nums = [to_px(x) for x in re.findall(r"-?[\d.]+(?:px|rem|em)?(?=\s|$)", COLOR_RE.sub(" ", shadow))]
                    nums = [x for x in nums if x is not None]
                    if len(nums) < 3:
                        continue
                    c = sc[0][1]
                    zero = abs(nums[0]) < 0.01 and abs(nums[1]) < 0.01 and nums[2] > 0
                    if (zero and is_saturated(c, 30) and c[3] >= 0.25) or (dark and is_saturated(c, 40) and c[3] >= 0.2):
                        rep.add("FAIL", "glow", where, "coloured glow %s: %s" % (k, shadow.strip()[:70]), hexify(c))
            if k in ("background-clip", "-webkit-background-clip") and "text" in low:
                bgv = (props.get("background") or "") + (props.get("background-image") or "")
                if "gradient" in bgv.lower():
                    rep.add("FAIL", "gradient-text", where, "gradient clipped to text")
            if k in ("backdrop-filter", "-webkit-backdrop-filter") and "blur" in low:
                rep.add("WARN", "glass", where, "frosted-glass panel (%s)" % v[:40])
            if k in ("transition", "transition-timing-function", "animation", "animation-timing-function"):
                for m in re.finditer(r"cubic-bezier\(([^)]*)\)", low):
                    try:
                        p = [float(x) for x in m.group(1).split(",")]
                    except ValueError:
                        continue
                    if len(p) == 4 and (p[1] > 1 or p[3] > 1 or p[1] < 0 or p[3] < 0):
                        rep.add("WARN", "bounce-easing", where, "overshooting curve cubic-bezier(%s)" % m.group(1))
                if re.search(r"\b(bounce|elastic|wobble|jello)\w*", low):
                    rep.add("WARN", "bounce-easing", where, "bounce/elastic animation: %s" % v[:60])
        if not state and props.get("box-shadow") and props["box-shadow"].strip().lower() not in ("none", "0", "initial", "unset"):
            shadows.setdefault(re.sub(r"\s+", " ", props["box-shadow"].strip().lower()), []).append(r.selector.strip())
        if not state and props.get("border-radius") and (to_px(props["border-radius"].split()[0]) or 0) > 0:
            if not re.search(r"\b(button|btn|input|select|textarea|img|avatar|badge|pill|chip|tag)\b", r.selector, re.I):
                radii.setdefault(props["border-radius"].strip(), []).append(r.selector.strip())

    # palette across the page, one finding per distinct colour
    if bg is not None:
        if dark:
            any_violet = any(is_violet(c) for _, _, _, c in colour_uses)
            seen = set()
            for where, k, raw, c in colour_uses:
                h = hexify(c)
                if is_cyan(c) and h not in seen:
                    seen.add(h)
                    rep.add("FAIL" if any_violet else "WARN", "cyan-on-dark", where,
                            "cyan %s on a dark page (%s)%s" % (raw, hexify(bg), " with violet" if any_violet else ""), h)
            acids = sorted(set(hexify(c) for _, _, _, c in colour_uses if is_acid(c)))
            if len(acids) == 1:
                rep.add("WARN", "dark-acid-accent", name, "near-black page %s with one acid accent %s" % (hexify(bg), acids[0]), acids)
        if is_cream(bg):
            clay = [(raw, c) for _, _, raw, c in colour_uses if is_clay(c)]
            if clay:
                rep.add("FAIL", "claude-default-palette", name, "cream page %s with clay accent %s" % (hexify(bg), clay[0][0]),
                        [hexify(clay[0][1]), hexify(bg)])
            else:
                rep.add("WARN", "cream-background", name, "warm cream page background %s" % hexify(bg), hexify(bg))
    violets = {}
    for where, k, raw, c in colour_uses:
        if is_violet(c) and k != "border-color":
            violets.setdefault(hexify(c), [where, raw, 0])[2] += 1
    for h, (where, raw, count) in violets.items():
        rep.add("WARN", "violet-accent", where, "violet/purple colour %s (%d use%s)" % (raw, count, "" if count == 1 else "s"), h)

    for val, sels in shadows.items():
        if len(sels) >= 3:
            rep.add("WARN", "same-shadow-everywhere", name, "one shadow on %d rules (%s)" % (len(sels), ", ".join(sels[:3])))
    total = sum(len(s) for s in radii.values())
    if total >= 5 and len(radii) == 1:
        rep.add("WARN", "one-radius-everywhere", name, "every rounded container uses %s" % list(radii)[0])

    # motion
    fade_frames = [k for k, body in page.keyframes.items() if "opacity" in body and re.search(r"translatey\(\s*[1-9]", body.lower())]
    marquee_frames = [k for k, body in page.keyframes.items() if re.search(r"translatex\(\s*-\s*(50|100)%", body.lower())]
    users, reveal_classes = 0, 0
    for n in iter_nodes(page.root):
        anim = (n.style.get("animation", "") + " " + n.style.get("animation-name", "")).lower()
        if any(re.search(r"\b%s\b" % re.escape(f.lower()), anim) for f in fade_frames):
            users += 1
        if any(re.search(r"\b%s\b" % re.escape(f.lower()), anim) for f in marquee_frames) and "infinite" in anim:
            rep.add("WARN", "marquee", "%s line %d" % (name, n.line), "auto-scrolling strip (%s)" % anim.strip()[:50])
        if n.tag == "marquee":
            rep.add("WARN", "marquee", "%s line %d" % (name, n.line), "<marquee> element")
        if set(c.lower() for c in n.classes) & {"reveal", "fade-up", "fade-in-up", "animate-on-scroll", "aos", "fadeup"} or "data-aos" in n.attrs:
            reveal_classes += 1
    if users >= 3 or reveal_classes >= 3:
        rep.add("WARN", "fade-up-everywhere", name, "fade-and-slide-up on %d elements" % max(users, reveal_classes))

    # boxes
    def has_bg(s):
        return any(opaque(c) for _, c in colors_in(s.get("background", "") + " " + s.get("background-color", "")))

    def is_card(n):
        if n.tag not in BLOCKISH:
            return False
        s = n.style
        surface = s.get("box-shadow", "none").lower() not in ("none", "") or (
            "border" in s and not re.search(r"\bnone\b|^\s*0\s*$", s["border"].lower()))
        return first_radius(s) >= 4 and surface and has_bg(s)

    def stateful(n):
        if "aria-current" in n.attrs or "aria-selected" in n.attrs:
            return True
        if not STATE_CLASSES.search(" ".join(n.classes)):
            return False
        a = n
        while a is not None and a.tag != "#root":
            if a.tag in ("nav", "a", "li", "button") or a.attrs.get("role") in ("tablist", "tab", "menu", "menubar"):
                return True
            a = a.parent
        return False

    nested, stripes = {}, {}
    for n in iter_nodes(page.root):
        if is_card(n):
            anc = n.parent
            while anc is not None and anc.tag != "#root":
                if is_card(anc):
                    nested.setdefault(id(anc), [anc, []])[1].append(n)
                    break
                anc = anc.parent
        if n.tag in NOT_BOX or stateful(n) or n.skip:
            continue
        info = side_info(n.style)
        widths = dict((sd, w) for sd, (w, kw, col) in info.items() if kw)
        found = None
        for side, (w, kw, col) in info.items():
            if not kw:
                continue
            limit = 2 if side in ("left", "right") else 3
            others = [widths.get(o, 0.0) for o in info if o != side]
            transparent = "transparent" in col.lower()
            if w >= limit and not transparent and all(o < w * 0.75 for o in others):
                found = (side, w, col)
                break
        if found is None:
            for m in re.finditer(r"inset\s+(-?[\d.]+)(?:px)?\s+(-?[\d.]+)(?:px)?\s+0(?:px)?\s+(?:0(?:px)?\s+)?([^,]*)", n.style.get("box-shadow", "")):
                x, y = float(m.group(1)), float(m.group(2))
                if (abs(x) >= 2 and y == 0) or (abs(y) >= 3 and x == 0):
                    side = ("left" if x > 0 else "right") if y == 0 else ("top" if y > 0 else "bottom")
                    found = (side, abs(x) or abs(y), m.group(3))
                    break
        if found:
            side, w, col = found
            tint = any(c[3] > 0.03 for _, c in colors_in(n.style.get("background", "") + " " + n.style.get("background-color", "")))
            boxed = tint or first_radius(n.style) > 0
            coloured = any(is_saturated(c, 30) for _, c in colors_in(col))
            if boxed and (coloured or first_radius(n.style) > 0):
                level = "FAIL"
            elif boxed or coloured:
                level = "WARN"
            else:
                continue
            key = (n.tag, " ".join(n.classes), side, level)
            stripes.setdefault(key, [n, w, coloured, boxed, 0])[4] += 1
    for outer, inner in nested.values():
        first = inner[0]
        rep.add("FAIL", "nested-cards", "%s line %d" % (name, outer.line),
                "%d boxed element(s) such as <%s class=\"%s\"> inside <%s class=\"%s\">" % (
                    len(inner), first.tag, " ".join(first.classes)[:30], outer.tag, " ".join(outer.classes)[:30]))
    for (tag, cls, side, level), (n, w, coloured, boxed, count) in stripes.items():
        rep.add(level, "side-stripe", "%s line %d" % (name, n.line),
                "%.0fpx %sstripe on the %s side of <%s%s>%s%s" % (
                    w, "coloured " if coloured else "", side, tag, (" class=\"%s\"" % cls[:30]) if cls else "",
                    " (a box)" if boxed else "", (" x%d" % count) if count > 1 else ""))

    # labels above headings
    def in_breadcrumb(n):
        a = n
        while a is not None and a.tag != "#root":
            label = (a.attrs.get("aria-label", "") + " " + " ".join(a.classes)).lower()
            if "breadcrumb" in label or a.tag == "nav":
                return True
            a = a.parent
        return False

    tiles = 0
    for n in [page.root] + list(iter_nodes(page.root)):
        kids = n.children
        for i, ch in enumerate(kids[:-1]):
            nxt = kids[i + 1]
            if nxt.tag not in HEADINGS or ch.tag in HEADINGS or ch.skip:
                continue
            s = ch.style
            fpx = to_px(s.get("font-size", "")) or 16
            track = tracking_em(s.get("letter-spacing", ""), fpx)
            text = ch.all_text()
            if s.get("text-transform", "").lower() == "uppercase" and track >= 0.05 and fpx <= 16 \
                    and 0 < len(text) <= 60 and not in_breadcrumb(ch):
                hero = nxt.tag == "h1" or track >= 0.15
                rep.add("FAIL" if hero else "WARN", "eyebrow-label", "%s line %d" % (name, ch.line),
                        "tracked caps label \"%s\" above <%s>" % (text[:40], nxt.tag))
            if first_radius(s) >= 100 and nxt.tag == "h1" and 0 < len(text) <= 50 and (
                    has_bg(s) or "border" in s) and not in_breadcrumb(ch):
                rep.add("WARN", "pill-badge", "%s line %d" % (name, ch.line), "pill badge \"%s\" above <%s>" % (text[:40], nxt.tag))
            w, h = to_px(s.get("width", "")), to_px(s.get("height", ""))
            if w and h and abs(w - h) < 1 and w <= 72 and first_radius(s) and has_bg(s):
                tiles += 1
    if tiles >= 2:
        rep.add("WARN", "icon-tile", name, "%d rounded icon tiles stacked above headings" % tiles)

    def navlike(c):
        a = c
        while a is not None and a.tag != "#root":
            if a.tag == "nav" or re.search(r"menu|toggle|nav|burger", " ".join(a.classes), re.I) or "aria-expanded" in a.attrs:
                return True
            a = a.parent
        return False

    for h1 in [n for n in iter_nodes(page.root) if n.tag == "h1"]:
        box = h1.parent
        for _ in range(2):
            if box is None or box.tag in ("#root", "body", "html", "main", "header"):
                break
            ctas = [c for c in iter_nodes(box) if c.tag in ("a", "button") and not navlike(c)
                    and re.search(r"btn|button|cta", " ".join(c.classes) + " " + c.tag, re.I)]
            if len(ctas) >= 2:
                solid = sum(1 for c in ctas if has_bg(c.style))
                ghost = sum(1 for c in ctas if not has_bg(c.style) and re.search(r"\b(solid|dashed)\b|\d", c.style.get("border", ""))
                            and not re.search(r"\bnone\b|^\s*0\s*$", c.style.get("border", "")))
                if solid and ghost:
                    rep.add("WARN", "button-pair", "%s line %d" % (name, h1.line), "solid button plus outlined ghost button under the headline")
                break
            box = box.parent

    # copy
    arrows = numbered = 0
    for n in iter_nodes(page.root):
        if n.skip:
            continue
        for t in n.text:
            if n.tag in ("a", "button") or (n.parent is not None and n.parent.tag in ("a", "button")):
                if t.rstrip().endswith(ARROWS):
                    arrows += 1
            if re.match(r"^0[1-9]\.?$", t.strip()):
                numbered += 1
            if t.count(MIDDOT) >= 2:
                rep.add("WARN", "middot-meta", "%s line %d" % (name, n.line), "\"%s\"" % t[:60])
            if EM in t:
                label = len(t.split()) <= 8 and re.search(r"\s" + EM + r"\s", t)
                rep.add("FAIL" if label else "WARN", "em-dash", "%s line %d" % (name, n.line), "\"%s\"" % t[:70])
            low = t.lower()
            hits = [w for w in BUZZWORDS if re.search(r"(?<![\w-])" + re.escape(w) + r"(?:s|es|d|ed|ing)?(?![\w-])", low)]
            if hits:
                rep.add("WARN", "buzzword", "%s line %d" % (name, n.line), "%s in \"%s\"" % (", ".join(hits), t[:50]), hits)
        s = n.style
        fam = (family_list(s.get("font-family", "")) or [""])[0].lower()
        if ("mono" in fam or fam in ("courier", "courier new", "consolas", "menlo")) \
                and (to_px(s.get("font-size", "")) or 16) <= 13 and n.text \
                and not all(re.search(r"\d", t) and len(t) <= 16 for t in n.text):
            rep.add("WARN", "mono-labels", name, "small monospace labels (first: \"%s\")" % n.text[0][:30])
    if arrows >= 2:
        rep.add("WARN", "arrow-suffix", name, "%d links or buttons end with an arrow" % arrows)
    if numbered >= 3:
        rep.add("WARN", "numbered-markers", name, "%d standalone 01/02/03 markers" % numbered)
    # keep one mono-labels finding per page
    mono = [i for i in rep.items if i["rule"] == "mono-labels" and i["where"] == name]
    for extra in mono[1:]:
        rep.items.remove(extra)


# ---------------------------------------------------------------- spec
def validate_spec(spec):
    if not isinstance(spec, dict):
        raise ValueError("the spec must be a JSON object")
    fonts = spec.get("fonts", {})
    if not isinstance(fonts, dict):
        raise ValueError("fonts must be an object of role: font, for example {\"display\": {\"family\": \"Bitter\"}}")
    for role, f in fonts.items():
        fam = f.get("family") if isinstance(f, dict) else f
        if not isinstance(fam, str):
            raise ValueError("fonts.%s: family must be one font name as text" % role)
    pal = spec.get("palette", {})
    if not isinstance(pal, dict):
        raise ValueError("palette must be an object of name: colour")
    for k, v in pal.items():
        raw = v.get("hex") if isinstance(v, dict) else v
        if not isinstance(raw, str) or parse_color(raw) is None:
            raise ValueError("palette.%s: cannot read colour %r" % (k, raw))
    for key in ("gradients", "text_pairs", "exceptions"):
        if key in spec and not isinstance(spec[key], list):
            raise ValueError("%s must be a list" % key)
    if "motion" in spec and not isinstance(spec["motion"], dict):
        raise ValueError("motion must be an object of name: value")
    for g in spec.get("gradients", []):
        if not isinstance(g, str):
            raise ValueError("each gradient must be text")
    for e in spec.get("exceptions", []):
        if not isinstance(e, dict) or not e.get("rule") or not isinstance(e.get("reason"), str) or not e["reason"].strip():
            raise ValueError("each exception needs a rule and a reason")
        if e["rule"] not in RULES:
            raise ValueError("exception rule %r is not a slop_check rule" % e["rule"])
        if "value" in e and not isinstance(e["value"], str):
            raise ValueError("exception value must be text, for example \"#6b3fa0\" or \"Inter\"")


def check_spec(spec, rep, where="spec"):
    fonts = spec.get("fonts") or {}
    if not fonts:
        rep.add("FAIL", "spec-missing", where, "no fonts in the spec")
    for role, f in fonts.items():
        fam = f.get("family") if isinstance(f, dict) else f
        check_family(rep, "%s fonts.%s" % (where, role), fam)
    pal = spec.get("palette") or {}
    if not pal:
        rep.add("FAIL", "spec-missing", where, "no palette in the spec")
    parsed = {}
    for k, v in pal.items():
        raw = v.get("hex") if isinstance(v, dict) else v
        parsed[k] = (raw, parse_color(raw))
    bg_key = next((k for k in ("background", "bg", "surface", "page", "paper", "canvas") if k in parsed), None)
    bg = parsed[bg_key][1] if bg_key else None
    for k, (raw, c) in parsed.items():
        if is_violet(c):
            rep.add("WARN", "violet-accent", "%s palette.%s" % (where, k), "violet/purple %s" % raw, hexify(c))
    if bg is not None:
        if is_dark(bg):
            any_violet = any(is_violet(c) for _, c in parsed.values())
            for k, (raw, c) in parsed.items():
                if is_cyan(c):
                    rep.add("FAIL" if any_violet else "WARN", "cyan-on-dark", "%s palette.%s" % (where, k),
                            "cyan %s on dark %s" % (raw, parsed[bg_key][0]), hexify(c))
            acids = [hexify(c) for k, (raw, c) in parsed.items() if is_acid(c)]
            if len(acids) == 1:
                rep.add("WARN", "dark-acid-accent", where, "near-black %s with one acid accent %s" % (parsed[bg_key][0], acids[0]), acids)
        if is_cream(bg):
            clay = [(raw, c) for k, (raw, c) in parsed.items() if is_clay(c)]
            if clay:
                rep.add("FAIL", "claude-default-palette", where, "cream %s with clay accent %s" % (parsed[bg_key][0], clay[0][0]),
                        [hexify(clay[0][1]), hexify(bg)])
            else:
                rep.add("WARN", "cream-background", where, "warm cream background %s" % parsed[bg_key][0], hexify(bg))
    for g in spec.get("gradients") or []:
        vio = sorted(set(hexify(c) for _, c in colors_in(g) if is_violet(c)))
        if vio:
            rep.add("FAIL", "ai-gradient", "%s gradients" % where, "violet/purple gradient %s" % g[:60], vio)
    for pair in spec.get("text_pairs") or []:
        if not isinstance(pair, (list, tuple)) or len(pair) < 2:
            raise ValueError("each text_pairs entry needs [text, background] and optionally \"large\"")
        cols = []
        for tok in pair[:2]:
            raw = pal.get(tok, tok)
            raw = raw.get("hex") if isinstance(raw, dict) else raw
            c = parse_color(str(raw))
            if c is None:
                raise ValueError("text_pairs: cannot read colour %r" % tok)
            cols.append(c)
        large = len(pair) > 2 and str(pair[2]).lower() == "large"
        fg, bgc = cols
        if bgc[3] < 0.999:
            raise ValueError("text_pairs: background %r must be opaque to measure contrast" % pair[1])
        a = fg[3]
        fg = tuple(fg[i] * a + bgc[i] * (1 - a) for i in range(3)) + (1.0,)
        ratio = contrast(fg, bgc)
        need = 3.0 if large else 4.5
        if ratio < need:
            rep.add("FAIL", "low-contrast", "%s text_pairs" % where, "%s on %s is %.2f:1, needs %.1f:1%s" % (
                pair[0], pair[1], ratio, need, " for large text" if large else ""))
    for k, v in (spec.get("motion") or {}).items():
        val = v if isinstance(v, str) else json.dumps(v)
        for m in re.finditer(r"cubic-bezier\(([^)]*)\)", val):
            try:
                p = [float(x) for x in m.group(1).split(",")]
            except ValueError:
                continue
            if len(p) == 4 and (p[1] > 1 or p[3] > 1 or p[1] < 0 or p[3] < 0):
                rep.add("WARN", "bounce-easing", "%s motion.%s" % (where, k), "overshooting curve cubic-bezier(%s)" % m.group(1))
        if re.search(r"\b(bounce|elastic)", val.lower()):
            rep.add("WARN", "bounce-easing", "%s motion.%s" % (where, k), "bounce/elastic easing")


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="Offline check for the look of AI-made websites.")
    ap.add_argument("pages", nargs="*", help="HTML files to check")
    ap.add_argument("--spec", help="design-spec JSON to check (its exceptions also apply to the pages)")
    ap.add_argument("--strict", action="store_true", help="WARN findings also fail")
    ap.add_argument("--json", action="store_true", help="print findings as JSON")
    a = ap.parse_args(argv)
    if not a.pages and not a.spec:
        ap.error("give at least one HTML file or --spec")
    spec = None
    try:
        if a.spec:
            with open(a.spec, encoding="utf-8-sig") as fh:
                spec = json.load(fh)
            validate_spec(spec)
        rep = Report(spec.get("exceptions") if spec else [])
        if spec is not None:
            check_spec(spec, rep, os.path.basename(a.spec))
        for p in a.pages:
            check_page(Page(p), rep)
    except (OSError, ValueError, UnicodeDecodeError) as e:
        print("ERROR: %s" % e, file=sys.stderr)
        return 1
    except RecursionError:
        print("ERROR: input nests too deeply to read", file=sys.stderr)
        return 1
    fails = [i for i in rep.items if i["level"] == "FAIL"]
    warns = [i for i in rep.items if i["level"] == "WARN"]
    if a.json:
        print(json.dumps({"findings": rep.items, "fail": len(fails), "warn": len(warns)}, indent=2, ensure_ascii=False))
    else:
        order = {"FAIL": 0, "WARN": 1, "INFO": 2}
        for i in sorted(rep.items, key=lambda x: (order[x["level"]], x["rule"])):
            print("%-4s %-24s %s: %s" % (i["level"], i["rule"], i["where"], i["detail"]))
            if i["level"] != "INFO":
                print("     fix: %s" % i["fix"])
        print("\n%d FAIL, %d WARN, %d INFO" % (len(fails), len(warns), len(rep.items) - len(fails) - len(warns)))
    if fails or (a.strict and warns):
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
