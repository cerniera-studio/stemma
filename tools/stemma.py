#!/usr/bin/env python3
"""
Stemma's pack, made from one place.

Run `python3 tools/stemma.py` after changing anything below. It writes:
  app/src/main/res/drawable/   the family tile, every glyph's foreground and monochrome layers,
                               and one adaptive icon per drawable named in the pack
  app/src/main/res/xml/appfilter.xml and drawable.xml   the pack, in the standard (ADW) format
  app/src/main/assets/appfilter.xml                     the same, for launchers that read assets
  app/src/main/res/drawable-nodpi/iconback.png          the tile that apps not yet drawn sit on
  preview.png                                           every icon, for looking at

`--check` writes nothing and fails if the res files are stale or a glyph leaves the safe zone.

The family standard (claude/cerniera-studio.md, 12 Nov 2026):
  ground  the smoked green-black radial, lit from the upper left
  lines   ivory #F6F1E6, stroke 1.8 on the 108 grid, round caps and joins
  solid   at most one element, in the champagne gradient #F7E6C2 to #B8995F
  mono    the same glyph in black, lines stroked, the one solid filled
  zone    the glyph stays inside 21..87, and must survive as a one-colour glyph

Glyphs for other makers' apps show what the app is for, never the maker's logo: the pack is
Cerniera's hand, not a copy of anyone else's. Two apps that do the same job are told apart by
their one champagne element.
"""
import math, os, re, sys, xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "app/src/main/res")
IVORY, CH_HI, CH_LO = "#FFF6F1E6", "#FFF7E6C2", "#FFB8995F"
ZONE = (21.0, 87.0)
SW = 1.8


def circle(cx, cy, r):
    return f"M{cx - r:g},{cy:g}a{r:g},{r:g} 0 1 0 {2 * r:g},0a{r:g},{r:g} 0 1 0 {-2 * r:g},0z"


def rrect(x0, y0, x1, y1, r):
    return (f"M{x0 + r:g},{y0:g}H{x1 - r:g}A{r:g},{r:g} 0 0 1 {x1:g},{y0 + r:g}V{y1 - r:g}"
            f"A{r:g},{r:g} 0 0 1 {x1 - r:g},{y1:g}H{x0 + r:g}A{r:g},{r:g} 0 0 1 {x0:g},{y1 - r:g}"
            f"V{y0 + r:g}A{r:g},{r:g} 0 0 1 {x0 + r:g},{y0:g}z")


def gear(cx, cy, r_in, r_out, teeth):
    pts, n = [], teeth * 4
    for i in range(n):
        a = 2 * math.pi * (i - 0.5) / n
        r = r_out if (i % 4) in (1, 2) else r_in
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return "M" + "L".join(f"{x:.2f},{y:.2f}" for x, y in pts) + "z"


