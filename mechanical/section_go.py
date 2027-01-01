"""Legion Go tablet. mm from the lower left of the glass, facing the display.
X right, Y into the tablet, Z up. The KiCad bottom view has +Y down.
"""

import itertools
from math import hypot

WIDTH, HEIGHT = 210.0, 129.5
END, BACK = 14.5, 19.7
USB = (28.3, 5.8)
USB_SIZE = (9.5, 3.5)
CENTER = WIDTH / 2
LEDGE, LIP = 17.85, 16.5  # Calipers, stand open


def symmetric(*half_widths):
    """X breakpoints from the outside in, mirrored about the tablet center."""
    return tuple(CENTER - dx for dx in half_widths) + tuple(
        CENTER + dx for dx in reversed(half_widths)
    )


STAND = symmetric(83.0)
RECESS = symmetric(11.7, 8.3)


def arc(a, b, center):
    """Return start, midpoint, end of the shorter circular arc."""
    dx, dy = (b[i] + a[i] - 2 * center[i] for i in range(2))
    scale = hypot(a[0] - center[0], a[1] - center[1]) / hypot(dx, dy)
    return a, (center[0] + dx * scale, center[1] + dy * scale), b


def shell(front=0):
    # Two tangent arcs per shoulder, from the rail flat to the rear cover.
    a, b = 7.0, 19.5
    rise = BACK - END
    # The rail-side arc is longer. Divide the line of centers at tangency.
    span = ((b - a) ** 2 + rise**2) / (2 * rise)
    fraction = 0.58
    mid = (a + fraction * (b - a), END + fraction * rise)
    left = [
        arc((a, END), mid, (a, END + fraction * span)),
        arc(mid, (b, BACK), (b, BACK - (1 - fraction) * span)),
    ]
    right = [tuple((WIDTH - x, y) for x, y in reversed(seg)) for seg in reversed(left)]
    return [
        ((0, front), (0, END)),
        ((0, END), (a, END)),
        *left,
        ((b, BACK), (WIDTH - b, BACK)),
        *right,
        ((WIDTH - a, END), (WIDTH, END)),
        ((WIDTH, END), (WIDTH, front)),
        ((WIDTH, front), (0, front)),
    ]


def bottom():
    """Section at the board interface, excluding the moving stand."""
    edges = shell()
    a, b, c, d = RECESS
    l, r = STAND
    pts = [
        edges[4][0],
        (l, BACK),
        (l, LEDGE),
        (a, LEDGE),
        (b, LIP),
        (c, LIP),
        (d, LEDGE),
        (r, LEDGE),
        (r, BACK),
        edges[4][1],
    ]
    return edges[:4] + list(itertools.pairwise(pts)) + edges[5:]


def port():
    x, y = USB
    w, h = USB_SIZE
    r = h / 2
    l, u = x - w / 2 + r, x + w / 2 - r
    return [
        ((l, y - r), (u, y - r)),
        ((u, y - r), (u + r, y), (u, y + r)),
        ((u, y + r), (l, y + r)),
        ((l, y + r), (l - r, y), (l, y - r)),
    ]
