from __future__ import annotations

import calendar as pycalendar

import re
import tkinter as tk
import tkinter.font as tkfont
from dataclasses import asdict, dataclass
from pathlib import Path
from datetime import date
from tkinter import messagebox
from tkinter import ttk
from typing import Callable, Dict, List, Optional

from app.models import DailyEntrySummary
from app.storage import JournalRepository
from app.validation import HABITS, MOODS, ValidationError, validate_daily_entry_input


MOOD_COLORS: Dict[str, str] = {
    "Great": "#2ecc71",  # green
    "Good": "#27ae60",  # darker green
    "Okay": "#f1c40f",  # yellow
    "Bad": "#e67e22",  # orange
    "Awful": "#e74c3c",  # red
}

HABIT_COLORS: Dict[str, str] = {
    "Water": "#74b9ff",  # light blue
    "Exercise": "#55efc4",  # mint
    "Study": "#a29bfe",  # purple
    "Sleep": "#81ecec",  # cyan
    "Meditation": "#ffeaa7",  # soft yellow
}


from app.settings import AppSettings


@dataclass(frozen=True)
class AppTheme:
    bg: str
    fg: str
    secondary_fg: str
    input_bg: str
    accent: str
    calendar_day_bg: str
    calendar_day_fg: str
    calendar_disabled_bg: str
    calendar_disabled_fg: str


def _build_theme(settings: AppSettings) -> AppTheme:
    if settings.dark_mode:
        return AppTheme(
            bg="#1e1e1e",
            fg="#e6e6e6",
            secondary_fg="#a8a8a8",
            input_bg="#2a2a2a",
            accent="#0078d4",
            calendar_day_bg="#2a2a2a",
            calendar_day_fg="#e6e6e6",
            calendar_disabled_bg="#333333",
            calendar_disabled_fg="#666666",
        )

    return AppTheme(
        bg="#f5f5f5",
        fg="#000000",
        secondary_fg="#555555",
        input_bg="#ffffff",
        accent="#0078d4",
        calendar_day_bg="#ffffff",
        calendar_day_fg="#000000",
        calendar_disabled_bg="#f0f0f0",
        calendar_disabled_fg="#999999",
    )


def _apply_theme_to_text_widget(widget: tk.Text, theme: AppTheme) -> None:
    widget.configure(
        bg=theme.input_bg,
        fg=theme.fg,
        insertbackground=theme.fg,
        selectbackground=theme.accent,
        selectforeground="#ffffff",
    )


def _contrast_text_color(bg: str) -> str:
    """Return black/white that contrasts with a hex background."""
    m = re.fullmatch(r"#?([0-9a-fA-F]{6})", (bg or "").strip())
    if not m:
        return "#000000"

    hexv = m.group(1)
    r = int(hexv[0:2], 16)
    g = int(hexv[2:4], 16)
    b = int(hexv[4:6], 16)

    # Simple perceived brightness (0..255)
    brightness = (0.2126 * r) + (0.7152 * g) + (0.0722 * b)
    return "#000000" if brightness >= 140 else "#ffffff"