# Each glyph: what it shows, its ivory lines, its one champagne solid (or None).
GLYPHS = {
    "stemma": ("Stemma: a crest split by the hinge, one roundel in champagne",
               ["M34,32H74V54C74,68 64,76 54,80C44,76 34,68 34,54Z", "M54,32V80"],
               circle(44, 44, 4.5)),
    "phone": ("Phone: the keypad, its call key in champagne",
              [circle(x, y, 3) for y in (34, 46, 58) for x in (42, 54, 66)],
              circle(54, 72, 4.6)),
    "messages": ("Messages: a speech bubble, the last dot in champagne",
                 ["M39,34H69A9,9 0 0 1 78,43V57A9,9 0 0 1 69,66H50L38,75L40,66H39A9,9 0 0 1 30,57V43A9,9 0 0 1 39,34Z",
                  circle(44, 50, 1.6), circle(54, 50, 1.6)],
                 circle(64, 50, 2.6)),
    "chat": ("Chat: two bubbles in conversation, the reply in champagne",
             ["M36,30H58A8,8 0 0 1 66,38V48A8,8 0 0 1 58,56H44L35,63L37,56H36A8,8 0 0 1 28,48V38A8,8 0 0 1 36,30Z"],
             rrect(46, 52, 80, 74, 7)),
    "camera": ("Camera: the body and lens, the flash in champagne",
               [rrect(30, 40, 78, 72, 6), "M44,40L48,34H60L64,40", circle(54, 56, 10), circle(54, 56, 4.5)],
               circle(70, 47, 2.2)),
    "gallery": ("Gallery: a frame and the hills in it, the sun in champagne",
                [rrect(30, 34, 78, 74, 5), "M34,68L46,52L56,62L62,56L74,68"],
                circle(64, 45, 4.2)),
    "settings": ("Settings: a gear, its hub in champagne",
                 [gear(54, 54, 17, 22, 8), circle(54, 54, 9)],
                 circle(54, 54, 4.2)),
    "browser": ("Browser: a globe, the crossing in champagne",
                [circle(54, 54, 22), "M54,32C44,40 44,68 54,76C64,68 64,40 54,32", "M32,54H76",
                 "M36,43H72", "M36,65H72"],
                circle(54, 54, 3.2)),
    "mail_seal": ("Mail (Gmail): an envelope sealed in champagne",
                  [rrect(30, 38, 78, 70, 4), "M31,40L54,58L77,40"],
                  circle(54, 58, 4.6)),
    "mail_tab": ("Mail (Outlook): an envelope with a champagne tab at its corner",
                 [rrect(30, 36, 74, 66, 4), "M31,38L52,54L73,38"],
                 rrect(64, 60, 78, 74, 2.5)),
    "music": ("Music: two notes beamed together, the second in champagne",
              ["M47,67V38L71,32V61", "M47,46L71,40", "M33,67a7,5.4 -20 1 0 14,0a7,5.4 -20 1 0 -14,0z"],
              "M57,61a7,5.4 -20 1 0 14,0a7,5.4 -20 1 0 -14,0z"),
    "store": ("Store: a shopping bag, play in champagne",
              ["M34,44H74L72,76H36Z", "M46,44V40A8,8 0 0 1 62,40V44"],
              "M49,52L63,60L49,68Z"),
    "video": ("Video: a screen on its stand, play in champagne",
              [rrect(28, 34, 80, 70, 5), "M46,78H62", "M54,70V78"],
              "M49,44L63,52L49,60Z"),
    "maps": ("Maps: a folded map, the pin in champagne",
             ["M30,40L44,34L64,40L78,34V70L64,76L44,70L30,76Z", "M44,34V70", "M64,40V76"],
             "M54,64C50,58 47,55 47,51A7,7 0 0 1 61,51C61,55 58,58 54,64Z"),
    "clock": ("Clock: a face at ten past, the pivot in champagne",
              [circle(54, 54, 22), "M54,54V40", "M54,54L64,59", "M54,34V36.5", "M74,54H71.5",
               "M54,74V71.5", "M34,54H36.5"],
              circle(54, 54, 2.8)),
    "calendar": ("Calendar: a page of days, today in champagne",
                 [rrect(32, 36, 76, 76, 4), "M32,46H76", "M42,32V40", "M66,32V40",
                  "M40,56H46", "M51,56H57", "M62,56H68", "M40,66H46", "M51,66H57"],
                 rrect(61, 62, 69, 70, 1.5)),
    "files": ("Files: a folder, its label in champagne",
              ["M30,40V72A3,3 0 0 0 33,75H75A3,3 0 0 0 78,72V46A3,3 0 0 0 75,43H52L47,37H33A3,3 0 0 0 30,40Z",
               "M30,50H78"],
              rrect(46, 58, 62, 63, 1.2)),
}

