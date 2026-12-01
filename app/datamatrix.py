"""Minimal ECC 200 Data Matrix encoder (ISO/IEC 16022), square symbols 10x10 to 52x52.

ASCII encodation (digit pairs packed, characters above 127 via upper shift), Reed-Solomon
over GF(256) with polynomial 0x12D, standard module placement, and the smallest square
symbol that fits. 52x52 holds 204 codewords: about 200 letters or 400 digits.
"""

# size: (data codewords, ecc codewords per block, regions per side, interleaved blocks)
SIZES = [
    (10, 3, 5, 1, 1), (12, 5, 7, 1, 1), (14, 8, 10, 1, 1), (16, 12, 12, 1, 1),
    (18, 18, 14, 1, 1), (20, 22, 18, 1, 1), (22, 30, 20, 1, 1), (24, 36, 24, 1, 1),
    (26, 44, 28, 1, 1), (32, 62, 36, 2, 1), (36, 86, 42, 2, 1), (40, 114, 48, 2, 1),
    (44, 144, 56, 2, 1), (48, 174, 68, 2, 1), (52, 204, 42, 2, 2),
]

# GF(256) tables, primitive polynomial x^8 + x^5 + x^3 + x^2 + 1 (0x12D)
_EXP = [0] * 512
_LOG = [0] * 256
_x = 1
for _i in range(255):
    _EXP[_i] = _x
    _LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x12D
for _i in range(255, 512):
    _EXP[_i] = _EXP[_i - 255]


def _mul(a: int, b: int) -> int:
    return 0 if a == 0 or b == 0 else _EXP[_LOG[a] + _LOG[b]]


def generator(n: int) -> list[int]:
    """Coefficients of prod(x - a^i), i = 1..n, highest degree first (leading 1 dropped)."""
    g = [1]
    for i in range(1, n + 1):
        g = [a ^ _mul(b, _EXP[i]) for a, b in zip(g + [0], [0] + g)]
    return g[1:]


def rs_ecc(data: list[int], n: int) -> list[int]:
    gen = generator(n)
    ecc = [0] * n
    for d in data:
        f = d ^ ecc[0]
        ecc = ecc[1:] + [0]
        if f:
            ecc = [e ^ _mul(f, g) for e, g in zip(ecc, gen)]
    return ecc


def encode_ascii(text: str) -> list[int]:
    try:
        raw = text.encode("latin-1")
    except UnicodeEncodeError:
        raise ValueError("Data Matrix supports plain text characters only.")
    out, i = [], 0
    while i < len(raw):
        a = raw[i]
        if 48 <= a <= 57 and i + 1 < len(raw) and 48 <= raw[i + 1] <= 57:
            out.append(130 + (a - 48) * 10 + (raw[i + 1] - 48))
            i += 2
            continue
        if a < 128:
            out.append(a + 1)
        else:
            out += [235, a - 127]  # upper shift
        i += 1
    return out


def _pad(cw: list[int], total: int) -> list[int]:
    cw = list(cw)
    if len(cw) < total:
        cw.append(129)
    while len(cw) < total:
        pos = len(cw) + 1
        v = 129 + ((149 * pos) % 253) + 1
        cw.append(v - 254 if v > 254 else v)
    return cw


