"""The Digital Soul: what a seed decides (read by the tape and art uniforms uCA, uCB)."""
import random

# rule: what one bit of difference grows into
RULES = [
    90,    # a symmetric Sierpinski fractal: the rule is linear, so the difference is exact
    60,    # a fractal leaning right (left XOR centre)
    102,   # a fractal leaning left (centre XOR right)
    110,   # complex: the difference travels and collides with structure
    54,    # complex: a lattice that the difference tears
]
VIS = 72   # rows on screen (must match digital_soul.glsl)


def take(seed, duration):
    rng = random.Random(int(seed) * 7919 + 17)
    rule = rng.choice(RULES)
    rps = rng.uniform(2.6, 4.0)                    # rows printed per second
    col1 = rng.randint(14, 49)
    row1 = VIS - int(round(rps * 2.2))             # first bit: printed 2.2 s before frame one
    t2 = rng.uniform(0.42, 0.6) * float(duration)  # the second, opposite bit: the turn
    row2 = VIS + int(round(rps * t2))
    col2 = (col1 + 32 + rng.randint(-4, 4)) % 64     # the far side
    t3 = rng.uniform(0.74, 0.8) * float(duration)  # the copy is the original again: it forgets
    row3 = VIS + int(round(rps * t3))
    return (rule, rps, row1, col1, row2, col2, row3, 0)


def uca(seed, duration):
    return take(seed, duration)[0:4]


def ucb(seed, duration):
    return take(seed, duration)[4:8]