# The family: each Cerniera app keeps the icon it already has (copied into family/ from its repo).
FAMILY = [
    ("Abaco", "com.cerniera.abaco/com.cerniera.abaco.MainActivity", "abaco"),
    ("Cielo", "com.fergusonconsultancy.cielo/com.fergusonconsultancy.cielo.MainActivity", "cielo"),
    ("Collaudo", "com.cerniera.collaudo/com.cerniera.collaudo.MainActivity", "collaudo"),
    ("Dorso", "com.cerniera.dorso/com.cerniera.dorso.MainActivity", "dorso"),
    ("Fold Motion", "com.fergusonconsultancy.foldmotion/com.fergusonconsultancy.foldmotion.MainActivity", "fold_motion"),
    ("Fold Taskbar", "com.fergusonconsultancy.foldtaskbar/com.fergusonconsultancy.foldtaskbar.MainActivity", "fold_taskbar"),
    ("Fold Widgets", "com.fergusonconsultancy.foldwidgets/com.fergusonconsultancy.foldwidgets.SettingsActivity", "fold_widgets"),
    ("Indagine", "com.fergusonconsultancy.indagine/com.fergusonconsultancy.indagine.MainActivity", "indagine"),
    ("Nastro", "com.fergusonconsultancy.nastro/com.fergusonconsultancy.nastro.MainActivity", "nastro"),
    ("Nodo", "com.cerniera.nodo/com.cerniera.nodo.MainActivity", "nodo"),
    ("Officina", "com.cerniera.officina/com.cerniera.officina.MainActivity", "officina"),
    ("Riserva", "com.cerniera.riserva/com.cerniera.riserva.MainActivity", "riserva"),
    ("Solco", "com.fergusonconsultancy.solco/com.fergusonconsultancy.solco.SettingsActivity", "solco"),
    ("Sveglia", "com.cerniera.sveglia/com.cerniera.sveglia.MainActivity", "sveglia"),
]

# Other makers' apps, glyph by job. Each door (launcher activity) is the best known name, not yet
# read from the Fold: Stemma's "Your apps" lists the real ones, and an app whose door differs
# shows as "drawn, door changed" until its line here is corrected.
APPS = [
    ("Stemma", "com.cerniera.stemma/com.cerniera.stemma.MainActivity", "stemma"),
    ("Phone", "com.samsung.android.dialer/com.samsung.android.dialer.DialtactsActivity", "phone"),
    ("Messages", "com.samsung.android.messaging/com.android.mms.ui.ConversationComposer", "messages"),
    ("WhatsApp", "com.whatsapp/com.whatsapp.Main", "chat"),
    ("Camera", "com.sec.android.app.camera/com.sec.android.app.camera.Camera", "camera"),
    ("Gallery", "com.sec.android.gallery3d/com.samsung.android.gallery.app.activity.GalleryActivity", "gallery"),
    ("Settings", "com.android.settings/com.android.settings.Settings", "settings"),
    ("Chrome", "com.android.chrome/com.google.android.apps.chrome.Main", "browser"),
    ("Gmail", "com.google.android.gm/com.google.android.gm.ConversationListActivityGmail", "mail_seal"),
    ("Outlook", "com.microsoft.office.outlook/com.microsoft.office.outlook.MainActivity", "mail_tab"),
    ("Spotify", "com.spotify.music/com.spotify.music.MainActivity", "music"),
    ("Play Store", "com.android.vending/com.android.vending.AssetBrowserActivity", "store"),
    ("YouTube", "com.google.android.youtube/com.google.android.youtube.app.honeycomb.Shell$HomeActivity", "video"),
    ("Maps", "com.google.android.apps.maps/com.google.android.maps.MapsActivity", "maps"),
    ("Clock", "com.sec.android.app.clockpackage/com.sec.android.app.clockpackage.ClockPackage", "clock"),
    ("Calendar", "com.samsung.android.calendar/com.android.calendar.AllInOneActivity", "calendar"),
    ("My Files", "com.sec.android.app.myfiles/com.sec.android.app.myfiles.external.ui.MainActivity", "files"),
    ("My Files", "com.sec.android.app.myfiles/com.sec.android.app.myfiles.common.MainActivity", "files"),
]

