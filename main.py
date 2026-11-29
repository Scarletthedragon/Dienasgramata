from __future__ import annotations

from pathlib import Path

import tkinter as tk

from app.storage import JournalRepository
from app.ui import JournalApp


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    db_path = base_dir / "notes.db"
    settings_path = base_dir / "settings.json"

    repository = JournalRepository(db_path)

    root = tk.Tk()
    try:
        from tkinter import ttk

        style = ttk.Style()
        if "clam" in style.theme_names():
            style.theme_use("clam")
    except Exception:
        pass

    JournalApp(root=root, repository=repository, settings_path=settings_path)
    root.mainloop()


if __name__ == "__main__":
    main()
