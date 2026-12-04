"""U-trap arena (world-local, centre 0,0): box 500x420, U opening down, food above it."""
import numpy as np
from model import Arena

START = (0.0, -15.0)
HEAD = -np.pi / 2
UW, UH = 70.0, 60.0
COAT = 8.0
BX, BY0, BY1 = 170.0, -150.0, 110.0
FOOD = (0.0, -112.0)


def make():
    A = Arena(-BX - 10, BY0 - 10, BX + 10, BY1 + 10)
    A.add_wall(-BX, BY0, BX, BY0); A.add_wall(BX, BY0, BX, BY1)
    A.add_wall(BX, BY1, -BX, BY1); A.add_wall(-BX, BY1, -BX, BY0)
    A.add_wall(-UW, -40, UW, -40)
    A.add_wall(-UW, -40, -UW, -40 + UH)
    A.add_wall(UW, -40, UW, -40 + UH)
    A.food = (FOOD[0], FOOD[1], 140.0)
    return A