HEAD = ('<?xml version="1.0" encoding="utf-8"?>\n<!-- Written by tools/stemma.py: change it there. -->\n')
VEC = ('<vector xmlns:android="http://schemas.android.com/apk/res/android"\n'
       '    xmlns:aapt="http://schemas.android.com/aapt"\n'
       '    android:width="108dp" android:height="108dp"\n'
       '    android:viewportWidth="108" android:viewportHeight="108">\n')
LINE = ('    <path android:fillColor="#00000000" android:strokeColor="{c}" android:strokeWidth="{w}" '
        'android:strokeLineCap="round" android:strokeLineJoin="round" android:pathData="{d}"/>\n')

TILE = HEAD + VEC + """    <!-- The family's smoked green-black, lit from the upper left -->
    <path android:pathData="M0,0h108v108h-108z">
        <aapt:attr name="android:fillColor">
            <gradient android:type="radial" android:centerX="38" android:centerY="32" android:gradientRadius="86">
                <item android:offset="0" android:color="#FF1F2823"/>
                <item android:offset="0.55" android:color="#FF121815"/>
                <item android:offset="1" android:color="#FF0A0E0C"/>
            </gradient>
        </aapt:attr>
    </path>
</vector>
"""


def bbox(d, pad=0.0):
    from svgpathtools import parse_path
    p = parse_path(d)
    x0, x1, y0, y1 = p.bbox()
    return x0 - pad, y0 - pad, x1 + pad, y1 + pad


def solid_xml(d):
    x0, y0, x1, y1 = bbox(d)
    return (f'    <path android:pathData="{d}">\n        <aapt:attr name="android:fillColor">\n'
            f'            <gradient android:type="linear" android:startX="{x0:.1f}" android:startY="{y0:.1f}" '
            f'android:endX="{x1:.1f}" android:endY="{y1:.1f}">\n'
            f'                <item android:offset="0" android:color="{CH_HI}"/>\n'
            f'                <item android:offset="1" android:color="{CH_LO}"/>\n'
            '            </gradient>\n        </aapt:attr>\n    </path>\n')


def glyph_files(name):
    note, lines, solid = GLYPHS[name]
    fg = HEAD + f"<!-- {note} -->\n" + VEC + "".join(LINE.format(c=IVORY, w=SW, d=d) for d in lines)
    mono = HEAD + VEC + "".join(LINE.format(c="#FF000000", w=SW, d=d) for d in lines)
    if solid:
        fg += solid_xml(solid)
        mono += f'    <path android:fillColor="#FF000000" android:pathData="{solid}"/>\n'
    return fg + "</vector>\n", mono + "</vector>\n"


def adaptive(fg, mono):
    return (HEAD + '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
            '    <background android:drawable="@drawable/stemma_tile"/>\n'
            f'    <foreground android:drawable="@drawable/{fg}"/>\n'
            f'    <monochrome android:drawable="@drawable/{mono}"/>\n</adaptive-icon>\n')


def outputs():
    """Every generated file, path to text (PNGs are written separately)."""
    out = {"drawable/stemma_tile.xml": TILE}
    for g in GLYPHS:
        fg, mono = glyph_files(g)
        out[f"drawable/g_{g}_fg.xml"] = fg
        out[f"drawable/g_{g}_mono.xml"] = mono
        out[f"drawable/{g}.xml"] = adaptive(f"g_{g}_fg", f"g_{g}_mono")
    for _, _, f in FAMILY:
        out[f"drawable/f_{f}_fg.xml"] = open(os.path.join(ROOT, "family", f"{f}_fg.xml")).read()
        out[f"drawable/f_{f}_mono.xml"] = open(os.path.join(ROOT, "family", f"{f}_mono.xml")).read()
        out[f"drawable/{f}.xml"] = adaptive(f"f_{f}_fg", f"f_{f}_mono")
    items = "".join(f'    <!-- {lab} -->\n    <item component="ComponentInfo{{{comp}}}" drawable="{d}"/>\n'
                    for lab, comp, d in FAMILY + APPS)
    af = (HEAD + "<resources>\n"
          "    <!-- Apps not yet drawn sit on the family tile, at 60% -->\n"
          '    <iconback img1="iconback"/>\n    <scale factor="0.6"/>\n' + items + "</resources>\n")
    out["xml/appfilter.xml"] = af
    out["../assets/appfilter.xml"] = af
    names = [f for _, _, f in FAMILY] + list(GLYPHS)
    out["xml/drawable.xml"] = (HEAD + '<resources>\n    <version>1</version>\n    <category title="Cerniera"/>\n'
                               + "".join(f'    <item drawable="{n}"/>\n' for n in names) + "</resources>\n")
    return out


