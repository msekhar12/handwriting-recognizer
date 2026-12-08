"""Train a digit classifier on MNIST and save it to model.joblib."""
import time
from pathlib import Path

import joblib
import numpy as np
from PIL import Image
from sklearn.datasets import fetch_openml
from sklearn.metrics import accuracy_score
from sklearn.neural_network import MLPClassifier

from preprocess import to_mnist_vector

HERE = Path(__file__).parent

print("Loading MNIST (first run downloads ~15 MB)...")
X, y = fetch_openml("mnist_784", version=1, as_frame=False, parser="liac-arff", data_home=HERE / "data", return_X_y=True)
X = (X / 255.0).astype(np.float32)
y = y.astype(int)
X_train, X_test, y_train, y_test = X[:60000], X[60000:], y[:60000], y[60000:]

print("Training a neural network (2 hidden layers)...")
t = time.time()
clf = MLPClassifier(hidden_layer_sizes=(256, 128), alpha=1e-4, batch_size=256,
                    learning_rate_init=1e-3, max_iter=30, early_stopping=True,
                    random_state=0, verbose=False)
clf.fit(X_train, y_train)
print(f"  done in {time.time() - t:.0f}s, {clf.n_iter_} epochs")

acc = accuracy_score(y_test, clf.predict(X_test))
print(f"Test accuracy on 10,000 unseen MNIST digits: {acc:.2%}")

# Check the drawing pipeline: scale test digits up to canvas size, run them
# through the same preprocessing the app uses, and check accuracy holds.
n = 1000
rows = []
for img in X_test[:n]:
    big = Image.fromarray((img.reshape(28, 28) * 255).astype(np.uint8)).resize((280, 280), Image.BILINEAR)
    rows.append(to_mnist_vector(big))
acc_pipe = accuracy_score(y_test[:n], clf.predict(np.array(rows)))
print(f"Accuracy after the app's preprocessing (1,000 digits): {acc_pipe:.2%}")

joblib.dump(clf, HERE / "model.joblib")
print("Saved model.joblib")
