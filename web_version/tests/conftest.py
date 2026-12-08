import sys
from pathlib import Path

# Make the shared core (mnist/) and the web_version package importable however pytest is launched.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