# ---- Pictures: Android vectors as SVG, for the preview and the fallback tile -----------------

A = "{http://schemas.android.com/apk/res/android}"


def col(c):
    c = c.lstrip("#")
    if len(c) == 8: a, rgb = int(c[:2], 16) / 255, c[2:]
    elif len(c) == 6: a, rgb = 1.0, c
    else: return "none", 0
    return "#" + rgb, a


def vector_svg(xml_text, gid):
    root = ET.fromstring(re.sub(r"<!--.*?-->", "", xml_text, flags=re.S))
    defs, body = [], []
    for i, p in enumerate(root.iter("path")):
        a = {k.replace(A, ""): v for k, v in p.attrib.items()}
        style = {}
        for which in ("fillColor", "strokeColor"):
            prop = "fill" if which == "fillColor" else "stroke"
            if which in a:
                c, al = col(a[which]); style[prop] = c; style[prop + "-opacity"] = al
            for attr in p.iter("{http://schemas.android.com/aapt}attr"):
                if attr.get("name") == "android:" + which:
                    g = attr.find("gradient"); ga = {k.replace(A, ""): v for k, v in g.attrib.items()}
                    stops = [({k.replace(A, ""): v for k, v in it.attrib.items()}) for it in g.findall("item")]
                    if not stops: stops = [{"offset": "0", "color": ga["startColor"]}, {"offset": "1", "color": ga["endColor"]}]
                    sid = f"{gid}g{i}{prop}"
                    st = "".join(f'<stop offset="{s["offset"]}" stop-color="{col(s["color"])[0]}" stop-opacity="{col(s["color"])[1]}"/>' for s in stops)
                    if ga.get("type") == "radial":
                        defs.append(f'<radialGradient id="{sid}" gradientUnits="userSpaceOnUse" cx="{ga["centerX"]}" cy="{ga["centerY"]}" r="{ga["gradientRadius"]}">{st}</radialGradient>')
                    else:
                        defs.append(f'<linearGradient id="{sid}" gradientUnits="userSpaceOnUse" x1="{ga["startX"]}" y1="{ga["startY"]}" x2="{ga["endX"]}" y2="{ga["endY"]}">{st}</linearGradient>')
                    style[prop] = f"url(#{sid})"; style[prop + "-opacity"] = 1
        style.setdefault("fill", "#000000")
        if "strokeWidth" in a: style["stroke-width"] = a["strokeWidth"]
        style["stroke-linecap"] = a.get("strokeLineCap", "butt")
        style["stroke-linejoin"] = a.get("strokeLineJoin", "miter")
        if a.get("fillType") == "evenOdd": style["fill-rule"] = "evenodd"
        s = ";".join(f"{k}:{v}" for k, v in style.items())
        body.append(f'<path d="{a["pathData"]}" style="{s}"/>')
    return "".join(defs), "".join(body)


SQUIRCLE = None


def squircle(n=4.0, size=108.0, steps=160):
    pts = []
    for i in range(steps):
        t = 2 * math.pi * i / steps
        c, s = math.cos(t), math.sin(t)
        x = abs(c) ** (2 / n) * (1 if c >= 0 else -1); y = abs(s) ** (2 / n) * (1 if s >= 0 else -1)
        pts.append((size / 2 + x * size / 2, size / 2 + y * size / 2))
    return "M" + "L".join(f"{x:.2f},{y:.2f}" for x, y in pts) + "z"


