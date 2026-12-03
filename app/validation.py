from __future__ import annotations

"""Ievades validācija dienasgrāmatas ierakstiem.

Svarīgi: datubāzē tiek glabātas iekšējās (angļu) vērtības MOODS un HABITS.
UI slānī tās var tikt attēlotas lokalizētā veidā (latviski).
"""

from dataclasses import dataclass
from datetime import date, datetime
from typing import List


MOODS: List[str] = [
    "Great",
    "Good",
    "Okay",
    "Bad",
    "Awful",
]


HABITS: List[str] = [
    "Water",
    "Exercise",
    "Study",
    "Sleep",
    "Meditation",
]


@dataclass(frozen=True)
class ValidatedDailyEntryInput:
    mood: str
    habits: List[str]
    feelings: str
    note: str
    q1: str
    q2: str
    q3: str


class ValidationError(ValueError):
    """Kļūda, kas tiek rādīta lietotājam validācijas gadījumā."""


def parse_date(value: str) -> date:
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValidationError("Datuma formātam jābūt YYYY-MM-DD (piem., 2026-11-29).") from exc


def validate_mood(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValidationError("Noskaņojums ir obligāts.")
    if cleaned not in MOODS:
        raise ValidationError("Noskaņojuma vērtība nav derīga.")
    return cleaned


def _clean_text(value: str) -> str:
    return (value or "").strip()


def validate_daily_entry_input(
    *,
    mood: str,
    habits: List[str],
    feelings: str,
    note: str,
    q1: str,
    q2: str,
    q3: str,
) -> ValidatedDailyEntryInput:
    cleaned_mood = validate_mood(mood)

    cleaned_habits = [h.strip() for h in habits if h.strip()]

    cleaned_feelings = _clean_text(feelings)
    cleaned_note = _clean_text(note)
    cleaned_q1 = _clean_text(q1)
    cleaned_q2 = _clean_text(q2)
    cleaned_q3 = _clean_text(q3)

    # Pieprasa vismaz minimālu saturu bez noskaņojuma.
    if not (cleaned_habits or cleaned_feelings or cleaned_note or cleaned_q1 or cleaned_q2 or cleaned_q3):
        raise ValidationError("Aizpildi vismaz vienu lauku (ieradumi / sajūtas / piezīme / jautājumi).")

    return ValidatedDailyEntryInput(
        mood=cleaned_mood,
        habits=cleaned_habits,
        feelings=cleaned_feelings,
        note=cleaned_note,
        q1=cleaned_q1,
        q2=cleaned_q2,
        q3=cleaned_q3,
    )
