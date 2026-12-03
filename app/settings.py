"""Lietotnes iestatījumu ielāde/saglabāšana.

Iestatījumi tiek glabāti failā `settings.json`.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AppSettings:
    dark_mode: bool = False
    font_size: str = "normal"  # mazs | normāls | liels (iekšēji: small|normal|large)

    @classmethod
    def load(cls, path: Path) -> "AppSettings":
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return cls()
        except (OSError, json.JSONDecodeError):
            return cls()

        return cls(
            dark_mode=bool(raw.get("dark_mode", False)),
            font_size=str(raw.get("font_size", "normal")),
        )

    def save(self, path: Path) -> None:
        payload = {"dark_mode": self.dark_mode, "font_size": self.font_size}
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
