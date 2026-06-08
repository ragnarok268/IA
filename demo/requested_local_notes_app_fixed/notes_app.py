from pathlib import Path


NOTES_FILE = Path("notes.txt")


def load_notes() -> list[str]:
    if not NOTES_FILE.exists():
        return []
    return NOTES_FILE.read_text(encoding="utf-8").splitlines()


def save_note(note: str) -> None:
    notes = load_notes()
    notes.append(note)
    NOTES_FILE.write_text("\n".join(notes) + "\n", encoding="utf-8")
