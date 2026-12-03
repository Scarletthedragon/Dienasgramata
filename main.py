"""Dienasgrāmatas lietotnes palaišanas punkts.

Šis fails inicializē Tkinter saknes logu, atver SQLite glabātuvi un palaiž
lietotnes saskarni.
"""

from __future__ import annotations

from pathlib import Path

import tkinter as tk

from app.storage import JournalRepository
from app.ui import JournalApp


def _try_enable_ttk_theme(root: tk.Tk) -> None:
    """Mēģina ieslēgt 	tk tēmu ar sakarīgu noklusējumu.

    Dažās sistēmās/vidēs tēmu saraksts var atšķirties, tāpēc kļūdas tiek ignorētas.
    """

    try:
        from tkinter import ttk

        style = ttk.Style(root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
    except Exception:
        # Tēma nav kritiska lietotnes darbībai.
        pass


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    db_path = base_dir / "notes.db"
    settings_path = base_dir / "settings.json"

    repository = JournalRepository(db_path)

    root = tk.Tk()
    _try_enable_ttk_theme(root)

    JournalApp(root=root, repository=repository, settings_path=settings_path)
    root.mainloop()


if __name__ == "__main__":
    main()
