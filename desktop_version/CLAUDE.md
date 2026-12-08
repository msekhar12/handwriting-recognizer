# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

The desktop version of the handwriting recognizer: a Tkinter app where the user draws and the model recognizes it offline, on the user's own computer. `app.py` is a working prototype that recognizes one digit. Packaging is not done yet. This file records the intended design, so confirm any change to it with the user.

## Intended design

- **Offline:** recognition runs in the app itself with the model on disk, with no network calls. Working offline is what sets this version apart from the web version.
- **Strokes are drawn twice** in `app.py`: on the visible Tk canvas and on an off-screen PIL image that is passed to `recognizer.recognize()`. Any change to pen size, canvas size or erasing must update both.
- **Packaging:** the goal is an installable macOS app (for example with PyInstaller) that bundles the model file. Load the model through a path that still works inside the bundle, not from the current working directory.

## Shared code with the web version

The recognition logic is shared with `../web_version` and lives in the parent `mnist/` folder: `recognizer.py` (what `app.py` calls), `preprocess.py`, the model `model.joblib` produced by `train.py`, and later `segment.py` from `../double_digit_enhancement.md`. Import it from there and don't copy it into this folder. If both versions start needing something new, add it to the shared code.

## Running

Use the shared venv at `../.venv` (see `../CLAUDE.md`). From the `mnist/` folder:

```bash
.venv/bin/python -m desktop_version.app
```

Run it in the background, because it opens a GUI window and blocks until the window closes. `app.py` adds the parent folder to `sys.path` itself, so it also works when started from elsewhere. There are no automated tests yet.
