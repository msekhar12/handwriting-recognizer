# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A handwritten-digit recognizer: a scikit-learn neural network trained on MNIST, plus a Tkinter window where the user draws a digit and sees the prediction. The planned direction is multi-digit recognition, then a paid handwriting-to-text API. Those plans are in `double_digit_enhancement.md` and `text_reader_brainstorming.md`. They're plans only, so check with the user before implementing them.

## Web and desktop versions

The program is developed as two products that share one recognition core. Each version folder has its own CLAUDE.md with its design; read it before working there.

| | `web_version/` | `desktop_version/` |
|---|---|---|
| What it is | Browser drawing page plus a FastAPI server | Tkinter app, packaged as an installable macOS app |
| Where recognition runs | On the server only, never in the browser | Locally, fully offline |
| Entry point | `web_version/server.py` | `desktop_version/app.py` |
| Longer-term role | Its HTTP API becomes the paid handwriting API | Offline product for users who can't or won't send data out |
| Status | Working (single digit) | Working prototype (single digit), not packaged yet |

**Folder layout:**
- **Shared core (this folder):** `preprocess.py`, `recognizer.py` (load the model once, image → result dict), `train.py`, the trained `model.joblib` and `requirements.txt`, plus `segment.py` once multi-digit support is built. Both versions import from here and keep no copies of their own. A change to the core affects both versions, so check both after changing it.
- **Version folders:** only interface code (web routes and the page, or the Tk window and packaging) belongs in the version folders.

Both versions use the one venv at `.venv`.

## Commands

All Python runs through the project venv at `.venv` (Python 3.14). Dependencies are pinned in `requirements.txt` (shared core) and `web_version/requirements.txt`. Only the web version has tests so far, and there's no linter.

```bash
# Train: downloads MNIST into data/ on first run, writes model.joblib, prints test accuracy
SSL_CERT_FILE=$(.venv/bin/python -m certifi) .venv/bin/python train.py

# Desktop app (opens a GUI window, so run it in the background)
.venv/bin/python -m desktop_version.app

# Web app at http://127.0.0.1:8000, and its tests
.venv/bin/uvicorn web_version.server:app --reload
.venv/bin/pytest web_version/tests
```

- `SSL_CERT_FILE` is only needed for the first download. The python.org build of Python on macOS has no root certificates, so without it the download fails with `CERTIFICATE_VERIFY_FAILED`.
- `fetch_openml` must keep `parser="liac-arff"`. The default parser needs pandas, and the installed pandas doesn't work with this scikit-learn version's ARFF parser (it fails with a `TypeError` in `strip_single_quotes`). pandas is installed in the venv but unused.

## Architecture

`preprocess.to_mnist_vector()` is the link between training and the app. It turns a drawing (white on black, any size) into a 784-value vector the way MNIST digits are prepared:
1. Crop to the ink.
2. Resize so the longest side is 20 px.
3. Place it in a 28×28 frame.
4. Shift it so its centre of mass is at the centre.

The app's predictions are only valid if drawings go through exactly this. Any change to it should be checked with the second accuracy line `train.py` prints, which enlarges 1,000 test digits to 280×280 and runs them through the function. That line should stay within about 1 point of the plain test accuracy (currently 98.3%, and 98.7% after preprocessing).

Both front ends call `recognizer.recognize()`, which flattens transparency, inverts dark-on-light images, runs `to_mnist_vector()` and returns `{"text", "characters", "model"}`. `characters` is a list so multi-digit results fit the same shape. Each front end must feed it white-on-black drawings with a pen about 20 px wide on a 280×280 canvas.

`model.joblib` (an `MLPClassifier` with hidden layers 256 and 128) and `data/` are generated files, so recreate them with `train.py` rather than editing them.
