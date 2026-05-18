"""Generate stylized typographic images for the C1 mastery deck.

Each image is a 640x480 vertical-gradient card with the word in bold
white type, the part-of-speech in a small chip, and a small LA cue
glyph. Images embed directly into the .apkg as media files so the
mastery deck works fully offline.
"""
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 640, 480
MEDIA_DIR = Path(__file__).parent / "media_cache" / "mastery"
MEDIA_DIR.mkdir(parents=True, exist_ok=True)

BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

# Vertical gradient stops (top RGB → bottom RGB) per category + a small
# emoji-free glyph hint baked into the image to keep cards visually
# distinct without relying on photographs.
PALETTES = {
    "society":    ((10, 31, 68),   (110, 31, 46),  "★"),
    "character":  ((176, 74, 47),  (244, 223, 182), "◆"),
    "time":       ((58, 123, 213), (247, 140, 160), "◷"),
    "cinema":     ((10, 10, 10),   (201, 162, 39),  "▶"),
    "realestate": ((31, 58, 46),   (212, 200, 168), "▣"),
    "civic":      ((44, 62, 80),   (230, 126, 34),  "▲"),
    "lacolor":    ((194, 24, 91),  (255, 138, 0),   "✦"),
    "language":   ((40, 53, 147),  (179, 157, 219), "“”"),
    "misc":       ((0, 106, 106),  (255, 111, 97),  "◉"),
}


def gradient(top, bottom):
    img = Image.new("RGB", (W, H), top)
    px = img.load()
    for y in range(H):
        t = y / (H - 1)
        r = int(top[0] + (bottom[0] - top[0]) * t)
        g = int(top[1] + (bottom[1] - top[1]) * t)
        b = int(top[2] + (bottom[2] - top[2]) * t)
        for x in range(W):
            px[x, y] = (r, g, b)
    return img


def fit_font(text, max_width, max_size, font_path=BOLD):
    size = max_size
    while size > 20:
        f = ImageFont.truetype(font_path, size)
        bbox = f.getbbox(text)
        if (bbox[2] - bbox[0]) <= max_width:
            return f
        size -= 4
    return ImageFont.truetype(font_path, 20)


def draw_card(word: str, pos: str, category: str) -> Image.Image:
    """Render a themed tile for the back-up visual of a mastery card.

    The word itself is NOT drawn — the card template already renders
    {{Word}} as live text above this image. This tile is a colored
    category cue (gradient + theme glyph + category name + POS chip).
    """
    top, bottom, glyph = PALETTES.get(category, PALETTES["misc"])
    img = gradient(top, bottom)

    # Soft dark vignette to make foreground elements pop
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 35))
    img.paste(overlay, (0, 0), overlay)
    d = ImageDraw.Draw(img, "RGBA")

    # Large centered glyph, faint
    glyph_font = ImageFont.truetype(BOLD, 300)
    gb = glyph_font.getbbox(glyph)
    gw, gh = gb[2] - gb[0], gb[3] - gb[1]
    gx = (W - gw) // 2 - gb[0]
    gy = (H - gh) // 2 - gb[1] - 20
    d.text((gx, gy), glyph, font=glyph_font, fill=(255, 255, 255, 60))

    # Category name in small caps, centered below glyph
    cat_label = category.upper().replace("LACOLOR", "LA COLOR").replace("REALESTATE", "REAL ESTATE")
    cat_font = ImageFont.truetype(BOLD, 22)
    cb = cat_font.getbbox(cat_label)
    cx = (W - (cb[2] - cb[0])) // 2
    d.text((cx + 4, H - 110 + 1), cat_label, font=cat_font, fill=(0, 0, 0, 90))
    d.text((cx, H - 110), cat_label, font=cat_font, fill=(255, 255, 255, 235))

    # POS chip, top-left
    pos_label = pos.upper().split(" / ")[0].split(" ")[0]
    pos_font = ImageFont.truetype(BOLD, 18)
    pb = pos_font.getbbox(pos_label)
    pw, ph = pb[2] - pb[0], pb[3] - pb[1]
    pad_x, pad_y = 14, 6
    d.rounded_rectangle(
        (28, 28, 28 + pw + pad_x * 2, 28 + ph + pad_y * 2 + 4),
        radius=14,
        fill=(255, 255, 255, 220),
    )
    d.text((28 + pad_x, 28 + pad_y - 2), pos_label, font=pos_font, fill=(20, 20, 20, 255))

    # Footer
    footer_font = ImageFont.truetype(REG, 16)
    footer = "LA LIFE · MASTERY · C1"
    fb = footer_font.getbbox(footer)
    fx = (W - (fb[2] - fb[0])) // 2
    d.text((fx, H - 40), footer, font=footer_font, fill=(255, 255, 255, 170))

    return img


def safe_filename(word: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", word.lower()).strip("_")
    return f"la_mastery_{s}.jpg"


def generate_all(entries) -> dict:
    """Return {word: absolute_path_to_jpg} for every entry."""
    paths = {}
    for entry in entries:
        filename = safe_filename(entry["word"])
        out = MEDIA_DIR / filename
        img = draw_card(entry["word"], entry["pos"], entry["category"])
        img.save(out, "JPEG", quality=85, optimize=True)
        paths[entry["word"]] = out
    return paths


if __name__ == "__main__":
    from words_mastery import WORDS_MASTERY
    paths = generate_all(WORDS_MASTERY)
    total = sum(p.stat().st_size for p in paths.values())
    print(f"Generated {len(paths)} images, total {total/1024:.1f} KB → {MEDIA_DIR}")
