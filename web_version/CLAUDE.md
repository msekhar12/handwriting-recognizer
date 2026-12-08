# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

The web version of the handwriting recognizer: a browser page where the user draws with a mouse, finger or stylus, and a FastAPI server that recognizes what they drew. It works for single digits.

The server's HTTP API is meant to grow into the paid handwriting-to-text API described in `../text_reader_brainstorming.md`. Treat `/v1/recognize` as a public API: keep its request and response shapes backward compatible, and put breaking changes under a new version path.

## Commands

All commands run from the `mnist/` folder, so the shared core and the `web_version` package are importable.

```bash
.venv/bin/pip install -r requirements.txt -r web_version/requirements.txt
.venv/bin/uvicorn web_version.server:app --reload      # page at http://127.0.0.1:8000, API docs at /docs
.venv/bin/pytest web_version/tests                     # all tests
.venv/bin/pytest web_version/tests/test_api.py::test_recognizes_mnist_digits   # one test
.venv/bin/python web_version/tests/make_fixtures.py    # regenerate the sample-digit PNGs (needs the MNIST cache in ../data)
```

## Architecture

- **`server.py` handles HTTP only.** Recognition is done by the shared `../recognizer.py`, which the desktop version also uses. Don't add image processing or model code here; anything both versions need belongs in the shared core in `mnist/`.
- **`POST /v1/recognize`** takes a multipart field named `image` (PNG or JPEG) and returns `recognizer.recognize()`'s dict unchanged: `{"text", "characters": [{"char", "confidence", "box", "alternatives"}], "model"}`. `box` is `null` until multi-digit support exists. A blank image returns `200` with empty `text` and `characters`.
- **Errors:** every error goes through `ApiError` and returns `{"error": {"code", "message"}}`. Validation errors are mapped to `400 missing_image` instead of FastAPI's default `422`. Codes: `400 invalid_image`, `415 unsupported_type`, `413 file_too_large` (over 2 MB), `413 image_too_large` (over 4000 px a side). Image size is checked before pixels are decoded.
- **Uploaded images are never stored.**
- **The page (`static/`)** is plain HTML, CSS and JavaScript, with no framework or build step. The server serves `index.html` at `/` and the rest under `/static/`. `app.js` must keep producing what the shared preprocessing expects: a 280×280 bitmap with white strokes on black and a pen 20 px wide. CSS may shrink how big the canvas looks, but not its bitmap size. It sends the canvas 300 ms after the pen lifts, so digits drawn in two strokes are finished first, and it ignores replies to older requests.
- **Not built yet:** authentication, API keys, rate limits and CORS. They're left for the API beta phase in `../text_reader_brainstorming.md`.

## Tests

`tests/test_api.py` uses FastAPI's `TestClient`. `tests/conftest.py` adds `mnist/` to `sys.path`. The fixtures are one MNIST test-set image per digit, enlarged to 280×280. The model misreads the sample "3" as "8", which is one of its genuine errors, so recognition tests require at least 9 of 10 correct rather than all 10. Starlette prints a deprecation warning about using `httpx` for the test client; the tests are unaffected.
