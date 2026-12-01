"""Plain 2D codes for arbitrary text (serial numbers, part numbers, etc.): QR and Data Matrix.

QR uses ReportLab's encoder (already a dependency); Data Matrix uses app/datamatrix.py.
Pillow draws the PNG; the SVG is written by hand.
"""
import io

from PIL import Image, ImageDraw, ImageFont
from reportlab.graphics.barcode import qrencoder

from . import datamatrix

MAX_TEXT = 500
KINDS = ("qr", "dm")
LEVELS = {
    "L": qrencoder.QRErrorCorrectLevel.L,
    "M": qrencoder.QRErrorCorrectLevel.M,
    "Q": qrencoder.QRErrorCorrectLevel.Q,
    "H": qrencoder.QRErrorCorrectLevel.H,
}
QUIET = {"qr": 4, "dm": 2}  # blank modules around the code; scanners need it


def matrix(kind: str, text: str, level: str = "M") -> list[list[bool]]:
    if kind == "dm":
        return [[bool(v) for v in row] for row in datamatrix.matrix(text)]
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


def png(kind: str, text: str, size: int = 600, level: str = "M", label: bool = False) -> bytes:
    """Black-on-white PNG, about `size` px wide, with crisp square modules."""
    m = matrix(kind, text, level)
    q = QUIET[kind]
    n = len(m) + 2 * q
    box = max(1, size // n)
    width = n * box
    font = None
    label_h = 0
    if label:
        font = _label_font(max(14, width // 14))
        while font.size > 10 and ImageDraw.Draw(Image.new("1", (1, 1))).textlength(text, font=font) > width - 2 * box:
            font = _label_font(font.size - 2)
        label_h = font.size + max(box, 8)
    img = Image.new("1", (width, width + label_h), 1)
    d = ImageDraw.Draw(img)
    for r, row in enumerate(m):
        for c, dark in enumerate(row):
            if dark:
                x, y = (c + q) * box, (r + q) * box
                d.rectangle([x, y, x + box - 1, y + box - 1], fill=0)
    if label:
        tw = d.textlength(text, font=font)
        d.text(((width - tw) / 2, width - max(box, 8) // 2), text, font=font, fill=0)
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def svg(kind: str, text: str, level: str = "M", label: bool = False) -> bytes:
    """Vector version; scales to any size without blurring (useful for label printers)."""
    from xml.sax.saxutils import escape
    m = matrix(kind, text, level)
    q = QUIET[kind]
    n = len(m) + 2 * q
    path = "".join(
        f"M{c + q},{r + q}h1v1h-1z"
        for r, row in enumerate(m) for c, dark in enumerate(row) if dark
    )
    h, extra = n, ""
    if label:
        fs = min(n / 14 * 1.0, (n - 2) / max(len(text), 1) * 1.6)
        h = n + fs * 1.4
        extra = (f'<text x="{n / 2}" y="{n + fs * 0.9:.2f}" font-family="Menlo, Consolas, monospace" '
                 f'font-size="{fs:.2f}" text-anchor="middle" fill="#000">{escape(text)}</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {n} {h:.2f}" shape-rendering="crispEdges">'
            f'<rect width="{n}" height="{h:.2f}" fill="#fff"/><path d="{path}" fill="#000"/>{extra}</svg>').encode()