class JournalApp:
    def __init__(self, *, root: tk.Tk, repository: JournalRepository, settings_path: Path):
        self._root = root
        self._repository = repository

        self._settings_path = settings_path
        self._settings = AppSettings.load(settings_path)

        self._style = ttk.Style(self._root)
        self._base_font_sizes = {}
        for _name in ["TkDefaultFont", "TkTextFont", "TkHeadingFont", "TkMenuFont"]:
            try:
                self._base_font_sizes[_name] = int(tkfont.nametofont(_name).cget("size"))
            except Exception:
                continue

        self._theme = _build_theme(self._settings)
        self._apply_settings()

        self._selected_date: date = date.today()

        self._delete_entry_button: ttk.Button | None = None

        self._root.title("Daily Journal")
        self._root.minsize(980, 600)

        self._build_ui()
        self._render_calendar()
        self._refresh_filter_results()

        self._refresh_today_toolbar()
        self._refresh_selected_actions()

        # On startup: if today's entry is missing, ask to create it.
        if not self._repository.has_entry(date.today()):
            should = messagebox.askyesno(
                "Daily entry",
                "No entry for today yet. Create one now?",
            )
            if should:
                self._open_entry_editor(date.today(), force_blank=True)

    def _build_ui(self) -> None:
        self._root.columnconfigure(0, weight=1)
        self._root.rowconfigure(0, weight=1)

        container = ttk.Frame(self._root, padding=10)
        container.grid(row=0, column=0, sticky="nsew")
        container.columnconfigure(0, weight=1)
        container.rowconfigure(1, weight=1)

        # Top toolbar
        toolbar = ttk.Frame(container)
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        toolbar.columnconfigure(1, weight=1)

        ttk.Label(toolbar, text="Daily Journal", font=("Segoe UI", 12, "bold")).grid(row=0, column=0, sticky="w")

        self._open_today_button = ttk.Button(
            toolbar,
            text="Open today",
            command=lambda: self._open_entry_editor(date.today()),
        )
        self._open_today_button.grid(row=0, column=2, padx=(8, 0))

        self._create_today_button = ttk.Button(
            toolbar,
            text="Create today",
            command=lambda: self._open_entry_editor(date.today(), force_blank=True),
        )
        self._create_today_button.grid(row=0, column=3, padx=(8, 0))

        ttk.Button(toolbar, text="Settings", command=self._open_settings).grid(row=0, column=4, padx=(8, 0))

        # Tabs (only Calendar now)
        self._tabs = ttk.Notebook(container)
        self._tabs.grid(row=1, column=0, sticky="nsew")

        self._calendar_tab = ttk.Frame(self._tabs, padding=10)
        self._tabs.add(self._calendar_tab, text="Calendar")

        self._build_calendar_tab(self._calendar_tab)

    # Entry editor

    def _open_entry_editor(self, entry_date: date, *, force_blank: bool = False) -> None:
        has_entry = self._repository.has_entry(entry_date)

        # One entry per day: if it exists, always open the existing entry.
        if has_entry and force_blank:
            force_blank = False

        # If missing, ask before creating (unless user explicitly clicked Create).
        if not has_entry and not force_blank:
            should = messagebox.askyesno(
                "Create entry",
                f"No entry for {entry_date.isoformat()} yet. Create one now?",
            )
            if not should:
                return
            force_blank = True

        EntryEditorWindow(
            parent=self._root,
            theme=self._theme,
            repository=self._repository,
            entry_date=entry_date,
            force_blank=force_blank,
            on_saved=self._on_entry_saved,
            on_deleted=self._on_entry_deleted,
        )

    def _on_entry_saved(self, entry_date: date) -> None:
        # Refresh calendar + filters after save
        self._selected_date = entry_date
        self._render_calendar()
        self._refresh_filter_results()
        self._refresh_today_toolbar()

    def _refresh_today_toolbar(self) -> None:
        today = date.today()
        if self._repository.has_entry(today):
            self._create_today_button.grid_remove()
        else:
            self._create_today_button.grid()

    def _refresh_selected_actions(self) -> None:
        if self._delete_entry_button is None:
            return

        if self._repository.has_entry(self._selected_date):
            self._delete_entry_button.state(["!disabled"])
        else:
            self._delete_entry_button.state(["disabled"])

    def _delete_selected_entry(self) -> None:
        entry_date = self._selected_date

        if not self._repository.has_entry(entry_date):
            messagebox.showinfo("Delete entry", f"No entry for {entry_date.isoformat()} to delete.", parent=self._root)
            self._refresh_selected_actions()
            return

        should = messagebox.askyesno("Delete entry", f"Delete entry for {entry_date.isoformat()}?\n\nThis cannot be undone.", parent=self._root)
        if not should:
            return

        try:
            self._repository.delete_entry(entry_date)
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("Database error", f"Could not delete.\n\n{exc}", parent=self._root)
            return

        self._on_entry_deleted(entry_date)

    def _on_entry_deleted(self, entry_date: date) -> None:
        self._selected_date = entry_date
        self._render_calendar()
        self._refresh_filter_results()
        self._refresh_today_toolbar()
        self._refresh_selected_actions()

    # Calendar tab

    def _build_calendar_tab(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(2, weight=1)

        top = ttk.Frame(parent)
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(6, weight=1)

        today = date.today()
        self._cal_year = today.year
        self._cal_month = today.month

        ttk.Button(top, text="<", width=3, command=self._prev_month).grid(row=0, column=0)
        ttk.Button(top, text=">", width=3, command=self._next_month).grid(row=0, column=1, padx=(6, 0))

        self._cal_title_var = tk.StringVar(value="")
        ttk.Label(top, textvariable=self._cal_title_var, font=("Segoe UI", 10, "bold")).grid(
            row=0, column=2, padx=(10, 0), sticky="w"
        )

        self._selected_var = tk.StringVar(value="")
        ttk.Label(top, textvariable=self._selected_var, style="Secondary.TLabel").grid(
            row=0, column=3, padx=(10, 0), sticky="w"
        )

        ttk.Button(top, text="Open entry", command=lambda: self._open_entry_editor(self._selected_date)).grid(
            row=0, column=4, padx=(10, 0)
        )

        self._delete_entry_button = ttk.Button(top, text="Delete entry", command=self._delete_selected_entry)
        self._delete_entry_button.grid(row=0, column=5, padx=(8, 0))

        # Filters
        filters = ttk.LabelFrame(parent, text="Filters")
        filters.grid(row=1, column=0, sticky="ew", pady=(10, 10))
        filters.columnconfigure(7, weight=1)

        ttk.Label(filters, text="Mood").grid(row=0, column=0, padx=(10, 6), pady=8, sticky="w")
        self._filter_mood_var = tk.StringVar(value="All")
        ttk.Combobox(filters, textvariable=self._filter_mood_var, values=["All"] + MOODS, state="readonly", width=10).grid(
            row=0, column=1, pady=8, sticky="w"
        )

        ttk.Label(filters, text="Habit").grid(row=0, column=2, padx=(14, 6), pady=8, sticky="w")
        self._filter_habit_var = tk.StringVar(value="All")
        ttk.Combobox(filters, textvariable=self._filter_habit_var, values=["All"] + HABITS, state="readonly", width=12).grid(
            row=0, column=3, pady=8, sticky="w"
        )

        self._filter_note_only = tk.BooleanVar(value=False)
        ttk.Checkbutton(filters, text="Only with note", variable=self._filter_note_only).grid(
            row=0, column=4, padx=(14, 0), pady=8, sticky="w"
        )

        ttk.Label(filters, text="Search").grid(row=0, column=5, padx=(14, 6), pady=8, sticky="w")
        self._filter_search_var = tk.StringVar(value="")
        search = ttk.Entry(filters, textvariable=self._filter_search_var)
        search.grid(row=0, column=6, pady=8, sticky="ew")
        search.bind("<Return>", lambda _e: self._refresh_filter_results())

        ttk.Button(filters, text="Apply", command=self._refresh_filter_results).grid(
            row=0, column=7, padx=(10, 10), pady=8, sticky="e"
        )

        # Calendar + results
        body = ttk.Frame(parent)
        body.grid(row=2, column=0, sticky="nsew")
        body.columnconfigure(0, weight=0)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        cal_box = ttk.LabelFrame(body, text="Month")
        cal_box.grid(row=0, column=0, sticky="ns", padx=(0, 10))

        days_row = ttk.Frame(cal_box)
        days_row.grid(row=0, column=0, padx=10, pady=(10, 0))
        for idx, name in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]):
            ttk.Label(days_row, text=name, width=4, anchor="center", style="Secondary.TLabel").grid(row=0, column=idx, padx=1)

        self._days_grid = ttk.Frame(cal_box)
        self._days_grid.grid(row=1, column=0, padx=10, pady=(6, 10))

        self._day_buttons: List[tk.Button] = []
        for r in range(6):
            for c in range(7):
                btn = tk.Button(self._days_grid, text="", width=4, relief="groove", command=lambda: None)
                btn.grid(row=r, column=c, padx=1, pady=1)
                self._day_buttons.append(btn)

        results = ttk.LabelFrame(body, text="Matches")
        results.grid(row=0, column=1, sticky="nsew")
        results.columnconfigure(0, weight=1)
        results.rowconfigure(0, weight=1)

        self._results_tree = ttk.Treeview(results, columns=("mood", "habits", "note"), show="headings")
        self._results_tree.heading("mood", text="Mood")
        self._results_tree.heading("habits", text="Habits")
        self._results_tree.heading("note", text="Note")
        self._results_tree.column("mood", width=80, anchor="center")
        self._results_tree.column("habits", width=260)
        self._results_tree.column("note", width=70, anchor="center")
        self._results_tree.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        self._results_tree.bind("<<TreeviewSelect>>", self._on_result_select)

        self._apply_mood_tag_styles()

    def _prev_month(self) -> None:
        if self._cal_month == 1:
            self._cal_month = 12
            self._cal_year -= 1
        else:
            self._cal_month -= 1
        self._render_calendar()
        self._refresh_filter_results()

    def _next_month(self) -> None:
        if self._cal_month == 12:
            self._cal_month = 1
            self._cal_year += 1
        else:
            self._cal_month += 1
        self._render_calendar()
        self._refresh_filter_results()


    def _render_calendar(self) -> None:
        self._cal_title_var.set(f"{pycalendar.month_name[self._cal_month]} {self._cal_year}")
        summaries = self._repository.month_summaries(year=self._cal_year, month=self._cal_month)

        cal = pycalendar.Calendar(firstweekday=0)
        weeks = cal.monthdayscalendar(self._cal_year, self._cal_month)
        while len(weeks) < 6:
            weeks.append([0] * 7)

        self._selected_var.set(f"Selected: {self._selected_date.isoformat()}")

        for idx, btn in enumerate(self._day_buttons):
            r = idx // 7
            c = idx % 7
            day = weeks[r][c]

            if day == 0:
                btn.configure(
                    text="",
                    state="disabled",
                    bg=self._theme.calendar_disabled_bg,
                    fg=self._theme.calendar_disabled_fg,
                    disabledforeground=self._theme.calendar_disabled_fg,
                )
                continue

            d = date(self._cal_year, self._cal_month, day)
            summary = summaries.get(day)

            if summary is not None:
                bg = MOOD_COLORS.get(summary.mood, "#dfe6e9")
                fg = "#000000"
            else:
                bg = self._theme.calendar_day_bg
                fg = self._theme.calendar_day_fg

            btn.configure(
                text=str(day),
                state="normal",
                bg=bg,
                fg=fg,
                activebackground=bg,
                activeforeground=fg,
                relief="sunken" if d == self._selected_date else "groove",
                command=lambda dd=d: self._select_day(dd),
            )

        self._refresh_selected_actions()

    def _select_day(self, d: date) -> None:
        self._selected_date = d
        self._selected_var.set(f"Selected: {d.isoformat()}")
        self._render_calendar()

    def _refresh_filter_results(self) -> None:
        for item in self._results_tree.get_children():
            self._results_tree.delete(item)

        summaries = self._repository.filter_month(
            year=self._cal_year,
            month=self._cal_month,
            mood=self._filter_mood_var.get(),
            habit=self._filter_habit_var.get(),
            text_search=self._filter_search_var.get(),
            only_with_note=bool(self._filter_note_only.get()),
        )

        for s in summaries:
            habits = ", ".join(s.habits)
            note = "Yes" if s.has_note else "No"
            iid = s.entry_date.isoformat()
            tag = s.mood if s.mood in MOOD_COLORS else ""
            self._results_tree.insert("", "end", iid=iid, values=(s.mood, habits, note), tags=(tag,))

    def _on_result_select(self, _event: object) -> None:
        selection = self._results_tree.selection()
        if not selection:
            return
        d = date.fromisoformat(selection[0])
        self._selected_date = d
        self._render_calendar()
        self._open_entry_editor(d)


    def _open_settings(self) -> None:
        SettingsWindow(
            parent=self._root,
            theme=self._theme,
            settings=self._settings,
            on_applied=self._on_settings_applied,
        )

    def _on_settings_applied(self, settings: AppSettings) -> None:
        self._settings = settings
        try:
            self._settings.save(self._settings_path)
        except Exception:
            # If saving fails, still apply for this session.
            pass

        self._theme = _build_theme(self._settings)
        self._apply_settings()
        self._apply_mood_tag_styles()
        self._render_calendar()

    def _apply_settings(self) -> None:
        self._apply_font_settings()
        self._apply_ttk_theme()
        self._apply_theme_to_open_text_widgets()

    def _apply_font_settings(self) -> None:
        delta = {"small": -1, "normal": 0, "large": 2}.get(self._settings.font_size, 0)
        for name, base_size in self._base_font_sizes.items():
            try:
                tkfont.nametofont(name).configure(size=base_size + delta)
            except Exception:
                continue

    def _apply_ttk_theme(self) -> None:
        theme = self._theme
        style = self._style

        # Base
        style.configure(".", background=theme.bg, foreground=theme.fg)
        style.configure("TFrame", background=theme.bg)
        style.configure("TLabel", background=theme.bg, foreground=theme.fg)
        style.configure("Secondary.TLabel", background=theme.bg, foreground=theme.secondary_fg)

        style.configure("TLabelframe", background=theme.bg, foreground=theme.fg)
        style.configure("TLabelframe.Label", background=theme.bg, foreground=theme.fg)

        style.configure("TButton", padding=6)
        style.configure("TCheckbutton", background=theme.bg, foreground=theme.fg)

        style.configure("TEntry", fieldbackground=theme.input_bg, foreground=theme.fg)
        style.configure("TCombobox", fieldbackground=theme.input_bg, foreground=theme.fg)
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", theme.input_bg), ("!disabled", theme.input_bg)],
            foreground=[("readonly", theme.fg), ("!disabled", theme.fg)],
            selectbackground=[("readonly", theme.accent)],
            selectforeground=[("readonly", "#ffffff")],
        )

        # Combobox dropdown (listbox) colors (important for dark mode on Windows).
        try:
            self._root.option_add("*TCombobox*Listbox.background", theme.input_bg)
            self._root.option_add("*TCombobox*Listbox.foreground", theme.fg)
            self._root.option_add("*TCombobox*Listbox.selectBackground", theme.accent)
            self._root.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")
        except Exception:
            pass

        style.configure("TNotebook", background=theme.bg)
        style.configure("TNotebook.Tab", background=theme.bg, foreground=theme.fg)
        style.map(
            "TNotebook.Tab",
            background=[("selected", theme.input_bg)],
            foreground=[("selected", theme.fg)],
        )

        style.configure("Treeview", background=theme.input_bg, foreground=theme.fg, fieldbackground=theme.input_bg)
        style.map(
            "Treeview",
            background=[("selected", theme.accent)],
            foreground=[("selected", "#ffffff")],
        )

        try:
            self._root.configure(bg=theme.bg)
        except Exception:
            pass

    def _apply_theme_to_open_text_widgets(self) -> None:
        theme = self._theme

        def walk(widget: tk.Misc) -> None:
            if isinstance(widget, tk.Text):
                _apply_theme_to_text_widget(widget, theme)
            for child in widget.winfo_children():
                walk(child)

        walk(self._root)


    def _apply_mood_tag_styles(self) -> None:
        if not hasattr(self, "_results_tree"):
            return
        for mood, color in MOOD_COLORS.items():
            self._results_tree.tag_configure(mood, background=color, foreground=_contrast_text_color(color))


