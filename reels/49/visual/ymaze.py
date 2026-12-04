"""Y-maze geometry (world-local, centre 0,0) and its pre-marked left arm."""
import numpy as np
from model import Arena, CELL

S, J = np.array([0.0, 200.0]), np.array([0.0, 30.0])
L, R = np.array([-160.0, -150.0]), np.array([160.0, -150.0])
HW = 34.0


def _edge(a, b, side):
    d = (b - a) / np.linalg.norm(b - a)
    n = np.array([-d[1], d[0]]) * side * HW
    return a + n, b + n


def _meet(p, q):
    (a, b), (c, d) = p, q
    r, s = b - a, d - c
    t = ((c[0] - a[0]) * s[1] - (c[1] - a[1]) * s[0]) / (r[0] * s[1] - r[1] * s[0])
    return a + r * t


def walls():
    sl, sr = _edge(S, J, +1), _edge(S, J, -1)      # stem edges (+1 = screen-left when going up)
    ll, lr = _edge(J, L, +1), _edge(J, L, -1)
    rl, rr = _edge(J, R, +1), _edge(J, R, -1)
    pts = {}
    # name edges by which side is outer
    stem_a, stem_b = (sl, sr) if sl[0][0] < 0 else (sr, sl)       # a = x<0 side
    la = ll if ll[1][1] < lr[1][1] or ll[0][0] < lr[0][0] else lr  # outer edge of left arm
    la = min((ll, lr), key=lambda e: e[1][0] + e[1][1] * -0.0 + (e[1][1]))
    lb = lr if la is ll else ll
    ra = min((rl, rr), key=lambda e: -e[1][0] + e[1][1])
    rb = rr if ra is rl else rl
    p_left = _meet(stem_a, la)          # outer corner, left
    p_right = _meet(stem_b, ra)         # outer corner, right
    crotch = _meet(lb, rb)              # inner point between arms
    segs = [
        (stem_a[0], p_left), (p_left, la[1]), (la[1], lb[1]), (lb[1], crotch),
        (crotch, rb[1]), (rb[1], ra[1]), (ra[1], p_right), (p_right, stem_b[0]),
        (stem_b[0], stem_a[0]),
    ]
    return segs


def make():
    A = Arena(-230, -215, 230, 225)
    A.food = (0.0, -400.0, 140.0)          # even pull up the maze: same for both arms
    for a, b in walls():
        A.add_wall(a[0], a[1], b[0], b[1], thick=4.0)
    return A


def marked_left(A, amount=6.0, sigma=14.0):
    """Field with slime laid along the left arm (from the junction outward)."""
    M = np.zeros_like(A.wall, float)
    ys, xs = np.mgrid[0:A.ny, 0:A.nx]
    X, Y = A.x0 + (xs + 0.5) * CELL, A.y0 + (ys + 0.5) * CELL
    d = L - J
    u = np.clip(((X - J[0]) * d[0] + (Y - J[1]) * d[1]) / (d @ d), 0, 1)
    px, py = J[0] + u * d[0], J[1] + u * d[1]
    dist = np.hypot(X - px, Y - py)
    M += amount * np.exp(-dist ** 2 / (2 * sigma ** 2)) * (u > 0.12)
    return M
