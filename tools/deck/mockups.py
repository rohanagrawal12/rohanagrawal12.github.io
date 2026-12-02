"""
Puts the real screenshots of the app into a phone frame or a laptop frame, as ordinary PNG pictures with a soft shadow.

The frame is part of the picture on purpose: it looks the same in Canva, Google Slides and PowerPoint, and the
rounded screen corners cannot go wrong. The screenshot itself is never changed (it is only made smaller).
Colours are the brand colours (Ink for the frame, Fog and Gray for the laptop base).
"""
from PIL import Image, ImageDraw, ImageFilter

INK = (17, 17, 19)
EDGE = (74, 74, 80)
BASE = (206, 206, 211)
BASE_DARK = (150, 150, 156)


def _mask(size, r):
    m = Image.new('L', size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), r, fill=255)
    return m


def _shadow(canvas_size, box, r, blur, dy, alpha):
    """A soft shadow under a rounded box (box = left, top, right, bottom)."""
    m = Image.new('L', canvas_size, 0)
    l, t, rr, b = box
    ImageDraw.Draw(m).rounded_rectangle((l, t + dy, rr, b + dy), r, fill=int(255 * alpha))
    m = m.filter(ImageFilter.GaussianBlur(blur))
    layer = Image.new('RGBA', canvas_size, INK + (0,))
    layer.putalpha(m)
    return layer


def phone(shot, out, screen_w=480, crop_h=None, shadow=True):
    """A phone: dark frame, rounded screen. `crop_h` cuts the picture off that many pixels from the top (for a phone
    that rises from the bottom edge of a slide). Returns the size of the finished picture in pixels."""
    im = Image.open(shot).convert('RGB')
    sw = screen_w
    sh = round(sw * im.height / im.width)
    im = im.resize((sw, sh), Image.LANCZOS)
    b = max(6, round(sw * 0.034))          # frame thickness
    R = round(sw * 0.15)                    # outer corner
    r = max(3, R - b)                       # screen corner
    ow, oh = sw + 2 * b, sh + 2 * b
    pad = round(sw * 0.14) if shadow else 2
    canvas = Image.new('RGBA', (ow + 2 * pad, oh + 2 * pad), (0, 0, 0, 0))
    if shadow:
        canvas = Image.alpha_composite(canvas, _shadow(canvas.size, (pad, pad, pad + ow, pad + oh), R, sw * 0.045, round(sw * 0.045), 0.30))
    body = Image.new('RGBA', (ow, oh), (0, 0, 0, 0))
    d = ImageDraw.Draw(body)
    d.rounded_rectangle((0, 0, ow - 1, oh - 1), R, fill=INK + (255,), outline=EDGE + (255,), width=max(1, round(sw * 0.004)))
    body.paste(im, (b, b), _mask((sw, sh), r))
    canvas.alpha_composite(body, (pad, pad))
    if crop_h:
        canvas = canvas.crop((0, 0, canvas.width, min(canvas.height, crop_h)))
    canvas.save(out)
    return canvas.size


def laptop(shot, out, screen_w=1200, shadow=True):
    """A laptop: thin dark lid with the screen, and a light base under it."""
    im = Image.open(shot).convert('RGB')
    sw = screen_w
    sh = round(sw * im.height / im.width)
    im = im.resize((sw, sh), Image.LANCZOS)
    b = max(6, round(sw * 0.011))
    top = round(b * 1.5)
    R = round(sw * 0.020)
    lw, lh = sw + 2 * b, sh + top + b
    base_w, base_h = round(lw * 1.075), max(8, round(lw * 0.020))
    pad = round(sw * 0.07) if shadow else 2
    cw, ch = base_w + 2 * pad, lh + base_h + 2 * pad
    canvas = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    ox = (cw - lw) // 2
    bx = (cw - base_w) // 2
    if shadow:
        canvas = Image.alpha_composite(canvas, _shadow(canvas.size, (bx, pad + lh - 4, bx + base_w, pad + lh + base_h), base_h, sw * 0.03, round(sw * 0.02), 0.32))
    d = ImageDraw.Draw(canvas)
    # the base: a flat bar a little wider than the lid, with a small notch to lift the lid
    d.rounded_rectangle((bx, pad + lh - 2, bx + base_w - 1, pad + lh + base_h - 1), base_h // 2, fill=BASE + (255,))
    d.rectangle((bx, pad + lh - 2, bx + base_w - 1, pad + lh + base_h // 3), fill=BASE + (255,))
    nw = round(base_w * 0.14)
    d.rounded_rectangle(((cw - nw) // 2, pad + lh - 2, (cw + nw) // 2, pad + lh + max(3, base_h // 2)), max(2, base_h // 4), fill=BASE_DARK + (255,))
    # the lid
    d.rounded_rectangle((ox, pad, ox + lw - 1, pad + lh - 1), R, fill=INK + (255,), outline=EDGE + (255,), width=max(1, round(sw * 0.002)))
    canvas.paste(im, (ox + b, pad + top), _mask((sw, sh), max(2, R // 3)))
    canvas.save(out)
    return canvas.size


def flat(shot, out, w=900, radius_frac=0.025, border=(196, 196, 202)):
    """A screenshot with rounded corners and a thin outline, no device (for small thumbnails)."""
    im = Image.open(shot).convert('RGB')
    h = round(w * im.height / im.width)
    im = im.resize((w, h), Image.LANCZOS)
    r = round(w * radius_frac)
    canvas = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    canvas.paste(im, (0, 0), _mask((w, h), r))
    ImageDraw.Draw(canvas).rounded_rectangle((0, 0, w - 1, h - 1), r, outline=border + (255,), width=max(2, round(w * 0.003)))
    canvas.save(out)
    return canvas.size


def paper(src, out, w=1400, angle=0.0, radius_frac=0.012, border=(196, 196, 202), shadow=True):
    """A flat picture (a screenshot of a sheet, a flyer, a strip of the newsletter) lying a little crooked, with a soft shadow, like a
    piece of paper dropped on a desk (the owner, 2026-12-02: "opportunities are scattered"). `w` is the width of the picture itself in
    pixels, `angle` the turn in degrees (clockwise). The finished picture is bigger than the picture itself (room for the turn and the
    shadow) but has the same middle, so a slide can put the middle of this picture where the middle of the piece should be.
    Returns the size of the finished picture in pixels."""
    im = Image.open(src).convert('RGB')
    h = round(w * im.height / im.width)
    im = im.resize((w, h), Image.LANCZOS)
    r = max(2, round(w * radius_frac))
    card = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    card.paste(im, (0, 0), _mask((w, h), r))
    ImageDraw.Draw(card).rounded_rectangle((0, 0, w - 1, h - 1), r, outline=border + (255,), width=max(2, round(w * 0.002)))
    pad = round(w * 0.10)
    layer = Image.new('RGBA', (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    layer.paste(card, (pad, pad), card)
    if angle:
        layer = layer.rotate(-angle, resample=Image.BICUBIC, expand=True)
    if shadow:
        a = layer.split()[3]
        m = Image.new('L', layer.size, 0)
        m.paste(a, (0, round(w * 0.014)))
        m = m.filter(ImageFilter.GaussianBlur(w * 0.018)).point(lambda v: int(v * 0.30))
        sh = Image.new('RGBA', layer.size, INK + (0,))
        sh.putalpha(m)
        layer = Image.alpha_composite(sh, layer)
    layer.save(out)
    return layer.size
