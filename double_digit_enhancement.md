# Plan: recognise several handwritten digits at once

## Approach

The current model can only read one digit at a time. The plan is to cut the drawing into one piece per digit, read each piece with the existing model, and join the results left to right.

This is recommended over training a new model that reads whole numbers in one go. That kind of model handles digits that touch better, but it needs PyTorch, which may not support Python 3.14 yet, plus a large set of made-up training data. Splitting first reuses the existing model and preprocessing, and it's easy to debug.

## Step 1: Splitting the drawing into digits (new file `segment.py`)

The new function is `segment(img) -> list[(box, digit_image)]`.

1. **Find the ink:** treat any pixel brighter than 30 as ink, the same cutoff `preprocess.py` uses.
2. **Join broken strokes:** thicken the ink slightly (about 2–3 px) with `scipy.ndimage.binary_dilation`. A "5" with a separate top bar or a "4" with a gap then counts as one shape. The thickened copy is only used for grouping; the model still reads the original strokes.
3. **Find the separate shapes:** label each connected blob of ink with `ndimage.label`, then get each blob's bounding box with `ndimage.find_objects`.
4. **Drop specks:** ignore blobs smaller than about 1% of the median blob area, or shorter than 15% of the tallest blob.
5. **Merge blobs stacked above each other:** if two boxes overlap horizontally by more than 50% of the narrower one, treat them as one digit.
6. **Split digits that touch:** a box wider than about 1.3 times the median digit height probably holds more than one digit. For each one:
   - Count the ink in each column and find the faintest columns as candidate cut points.
   - For each candidate, classify both halves and keep the cut where the model is most confident overall.
   - Repeat on the halves, up to 3 levels deep.
7. **Isolate each digit:** for each final box, keep only that digit's own pixels, so strokes from neighbouring digits that reach into the box are removed. The existing `to_mnist_vector()` already handles cropping, resizing and centring, so it's reused unchanged.
8. **Sort** the boxes left to right by their left edge.

## Step 2: App changes (`desktop_version/app.py`, and the canvas page in `web_version/static/`)

1. Make the canvas wider, about **840 × 280**, so several digits fit in a row. Keep the pen width at 20.
2. When the mouse is released, run `segment`, classify each piece, and show the joined result, such as **"4071"**, in large type.
3. Draw a box around each digit on the canvas, labelled with the predicted digit and confidence.
4. Colour boxes below 60% confidence orange to show where the model is unsure.
5. Optional: show each piece at 28 × 28 under the canvas, to see exactly what the model saw. This is the most useful debugging aid.
6. Keep `Clear` and the space shortcut.

## Step 3: Make the model handle less tidy digits (`train.py`)

Digits cut out of a longer number are messier than MNIST digits, so the model needs more robust training.

1. **Distort the training images:** add random shifts (±2 px), rotations (±12°), scaling (0.85–1.15×) and thicker or thinner strokes (using `grey_dilation` or `grey_erosion`). Each digit gets one or two distorted copies.
2. Retrain the same neural network, and save it as `model_v2.joblib` so the current model stays available.
3. Optional, if PyTorch installs on Python 3.14: train a small image model (a CNN) to reach about 99.3% or better. The app loads whichever model file exists.

## Step 4: Testing (new file `test_multi.py`)

1. **Made-up test numbers:** place 2–6 random MNIST test digits side by side at random spacing, from −4 px (touching or overlapping) to +20 px. Then enlarge them to canvas size.
2. **Measures:**
   - How often the number of digits found is correct (target: at least 97% when spacing is 0 px or more).
   - Accuracy per digit (target: at least 97%).
   - How often the whole number is right (target: at least 90% for 4-digit numbers).
3. Report the touching-digit cases separately, because they're the hardest.
4. Hand-written checks: draw and save about 10 PNG files covering tricky cases, such as a broken 5, a 1 next to a 7, and "11" drawn close together. Check that each splits correctly.

## Order of work and when each step is done

| # | Step | Done when |
|---|------|-----------|
| 1 | `segment.py`, steps 1–5 and 7–8 (no splitting of touching digits yet) | The test numbers with spacing of 0 px or more split correctly at least 97% of the time |
| 2 | `test_multi.py` | Prints all the measures above |
| 3 | The desktop and web apps with the wide canvas and labelled boxes | Drawing "2025" is read correctly |
| 4 | Splitting touching digits (step 1.6) | Results on touching digits improve, and results on spaced digits don't get worse |
| 5 | Distorted training images and `model_v2` | Accuracy per digit improves on the made-up test numbers |
| 6 | Optional: CNN | 99% or better on the MNIST test set |

## Out of scope for now (possible later additions)

- More than one line of digits (find the lines first by counting ink in each row).
- Decimal points, minus signs and spaces (needs extra classes, or rules based on size).
- Fixing numbers that are only partly correct by checking them against a known format, such as dates or amounts.
