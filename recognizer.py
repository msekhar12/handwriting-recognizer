"""Shared recognition core used by both web_version and desktop_version.

recognize(image) takes any PIL image (canvas drawing, photo of paper, transparent PNG)
and returns the predicted digit with confidences. No UI or web code belongs here.
"""
from pathlib import Path

import joblib
import numpy as np
from PIL import Image

from preprocess import to_mnist_vector

MODEL_PATH = Path(__file__).parent / "model.joblib"
MODEL_NAME = "mnist-mlp-v1"
TOP_K = 3

_model = None


def get_model():
    """Load the model once, on first use."""
    global _model
    if _model is None:
        _model = joblib.load(MODEL_PATH)
    return _model


def normalize_input(img: Image.Image) -> Image.Image:
    """Return grayscale, white ink on black, whatever the input looked like."""
    if img.mode in ("RGBA", "LA", "PA") or (img.mode == "P" and "transparency" in img.info):
        rgba = img.convert("RGBA")
        alpha = rgba.getchannel("A")
        # Ink drawn on a transparent background: the alpha channel is the ink,
        # whatever colour the strokes are.
        if np.asarray(alpha).min() < 128:
            return alpha
        img = rgba.convert("RGB")

    gray = img.convert("L")
    # Mostly light image means dark ink on paper: invert so the ink is white.
    if np.asarray(gray).mean() > 127:
        gray = Image.eval(gray, lambda p: 255 - p)
    return gray


def recognize(img: Image.Image) -> dict:
    """Recognize a handwritten digit.

    Returns {"text", "characters", "model"}. "characters" is a list so multi-digit
    support can be added later without changing the shape. Blank input gives text "".
    """
    vec = to_mnist_vector(normalize_input(img))
    if vec is None:
        return {"text": "", "characters": [], "model": MODEL_NAME}

    model = get_model()
    probs = model.predict_proba([vec])[0]
    order = np.argsort(probs)[::-1][:TOP_K]
    labels = [str(model.classes_[i]) for i in order]
    best, *alts = zip(labels, (float(probs[i]) for i in order))
    char = {
        "char": best[0],
        "confidence": round(best[1], 4),
        "box": None,
        "alternatives": [{"char": c, "confidence": round(p, 4)} for c, p in alts],
    }
    return {"text": char["char"], "characters": [char], "model": MODEL_NAME}
