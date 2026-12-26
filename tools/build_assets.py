"""Builds the animated SVGs in assets/profile (a dark and a light file for each).

    pip install fonttools brotli pillow
    python tools/build_assets.py

GitHub shows README images without scripts or network access, so fonts and
pictures are embedded in every file.
"""
import base64
import io
import math
import random
import re
from html import escape
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "profile"
FONTS = ROOT / "tools" / "fonts"

THEMES = {
    "light": dict(bg="#FBF6EC", bg2="#F1E9DC", ink="#2F4038", mute="#5C6B60", line="#C9CDB9",
                  sage="#82998C", leaf="#C7D2B1", blush="#DDA095", clay="#B86752", sun="#EBC9B8", panel="#E9E4D2"),
    "dark": dict(bg="#16221B", bg2="#101813", ink="#F4ECDD", mute="#A9B8AA", line="#35483B",
                 sage="#82998C", leaf="#B4C49A", blush="#E3A99E", clay="#DB8468", sun="#8C4F40", panel="#1F2F26"),
}

# ---------------------------------------------------------------- helpers

FACES = {
    "Display": "fraunces-latin-600-normal.woff2",
    "DisplayExt": "fraunces-latin-ext-600-normal.woff2",
    "Body": "inter-latin-500-normal.woff2",
    "Mono": "jetbrains-mono-latin-500-normal.woff2",
}
_advance = {}


def font_face(family, chars):
    font = TTFont(FONTS / FACES[family])
    options = subset.Options(flavor="woff2", layout_features=["kern"], notdef_outline=True)
    sub = subset.Subsetter(options)
    sub.populate(text="".join(sorted(chars)))
    sub.subset(font)
    font.flavor = "woff2"
    buf = io.BytesIO()
    font.save(buf)
    data = base64.b64encode(buf.getvalue()).decode()
    return f"@font-face{{font-family:{family};src:url(data:font/woff2;base64,{data}) format('woff2')}}"


def width(text, family, size):
    if family not in _advance:
        f = TTFont(FONTS / FACES[family])
        _advance[family] = (f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm)
    cmap, hmtx, upm = _advance[family]
    return sum(hmtx[cmap[ord(c)]][0] for c in text) * size / upm


def text(x, y, s, family, size, fill, extra=""):
    return f'<text x="{x:g}" y="{y:g}" font-family="{family}" font-size="{size:g}" fill="{fill}" {extra}>{escape(s)}</text>'


def picture(name, w, quality=82):
    img = Image.open(ROOT / "assets" / "flora" / name).convert("RGBA")
    img = img.resize((w, round(img.height * w / img.width)), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "WEBP", quality=quality, method=6)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()


def svg(name, w, h, label, body, css=""):
    used = {}
    for fam, content in re.findall(r'<text[^>]*font-family="(\w+)"[^>]*>(.*?)</text>', body, re.S):
        plain = re.sub(r"<[^>]+>", "", content)
        for a, b in (("&lt;", "<"), ("&gt;", ">"), ("&#x27;", "'"), ("&quot;", '"'), ("&amp;", "&")):
            plain = plain.replace(a, b)
        used.setdefault(fam, set()).update(plain)
    faces = "".join(font_face(f, c) for f, c in sorted(used.items()))
    calm = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    doc = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
           f'role="img" aria-label="{escape(label)}"><title>{escape(label)}</title>'
           f"<style>{faces}{css}{calm}</style>{body}</svg>\n")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.svg").write_text(doc, encoding="utf-8")


PETAL = "M0 0C-9-9-9-22 0-32C9-22 9-9 0 0Z"


def flower(x, y, r, t, cls=""):
    s = r / 32
    petals = "".join(f'<path d="{PETAL}" transform="rotate({a})"/>' for a in range(0, 360, 60))
    return (f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.3f})"><g class="{cls}">'
            f'<g fill="{t["blush"]}" stroke="{t["clay"]}" stroke-width="2">{petals}</g>'
            f'<circle r="7" fill="{t["clay"]}"/></g></g>')


# ---------------------------------------------------------------- hero