class SettingsWindow:
    def __init__(
        self,
        *,
        parent: tk.Tk,
        theme: AppTheme,
        settings: AppSettings,
        on_applied: Callable[[AppSettings], None],
    ):
        self._parent = parent
        self._theme = theme
        self._on_applied = on_applied

        self._win = tk.Toplevel(parent)
        self._win.configure(bg=theme.bg)
        self._win.title("Settings")
        self._win.transient(parent)
        self._win.grab_set()
        self._win.resizable(False, False)

        container = ttk.Frame(self._win, padding=12)
        container.grid(row=0, column=0, sticky="nsew")

        self._dark_mode_var = tk.BooleanVar(value=settings.dark_mode)
        ttk.Checkbutton(container, text="Dark mode", variable=self._dark_mode_var).grid(row=0, column=0, sticky="w")

        ttk.Label(container, text="Font size").grid(row=1, column=0, sticky="w", pady=(10, 4))
        self._font_size_var = tk.StringVar(value=settings.font_size)
        ttk.Combobox(
            container,
            textvariable=self._font_size_var,
            values=["small", "normal", "large"],
            state="readonly",
            width=12,
        ).grid(row=2, column=0, sticky="w")

        actions = ttk.Frame(container)
        actions.grid(row=3, column=0, sticky="ew", pady=(14, 0))
        actions.columnconfigure(1, weight=1)

        ttk.Button(actions, text="Cancel", command=self._close).grid(row=0, column=0, sticky="w")
        ttk.Button(actions, text="Apply", command=self._save).grid(row=0, column=1, sticky="e")

        self._win.bind("<Escape>", lambda _e: self._close())

    def _close(self) -> None:
        self._win.grab_release()
        self._win.destroy()

    def _save(self) -> None:
        settings = AppSettings(
            dark_mode=bool(self._dark_mode_var.get()),
            font_size=str(self._font_size_var.get() or "normal"),
        )
        self._on_applied(settings)
        self._close()







