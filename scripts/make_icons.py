"""
Logo va PWA ikonkalarini generatsiya qiladi.

Manba: static/img/logo-full.png  (foydalanuvchi bergan original logo)

Originaldan faqat BELGI (suzuvchi + to'lqin) kesib olinadi — pastdagi oq
to'rtburchak va matn ikonkaga kerak emas (matn navbarda alohida chiqadi).
Belgi originalning gradient foniga joylanadi.

Ishga tushirish:
    .venv/Scripts/python.exe scripts/make_icons.py
"""
from pathlib import Path

from PIL import Image, ImageDraw

BASE = Path(__file__).resolve().parent.parent
SRC = BASE / 'static' / 'img' / 'logo-full.png'
IMG = BASE / 'static' / 'img'
ICONS = BASE / 'static' / 'icons'
ICONS.mkdir(parents=True, exist_ok=True)

SIZE = 512

# Originaldagi belgi joylashuvi (o'lchab aniqlangan; oq to'rtburchak y=516 dan boshlanadi)
MARK_BOX = (220, 205, 820, 505)     # (chap, yuqori, o'ng, past)
MARK_WIDTH_RATIO = 0.88             # belgi ikonka kengligining necha qismini egallaydi


def corner_colors(im):
    """Original fonning 4 burchak rangi — gradientni qayta tiklash uchun."""
    px = im.load()
    w, h = im.size
    return (px[2, 2], px[w - 3, 2], px[2, h - 3], px[w - 3, h - 3])


def gradient_bg(size, corners):
    """4 burchak rangi bo'yicha bilinear gradient."""
    tl, tr, bl, br = corners
    img = Image.new('RGB', (size, size))
    data = []
    for y in range(size):
        fy = y / (size - 1)
        left = [tl[i] + (bl[i] - tl[i]) * fy for i in range(3)]
        right = [tr[i] + (br[i] - tr[i]) * fy for i in range(3)]
        for x in range(size):
            fx = x / (size - 1)
            data.append(tuple(round(left[i] + (right[i] - left[i]) * fx) for i in range(3)))
    img.putdata(data)
    return img


def mark_layer(src):
    """Belgini fondan ajratib oladi (fon shaffof bo'ladi).

    Belgi oq/och-havorang, fon esa to'q ko'k — yorqinlik bo'yicha ajratamiz.
    """
    crop = src.crop(MARK_BOX).convert('RGB')
    w, h = crop.size
    px = crop.load()
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    op = out.load()
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            # Fon ko'k (r kichik, b katta); belgi oqish (r ham katta).
            # r kanali eng ishonchli ajratuvchi.
            a = max(0, min(255, round((r - 60) * 255 / 150)))
            if a:
                op[x, y] = (255, 255, 255, a)
    return out


def compose(size, corners, mark, scale=1.0):
    """Gradient fon + markazlashtirilgan belgi."""
    img = gradient_bg(size, corners).convert('RGBA')
    target_w = round(size * MARK_WIDTH_RATIO * scale)
    ratio = target_w / mark.width
    m = mark.resize((target_w, max(1, round(mark.height * ratio))), Image.LANCZOS)
    img.alpha_composite(m, ((size - m.width) // 2, (size - m.height) // 2))
    return img


def rounded_mask(size, radius):
    m = Image.new('L', (size, size), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=255)
    return m


def main():
    if not SRC.exists():
        raise SystemExit(f"Manba topilmadi: {SRC}")

    src = Image.open(SRC).convert('RGB')
    corners = corner_colors(src)
    mark = mark_layer(src)

    # Veb/manifest ikonkasi — yumaloq burchak
    icon = compose(SIZE, corners, mark)
    icon.putalpha(rounded_mask(SIZE, 112))
    icon.save(ICONS / 'icon-512.png')
    icon.resize((192, 192), Image.LANCZOS).save(ICONS / 'icon-192.png')
    icon.resize((32, 32), Image.LANCZOS).save(ICONS / 'favicon-32.png')

    # Navbar/sahifalar uchun belgi (yumaloq burchakli PNG)
    icon.resize((256, 256), Image.LANCZOS).save(IMG / 'logo-mark.png')

    # iOS: to'liq kvadrat, SHAFFOFLIKSIZ (iOS shaffof joyni qora qiladi,
    # burchakni esa o'zi yumaloqlaydi)
    compose(SIZE, corners, mark).convert('RGB') \
        .resize((180, 180), Image.LANCZOS).save(ICONS / 'apple-touch-icon.png')

    # Android maskable: fon to'liq, tarkib xavfsiz zonada
    compose(SIZE, corners, mark, scale=0.78).save(ICONS / 'icon-maskable-512.png')

    for p in sorted(list(ICONS.glob('*.png')) + [IMG / 'logo-mark.png']):
        print(f"  {p.name:26} {p.stat().st_size:>7,} bayt")


if __name__ == '__main__':
    main()