def icon_svg(fg_xml, gid, px):
    tdefs, tbody = vector_svg(TILE, gid + "t")
    fdefs, fbody = vector_svg(fg_xml, gid + "f")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{px}" height="{px}" viewBox="0 0 108 108">'
            f'<defs>{tdefs}{fdefs}<clipPath id="{gid}c"><path d="{squircle()}"/></clipPath></defs>'
            f'<g clip-path="url(#{gid}c)">{tbody}{fbody}</g></svg>')


def write_pngs(out):
    import cairosvg
    nodpi = os.path.join(RES, "drawable-nodpi"); os.makedirs(nodpi, exist_ok=True)
    # The tile apps not yet drawn sit on: the ground in the family's squircle, nothing on it
    cairosvg.svg2png(bytestring=icon_svg(VEC + "</vector>", "b", 192).encode(), write_to=os.path.join(nodpi, "iconback.png"))
    # The preview: the family first, then the glyphs, with their names
    entries = [(lab, out[f"drawable/f_{f}_fg.xml"]) for lab, _, f in FAMILY]
    seen = set()
    for lab, _, g in APPS:
        if g in seen: continue
        seen.add(g); entries.append((lab, out[f"drawable/g_{g}_fg.xml"]))
    cols, cell = 8, 150
    rows = (len(entries) + cols - 1) // cols
    parts = []
    for i, (lab, fg) in enumerate(entries):
        x, y = (i % cols) * cell + 19, (i // cols) * cell + 14
        inner = icon_svg(fg, f"p{i}", 112).replace('<svg xmlns="http://www.w3.org/2000/svg" ', f'<svg x="{x}" y="{y}" ')
        parts.append(inner + f'<text x="{x + 56}" y="{y + 130}" font-family="sans-serif" font-size="13" fill="#96A098" text-anchor="middle">{lab}</text>')
    sheet = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{cols * cell}" height="{rows * cell + 10}">'
             f'<rect width="100%" height="100%" fill="#0E1311"/>' + "".join(parts) + "</svg>")
    cairosvg.svg2png(bytestring=sheet.encode(), write_to=os.path.join(ROOT, "preview.png"))


def zone_faults():
    faults = []
    for name, (_, lines, solid) in GLYPHS.items():
        for d in lines + ([solid] if solid else []):
            x0, y0, x1, y1 = bbox(d, SW / 2 if d in lines else 0)
            if x0 < ZONE[0] or y0 < ZONE[0] or x1 > ZONE[1] or y1 > ZONE[1]:
                faults.append(f"{name}: {d[:40]}… reaches {x0:.1f},{y0:.1f} to {x1:.1f},{y1:.1f}, outside {ZONE}")
    used = {g for _, _, g in APPS}
    faults += [f"{g} is drawn but no app uses it" for g in GLYPHS if g not in used]
    comps = [c for _, c, _ in FAMILY + APPS]
    faults += [f"{c} is listed twice" for c in set(comps) if comps.count(c) > 1]
    return faults


def main():
    check = "--check" in sys.argv
    faults = zone_faults()
    out = outputs()
    for rel, text in out.items():
        path = os.path.normpath(os.path.join(RES, rel))
        if check:
            if not os.path.exists(path) or open(path).read() != text:
                faults.append(f"{os.path.relpath(path, ROOT)} is stale: run python3 tools/stemma.py")
        else:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            open(path, "w").write(text)
    if not check: write_pngs(out)
    for f in faults: print("::error::" + f)
    print(f"{len(FAMILY)} family icons, {len(GLYPHS)} glyphs, {len(FAMILY) + len(APPS)} doors in the pack")
    sys.exit(1 if faults else 0)


if __name__ == "__main__":
    main()