def _place(codewords: list[int], nrow: int, ncol: int) -> list[list[int]]:
    """ISO 16022 Annex F module placement. Returns nrow x ncol of 0/1."""
    grid = [[None] * ncol for _ in range(nrow)]

    def module(r, c, k, bit):
        if r < 0:
            r += nrow
            c += 4 - ((nrow + 4) % 8)
        if c < 0:
            c += ncol
            r += 4 - ((ncol + 4) % 8)
        grid[r][c] = (codewords[k] >> (8 - bit)) & 1 if k < len(codewords) else 0

    def utah(r, c, k):
        for dr, dc, b in ((-2, -2, 1), (-2, -1, 2), (-1, -2, 3), (-1, -1, 4),
                          (-1, 0, 5), (0, -2, 6), (0, -1, 7), (0, 0, 8)):
            module(r + dr, c + dc, k, b)

    def corner(k, cells):
        for b, (r, c) in enumerate(cells, 1):
            module(r, c, k, b)

    n, m = nrow, ncol
    c1 = lambda: [(n - 1, 0), (n - 1, 1), (n - 1, 2), (0, m - 2), (0, m - 1), (1, m - 1), (2, m - 1), (3, m - 1)]
    c2 = lambda: [(n - 3, 0), (n - 2, 0), (n - 1, 0), (0, m - 4), (0, m - 3), (0, m - 2), (0, m - 1), (1, m - 1)]
    c3 = lambda: [(n - 3, 0), (n - 2, 0), (n - 1, 0), (0, m - 2), (0, m - 1), (1, m - 1), (2, m - 1), (3, m - 1)]
    c4 = lambda: [(n - 1, 0), (n - 1, m - 1), (0, m - 3), (0, m - 2), (0, m - 1), (1, m - 3), (1, m - 2), (1, m - 1)]

    k, r, c = 0, 4, 0
    while True:
        if r == n and c == 0:
            corner(k, c1()); k += 1
        if r == n - 2 and c == 0 and m % 4:
            corner(k, c2()); k += 1
        if r == n - 2 and c == 0 and m % 8 == 4:
            corner(k, c3()); k += 1
        if r == n + 4 and c == 2 and not m % 8:
            corner(k, c4()); k += 1
        while True:  # sweep up-right
            if 0 <= r < n and 0 <= c < m and grid[r][c] is None:
                utah(r, c, k); k += 1
            r -= 2; c += 2
            if not (r >= 0 and c < m):
                break
        r += 1; c += 3
        while True:  # sweep down-left
            if 0 <= r < n and 0 <= c < m and grid[r][c] is None:
                utah(r, c, k); k += 1
            r += 2; c -= 2
            if not (r < n and c >= 0):
                break
        r += 3; c += 1
        if not (r < n or c < m):
            break
    if grid[n - 1][m - 1] is None:
        grid[n - 1][m - 1] = grid[n - 2][m - 2] = 1
        grid[n - 1][m - 2] = grid[n - 2][m - 1] = 0
    return [[v or 0 for v in row] for row in grid]


def _with_finders(data: list[list[int]], size: int, regions: int) -> list[list[int]]:
    """Split the mapping matrix into data regions and surround each with the finder/clock pattern."""
    reg = size // regions - 2
    out = [[0] * size for _ in range(size)]
    for ry in range(regions):
        for rx in range(regions):
            top, left = ry * (reg + 2), rx * (reg + 2)
            for i in range(reg + 2):
                out[top + reg + 1][left + i] = 1          # solid bottom
                out[top + i][left] = 1                    # solid left
                out[top][left + i] = 1 if i % 2 == 0 else 0           # dashed top
                out[top + i][left + reg + 1] = 1 if i % 2 == 1 else 0  # dashed right
            out[top + reg + 1][left + reg + 1] = 1
            for y in range(reg):
                for x in range(reg):
                    out[top + 1 + y][left + 1 + x] = data[ry * reg + y][rx * reg + x]
    return out


def pick_size(n_codewords: int):
    for spec in SIZES:
        if n_codewords <= spec[1]:
            return spec
    raise ValueError("Text is too long for a Data Matrix code (about 200 characters maximum).")


def codewords_for(data: list[int], spec) -> list[int]:
    size, n_data, n_ecc, regions, blocks = spec
    data = _pad(data, n_data)
    if blocks == 1:
        return data + rs_ecc(data, n_ecc)
    parts = [data[b::blocks] for b in range(blocks)]
    eccs = [rs_ecc(p, n_ecc) for p in parts]
    ecc = [eccs[i % blocks][i // blocks] for i in range(n_ecc * blocks)]
    return data + ecc


def matrix(text: str) -> list[list[int]]:
    """Data Matrix modules (1 = dark), top row first, without the quiet zone."""
    data = encode_ascii(text)
    spec = pick_size(len(data))
    size, _, _, regions, _ = spec
    cw = codewords_for(data, spec)
    reg = size // regions - 2
    mapping = _place(cw, reg * regions, reg * regions)
    return _with_finders(mapping, size, regions)