def hero(mode, t):
    rnd = random.Random(7)
    W, H = 1200, 460
    petals, css = "", ""
    for i in range(16):
        x, size = rnd.randint(40, 1160), rnd.uniform(.45, .95)
        dur, delay = rnd.uniform(11, 20), -rnd.uniform(0, 20)
        dx, turn = rnd.randint(-200, -60), rnd.randint(240, 620)
        css += (f"@keyframes p{i}{{0%{{transform:translate({x}px,-40px) rotate(0)}}"
                f"50%{{transform:translate({x + dx * .2:.0f}px,{H / 2:.0f}px) rotate({turn / 2:.0f}deg)}}"
                f"100%{{transform:translate({x + dx}px,{H + 50}px) rotate({turn}deg)}}}}"
                f".p{i}{{animation:p{i} {dur:.1f}s linear {delay:.1f}s infinite}}")
        petals += (f'<g class="p{i}" transform="translate({x} -60)"><path d="{PETAL}" transform="scale({size:.2f})" '
                   f'fill="{t["blush"] if i % 3 else t["leaf"]}" opacity=".8"/></g>')
    phrases = ["native apps with Rust and Tauri", "interfaces in TypeScript and React",
               "maths you can see and play with", "tools for the Uzbek alphabet"]
    lines, n = "", len(phrases)
    step, total = 4, 4 * n
    size = 25
    for i, p in enumerate(phrases):
        w = width(p, "Mono", size)
        a = 100 / n
        k = len(p)
        css += (f"@keyframes show{i}{{0%,{a - .2:.2f}%{{opacity:1}}{a:.2f}%,100%{{opacity:0}}}}"
                f".s{i}{{opacity:{1 if i == 0 else 0};animation:show{i} {total}s step-end {i * step - total}s infinite}}"
                f"@keyframes type{i}{{0%{{transform:translateX(0)}}{a * .45:.2f}%,100%{{transform:translateX({w:.0f}px)}}}}"
                f".c{i}{{transform:translateX({w:.0f}px);animation:type{i} {total}s steps({k}) {i * step - total}s infinite}}")
        lines += (f'<g class="s{i}">{text(106, 350, p, "Mono", size, t["ink"])}'
                  f'<g class="c{i}"><rect x="106" y="322" width="{w + 30:.0f}" height="40" fill="{t["bg"]}"/>'
                  f'<rect x="109" y="328" width="12" height="28" fill="{t["clay"]}" class="blink"/></g></g>')
    css += ("@keyframes blink{50%{opacity:.15}}.blink{animation:blink 1s step-end infinite}"
            "@keyframes sway{from{transform:rotate(-2.2deg)}to{transform:rotate(2.2deg)}}"
            ".branch{transform-origin:850px 470px;animation:sway 7s ease-in-out infinite alternate}"
            ".bloom{transform-origin:1090px 470px;animation:sway 5.5s ease-in-out infinite alternate-reverse}"
            "@keyframes breathe{to{transform:scale(1.04)}}.sun{transform-origin:935px 225px;animation:breathe 6s ease-in-out infinite alternate}"
            "@keyframes ring{to{transform:rotate(360deg)}}.ring{transform-origin:935px 225px;animation:ring 90s linear infinite}"
            "@keyframes draw{from{stroke-dashoffset:560}to{stroke-dashoffset:0}}.draw{stroke-dasharray:560;animation:draw 2.4s ease-out both}")
    body = f'''<defs><clipPath id="frame"><rect x="4" y="4" width="{W - 8}" height="{H - 8}" rx="26"/></clipPath><clipPath id="line"><rect x="100" y="315" width="560" height="55"/></clipPath></defs>
<g clip-path="url(#frame)"><rect width="{W}" height="{H}" fill="{t["bg"]}"/>
<circle class="sun" cx="935" cy="225" r="172" fill="{t["sun"]}"/>
<circle class="ring" cx="935" cy="225" r="200" fill="none" stroke="{t["clay"]}" stroke-width="2.5" stroke-dasharray="2 15.45" stroke-linecap="round"/>
<g class="branch"><image href="{picture("floral-left.webp", 330)}" x="735" y="-20" width="330" height="495"/></g>
<g class="bloom"><image href="{picture("floral-bloom.webp", 330)}" x="885" y="165" width="310" height="310"/></g>
{petals}
{text(66, 152, "Jasurbek", "Display", 104, t["ink"], 'letter-spacing="-2"')}
{text(66, 252, "Haydarov", "Display", 104, t["ink"], 'letter-spacing="-2"')}
<path class="draw" d="M70 286c60-14 110 12 170 0s110-12 170 0 90 8 130-2" fill="none" stroke="{t["clay"]}" stroke-width="5" stroke-linecap="round"/>
{text(70, 350, ">", "Mono", 25, t["clay"])}<g clip-path="url(#line)">{lines}</g>
{text(70, 404, "Software Engineer, Builder, Technical Explorer", "Body", 23, t["mute"])}
</g><rect x="4" y="4" width="{W - 8}" height="{H - 8}" rx="26" fill="none" stroke="{t["line"]}" stroke-width="3"/>'''
    svg(f"hero-{mode}", W, H, "Jasurbek Haydarov. Software Engineer, Builder, Technical Explorer", body, css)


# ---------------------------------------------------------------- project scenes (620 x 180)

def scene_numeric(t):
    f = lambda x: .12 * x ** 3 + .25 * x - 1.2
    d = lambda x: .36 * x * x + .25
    X, Y = lambda x: 190 + x * 92, lambda y: 122 - y * 26
    curve = "M" + "L".join(f"{X(i / 20):.1f} {Y(f(i / 20)):.1f}" for i in range(-40, 81))
    out = "".join(f'<path d="M{x} 0V180" stroke="{t["line"]}" opacity=".55"/>' for x in range(20, 620, 40))
    out += "".join(f'<path d="M0 {y}H620" stroke="{t["line"]}" opacity=".55"/>' for y in range(2, 180, 40))
    out += f'<path d="M0 122H620" stroke="{t["sage"]}" stroke-width="2.5"/><path d="{curve}" fill="none" stroke="{t["ink"]}" stroke-width="4"/>'
    css, x = "", 3.35
    for i in range(4):
        nx = x - f(x) / d(x)
        a = 6 + i * 18
        css += f"@keyframes n{i}{{0%,{a}%{{opacity:0}}{a + 5}%,92%{{opacity:1}}98%,100%{{opacity:0}}}}.n{i}{{animation:n{i} 8s linear infinite}}"
        out += (f'<g class="n{i}"><path d="M{X(x):.1f} {Y(0)}V{Y(f(x)):.1f}" stroke="{t["blush"]}" stroke-width="2.5" stroke-dasharray="5 5"/>'
                f'<path d="M{X(x):.1f} {Y(f(x)):.1f}L{X(nx):.1f} {Y(0)}" stroke="{t["clay"]}" stroke-width="3"/>'
                f'<circle cx="{X(x):.1f}" cy="{Y(f(x)):.1f}" r="6.5" fill="{t["clay"]}"/></g>')
        x = nx
    out += f'<circle cx="{X(x):.1f}" cy="122" r="9" fill="{t["leaf"]}" stroke="{t["ink"]}" stroke-width="3"/>'
    return out, css


