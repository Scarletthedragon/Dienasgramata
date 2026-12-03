"""SQLite glabātuve dienasgrāmatas ierakstiem."""

from __future__ import annotations

import sqlite3
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional

from app.models import DailyEntry, DailyEntrySummary


class JournalRepository:
    def __init__(self, db_path: Path):
        self._db_path = db_path
        self._ensure_parent_dir()
        self._init_db()

    def _ensure_parent_dir(self) -> None:
        self._db_path.parent.mkdir(parents=True, exist_ok=True)

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _init_db(self) -> None:
        # Vecākas versijas var saturēt citas tabulas; tās saglabājam.
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS daily_entries (
                    entry_date TEXT PRIMARY KEY,
                    mood TEXT NOT NULL,
                    habits TEXT NOT NULL DEFAULT '',
                    feelings TEXT NOT NULL DEFAULT '',
                    note TEXT NOT NULL DEFAULT '',
                    q1 TEXT NOT NULL DEFAULT '',
                    q2 TEXT NOT NULL DEFAULT '',
                    q3 TEXT NOT NULL DEFAULT '',
                    created_at_iso TEXT NOT NULL,
                    updated_at_iso TEXT NOT NULL
                );
                """
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_daily_entries_mood ON daily_entries(mood);"
            )

    def has_entry(self, entry_date: date) -> bool:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT 1 FROM daily_entries WHERE entry_date = ?",
                (entry_date.isoformat(),),
            ).fetchone()
        return row is not None

    def get_entry(self, entry_date: date) -> Optional[DailyEntry]:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM daily_entries WHERE entry_date = ?",
                (entry_date.isoformat(),),
            ).fetchone()

        if row is None:
            return None

        habits = _deserialize_habits(row["habits"])
        return DailyEntry(
            entry_date=_text_to_date(row["entry_date"]),
            mood=str(row["mood"]),
            habits=habits,
            feelings=str(row["feelings"]),
            note=str(row["note"]),
            q1=str(row["q1"]),
            q2=str(row["q2"]),
            q3=str(row["q3"]),
            created_at_iso=str(row["created_at_iso"]),
            updated_at_iso=str(row["updated_at_iso"]),
        )

    def upsert_entry(
        self,
        *,
        entry_date: date,
        mood: str,
        habits: List[str],
        feelings: str,
        note: str,
        q1: str,
        q2: str,
        q3: str,
    ) -> None:
        now_iso = _now_iso()
        habits_text = _serialize_habits(habits)

        with self._connect() as connection:
            existing = connection.execute(
                "SELECT created_at_iso FROM daily_entries WHERE entry_date = ?",
                (entry_date.isoformat(),),
            ).fetchone()

            if existing is None:
                connection.execute(
                    """
                    INSERT INTO daily_entries (
                        entry_date, mood, habits, feelings, note, q1, q2, q3, created_at_iso, updated_at_iso
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        entry_date.isoformat(),
                        mood,
                        habits_text,
                        feelings,
                        note,
                        q1,
                        q2,
                        q3,
                        now_iso,
                        now_iso,
                    ),
                )
            else:
                created_at_iso = str(existing["created_at_iso"])
                connection.execute(
                    """
                    UPDATE daily_entries
                    SET mood = ?, habits = ?, feelings = ?, note = ?, q1 = ?, q2 = ?, q3 = ?, updated_at_iso = ?
                    WHERE entry_date = ?
                    """,
                    (
                        mood,
                        habits_text,
                        feelings,
                        note,
                        q1,
                        q2,
                        q3,
                        now_iso,
                        entry_date.isoformat(),
                    ),
                )
                # keep created_at_iso stable
                connection.execute(
                    "UPDATE daily_entries SET created_at_iso = ? WHERE entry_date = ?",
                    (created_at_iso, entry_date.isoformat()),
                )

    def delete_entry(self, entry_date: date) -> bool:
        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM daily_entries WHERE entry_date = ?",
                (entry_date.isoformat(),),
            )
        # sqlite3 returns 0 when nothing was deleted.
        return int(cursor.rowcount or 0) > 0

    def month_summaries(self, *, year: int, month: int) -> Dict[int, DailyEntrySummary]:
        prefix = f"{year:04d}-{month:02d}-"
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT entry_date, mood, habits, note
                FROM daily_entries
                WHERE entry_date LIKE ?
                """,
                (prefix + "%",),
            ).fetchall()

        result: Dict[int, DailyEntrySummary] = {}
        for row in rows:
            d = _text_to_date(str(row["entry_date"]))
            result[d.day] = DailyEntrySummary(
                entry_date=d,
                mood=str(row["mood"]),
                habits=_deserialize_habits(row["habits"]),
                has_note=bool(str(row["note"]).strip()),
            )
        return result

    def filter_month(
        self,
        *,
        year: int,
        month: int,
        mood: Optional[str] = None,
        habit: Optional[str] = None,
        text_search: str = "",
        only_with_note: bool = False,
    ) -> List[DailyEntrySummary]:
        prefix = f"{year:04d}-{month:02d}-"
        filters: List[str] = ["entry_date LIKE ?"]
        params: List[object] = [prefix + "%"]

        if mood and mood != "All":
            filters.append("mood = ?")
            params.append(mood)

        if habit and habit != "All":
            filters.append("habits LIKE ?")
            params.append(f"%|{habit}|%")

        cleaned_search = text_search.strip()
        if cleaned_search:
            filters.append("(feelings LIKE ? OR note LIKE ? OR q1 LIKE ? OR q2 LIKE ? OR q3 LIKE ?)")
            like = f"%{cleaned_search}%"
            params.extend([like, like, like, like, like])

        if only_with_note:
            filters.append("TRIM(note) <> ''")

        where_clause = "WHERE " + " AND ".join(filters)

        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT entry_date, mood, habits, note
                FROM daily_entries
                """
                + where_clause
                + " ORDER BY entry_date DESC",
                params,
            ).fetchall()

        out: List[DailyEntrySummary] = []
        for row in rows:
            d = _text_to_date(str(row["entry_date"]))
            out.append(
                DailyEntrySummary(
                    entry_date=d,
                    mood=str(row["mood"]),
                    habits=_deserialize_habits(row["habits"]),
                    has_note=bool(str(row["note"]).strip()),
                )
            )
        return out


def _now_iso() -> str:
    from datetime import datetime

    return datetime.now().isoformat(timespec="seconds")


def _text_to_date(value: str) -> date:
    from datetime import datetime

    return datetime.strptime(value, "%Y-%m-%d").date()


def _serialize_habits(habits: List[str]) -> str:
    # Glabā meklēšanai ērtā formātā: |Water||Exercise|
    cleaned = [h.strip() for h in habits if h.strip()]
    if not cleaned:
        return ""
    return "|" + "|".join(cleaned) + "|"


def _deserialize_habits(value: object) -> List[str]:
    text = str(value or "")
    if not text:
        return []
    # |A|B| -> [A, B]
    parts = [p for p in text.split("|") if p]
    return parts
