"""sheet.py a b [n] [name]: contact sheet of n frames between a and b seconds."""
import sys

import numpy as np

import render

a, b = float(sys.argv[1]), float(sys.argv[2])
n = int(sys.argv[3]) if len(sys.argv) > 3 else 13
name = sys.argv[4] if len(sys.argv) > 4 else f"sheet_{a:04.1f}_{b:04.1f}"
render.contact(list(np.round(np.linspace(a, b, n), 2)), render.OUT / f"{name}.png")