def scene_harfchi(t):
    out, css, n = "", "", 4

    def key(x, ch):
        return (f'<rect x="{x}" y="50" width="82" height="86" rx="12" fill="{t["line"]}"/><rect x="{x}" y="44" width="82" height="82" rx="12" fill="{t["bg"]}" stroke="{t["sage"]}" stroke-width="2.5"/>'
                + text(x + 41, 98, ch, "Display", 44, t["ink"], 'text-anchor="middle"'))

    for i, (a, b, c) in enumerate([("s", "h", "ş"), ("c", "h", "ç"), ("o", "'", "ö"), ("g", "'", "ğ")]):
        css += (f"@keyframes h{i}{{0%,24%{{opacity:1}}25%,100%{{opacity:0}}}}.h{i}{{opacity:{int(i == 0)};animation:h{i} 10s linear {i * 2.5 - 10}s infinite}}"
                f"@keyframes o{i}{{0%,4%{{transform:scale(.4);opacity:0}}8%{{transform:scale(1.12);opacity:1}}10%,100%{{transform:scale(1);opacity:1}}}}"
                f".o{i}{{transform-origin:450px 88px;animation:o{i} 10s ease-out {i * 2.5 - 10}s infinite}}")
        fam = "DisplayExt" if c in "şğ" else "Display"
        out += (f'<g class="h{i}">{key(118, a)}{key(214, b)}<g class="o{i}"><circle cx="450" cy="88" r="62" fill="{t["clay"]}"/>'
                + text(450, 112, c, fam, 78, "#FBF6EC", 'text-anchor="middle"') + "</g></g>")
    out += f'<path d="M322 88h40m-13-12 13 12-13 12" fill="none" stroke="{t["sage"]}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>'
    return out, css