class EntryEditorWindow:
    def __init__(
        self,
        *,
        parent: tk.Tk,
        theme: AppTheme,
        repository: JournalRepository,
        entry_date: date,
        force_blank: bool,
        on_saved: Callable[[date], None],
        on_deleted: Callable[[date], None] | None = None,
    ):
        self._parent = parent
        self._repository = repository
        self._entry_date = entry_date
        self._on_saved = on_saved
        self._on_deleted = on_deleted

        existing = None if force_blank else self._repository.get_entry(entry_date)

        self._win = tk.Toplevel(parent)
        self._win.configure(bg=theme.bg)
        self._win.title(f"Entry: {entry_date.isoformat()}")
        self._win.transient(parent)
        self._win.grab_set()
        self._win.minsize(820, 560)

        container = ttk.Frame(self._win, padding=12)
        container.grid(row=0, column=0, sticky="nsew")
        container.columnconfigure(1, weight=1)

        header = ttk.Frame(container)
        header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        header.columnconfigure(1, weight=1)

        ttk.Label(header, text=f"Entry for {entry_date.isoformat()}", font=("Segoe UI", 12, "bold")).grid(
            row=0, column=0, sticky="w"
        )

        self._status_var = tk.StringVar(value="")
        ttk.Label(header, textvariable=self._status_var, style="Secondary.TLabel").grid(row=0, column=1, sticky="e")

        # Mood buttons
        ttk.Label(container, text="Mood").grid(row=1, column=0, sticky="w", pady=(0, 6))
        self._mood_var = tk.StringVar(value=existing.mood if existing else "Good")
        mood_row = ttk.Frame(container)
        mood_row.grid(row=1, column=1, sticky="w", pady=(0, 6))

        self._mood_buttons: Dict[str, tk.Button] = {}
        for idx, mood in enumerate(MOODS):
            btn = tk.Button(
                mood_row,
                text=mood,
                width=8,
                relief="raised",
                command=lambda m=mood: self._set_mood(m),
            )
            btn.grid(row=0, column=idx, padx=3)
            self._mood_buttons[mood] = btn

        # Habits
        ttk.Label(container, text="Habits").grid(row=2, column=0, sticky="nw", pady=6)
        habits_box = ttk.Frame(container)
        habits_box.grid(row=2, column=1, sticky="w", pady=6)

        self._habit_vars: Dict[str, tk.BooleanVar] = {}
        self._habit_buttons: Dict[str, tk.Button] = {}
        selected_habits = set(existing.habits) if existing else set()
        for idx, habit in enumerate(HABITS):
            var = tk.BooleanVar(value=habit in selected_habits)
            self._habit_vars[habit] = var

            color = HABIT_COLORS.get(habit, "#ddd")
            btn = tk.Button(
                habits_box,
                text=habit,
                width=10,
                bg=color,
                activebackground=color,
                relief="raised",
                command=lambda h=habit: self._toggle_habit(h),
            )
            btn.grid(row=0, column=idx, padx=3)
            self._habit_buttons[habit] = btn

        self._apply_habit_button_styles()

        # Questions + text fields
        ttk.Label(container, text="Q1: What did you do today?").grid(row=3, column=0, sticky="nw", pady=(10, 4))
        self._q1_text = tk.Text(container, height=3, wrap="word")
        self._q1_text.grid(row=3, column=1, sticky="ew", pady=(10, 4))

        ttk.Label(container, text="Q2: What are you grateful for?").grid(row=4, column=0, sticky="nw", pady=4)
        self._q2_text = tk.Text(container, height=3, wrap="word")
        self._q2_text.grid(row=4, column=1, sticky="ew", pady=4)

        ttk.Label(container, text="Q3: What will you improve tomorrow?").grid(row=5, column=0, sticky="nw", pady=4)
        self._q3_text = tk.Text(container, height=3, wrap="word")
        self._q3_text.grid(row=5, column=1, sticky="ew", pady=4)

        ttk.Label(container, text="How are you feeling?").grid(row=6, column=0, sticky="nw", pady=(10, 4))
        self._feelings_text = tk.Text(container, height=4, wrap="word")
        self._feelings_text.grid(row=6, column=1, sticky="ew", pady=(10, 4))

        ttk.Label(container, text="Note").grid(row=7, column=0, sticky="nw", pady=4)
        self._note_text = tk.Text(container, height=6, wrap="word")
        self._note_text.grid(row=7, column=1, sticky="ew", pady=4)

        _apply_theme_to_text_widget(self._q1_text, theme)
        _apply_theme_to_text_widget(self._q2_text, theme)
        _apply_theme_to_text_widget(self._q3_text, theme)
        _apply_theme_to_text_widget(self._feelings_text, theme)
        _apply_theme_to_text_widget(self._note_text, theme)

        actions = ttk.Frame(container)
        actions.grid(row=8, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        actions.columnconfigure(2, weight=1)

        ttk.Button(actions, text="Cancel", command=self._close).grid(row=0, column=0, sticky="w")
        if existing is not None:
            ttk.Button(actions, text="Delete", command=self._delete).grid(row=0, column=1, padx=(10, 0), sticky="w")
        ttk.Button(actions, text="Save", command=self._save).grid(row=0, column=2, sticky="e")

        self._win.bind("<Escape>", lambda _e: self._close())

        if existing is not None:
            self._status_var.set(f"Last updated: {existing.updated_at_iso}")
            _set_text(self._q1_text, existing.q1)
            _set_text(self._q2_text, existing.q2)
            _set_text(self._q3_text, existing.q3)
            _set_text(self._feelings_text, existing.feelings)
            _set_text(self._note_text, existing.note)

        self._apply_mood_button_styles()

    def _set_mood(self, mood: str) -> None:
        self._mood_var.set(mood)
        self._apply_mood_button_styles()

    def _toggle_habit(self, habit: str) -> None:
        var = self._habit_vars.get(habit)
        if var is None:
            return
        var.set(not var.get())
        self._apply_habit_button_styles()

    def _apply_habit_button_styles(self) -> None:
        for habit, btn in self._habit_buttons.items():
            var = self._habit_vars.get(habit)
            selected = bool(var.get()) if var is not None else False
            if selected:
                btn.configure(relief="sunken")
            else:
                btn.configure(relief="raised")

    def _apply_mood_button_styles(self) -> None:
        selected = self._mood_var.get()
        for mood, btn in self._mood_buttons.items():
            color = MOOD_COLORS.get(mood, "#ddd")
            if mood == selected:
                btn.configure(bg=color, activebackground=color, relief="sunken")
            else:
                btn.configure(bg=color, activebackground=color, relief="raised")

    def _close(self) -> None:
        self._win.grab_release()
        self._win.destroy()

    def _delete(self) -> None:
        should = messagebox.askyesno("Delete entry", f"Delete entry for {self._entry_date.isoformat()}?\n\nThis cannot be undone.", parent=self._win)
        if not should:
            return

        try:
            deleted = self._repository.delete_entry(self._entry_date)
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("Database error", f"Could not delete.\n\n{exc}", parent=self._win)
            return

        if not deleted:
            messagebox.showinfo("Delete entry", "Entry was already deleted.", parent=self._win)
            return

        if self._on_deleted is not None:
            self._on_deleted(self._entry_date)
        else:
            self._on_saved(self._entry_date)

        self._close()

    def _save(self) -> None:
        habits = [name for name, var in self._habit_vars.items() if var.get()]
        try:
            validated = validate_daily_entry_input(
                mood=self._mood_var.get(),
                habits=habits,
                feelings=_get_text(self._feelings_text),
                note=_get_text(self._note_text),
                q1=_get_text(self._q1_text),
                q2=_get_text(self._q2_text),
                q3=_get_text(self._q3_text),
            )
        except ValidationError as exc:
            messagebox.showerror("Invalid input", str(exc), parent=self._win)
            return

        try:
            self._repository.upsert_entry(entry_date=self._entry_date, **asdict(validated))
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("Database error", f"Could not save.\n\n{exc}", parent=self._win)
            return

        self._on_saved(self._entry_date)
        self._close()


def _get_text(widget: tk.Text) -> str:
    return widget.get("1.0", "end").rstrip("\n")


def _set_text(widget: tk.Text, value: str) -> None:
    widget.delete("1.0", "end")
    widget.insert("1.0", value or "")



