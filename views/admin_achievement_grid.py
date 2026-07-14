"""Gerçekleşme oranı girişi — Excel Bonus_Bertay Gerçekleşme (R:X) + AL/AM sütunları."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox

from bonus_calculator import calculate_bonus, compute_earned_summary
from db import (
    get_employee_bonus_targets,
    list_achievement_rows,
    save_bonus_result_from_achievement,
)
from utils import format_achievement_input, format_decimal_input, format_money, parse_achievement_rate
from views.common import department_label
from views.theme import EXCEL, FESTO_BLUE, show_festo_popup_menu

_CELL_FONT = ("Segoe UI", 10)
_CELL_FONT_BOLD = ("Segoe UI", 10, "bold")
_CELL_H = 28
_META_H = 26
_DATA_H = 36
_DATA_ROW_START = 4

_W = {
    "name": 120,
    "dept": 58,
    "func": 58,
    "total_earned": 100,
    "quarter_pay": 96,
    "year_end_earned": 96,
}
_ACH_FIXED_KEYS = tuple(_W)
_ACH_FIXED_LABELS = (
    "Ad",
    "Bölüm",
    "Function",
    "Toplam Hak Edilen",
    "Çeyrek Ödemesi",
    "Yılsonu Hak Edilen",
)
_NUM_FIXED = len(_ACH_FIXED_KEYS)
_SLOT_COL_START = _NUM_FIXED
_DEPARTMENT_FILTER_ALL = "Hepsi"


class AchievementGridPanel(tk.Frame):
    """Prim planı ile aynı düzen; hücrelerde plan tutarı + gerçekleşme % girişi."""

    def __init__(self, parent: tk.Misc, admin) -> None:
        super().__init__(parent, bg=EXCEL["bg"])
        self.admin = admin
        self.employee_rows: list[dict] = []
        self._body_spacer: tk.Frame | None = None
        self.dept_header_label: tk.Label | None = None
        self.period_header_label: tk.Label | None = None
        self.topic_headers: list[tk.Label] = []

        self.table = tk.Frame(self, bg=EXCEL["bg"])
        self.table.pack(fill="both", expand=True)
        self._configure_table_columns(self.table)
        for r in range(_DATA_ROW_START):
            self.table.grid_rowconfigure(r, minsize=_META_H if r < 3 else _CELL_H, weight=0)
        self._build_grid_headers()

    def _slot_col(self, slot: int) -> int:
        return _SLOT_COL_START + slot

    def _num_cols(self) -> int:
        return _NUM_FIXED + self.admin._total_slot_count()

    def _configure_table_columns(self, parent: tk.Misc) -> None:
        for col, key in enumerate(_ACH_FIXED_KEYS):
            parent.grid_columnconfigure(col, minsize=_W[key], weight=0)
        for slot in range(self.admin._total_slot_count()):
            parent.grid_columnconfigure(self._slot_col(slot), minsize=76, weight=1)

    @staticmethod
    def _grid_border(parent: tk.Misc, row: int, col: int) -> tk.Frame:
        wrap = tk.Frame(parent, bg=EXCEL["border"], bd=0)
        wrap.grid(row=row, column=col, sticky="nsew", padx=0, pady=0)
        inner = tk.Frame(wrap, bg=EXCEL["row"])
        inner.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)
        return inner

    @staticmethod
    def _cell_entry(parent: tk.Misc, *, bg: str, justify: str = "center") -> tk.Entry:
        return tk.Entry(
            parent,
            font=_CELL_FONT,
            bg=bg,
            fg=EXCEL["text"],
            relief="solid",
            borderwidth=1,
            highlightthickness=0,
            justify=justify,
            width=6,
        )

    def _slot_header_text(self, slot: int) -> str:
        headers = self.admin.meta_widgets.get("topic_header", [])
        if slot < len(headers):
            return headers[slot].cget("text")
        return self.admin._slot_label(slot)

    def rebuild_and_load(self) -> None:
        self.clear_rows()
        for child in list(self.table.winfo_children()):
            child.destroy()
        self.topic_headers = []
        self._configure_table_columns(self.table)
        for r in range(_DATA_ROW_START):
            self.table.grid_rowconfigure(r, minsize=_META_H if r < 3 else _CELL_H, weight=0)
        self._build_grid_headers()
        self.load_rows()

    def _build_grid_headers(self) -> None:
        period_code = self.admin.period_code
        self.period_header_label = tk.Label(
            self.table,
            text=f"Period  {period_code}",
            font=_CELL_FONT_BOLD,
            bg=FESTO_BLUE,
            fg="#FFFFFF",
            relief="flat",
            anchor="center",
        )
        self.period_header_label.grid(row=0, column=0, columnspan=_NUM_FIXED, sticky="nsew", padx=1, pady=1)

        tk.Label(
            self.table,
            text="GERÇEKLEŞME",
            font=_CELL_FONT_BOLD,
            bg=EXCEL["header_yellow"],
            fg=EXCEL["text"],
            relief="flat",
        ).grid(
            row=0,
            column=_SLOT_COL_START,
            columnspan=self.admin.visible_quarter_slots,
            sticky="nsew",
            padx=1,
            pady=1,
        )

        from constants import GRID_YEAR_END_TARGETS

        tk.Label(
            self.table,
            text="YIL SONU",
            font=_CELL_FONT_BOLD,
            bg=EXCEL["header_blue"],
            fg=EXCEL["text"],
            relief="flat",
        ).grid(
            row=0,
            column=_SLOT_COL_START + self.admin.visible_quarter_slots,
            columnspan=GRID_YEAR_END_TARGETS,
            sticky="nsew",
            padx=1,
            pady=1,
        )

        meta_labels = ("Hedef Tutarı (plan)", "Gerçekleşme %")
        for i, label in enumerate(meta_labels):
            tk.Label(
                self.table,
                text=label,
                font=_CELL_FONT,
                bg=EXCEL["frozen_bg"],
                fg=EXCEL["text_muted"],
                relief="flat",
                anchor="w",
                padx=8,
            ).grid(row=i + 1, column=0, columnspan=_NUM_FIXED, sticky="nsew", padx=1, pady=1)

        header_row = _DATA_ROW_START - 1
        for col, label in enumerate(_ACH_FIXED_LABELS):
            if col == 1:
                self.dept_header_label = tk.Label(
                    self.table,
                    text="Bölüm",
                    font=_CELL_FONT_BOLD,
                    bg=EXCEL["header"],
                    fg=EXCEL["text"],
                    relief="flat",
                    anchor="center",
                    padx=6,
                    cursor="hand2",
                )
                self.dept_header_label.grid(row=header_row, column=col, sticky="nsew", padx=1, pady=1)
                self.dept_header_label.bind("<Button-1>", lambda _e: self._pick_department_filter())
                self._update_dept_header_label()
                continue
            tk.Label(
                self.table,
                text=label,
                font=_CELL_FONT_BOLD,
                bg=EXCEL["header"],
                fg=EXCEL["text"],
                relief="flat",
                anchor="w" if col == 0 else "center",
                padx=6,
            ).grid(row=header_row, column=col, sticky="nsew", padx=1, pady=1)

        self.topic_headers = []
        for slot in range(self.admin._total_slot_count()):
            col = self._slot_col(slot)
            year_end = self.admin._is_year_end_slot(slot)
            bg = EXCEL["header_blue"] if year_end else EXCEL["header_yellow"]
            header_lbl = tk.Label(
                self.table,
                text=self._slot_header_text(slot),
                font=_CELL_FONT_BOLD,
                bg=bg,
                fg=EXCEL["text"],
                relief="flat",
            )
            header_lbl.grid(row=header_row, column=col, sticky="nsew", padx=1, pady=1)
            self.topic_headers.append(header_lbl)

    def _update_dept_header_label(self) -> None:
        if self.dept_header_label is None:
            return
        if self.admin.department_filter == _DEPARTMENT_FILTER_ALL:
            self.dept_header_label.configure(text="Bölüm", bg=EXCEL["header"], fg=EXCEL["text"])
        else:
            self.dept_header_label.configure(
                text=self.admin.department_filter,
                bg=FESTO_BLUE,
                fg="#FFFFFF",
            )

    def _pick_department_filter(self) -> None:
        if self.dept_header_label is None:
            return
        items = [
            (dept, lambda d=dept: self.admin._set_department_filter(d))
            for dept in self.admin._department_options()
        ]
        show_festo_popup_menu(self.admin, self.dept_header_label, items)

    def refresh_headers(self) -> None:
        if hasattr(self, "period_header_label") and self.period_header_label:
            self.period_header_label.configure(text=f"Period  {self.admin.period_code}")
        for slot, header in enumerate(self.topic_headers):
            header.configure(text=self._slot_header_text(slot))
        self._update_dept_header_label()

    def load_rows(self) -> None:
        self.clear_rows()
        employees = self.admin._filtered_employees()
        period_code = self.admin.period_code
        for index, employee in enumerate(employees):
            row = self._build_employee_row(employee, index)
            self._populate_row(row, employee["id"], period_code)
            self.employee_rows.append(row)
        self._ensure_body_spacer()

    def clear_rows(self) -> None:
        if self._body_spacer is not None:
            self._body_spacer.destroy()
            self._body_spacer = None
        for child in list(self.table.winfo_children()):
            info = child.grid_info()
            if info and int(info.get("row", 0)) >= _DATA_ROW_START:
                child.destroy()
        self.employee_rows.clear()

    def _build_employee_row(self, employee: dict, index: int) -> dict:
        bg = EXCEL["row_alt"] if index % 2 else EXCEL["row"]
        row_idx = _DATA_ROW_START + index
        widgets: dict = {"employee_id": employee["id"], "grid_row": row_idx}

        name_lbl = tk.Label(
            self.table,
            text=employee["full_name"],
            font=_CELL_FONT,
            bg=bg,
            fg=FESTO_BLUE,
            anchor="w",
            padx=8,
            relief="flat",
            cursor="hand2",
        )
        name_lbl.grid(row=row_idx, column=0, sticky="nsew", padx=1, pady=1)
        name_lbl.bind("<Button-1>", lambda _e: self.admin._open_employee_detail(widgets))

        for col, key in enumerate(("dept", "func"), start=1):
            val = employee.get("department" if key == "dept" else "position") or ""
            tk.Label(
                self.table,
                text=val,
                font=_CELL_FONT,
                bg=bg,
                fg=EXCEL["text"],
                anchor="center",
                relief="flat",
            ).grid(row=row_idx, column=col, sticky="nsew", padx=1, pady=1)

        total_lbl = tk.Label(
            self.table, text="—", font=_CELL_FONT, bg=bg, fg=EXCEL["text"], anchor="e", padx=6, relief="flat"
        )
        total_lbl.grid(row=row_idx, column=3, sticky="nsew", padx=1, pady=1)

        q_pay_lbl = tk.Label(
            self.table,
            text="—",
            font=_CELL_FONT,
            bg=bg,
            fg=EXCEL["text_muted"],
            anchor="e",
            padx=6,
            relief="flat",
        )
        q_pay_lbl.grid(row=row_idx, column=4, sticky="nsew", padx=1, pady=1)

        ys_lbl = tk.Label(
            self.table,
            text="—",
            font=_CELL_FONT,
            bg=bg,
            fg=EXCEL["text_muted"],
            anchor="e",
            padx=6,
            relief="flat",
        )
        ys_lbl.grid(row=row_idx, column=5, sticky="nsew", padx=1, pady=1)

        widgets.update({"name": name_lbl, "total_earned": total_lbl, "quarter_pay": q_pay_lbl, "year_end": ys_lbl})
        widgets["amounts"] = []
        widgets["rates"] = []

        for slot in range(self.admin._total_slot_count()):
            col = self._slot_col(slot)
            cell = self._grid_border(self.table, row_idx, col)
            cell.configure(bg=bg)

            amount_lbl = tk.Label(
                cell,
                text="—",
                font=("Segoe UI", 8),
                bg=bg,
                fg=EXCEL["text_muted"],
                anchor="e",
            )
            amount_lbl.pack(fill=tk.X, padx=3, pady=(2, 0))

            rate_e = self._cell_entry(cell, bg=bg, justify="center")
            rate_e.pack(fill=tk.X, padx=2, pady=(1, 3))
            rate_e.configure(fg=EXCEL["text_muted"], state="disabled")
            rate_e.bind("<FocusIn>", lambda _e, entry=rate_e: entry.configure(fg=EXCEL["text"]))
            rate_e.bind("<FocusOut>", lambda _e, entry=rate_e: self._dim_if_empty(entry))
            rate_e.bind("<KeyRelease>", lambda _e, r=widgets: self._recalc_row(r))

            widgets["amounts"].append(amount_lbl)
            widgets["rates"].append(rate_e)

        self.table.grid_rowconfigure(row_idx, minsize=_DATA_H, weight=0)
        return widgets

    @staticmethod
    def _dim_if_empty(entry: tk.Entry) -> None:
        if not entry.get().strip():
            entry.configure(fg=EXCEL["text_muted"])

    def _populate_row(self, row: dict, employee_id: int, period_code: str) -> None:
        targets = get_employee_bonus_targets(employee_id, period_code)
        target_by_no = {int(t["target_no"]): t for t in targets}
        achievements = {
            int(item["target_no"]): item for item in list_achievement_rows(employee_id, period_code)
        }

        for slot in range(self.admin._total_slot_count()):
            target_no = self.admin._slot_target_no(slot)
            amount_lbl = row["amounts"][slot]
            rate_e = row["rates"][slot]
            rate_e.delete(0, tk.END)

            target = target_by_no.get(target_no)
            amount = float(target["target_amount"]) if target and target.get("target_amount") else 0.0
            if amount > 0:
                amount_lbl.configure(text=format_decimal_input(amount))
                rate_e.configure(state="normal")
            else:
                amount_lbl.configure(text="—")
                rate_e.configure(state="disabled", fg=EXCEL["text_muted"])
                continue

            ach = achievements.get(target_no)
            if ach and ach.get("achievement_rate") is not None:
                rate_e.insert(0, format_achievement_input(float(ach["achievement_rate"])))
                rate_e.configure(fg=EXCEL["text"])

        self._recalc_row(row)

    def _parse_optional_rate(self, text: str) -> float | None:
        raw = text.strip()
        if not raw:
            return None
        try:
            return parse_achievement_rate(raw)
        except ValueError:
            return None

    def _target_amount_for_slot(self, row: dict, slot: int) -> float:
        text = row["amounts"][slot].cget("text").strip()
        if not text or text == "—":
            return 0.0
        try:
            from utils import parse_decimal

            return float(parse_decimal(text.replace("—", "")))
        except ValueError:
            return 0.0

    def _recalc_row(self, row: dict) -> None:
        period_code = self.admin.period_code
        calc_entries: list[tuple[float, str, float | None, str]] = []

        for slot in range(self.admin._total_slot_count()):
            amount = self._target_amount_for_slot(row, slot)
            if amount <= 0:
                continue
            rate = self._parse_optional_rate(row["rates"][slot].get())
            meta = self.admin._meta_for_slot(slot)
            calc_entries.append((amount, meta["payment_period"], rate, meta["bonus_type"]))

        earned = compute_earned_summary(calc_entries, period_code)
        row["total_earned"].configure(
            text=format_money(float(earned["total_earned"])) if earned["has_achievements"] else "—"
        )
        row["quarter_pay"].configure(
            text=format_money(float(earned["quarter_period_payout"]))
            if earned["has_achievements"]
            else "—"
        )
        row["year_end"].configure(
            text=format_money(float(earned["year_end_earned"]))
            if earned["year_end_earned"]
            else "—"
        )

    def _ensure_body_spacer(self) -> None:
        spacer_row = _DATA_ROW_START + len(self.employee_rows)
        if self._body_spacer is not None:
            self._body_spacer.grid_forget()
        self._body_spacer = tk.Frame(self.table, bg=EXCEL["bg"])
        self._body_spacer.grid(row=spacer_row, column=0, columnspan=self._num_cols(), sticky="nsew")
        self.table.grid_rowconfigure(spacer_row, weight=1)

    def save_all(self) -> tuple[str, list[str]]:
        period_code = self.admin.period_code
        saved_employees = 0
        saved_achievements = 0
        errors: list[str] = []

        for row in self.employee_rows:
            employee_id = row["employee_id"]
            employee_name = row["name"].cget("text")
            has_any = False

            for slot in range(self.admin._total_slot_count()):
                amount = self._target_amount_for_slot(row, slot)
                if amount <= 0:
                    continue
                rate = self._parse_optional_rate(row["rates"][slot].get())
                if rate is None:
                    continue

                target_no = self.admin._slot_target_no(slot)
                meta = self.admin._meta_for_slot(slot)
                try:
                    earned = calculate_bonus(amount, rate, meta["bonus_type"], period_code)
                    save_bonus_result_from_achievement(
                        employee_id,
                        period_code,
                        target_no,
                        meta["target_name"],
                        meta["payment_period"],
                        amount,
                        rate,
                        meta["bonus_type"],
                        earned,
                    )
                    saved_achievements += 1
                    has_any = True
                except Exception as exc:
                    errors.append(f"{employee_name} · {self.admin._slot_label(slot)}: {exc}")

            if has_any:
                saved_employees += 1
            self._recalc_row(row)

        summary = f"{period_code} gerçekleşme kaydedildi — {saved_employees} çalışan, {saved_achievements} hedef"
        return summary, errors
