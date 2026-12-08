"""Turn a hand-drawn image into an MNIST-style 28x28 vector.

MNIST digits are white on black, scaled so the longest side is 20 px,
and placed in a 28x28 frame with their centre of mass at the centre.
Drawings must go through the same steps or the model sees something unfamiliar.
"""
import numpy as np
from PIL import Image
from scipy import ndimage


def to_mnist_vector(img: Image.Image) -> np.ndarray | None:
    """img: grayscale, white strokes on black. Returns shape (784,) in [0, 1], or None if blank."""
    a = np.asarray(img.convert("L"), dtype=np.uint8)
    ys, xs = np.nonzero(a > 30)
    if len(xs) == 0:
        return None

    # Crop to the bounding box of the strokes.
    crop = Image.fromarray(a[ys.min(): ys.max() + 1, xs.min(): xs.max() + 1])

    # Scale so the longest side is 20 px, keeping aspect ratio.
    w, h = crop.size
    s = 20.0 / max(w, h)
    crop = crop.resize((max(1, round(w * s)), max(1, round(h * s))), Image.LANCZOS)

    # Paste into a 28x28 canvas, then shift so the centre of mass is at (14, 14).
    canvas = np.zeros((28, 28), dtype=np.float32)
    cw, ch = crop.size
    x0, y0 = (28 - cw) // 2, (28 - ch) // 2
    canvas[y0: y0 + ch, x0: x0 + cw] = np.asarray(crop, dtype=np.float32)
    cy, cx = ndimage.center_of_mass(canvas)
    canvas = ndimage.shift(canvas, (14 - cy, 14 - cx), order=1, mode="constant")

    return np.clip(canvas / 255.0, 0, 1).reshape(-1)
