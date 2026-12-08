import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from web_version.server import MAX_BYTES, app

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def post_image(client, data: bytes, content_type="image/png", filename="drawing.png"):
    return client.post("/v1/recognize", files={"image": (filename, data, content_type)})


def digit(d: int) -> Image.Image:
    return Image.open(FIXTURES / f"digit_{d}.png")


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "model": "mnist-mlp-v1"}


def test_recognizes_mnist_digits(client):
    correct = 0
    for d in range(10):
        r = post_image(client, png_bytes(digit(d)))
        assert r.status_code == 200
        body = r.json()
        char = body["characters"][0]
        assert set(char) == {"char", "confidence", "box", "alternatives"}
        assert len(char["alternatives"]) == 2
        assert 0 <= char["confidence"] <= 1
        correct += body["text"] == str(d)
    assert correct >= 9


def test_dark_ink_on_paper(client):
    correct = 0
    for d in range(10):
        paper = Image.eval(digit(d), lambda p: 255 - p).convert("RGB")
        buf = io.BytesIO()
        paper.save(buf, "JPEG")
        r = post_image(client, buf.getvalue(), "image/jpeg", "scan.jpg")
        assert r.status_code == 200
        correct += r.json()["text"] == str(d)
    assert correct >= 9


def test_blank_canvas_returns_empty(client):
    r = post_image(client, png_bytes(Image.new("L", (280, 280), 0)))
    assert r.status_code == 200
    assert r.json()["text"] == ""
    assert r.json()["characters"] == []


def test_transparent_png_matches_opaque(client):
    # Note: the model misreads the sample "3" as "8" (one of its ~1.7% errors), so compare
    # against the opaque result instead of the true label.
    for d in range(10):
        ink = digit(d)
        rgba = Image.merge("RGBA", (*[Image.new("L", ink.size, 255)] * 3, ink))  # white strokes, clear background
        opaque = post_image(client, png_bytes(ink)).json()
        transparent = post_image(client, png_bytes(rgba)).json()
        assert transparent == opaque


def test_text_file_rejected(client):
    r = post_image(client, b"hello", "text/plain", "notes.txt")
    assert r.status_code == 415
    assert r.json()["error"]["code"] == "unsupported_type"


def test_garbage_bytes_rejected(client):
    r = post_image(client, b"not really a png", "image/png")
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "invalid_image"


def test_gif_rejected(client):
    buf = io.BytesIO()
    digit(1).save(buf, "GIF")
    r = post_image(client, buf.getvalue(), "application/octet-stream", "d.gif")
    assert r.status_code == 415


def test_file_too_large(client):
    r = post_image(client, b"\0" * (MAX_BYTES + 1))
    assert r.status_code == 413
    assert r.json()["error"]["code"] == "file_too_large"


def test_image_too_large(client):
    big = Image.new("L", (4001, 10), 0)  # small file, too many pixels on one side
    r = post_image(client, png_bytes(big))
    assert r.status_code == 413
    assert r.json()["error"]["code"] == "image_too_large"


def test_missing_field(client):
    r = client.post("/v1/recognize", files={"file": ("d.png", b"x", "image/png")})
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "missing_image"


def test_page_and_assets_served(client):
    page = client.get("/")
    assert page.status_code == 200
    assert "text/html" in page.headers["content-type"]
    assert '<canvas id="pad"' in page.text
    for asset in ("/static/app.js", "/static/style.css"):
        assert client.get(asset).status_code == 200