def scene_yolnoma(t):
    out = (f'<rect x="90" y="22" width="440" height="190" rx="14" fill="{t["bg"]}" stroke="{t["sage"]}" stroke-width="2.5"/>'
           + "".join(f'<circle cx="{112 + i * 18}" cy="42" r="5" fill="{t[c]}"/>' for i, c in enumerate(("clay", "blush", "leaf")))
           + f'<path d="M90 60H530M200 60V212" stroke="{t["line"]}" stroke-width="2.5"/>')
    css = "@keyframes nav{0%,20%{transform:translateY(0)}25%,45%{transform:translateY(27px)}50%,70%{transform:translateY(54px)}75%,95%{transform:translateY(81px)}100%{transform:translateY(0)}}.nav{animation:nav 10s ease-in-out infinite}"
    out += f'<rect class="nav" x="102" y="71" width="86" height="20" rx="7" fill="{t["leaf"]}" opacity=".75"/>'
    out += "".join(f'<rect x="112" y="{78 + i * 27}" width="{(58, 44, 64, 50)[i]}" height="6" rx="3" fill="{t["ink"]}" opacity=".7"/>' for i in range(4))
    css += "@keyframes tile{0%,60%,100%{opacity:.35}12%,34%{opacity:1}}"
    glyphs = ["{ }", "DNS", "JWT", "git", "AI", "SSL", "SQL", "cURL"]
    for i, g in enumerate(glyphs):
        x, y = 216 + (i % 4) * 77, 74 + (i // 4) * 54
        css += f".t{i}{{animation:tile 6s ease-in-out {-i * 1.7 % 6:.1f}s infinite}}"
        out += (f'<g class="t{i}"><rect x="{x}" y="{y}" width="66" height="44" rx="9" fill="{t["sage"]}" opacity=".35"/>'
                + text(x + 33, y + 28, g, "Mono", 17, t["ink"], 'text-anchor="middle"') + "</g>")
    return out, css


def scene_waves(t):
    css = ("@keyframes flat{to{transform:translateX(34px)}}.flat{animation:flat 1.6s linear infinite}"
           "@keyframes rip{from{transform:scale(.02);opacity:1}to{transform:scale(1);opacity:0}}")
    out = f'<clipPath id="in"><rect width="236" height="180"/></clipPath><clipPath id="outw"><rect x="246" width="374" height="180"/></clipPath><g clip-path="url(#in)"><g class="flat">'
    out += "".join(f'<path d="M{x} 0V180" stroke="{t["sage"]}" stroke-width="5" opacity=".75"/>' for x in range(-28, 240, 34))
    out += '</g></g><g clip-path="url(#outw)" fill="none" stroke-width="3">'
    n = 12
    for i in range(n):
        for k, y in enumerate((58, 122)):
            css += f".w{k}{{transform-origin:241px {y}px}}" if i == 0 else ""
            out += (f'<circle class="w{k}" cx="241" cy="{y}" r="408" stroke="{t["clay" if k else "leaf"]}" vector-effect="non-scaling-stroke" '
                    f'style="animation:rip {1.6 * n:.1f}s linear {-i * 1.6:.1f}s infinite"/>')
    out += f'</g><path d="M241 0V44M241 72V108M241 136V180" stroke="{t["ink"]}" stroke-width="10"/>'
    return out, css


def scene_canvas(t):
    rnd = random.Random(4)
    dots = "".join(f'<circle cx="{x}" cy="{y}" r="1.8" fill="{t["sage"]}" opacity=".5"/>' for x in range(-20, 680, 28) for y in range(-10, 210, 28))
    tiles = ""
    cols = ["sage", "blush", "leaf", "clay"]
    for i in range(12):
        x, y = 20 + (i % 6) * 104, 14 + (i // 6) * 84
        if i == 8:
            continue
        c = t[cols[(i * 3 + i // 6) % 4]]
        tiles += (f'<g transform="translate({x} {y})"><rect width="88" height="68" rx="8" fill="{c}" opacity=".55"/>'
                  f'<path d="M6 60 L{rnd.randint(24, 34)} {rnd.randint(28, 38)} L48 52 L{rnd.randint(58, 66)} {rnd.randint(34, 42)} L82 60Z" fill="{t["bg"]}" opacity=".75"/><circle cx="66" cy="18" r="6" fill="{t["bg"]}" opacity=".75"/></g>')
    css = ("@keyframes pan{0%,100%{transform:translate(0,0)}50%{transform:translate(-18px,-6px)}}.pan{animation:pan 12s ease-in-out infinite}"
           "@keyframes drag{0%,12%{transform:translate(0,0)}20%{transform:translate(0,-8px) rotate(-4deg)}50%,60%{transform:translate(120px,-50px) rotate(4deg)}85%,100%{transform:translate(0,0)}}"
           ".drag{transform-origin:280px 130px;animation:drag 7s ease-in-out infinite}")
    moving = (f'<g class="drag"><rect x="228" y="98" width="88" height="68" rx="8" fill="{t["clay"]}"/><path d="M234 158l24-28 18 20 16-16 18 24Z" fill="{t["bg"]}"/>'
              f'<path d="M290 136l0 30 8-7 6 13 7-3-6-13 11-1Z" fill="{t["ink"]}" stroke="{t["bg"]}" stroke-width="2.5" stroke-linejoin="round"/></g>')
    return f'<g class="pan">{dots}{tiles}{moving}</g>', css


def scene_agents(t):
    out = f'<rect x="60" y="20" width="500" height="190" rx="14" fill="{t["bg"]}" stroke="{t["sage"]}" stroke-width="2.5"/>'
    out += "".join(f'<circle cx="{82 + i * 18}" cy="40" r="5" fill="{t[c]}"/>' for i, c in enumerate(("clay", "blush", "leaf")))
    cmd = "npx -y @hexjasur/agents-md"
    w = width(cmd, "Mono", 20)
    out += text(82, 80, "$", "Mono", 20, t["clay"]) + text(104, 80, cmd, "Mono", 20, t["ink"])
    out += f'<clipPath id="term"><rect x="100" y="56" width="455" height="36"/></clipPath><g clip-path="url(#term)"><g class="ty"><rect x="104" y="60" width="{w + 20:.0f}" height="28" fill="{t["bg"]}"/><rect x="105" y="63" width="10" height="21" fill="{t["clay"]}"/></g></g>'
    css = f"@keyframes ty{{0%,4%{{transform:translateX(0)}}32%,100%{{transform:translateX({w:.0f}px)}}}}.ty{{transform:translateX({w:.0f}px);animation:ty 9s steps({len(cmd)}) infinite}}"
    for i, (s, c) in enumerate([("Continue with installation? [y/N] y", "mute"), ("+ AGENTS.md", "leaf"), ("+ .agent/skills/", "leaf")]):
        a = 38 + i * 9
        css += f"@keyframes l{i}{{0%,{a}%{{opacity:0}}{a + 1}%,97%{{opacity:1}}100%{{opacity:0}}}}.l{i}{{animation:l{i} 9s linear infinite}}"
        color = t["sage"] if c == "leaf" and t["bg"] == "#FBF6EC" else t[c]
        out += f'<g class="l{i}">{text(82, 110 + i * 27, s, "Mono", 18, color)}</g>'
    return out, css


def scene_viewer(t):
    p = (1 + 5 ** .5) / 2
    V = [(0, a, b * p) for a in (-1, 1) for b in (-1, 1)]
    V += [(a, b * p, 0) for a in (-1, 1) for b in (-1, 1)] + [(b * p, 0, a) for a in (-1, 1) for b in (-1, 1)]
    E = [(i, j) for i in range(12) for j in range(i) if abs(math.dist(V[i], V[j]) - 2) < .01]
    frames, n = [], 36
    for k in range(n + 1):
        a = 2 * math.pi * k / n
        pts = []
        for x, y, z in V:
            x, z = x * math.cos(a) + z * math.sin(a), z * math.cos(a) - x * math.sin(a)
            y, z = y * math.cos(.35) - z * math.sin(.35), y * math.sin(.35) + z * math.cos(.35)
            s = 42 * 7 / (7 - z)
            pts.append((310 + x * s, 86 + y * s))
        frames.append("".join(f"M{pts[i][0]:.0f} {pts[i][1]:.0f}L{pts[j][0]:.0f} {pts[j][1]:.0f}" for i, j in E))
    floor = "".join(f'<path d="M{310 + i * 22} 128L{310 + i * 74} 180" stroke="{t["line"]}" stroke-width="2"/>' for i in range(-9, 10))
    floor += "".join(f'<path d="M0 {y}H620" stroke="{t["line"]}" stroke-width="2"/>' for y in (128, 138, 153, 174))
    return (floor + f'<ellipse cx="310" cy="160" rx="82" ry="9" fill="{t["sage"]}" opacity=".45"/>'
            f'<path d="{frames[4]}" fill="none" stroke="{t["clay"]}" stroke-width="3.5" stroke-linecap="round">'
            f'<animate attributeName="d" dur="14s" repeatCount="indefinite" values="{";".join(frames)}"/></path>'), ""


def scene_forest(t):
    rnd = random.Random(11)
    out = f'<circle cx="470" cy="56" r="30" fill="{t["blush"]}"/>'
    css = "@keyframes tr{from{transform:rotate(-1.6deg)}to{transform:rotate(1.6deg)}}.tr{transform-box:fill-box;transform-origin:50% 100%;animation:tr 4s ease-in-out infinite alternate}"
    for layer, (base, col, op, lo, hi, n) in enumerate([(128, "sage", .45, 40, 66, 17), (152, "sage", .8, 56, 86, 13), (184, "leaf", 1, 60, 104, 9)]):
        out += f'<g fill="{t[col]}" opacity="{op}"><path d="M0 {base}q155-22 310-4t310-6V180H0Z"/>'
        for i in range(n):
            x, h = (i + .5) * 620 / n + rnd.randint(-14, 14), rnd.randint(lo, hi)
            if layer == 2 and 230 < x < 390:
                continue
            w = h * .3
            y = base - 4
            tree = "".join(f"M{x:.0f} {y - h + h * k * .24:.0f}l{w * (.5 + k * .25):.0f} {h * .42:.0f}h{-2 * w * (.5 + k * .25):.0f}Z" for k in range(3))
            out += f'<path class="tr" style="animation-delay:{-rnd.uniform(0, 8):.1f}s" d="{tree}"/>'
        out += "</g>"
    # tent and fire
    out += f'<path d="M262 176l34-44 34 44Z" fill="{t["clay"]}"/><path d="M288 176l8-28 9 28Z" fill="{t["bg2"]}"/>'
    out += f'<path class="fire" d="M352 176c-14-10-3-20 0-32 9 10 15 22 0 32Z" fill="{t["blush"]}" stroke="{t["clay"]}" stroke-width="3"/>'
    css += "@keyframes fire{to{transform:scaleY(1.25) skewX(5deg)}}.fire{transform-box:fill-box;transform-origin:50% 100%;animation:fire .5s ease-in-out infinite alternate}"
    css += "@keyframes fly{0%,100%{opacity:.1;transform:translate(0,0)}50%{opacity:1;transform:translate(12px,-14px)}}"
    for i in range(14):
        out += f'<circle cx="{rnd.randint(20, 600)}" cy="{rnd.randint(50, 160)}" r="3" fill="{t["ink"] if t["bg"] == "#FBF6EC" else "#F6D9A8"}" style="animation:fly {rnd.uniform(3, 6):.1f}s ease-in-out {-rnd.uniform(0, 6):.1f}s infinite"/>'
    return out, css


def scene_buta(t):
    rnd = random.Random(5)
    leaf = "M0 0C-7-6-7-16 0-24C7-16 7-6 0 0Z"
    css = ("@keyframes bu{from{transform:rotate(-2.4deg)}to{transform:rotate(2.4deg)}}.bu{animation:bu 3.6s ease-in-out infinite alternate}"
           "@keyframes up{0%{transform:scale(.05)}16%{transform:scale(1.05)}20%,94%{transform:scale(1)}100%{transform:scale(.05)}}"
           ".up{animation:up 13s ease-in-out infinite}")
    out = f'<path d="M0 158q155-12 310-3t310-3V180H0Z" fill="{t["sage"]}" opacity=".45"/>'
    # berry, bloom and autumn bushes: x, size, leaf colours, extras
    for k, (bx, size, cols, extra) in enumerate([(118, .82, ("sage", "leaf"), "berry"), (310, 1.08, ("leaf", "sage"), "bloom"), (502, .82, ("clay", "blush"), "")]):
        twigs = "".join(f'<path d="M0 0Q{x * .2:.0f} {y * .6:.0f} {x} {y}" fill="none" stroke="{t["mute"]}" stroke-width="3.5" stroke-linecap="round"/>'
                        for x, y in ((-52, -50), (-26, -82), (4, -96), (30, -80), (54, -48)))
        leaves = {c: "" for c in cols}
        for i in range(110):
            a, r = rnd.uniform(0, 2 * math.pi), rnd.random() ** .5
            x, y = 70 * r * math.cos(a), -60 + 50 * r * math.sin(a)
            turn = math.degrees(math.atan2(x, 60 - y - 60)) * .8 + rnd.uniform(-45, 45)
            leaves[cols[i % 3 == 0]] += f'<path d="{leaf}" transform="translate({x:.0f} {y + 8:.0f}) rotate({turn:.0f}) scale({rnd.uniform(.7, 1.05):.2f})"/>'
        crown = "".join(f'<g fill="{t[c]}" stroke="{t["panel"]}" stroke-width="1.2">{p}</g>' for c, p in leaves.items())
        for x, y in ((-44, -52), (-20, -86), (8, -58), (30, -90), (48, -48), (-14, -28), (28, -24)):
            if extra == "bloom":
                crown += flower(x, y, 13, t)
            elif extra == "berry":
                crown += "".join(f'<circle cx="{x + i}" cy="{y + j}" r="4.5" fill="{t["clay"]}"/>' for i, j in ((-4, 0), (4, 1), (0, 7)))
        out += (f'<ellipse cx="{bx}" cy="161" rx="{66 * size:.0f}" ry="7" fill="{t["ink"] if t["bg"] == "#FBF6EC" else t["bg2"]}" opacity=".22"/>'
                f'<g transform="translate({bx} 162) scale({size})"><g class="up" style="animation-delay:{k * .5 - 3:.1f}s"><g class="bu" style="animation-delay:{-k * 1.3:.1f}s">{twigs}{crown}</g></g></g>')
    css += "@keyframes fall{0%{transform:translate(0,0) rotate(0);opacity:0}12%{opacity:1}88%{opacity:1}100%{transform:translate(-46px,92px) rotate(300deg);opacity:0}}"
    for i in range(5):
        out += (f'<g transform="translate({470 + i * 22} {66 + i % 2 * 8})"><path d="{leaf}" fill="{t["clay" if i % 2 else "blush"]}" '
                f'style="animation:fall 6s linear {-i * 1.3:.1f}s infinite"/></g>')
    return out, css


def scene_flora(t):
    css = "@keyframes st{from{transform:rotate(-2.5deg)}to{transform:rotate(2.5deg)}}.st{animation:st 4s ease-in-out infinite alternate}"
    petal = "M0 0C-15-12-16-34 0-50C16-34 15-12 0 0Z"
    used = set()

    def opening(angle, scale, fill, d=petal):
        """One petal that turns from the bud (upright) to its open angle."""
        nonlocal css
        key = f"{'m' if angle < 0 else 'p'}{abs(round(angle))}"
        if key not in used:
            used.add(key)
            css += (f"@keyframes {key}{{0%,8%,100%{{transform:rotate({angle * .12:.1f}deg) scale(.72)}}38%,82%{{transform:rotate({angle:.1f}deg) scale(1)}}}}"
                    f".{key}{{transform:rotate({angle:.1f}deg);animation:{key} 9s ease-in-out infinite}}")
        return f'<g transform="scale({scale})"><path class="{key}" d="{d}" fill="{fill}" stroke="{t["bg"]}" stroke-width="1.8"/></g>'

    def stem(h):
        return (f'<path d="M0 0Q-5 {-h / 2:.0f} 0 {-h}" fill="none" stroke="{t["sage"]}" stroke-width="5" stroke-linecap="round"/>'
                f'<path d="M-1-8C-28-14-34-36-32-52C-16-42-4-28-1-8Z" fill="{t["sage"]}"/><path d="M1-6C24-10 32-26 32-42C16-34 4-24 1-6Z" fill="{t["sage"]}"/>')

    tulip = stem(66) + '<g transform="translate(0 -62)">' + "".join(opening(a, 1.05, t[c]) for a, c in ((-34, "blush"), (34, "blush"), (-17, "clay"), (17, "clay"), (0, "blush"))) + "</g>"
    poppy = (stem(84) + '<g transform="translate(0 -88)">'
             + "".join(opening(a, .86, t["blush" if i % 2 else "clay"]) for i, a in enumerate((-150, 150, -90, 90, -30, 30)))
             + f'<circle r="9" fill="{t["leaf"]}"/><circle r="4" fill="{t["ink"]}"/></g>')
    rosette = ('<g transform="translate(0 -22)">'
               + "".join(opening(a, 1.2, t["sage"]) for a in (-84, 84, -62, 62)) + "".join(opening(a, 1.1, t["leaf"]) for a in (-42, 42, -21, 21))
               + opening(0, .95, t["blush"]) + "</g>")
    ribs = "".join(f'<ellipse cx="0" cy="-42" rx="{r}" ry="42" fill="none" stroke="{t["bg"]}" stroke-width="2.5"/>' for r in (12, 28, 41))
    spines = "".join(f'<path d="M{x}{y:+d}l-5-5m5 5l5-5m-5 5v-7" stroke="{t["ink"]}" stroke-width="1.6" stroke-linecap="round"/>'
                     for x in (-28, -12, 12, 28) for y in (-58, -40, -22))
    cactus = (f'<ellipse cx="0" cy="-42" rx="50" ry="42" fill="{t["sage"]}"/>{ribs}{spines}<g transform="translate(0 -80)">'
              + "".join(opening(a, .5, t["clay"]) for a in (-62, 62, -31, 31, 0)) + "</g>")

    out = ""
    for i, (plant, back) in enumerate(((tulip, "sun"), (poppy, "leaf"), (rosette, "sun"), (cactus, "leaf"))):
        x = 88 + i * 148
        sway = "st" if i < 2 else ""
        out += (f'<path d="M{x - 62} 180V80a62 62 0 0 1 124 0V180Z" fill="{t[back]}" opacity="{".55" if back == "sun" else ".3"}"/>'
                f'<g transform="translate({x} 160)"><g class="{sway}" style="animation-delay:{-i * 1.4:.1f}s">{plant}</g></g>')
    out += f'<path d="M0 160H620V180H0Z" fill="{t["bg"]}"/><path d="M0 160H620" stroke="{t["line"]}" stroke-width="2.5"/>'
    return out, css


PROJECTS = [
    ("numeric-methods", "Numeric Methods", ["Numerical methods solved step by step,", "on the web, desktop and Android."], "TypeScript / Tauri", scene_numeric),
    ("yolnoma", "Yolnoma", ["One desktop workspace for developer,", "network, media and AI tools."], "React / Rust / Tauri", scene_yolnoma),
    ("harfchi", "Harfchi", ["Types the new Uzbek Latin letters on a", "normal keyboard. A 145 KB tray app."], "Rust / Win32", scene_harfchi),
    ("agents-md", "AGENTS.md", ["Project rules and Agent Skills, added", "to any repo with one command."], "npm / CLI", scene_agents),
    ("canvas-board", "canvas-board", ["An infinite canvas for every image and", "video in a folder, with a 3D gallery."], "React / Next.js / Tauri", scene_canvas),
    ("hexlab", "hexlab", ["Wave Lab, a 3D pool with a real wave", "solver, and Repo Doctor for GitHub."], "Browser / Simulation", scene_waves),
    ("3d-viewer", "glb-viewer", ["Drop in a glTF model, inspect it, play", "its clips and export a PNG."], "React / three.js", scene_viewer),
    ("forest", "Forest", ["A 3D forest walk with weather, a", "campsite and procedural sound."], "three.js / Web Audio", scene_forest),
    ("three-buta", "three-buta", ["Procedural 3D bushes with real leaves,", "wind, growth, flowers and berries."], "three.js / npm", scene_buta),
    ("three-flora", "three-flora", ["12 real rare plants in procedural 3D", "that open from bud to bloom."], "three.js / npm", scene_flora),
]


def cards(mode, t):
    W, H = 620, 352
    for slug, title, desc, stack, scene in PROJECTS:
        art, css = scene(t)
        sw = width(stack, "Mono", 16)
        body = (f'<defs><clipPath id="frame"><rect x="2" y="2" width="{W - 4}" height="{H - 4}" rx="20"/></clipPath>'
                f'<clipPath id="art"><rect width="{W}" height="180"/></clipPath></defs>'
                f'<g clip-path="url(#frame)"><rect width="{W}" height="{H}" fill="{t["bg"]}"/>'
                f'<g clip-path="url(#art)"><rect width="{W}" height="180" fill="{t["panel"]}"/>{art}</g>'
                f'<path d="M0 180H{W}" stroke="{t["line"]}" stroke-width="2.5"/>'
                + text(30, 228, title, "Display", 35, t["ink"])
                + "".join(text(30, 264 + i * 28, s, "Body", 20.5, t["mute"]) for i, s in enumerate(desc))
                + text(30, 328, stack, "Mono", 16, t["clay"])
                + f'<path d="M{W - 58} 218h24m-9-9 9 9-9 9" fill="none" stroke="{t["clay"]}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>'
                f'</g><rect x="2" y="2" width="{W - 4}" height="{H - 4}" rx="20" fill="none" stroke="{t["line"]}" stroke-width="3"/>')
        assert 30 + sw < W
        for s in desc:
            assert 30 + width(s, "Body", 20.5) < W - 20, s
        svg(f"card-{slug}-{mode}", W, H, f"{title}. {' '.join(desc)}", body, css)


# ---------------------------------------------------------------- technology strip

TECH = [[("typescript", "TypeScript"), ("javascript", "JavaScript"), ("react", "React"), ("nextdotjs", "Next.js"),
         ("astro", "Astro"), ("tailwindcss", "Tailwind CSS"), ("vite", "Vite"), ("threedotjs", "Three.js")],
        [("rust", "Rust"), ("tauri", "Tauri"), ("nodedotjs", "Node.js"), ("bun", "Bun"), ("python", "Python"),
         ("postgresql", "PostgreSQL"), ("docker", "Docker"), ("githubactions", "GitHub Actions")]]


def tech(mode, t):
    W, H, css, body = 1200, 210, "", ""
    ids = ""
    for r, row in enumerate(TECH):
        x, strip = 0, ""
        for i, (icon, name) in enumerate(row):
            d = re.search(r'<path d="([^"]+)"', (ROOT / "tools" / "icons" / f"{icon}.svg").read_text()).group(1)
            w = 92 + width(name, "Body", 26)
            fill, ink = [(t["panel"], t["ink"]), (t["clay"], "#FBF6EC" if mode == "light" else "#16221B"),
                         (t["leaf"], "#2F4038"), (t["blush"], "#2F4038")][(i + r * 2) % 4]
            strip += (f'<g transform="translate({x:.0f} 0)"><rect width="{w:.0f}" height="76" rx="38" fill="{fill}"/>'
                      f'<path d="{d}" transform="translate(24 23) scale(1.25)" fill="{ink}"/>{text(66, 47, name, "Body", 26, ink)}</g>')
            x += w + 16
        ids += f'<g id="r{r}">{strip}</g>'
        copies = "".join(f'<use href="#r{r}" x="{x * k:.0f}"/>' for k in range(3))
        a, b = (0, -x) if r == 0 else (-x, 0)
        css += f"@keyframes m{r}{{from{{transform:translateX({a:.0f}px)}}to{{transform:translateX({b:.0f}px)}}}}.m{r}{{animation:m{r} {38 + r * 6}s linear infinite}}"
        body += f'<g transform="translate(0 {14 + r * 96})"><g class="m{r}">{copies}</g></g>'
    body = (f'<defs>{ids}<linearGradient id="g"><stop offset="0" stop-color="#000"/><stop offset=".09" stop-color="#fff"/>'
            f'<stop offset=".91" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient>'
            f'<mask id="fade"><rect width="{W}" height="{H}" fill="url(#g)"/></mask></defs><g mask="url(#fade)">{body}</g>')
    svg(f"tech-{mode}", W, H, "Technologies: " + ", ".join(n for row in TECH for _, n in row), body, css)


# ---------------------------------------------------------------- divider, garden, buttons

def divider(mode, t):
    css = ("@keyframes br{to{transform:scale(1.14) rotate(12deg)}}.br{animation:br 4s ease-in-out infinite alternate}"
           "@keyframes run{to{stroke-dashoffset:-460}}.run{stroke-dasharray:34 426;animation:run 6s linear infinite}")
    half = "M450 45C400 45 392 22 352 22S296 45 250 45H40"
    leaves = "".join(f'<path d="M{x} {y}q12-20 30-16q-6 18-30 16Z" transform="rotate({r} {x} {y})" fill="{t["leaf"]}"/>'
                     for x, y, r in ((400, 38, -150), (352, 22, 65), (300, 36, 100), (250, 45, -40), (180, 45, 60), (120, 45, -50)))
    side = (f'{leaves}<path d="{half}" fill="none" stroke="{t["sage"]}" stroke-width="4" stroke-linecap="round"/>'
            f'<path class="run" d="{half}" fill="none" stroke="{t["clay"]}" stroke-width="4" stroke-linecap="round"/><circle cx="36" cy="45" r="5" fill="{t["clay"]}"/>')
    svg(f"divider-{mode}", 960, 90, "Botanical divider",
        f'<g>{side}</g><g transform="translate(960 0) scale(-1 1)">{side}</g>{flower(480, 45, 36, t, "br")}', css)


def garden(mode, t):
    rnd = random.Random(23)
    W, H = 1200, 230
    css = ("@keyframes sw{from{transform:rotate(-3deg)}to{transform:rotate(3deg)}}.sw{animation:sw 4s ease-in-out infinite alternate}"
           "@keyframes grow{from{transform:scale(0)}to{transform:scale(1)}}.grow{animation:grow 1.6s cubic-bezier(.2,.8,.3,1) both}")
    out = ""
    for i in range(46):
        x = 14 + i * 26 + rnd.randint(-9, 9)
        edge = abs(x - W / 2) / (W / 2)
        h = rnd.randint(34, 70) + edge ** 1.6 * 100
        bend = rnd.randint(-16, 16)
        green = t["sage"] if i % 3 else t["leaf"]
        stem = f'<path d="M0 0Q{bend * .2:.0f} {-h * .5:.0f} {bend} {-h:.0f}" fill="none" stroke="{t["sage"]}" stroke-width="3.5" stroke-linecap="round"/>'
        for k in (.35, .58):
            s = 1 if (i + int(k * 10)) % 2 else -1
            stem += f'<path d="M{bend * k * .6:.0f} {-h * k:.0f}q{s * 8} -18 {s * 26} -17q{-s * 3} 17 {-s * 26} 17Z" fill="{green}"/>'
        kind = i % 4
        if kind == 0:
            top = flower(bend, -h, rnd.randint(17, 25), t)
        elif kind == 1:
            top = f'<circle cx="{bend}" cy="{-h:.0f}" r="7" fill="{t["clay"]}"/>'
        elif kind == 2:
            top = f'<path d="{PETAL}" transform="translate({bend} {-h + 6:.0f}) scale(.9)" fill="{t["blush"]}" stroke="{t["clay"]}" stroke-width="2"/>'
        else:
            top = f'<path d="{PETAL}" transform="translate({bend} {-h + 6:.0f}) scale(.8)" fill="{t["leaf"]}"/>'
        out += (f'<g transform="translate({x} {H})"><g class="grow" style="animation-delay:{edge * -.4 + .5:.2f}s">'
                f'<g class="sw" style="animation-delay:{-x / 160:.1f}s">{stem}{top}</g></g></g>')
    svg(f"garden-{mode}", W, H, "A row of flowers swaying in the wind", out, css)


def buttons(mode, t):
    globe = '<circle cx="12" cy="12" r="9.5"/><path d="M2.5 12h19M12 2.5c-6 6-6 13 0 19c6-6 6-13 0-19Z"/>'
    plane = '<path d="M21.5 3 2.5 10.5l6.5 3L18 7l-6.500 8 6 5.500Z"/>'
    note = '<path d="M5 2.500h10l4 4v15H5ZM8.500 10h7M8.500 14h7"/>'
    for slug, label, icon, main in (("portfolio", "jasurdev.uz", globe, True), ("blog", "Telegram blog", note, False), ("telegram", "Message me", plane, False)):
        w = round(100 + width(label, "Body", 25))
        bg, ink, br = (t["clay"], "#FFFFFF" if mode == "light" else "#16221B", t["clay"]) if main else (t["bg"], t["ink"], t["sage"])
        svg(f"btn-{slug}-{mode}", w, 68, label,
            f'<rect x="2" y="2" width="{w - 4}" height="64" rx="32" fill="{bg}" stroke="{br}" stroke-width="3"/>'
            f'<g transform="translate(26 20) scale(1.17)" fill="none" stroke="{ink}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round">{icon}</g>'
            + text(66, 43, label, "Body", 25, ink))


if __name__ == "__main__":
    for mode, theme in THEMES.items():
        for build in (hero, cards, tech, divider, garden, buttons):
            build(mode, theme)
    print(f"{len(list(OUT.glob('*.svg')))} files in {OUT.relative_to(ROOT)}")
