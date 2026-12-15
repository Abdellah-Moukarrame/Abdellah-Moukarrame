#!/usr/bin/env python3
"""Generate an Andrew6rant-style neofetch profile card (dark + light SVG)
with an ASCII portrait, for Abdellah Moukarrame's GitHub profile README.

Usage:
    python3 scripts/generate_card.py [path/to/photo.jpg]

Defaults to the photo sent on 2026-12-15. Outputs:
    assets/readme-dark.svg
    assets/readme-light.svg
    preview-dark.png        (local preview only, not needed on GitHub)
"""
import html
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PHOTO = (
    ROOT.parent / "user/media_library/image/Gemini_Generated_Image_2ahev72ahev72ahe.jpg"
)

# --- portrait tuning -------------------------------------------------------
CROP = (240, 5, 795, 690)    # head + neck + collar, from the 1024x1024 photo
COLS = 72
RAMP = " .:-=+*#%@"          # sparse -> dense (dark pixels get dense glyphs)
BG_LUM, BG_SAT = 208, 42     # near-white, low-saturation pixels = background

INFO = [
    ("Name", "Abdellah Moukarrame"),
    ("Role", "ServiceNow Dev | Full Stack Java"),
    ("Cert", "ServiceNow CSA"),
    ("Focus", "CMDB · CSDM · CMDB Health"),
    ("Backend", "Java · Spring Boot · REST APIs"),
    ("Frontend", "Angular · Vue.js · React · Next.js"),
    ("Data", "PostgreSQL · MySQL"),
    ("Tools", "Docker · Jenkins · Git"),
    ("School", "YouCode UM6P"),
    ("Base", "Morocco · open to remote"),
    ("Languages", "Arabic · French · English"),
    ("Status", "Open to internship / CDI"),
]

THEMES = {
    "dark": dict(bg="#0d1117", border="#30363d", title="#8b949e",
                 portrait="#c9d1d9", label="#3fb950", value="#c9d1d9",
                 head="#58a6ff", dots=["#ff5f56", "#ffbd2e", "#27c93f"]),
    "light": dict(bg="#ffffff", border="#d0d7de", title="#57606a",
                  portrait="#24292f", label="#1a7f37", value="#1f2328",
                  head="#0969da", dots=["#ff5f56", "#ffbd2e", "#27c93f"]),
}

W, H = 1000, 540
FONT = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"


def ascii_cells(photo: Path):
    """Return rows of (glyph, luminance, saturation) cells.

    Contrast comes from two channels: glyph density (dark pixels get dense
    glyphs, boosted on edges so brows/eyes/moustache read) and glyph colour
    brightness (skin bright, hair/shirt dim on the dark card).
    """
    im = Image.open(photo).convert("RGB").crop(CROP)
    im = ImageEnhance.Contrast(im).enhance(1.3)
    im = ImageEnhance.Sharpness(im).enhance(3.0)
    w, h = im.size
    rows = int(COLS * (h / w) * 0.52)
    px = np.asarray(im.resize((COLS, rows), Image.LANCZOS)).astype(float)
    lum = px @ np.array([0.299, 0.587, 0.114])
    sat = px.max(axis=2) - px.min(axis=2)
    gy, gx = np.gradient(lum)
    edge = np.clip(np.sqrt(gx**2 + gy**2) / 55, 0, 1)
    out = []
    for y in range(rows):
        row = []
        for x in range(COLS):
            if lum[y, x] > BG_LUM and sat[y, x] < BG_SAT:
                row.append((" ", 0, 0))
                continue
            v = np.clip((0.92 - lum[y, x] / 255) / 0.92, 0, 1) ** 0.8
            v = np.clip(v + edge[y, x] * 0.38, 0, 1)
            idx = min(len(RAMP) - 1, max(1, round(v * (len(RAMP) - 1))))
            row.append((RAMP[idx], lum[y, x], sat[y, x]))
        out.append(row)
    return out


def cell_color(lum: float, sat: float, dark: bool) -> str:
    t = min(1.0, max(0.0, (lum - 15) / 200))
    b = 85 + 170 * t if dark else 35 + 105 * t
    if sat > 28:  # skin: warm tint
        r, g, bl = min(255, b * 1.06), b * 0.92, b * 0.78
    else:
        r = g = bl = b
    return f"#{int(r):02x}{int(g):02x}{int(bl):02x}"


