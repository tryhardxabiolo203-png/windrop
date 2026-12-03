from PIL import Image, ImageDraw
from pathlib import Path

ROOT = Path(__file__).parent
SIZE = 512

def draw(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # background gradient disc (fake radial via concentric)
    for i in range(size // 2, 0, -1):
        t = i / (size / 2)
        r = int(10  + (6  - 10) * (1 - t))
        g = int(132 + (24 - 132)* (1 - t))
        b = int(255 + (48 - 255)* (1 - t))
        d.ellipse([size/2-i, size/2-i, size/2+i, size/2+i], fill=(r, g, b, 255))
    # sonar rings
    cx = cy = size // 2
    for frac, alpha in [(0.9, 60), (0.72, 90), (0.55, 140), (0.38, 200)]:
        r = int(size * 0.42 * frac)
        d.ellipse([cx-r, cy-r, cx+r, cy+r], outline=(255, 255, 255, alpha), width=max(2, size//128))
    # bluetooth glyph white
    s = size * 0.12
    w = max(3, size // 80)
    def ln(a, b): d.line([a, b], fill=(255, 255, 255, 255), width=w)
    ln((cx, cy - s), (cx, cy + s))
    ln((cx, cy - s), (cx + s*0.7, cy - s*0.4))
    ln((cx + s*0.7, cy - s*0.4), (cx, cy + s*0.4))
    ln((cx, cy - s*0.4), (cx + s*0.7, cy + s*0.4))
    ln((cx + s*0.7, cy + s*0.4), (cx, cy + s))
    return img

base = draw(SIZE)
base.save(ROOT / "icon.png")
# .ico multi-size
sizes = [16, 24, 32, 48, 64, 128, 256]
base.save(ROOT / "icon.ico", sizes=[(s, s) for s in sizes])
print("wrote icon.png and icon.ico")
