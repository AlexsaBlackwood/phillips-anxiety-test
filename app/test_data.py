import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def load_questions():
    with open(DATA_DIR / "questions.json", encoding="utf-8") as f:
        return json.load(f)


def load_key():
    with open(DATA_DIR / "key.json", encoding="utf-8") as f:
        return json.load(f)


def load_factors():
    with open(DATA_DIR / "factors.json", encoding="utf-8") as f:
        return json.load(f)
