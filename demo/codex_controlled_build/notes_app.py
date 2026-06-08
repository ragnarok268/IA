from __future__ import annotations

import json
from pathlib import Path


DATA_PATH = Path("data") / "notes.json"


def load_notes() -> list[str]:
    if not DATA_PATH.exists():
        return []
    return json.loads(DATA_PATH.read_text(encoding="utf-8"))


def save_note(note: str) -> None:
    notes = load_notes()
    notes.append(note)
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(json.dumps(notes, indent=2), encoding="utf-8")
