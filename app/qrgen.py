"""Plain QR codes for arbitrary text (serial numbers, part numbers, etc.).

Uses ReportLab's QR encoder, which the template already depends on, and Pillow to draw.
"""
import io

from PIL import Image, ImageDraw, ImageFont
from reportlab.graphics.barcode import qrencoder

MAX_TEXT = 500
LEVELS = {
    "L": qrencoder.QRErrorCorrectLevel.L,
    "M": qrencoder.QRErrorCorrectLevel.M,
    "Q": qrencoder.QRErrorCorrectLevel.Q,
    "H": qrencoder.QRErrorCorrectLevel.H,
}
QUIET = 4  # blank modules around the code; scanners need it


def matrix(text: str, level: str = "M") -> list[list[bool]]:
    qr = qrencoder.QRCode(None, LEVELS[level])
    qr.addData(text)
    qr.make()
    n = qr.getModuleCount()
    return [[qr.isDark(r, c) for c in range(n)] for r in range(n)]


def _label_font(size: int):
    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
                 "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf"):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def png(text: str, size: int = 600, level: str = "M", label: bool = False) -> bytes:
    """Black-on-white PNG, about `size` px wide, with crisp square modules."""
    m = matrix(text, level)
    n = len(m) + 2 * QUIET
    box = max(1, size // n)
    side = n * box
    label_h = 0
    font = None
    if label:
        font = _label_font(max(12, box * 3))
        label_h = font.size + box * 2
    img = Image.new("1", (side, side + label_h), 1)
    d = ImageDraw.Draw(img)
    for r, row in enumerate(m):
        for c, dark in enumerate(row):
            if dark:
                x, y = (c + QUIET) * box, (r + QUIET) * box
                d.rectangle([x, y, x + box - 1, y + box - 1], fill=0)
    if label:
        tw = d.textlength(text, font=font)
        d.text(((side - tw) / 2, side - box), text, font=font, fill=0)
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def svg(text: str, level: str = "M") -> bytes:
    """Vector version; scales to any size without blurring (useful for label printers)."""
    m = matrix(text, level)
    n = len(m) + 2 * QUIET
    path = "".join(
        f"M{c + QUIET},{r + QUIET}h1v1h-1z"
        for r, row in enumerate(m) for c, dark in enumerate(row) if dark
    )
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {n} {n}" shape-rendering="crispEdges">'
            f'<rect width="{n}" height="{n}" fill="#fff"/><path d="{path}" fill="#000"/></svg>').encode()
