"""Desktop version: draw a digit with the mouse; it's recognized offline when you lift the button.

Run from the mnist/ folder:  .venv/bin/python -m desktop_version.app
Recognition itself lives in the shared ../recognizer.py; this file only handles the window.
"""
import sys
import tkinter as tk
from pathlib import Path

from PIL import Image, ImageDraw

# The shared core lives in the parent folder; make it importable however the app is started.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from recognizer import get_model, recognize  # noqa: E402

SIZE = 280      # canvas size in pixels
PEN = 20        # stroke width


class App:
    def __init__(self, root):
        root.title("Handwritten digit recognizer")
        root.configure(bg="#1e1e1e")

        self.canvas = tk.Canvas(root, width=SIZE, height=SIZE, bg="black",
                                highlightthickness=2, highlightbackground="#555", cursor="pencil")
        self.canvas.grid(row=0, column=0, rowspan=3, padx=12, pady=12)

        self.result = tk.Label(root, text="?", font=("Helvetica", 96, "bold"),
                               fg="white", bg="#1e1e1e", width=2)
        self.result.grid(row=0, column=1, padx=12)

        self.details = tk.Label(root, text="Draw a digit 0–9", font=("Menlo", 13),
                                fg="#bbb", bg="#1e1e1e", justify="left")
        self.details.grid(row=1, column=1, padx=12, sticky="n")

        tk.Button(root, text="Clear  (space)", command=self.clear).grid(row=2, column=1, pady=12)
        root.bind("<space>", lambda e: self.clear())

        # Strokes go both to the visible canvas and to an off-screen image the model reads.
        self.image = Image.new("L", (SIZE, SIZE), 0)
        self.draw = ImageDraw.Draw(self.image)
        self.last = None
        self.canvas.bind("<ButtonPress-1>", self.start)
        self.canvas.bind("<B1-Motion>", self.move)
        self.canvas.bind("<ButtonRelease-1>", self.predict)

    def start(self, e):
        self.last = (e.x, e.y)
        self.move(e)

    def move(self, e):
        x0, y0 = self.last
        r = PEN // 2
        self.canvas.create_line(x0, y0, e.x, e.y, fill="white", width=PEN, capstyle="round", smooth=True)
        self.draw.line([x0, y0, e.x, e.y], fill=255, width=PEN)
        self.draw.ellipse([e.x - r, e.y - r, e.x + r, e.y + r], fill=255)
        self.last = (e.x, e.y)

    def predict(self, _e=None):
        result = recognize(self.image)
        if not result["characters"]:
            return
        ch = result["characters"][0]
        guesses = [(ch["char"], ch["confidence"])] + [(a["char"], a["confidence"]) for a in ch["alternatives"]]
        self.result.config(text=result["text"])
        lines = [f"{d}  {'█' * round(p * 20):<20} {p:5.1%}" for d, p in guesses]
        self.details.config(text="\n".join(lines))

    def clear(self):
        self.canvas.delete("all")
        self.draw.rectangle([0, 0, SIZE, SIZE], fill=0)
        self.result.config(text="?")
        self.details.config(text="Draw a digit 0–9")


if __name__ == "__main__":
    get_model()  # load before the window opens, so the first prediction isn't slow
    root = tk.Tk()
    App(root)
    root.mainloop()
