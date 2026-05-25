"""Generate a custom favicon for the WCVD9 archive site.

Design: conference-blue rounded square with a bold white "9" centred. Renders
crisply from 16x16 up. Outputs:
  public/favicon.ico  (multi-size: 16, 32, 48, 64)
  public/favicon.svg  (vector source, replaces Astro default)
  public/apple-touch-icon.png  (180x180 for iOS home-screen)
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"

BG = (26, 60, 102, 255)   # wcvd-800 — #1a3c66
FG = (255, 255, 255, 255)


def find_bold_font() -> Path | None:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    ]
    for p in candidates:
        if Path(p).exists():
            return Path(p)
    return None


def render(size: int, font_path: Path | None) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    radius = max(2, size // 6)
    draw.rounded_rectangle((0, 0, size - 1, size - 1), radius=radius, fill=BG)

    if font_path:
        # Pick a font size that gives a tall, prominent "9"
        font_px = int(size * 0.78)
        font = ImageFont.truetype(str(font_path), size=font_px)
        text = "9"
        bbox = draw.textbbox((0, 0), text, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        # bbox[0]/bbox[1] are the offsets from the anchor; compensate so the
        # glyph centres optically (slight vertical lift makes it look balanced
        # in the square).
        x = (size - tw) // 2 - bbox[0]
        y = (size - th) // 2 - bbox[1] - max(1, size // 32)
        draw.text((x, y), text, fill=FG, font=font)
    return img


def write_svg() -> None:
    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <rect width="64" height="64" rx="10" ry="10" fill="#1a3c66"/>
  <text x="32" y="49" font-family="Helvetica, Arial, sans-serif" font-weight="800" font-size="50" fill="#ffffff" text-anchor="middle">9</text>
</svg>
"""
    (PUBLIC / "favicon.svg").write_text(svg)


def main() -> None:
    PUBLIC.mkdir(exist_ok=True)
    font_path = find_bold_font()
    if not font_path:
        raise SystemExit("No TrueType bold sans font found; install dejavu-sans-bold or similar.")

    sizes = [16, 32, 48, 64]
    images = [render(s, font_path) for s in sizes]

    ico_path = PUBLIC / "favicon.ico"
    images[0].save(ico_path, format="ICO", sizes=[(s, s) for s in sizes])

    touch = render(180, font_path)
    touch.save(PUBLIC / "apple-touch-icon.png", format="PNG")

    write_svg()
    print(f"Wrote {ico_path} ({len(sizes)} sizes), apple-touch-icon.png, favicon.svg")


if __name__ == "__main__":
    main()
