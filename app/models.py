"""Datu modeļi dienasgrāmatas ierakstiem."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import List, Optional


@dataclass(frozen=True)
class DailyEntry:
    entry_date: date
    mood: str
    habits: List[str]
    feelings: str
    note: str
    q1: str
    q2: str
    q3: str
    created_at_iso: str
    updated_at_iso: str


@dataclass(frozen=True)
class DailyEntrySummary:
    entry_date: date
    mood: str
    habits: List[str]
    has_note: bool
