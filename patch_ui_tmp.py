from pathlib import Path
import re

HABIT_BLOCK = r"""
    def _apply_habit_button_styles(self) -> None:
        for habit, btn in self._habit_buttons.items():
            color = HABIT_COLORS.get(habit, "#ddd")
            fg = _contrast_text_color(color)

            var = self._habit_vars.get(habit)
            selected = bool(var.get()) if var is not None else False
            btn.configure(
                bg=color,
                activebackground=color,
                fg=fg,
                activeforeground=fg,
                disabledforeground=fg,
                relief="sunken" if selected else "raised",
            )
"""

MOOD_BLOCK = r"""
    def _apply_mood_button_styles(self) -> None:
        selected = self._mood_var.get()
        for mood, btn in self._mood_buttons.items():
            color = MOOD_COLORS.get(mood, "#ddd")
            fg = _contrast_text_color(color)
            if mood == selected:
                btn.configure(
                    bg=color,
                    activebackground=color,
                    fg=fg,
                    activeforeground=fg,
                    disabledforeground=fg,
                    relief="sunken",
                )
            else:
                btn.configure(
                    bg=color,
                    activebackground=color,
                    fg=fg,
                    activeforeground=fg,
                    disabledforeground=fg,
                    relief="raised",
                )
"""

def main() -> None:
    p = Path("app/ui.py")
    t = p.read_text(encoding="utf-8")

    t = t.replace("top.columnconfigure(4, weight=1)", "top.columnconfigure(3, weight=1)")

    t = re.sub(
        r"(\n\s*self\._selected_var = tk\.StringVar\(value=\"\"\)\r?\n)"
        r"\s*ttk\.Label\(top, textvariable=self\._selected_var, style=\"Secondary\.TLabel\"\)\.grid\(\r?\n"
        r"\s*row=0, column=3, padx=\(10, 0\), sticky=\"w\"\r?\n"
        r"\s*\)\r?\n",
        r"\1",
        t,
        count=1,
    )
    t = re.sub(
        r'(cal_box = ttk\\.LabelFrame\\(body, text="[^"]*"\\)\\r?\\n        cal_box\\.grid\\(row=0, column=0, sticky="ns", padx=\\(0, 10\\)\\)\\r?\\n)',
        r'\\1\\n        ttk.Label(cal_box, textvariable=self._selected_var, style="Secondary.TLabel").grid(\\n            row=0, column=0, padx=10, pady=(10, 0), sticky="w"\\n        )\\n',
        t,
        count=1,
    )

    t = t.replace(
        "days_row.grid(row=0, column=0, padx=10, pady=(10, 0))",
        "days_row.grid(row=1, column=0, padx=10, pady=(6, 0))",
    )
    t = t.replace(
        "self._days_grid.grid(row=1, column=0, padx=10, pady=(6, 10))",
        "self._days_grid.grid(row=2, column=0, padx=10, pady=(6, 10))",
    )

    t = re.sub(
        r"(?s)\n    def _apply_habit_button_styles\(self\) -> None:.*?\n\n    def _apply_mood_button_styles",
        "\\n" + HABIT_BLOCK + "\\n\\n    def _apply_mood_button_styles",
        t,
        count=1,
    )
    t = re.sub(
        r"(?s)\n    def _apply_mood_button_styles\(self\) -> None:.*?\n\n    def _close",
        "\\n" + MOOD_BLOCK + "\\n\\n    def _close",
        t,
        count=1,
    )

    p.write_text(t, encoding="utf-8")

if __name__ == "__main__":
    main()