def svg(rows: list[str], t: dict) -> str:
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
         f'viewBox="0 0 {W} {H}" font-family="{FONT}">']
    p.append(f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="12" '
             f'fill="{t["bg"]}" stroke="{t["border"]}"/>')
    for i, c in enumerate(t["dots"]):
        p.append(f'<circle cx="{28 + i*22}" cy="26" r="6" fill="{c}"/>')
    p.append(f'<text x="{W//2}" y="31" font-size="13" fill="{t["title"]}" '
             f'text-anchor="middle">Abdellah-Moukarrame@github: ~/profile</text>')

    # ASCII portrait, left (colour runs as tspans)
    dark = t["bg"] == "#0d1117"
    for i, row in enumerate(rows):
        runs, cur, buf = [], None, ""
        for glyph, lum, sat in row:
            color = None if glyph == " " else cell_color(lum, sat, dark)
            if color != cur:
                if buf:
                    runs.append((cur, buf))
                cur, buf = color, glyph
            else:
                buf += glyph
        if buf:
            runs.append((cur, buf))
        tspans = "".join(
            f'<tspan fill="{c}">{html.escape(txt)}</tspan>' if c
            else html.escape(txt)
            for c, txt in runs)
        p.append(f'<text x="28" y="{80 + i*9.6:.0f}" font-size="10" '
                 f'xml:space="preserve">{tspans}</text>')

    # neofetch info, right
    x, y = 492, 92
    p.append(f'<text x="{x}" y="{y}" font-size="19" font-weight="bold" '
             f'fill="{t["head"]}">Abdellah-Moukarrame@github</text>')
    p.append(f'<text x="{x}" y="{y+24}" font-size="14" fill="{t["title"]}">'
             f'{"-" * 34}</text>')
    y += 56
    for label, value in INFO:
        p.append(f'<text x="{x}" y="{y}" font-size="14.5" font-weight="bold" '
                 f'fill="{t["label"]}">{html.escape(label)}:</text>')
        p.append(f'<text x="{x+122}" y="{y}" font-size="14.5" '
                 f'fill="{t["value"]}">{html.escape(value)}</text>')
        y += 27
    y += 8
    for i, c in enumerate(["#0d47a1", "#1976d2", "#2e7d32", "#3fb950",
                           "#f0883e", "#bc8cff"]):
        p.append(f'<rect x="{x + i*34}" y="{y}" width="26" height="14" '
                 f'rx="3" fill="{c}"/>')
    p.append("</svg>")
    return "\n".join(p)


def preview(rows: list[str], t: dict, out: Path) -> None:
    img = Image.new("RGB", (W, H), t["bg"])
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([1, 1, W - 2, H - 2], 12, outline=t["border"])
    mono = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
    bold = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
    for i, c in enumerate(t["dots"]):
        d.ellipse([22 + i * 22, 20, 34 + i * 22, 32], fill=c)
    d.text((W // 2, 26), "Abdellah-Moukarrame@github: ~/profile",
           font=ImageFont.truetype(mono, 13), fill=t["title"], anchor="mm")
    fp = ImageFont.truetype(mono, 10)
    for i, row in enumerate(rows):
        for j, (glyph, lum, sat) in enumerate(row):
            if glyph != " ":
                d.text((28 + j * 6.02, 70 + i * 9.6), glyph, font=fp,
                       fill=cell_color(lum, sat, True))
    x, y = 492, 80
    d.text((x, y), "Abdellah-Moukarrame@github", font=ImageFont.truetype(bold, 19),
           fill=t["head"])
    d.text((x, y + 26), "-" * 34, font=ImageFont.truetype(mono, 14),
           fill=t["title"])
    y += 58
    fl, fv = ImageFont.truetype(bold, 14), ImageFont.truetype(mono, 14)
    for label, value in INFO:
        d.text((x, y), f"{label}:", font=fl, fill=t["label"])
        d.text((x + 122, y), value, font=fv, fill=t["value"])
        y += 27
    for i, c in enumerate(["#0d47a1", "#1976d2", "#2e7d32", "#3fb950",
                           "#f0883e", "#bc8cff"]):
        d.rounded_rectangle([x + i * 34, y + 8, x + i * 34 + 26, y + 22],
                            3, fill=c)
    img.save(out)


def main() -> None:
    photo = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PHOTO
    rows = ascii_cells(photo)
    (ROOT / "assets").mkdir(parents=True, exist_ok=True)
    for name, theme in THEMES.items():
        (ROOT / "assets" / f"readme-{name}.svg").write_text(svg(rows, theme))
    preview(rows, THEMES["dark"], ROOT / "preview-dark.png")
    print(f"portrait: {COLS}x{len(rows)} chars -> assets/readme-dark.svg, "
          f"assets/readme-light.svg, preview-dark.png")


if __name__ == "__main__":
    main()
