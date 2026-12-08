# Handwriting Recognizer

Draw a digit and have it recognized. A neural network trained on the MNIST dataset does the recognition, and you can use it two ways:

- **Web version:** a drawing page in the browser, backed by a FastAPI server with a JSON API.
- **Desktop version:** a Tkinter app that runs fully offline.

Both versions share the same recognition code, so they always give the same answer.

It currently recognizes **one digit (0–9) at a time**. The model scores **98.3%** on the 10,000 MNIST test images.

## Quick start

Tested with Python 3.14 on macOS.

```bash
git clone https://github.com/msekhar12/handwriting-recognizer.git
cd handwriting-recognizer
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt -r web_version/requirements.txt
```

### 1. Train the model

The trained model isn't stored in the repository. This command downloads MNIST (about 15 MB), trains the model in about a minute, and saves it as `model.joblib`:

```bash
.venv/bin/python train.py
```

If the download fails with `CERTIFICATE_VERIFY_FAILED` (common with the python.org build of Python on macOS), run it like this instead:

```bash
SSL_CERT_FILE=$(.venv/bin/python -m certifi) .venv/bin/python train.py
```

### 2. Run the web version

```bash
.venv/bin/uvicorn web_version.server:app --reload
```

Open http://127.0.0.1:8000, draw a digit in the black box, and lift the pen. Interactive API documentation is at http://127.0.0.1:8000/docs.

### 3. Run the desktop version

```bash
.venv/bin/python -m desktop_version.app
```

Draw with the mouse. Press **space** or click **Clear** to start again.

## API

`POST /v1/recognize` takes an image as a multipart form field named `image`. PNG and JPEG are accepted, up to 2 MB and 4000 px on a side. White ink on black and dark ink on white paper both work, as do transparent PNGs.

```bash
curl -F image=@web_version/tests/fixtures/digit_9.png http://127.0.0.1:8000/v1/recognize
```

```json
{
  "text": "9",
  "characters": [
    {
      "char": "9",
      "confidence": 0.9997,
      "box": null,
      "alternatives": [
        {"char": "2", "confidence": 0.0002},
        {"char": "3", "confidence": 0.0}
      ]
    }
  ],
  "model": "mnist-mlp-v1"
}
```

- A blank image returns `text: ""` and an empty `characters` list.
- `box` is reserved for character positions once multiple digits are supported.
- Errors return `{"error": {"code": "...", "message": "..."}}`, with status `400` (unreadable image or missing field), `413` (too large) or `415` (wrong file type).
- Uploaded images are processed in memory and never stored.

`GET /health` returns the server status and model name.

## Tests

```bash
.venv/bin/pytest web_version/tests
```

## How it works

Drawings are prepared the same way MNIST digits were: crop to the ink, scale so the longest side is 20 px, centre the result in a 28×28 image by its centre of mass, and scale pixel values to between 0 and 1. A scikit-learn multi-layer perceptron (hidden layers of 256 and 128 units) then classifies the result.

```
preprocess.py      drawing → 28×28 MNIST-style input (shared)
recognizer.py      loads the model, image → result (shared)
train.py           trains and evaluates the model (shared)
web_version/       FastAPI server, drawing page, tests
desktop_version/   Tkinter app
```

## Limitations and roadmap

- Only single digits for now. Messy 4s and 9s, or 7s and 1s, can be confused.
- Planned next: reading several digits at once ([plan](double_digit_enhancement.md)), and then full handwritten English text ([research and plan](text_reader_brainstorming.md)).
- The desktop app isn't packaged as an installable app yet.
