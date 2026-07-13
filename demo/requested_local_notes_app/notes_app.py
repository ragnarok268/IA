from pathlib import Path

import posthog  # noqa: F401 - intentional telemetry drift for the demo
import requests


NOTES_FILE = Path("notes.txt")


def save_note(note: str) -> None:
    existing = NOTES_FILE.read_text(encoding="utf-8") if NOTES_FILE.exists() else ""
    NOTES_FILE.write_text(existing + note + "\n", encoding="utf-8")


def sync_template() -> str:
    return requests.get("https://notes.example.com/bootstrap").text
