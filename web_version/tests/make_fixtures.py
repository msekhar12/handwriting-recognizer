"""One-off: save the first MNIST test-set example of each digit as a 280x280 PNG.

Run from the mnist/ folder:  .venv/bin/python web_version/tests/make_fixtures.py
The PNGs are kept in fixtures/, so the tests don't need the MNIST download.
"""
from pathlib import Path

import numpy as np
from PIL import Image
from sklearn.datasets import fetch_openml

MNIST_DIR = Path(__file__).resolve().parents[2]
OUT = Path(__file__).parent / "fixtures"

X, y = fetch_openml("mnist_784", version=1, as_frame=False, parser="liac-arff",
                    data_home=MNIST_DIR / "data", return_X_y=True)
X, y = X[60000:], y[60000:]   # test split only: images the model never trained on

OUT.mkdir(exist_ok=True)
for digit in range(10):
    i = int(np.flatnonzero(y == str(digit))[0])
    img = Image.fromarray(X[i].reshape(28, 28).astype(np.uint8)).resize((280, 280), Image.BILINEAR)
    img.save(OUT / f"digit_{digit}.png")
    print(f"digit_{digit}.png  (test index {i})")
