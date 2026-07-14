"""Hakedilen Prim — Excel Bonus_Bertay AB:AM salt okunur hesaplama görünümü."""

from __future__ import annotations

import tkinter as tk

from bonus_calculator import calculate_bonus, compute_earned_summary
from constants import GRID_YEAR_END_TARGETS
from db import get_employee_bonus_targets, list_achievement_rows
from utils import format_money
from views.theme import EXCEL, FESTO_BLUE, show_festo_popup_menu

_TITLE_FONT = ("Segoe UI", 12, "bold")
_CELL_FONT = ("Segoe UI", 11)
_CELL_FONT_BOLD = ("Segoe UI", 11, "bold")
_NAME_FONT = ("Segoe UI", 11, "bold")
_HEADER_H = 30
_GROUP_H = 28
_DATA_H = 34
_DATA_ROW_START = 3

_W = {
    "name": 168,
    "dept": 112,
    "func": 96,
    "slot": 100,
    "total": 138,
    "payout": 118,
}
_FIXED_KEYS = ("name", "dept", "func")
_FIXED_LABELS = ("Ad", "Bölüm", "Function")
_NUM_FIXED = len(_FIXED_KEYS)
_SLOT_COL_START = _NUM_FIXED
_DEPARTMENT_FILTER_ALL = "Hepsi"


class EarnedGridPanel(tk.Frame):
    """Prim Planı + Gerçekleşme verilerinden Excel AB:AM hakedilen tutarları."""

    def __init__(self, parent: tk.Misc, admin) -> None:
        super().__init__(parent, bg=EXCEL["bg"])
        self.admin = admin
        self.employee_rows: list[dict] = []
        self._body_spacer: tk.Frame | None = None
        self.dept_header_label: tk.Label | None = None
        self.period_header_label: tk.Label | None = None
        self.period_payout_header: tk.Label | None = None
        self.payout_col_header: tk.Label | None = None
        self.topic_headers: list[tk.Label] = []

        self.table = tk.Frame(self, bg=EXCEL["bg"])
        self.table.pack(fill="both", expand=True)
        self._configure_table_columns(self.table)
        self.table.grid_rowconfigure(0, minsize=_HEADER_H, weight=0)
        self.table.grid_rowconfigure(1, minsize=_GROUP_H, weight=0)
        self.table.grid_rowconfigure(2, minsize=_HEADER_H, weight=0)
        self._build_grid_headers()

    def _slot_col(self, slot: int) -> int:
        return _SLOT_COL_START + slot

    def _total_col(self) -> int:
        return _SLOT_COL_START + self.admin._total_slot_count()

    def _payout_col(self) -> int:
        return self._total_col() + 1

    def _num_cols(self) -> int:
        return _NUM_FIXED + self.admin._total_slot_count() + 2

    def _configure_table_columns(self, parent: tk.Misc) -> None:
        for col, key in enumerate(_FIXED_KEYS):
            parent.grid_columnconfigure(col, minsize=_W[key], weight=0, uniform="earned_fixed")
        for slot in range(self.admin._total_slot_count()):
            parent.grid_columnconfigure(
                self._slot_col(slot), minsize=_W["slot"], weight=1, uniform="earned_slot"
            )
        parent.grid_columnconfigure(self._total_col(), minsize=_W["total"], weight=0)
        parent.grid_columnconfigure(self._payout_col(), minsize=_W["payout"], weight=0)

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
        self.dept_header_label = None
        self.period_header_label = None
        self.period_payout_header = None
        self.payout_col_header = None
        self._configure_table_columns(self.table)
        self.table.grid_rowconfigure(0, minsize=_HEADER_H, weight=0)
        self.table.grid_rowconfigure(1, minsize=_GROUP_H, weight=0)
        self.table.grid_rowconfigure(2, minsize=_HEADER_H, weight=0)
        self._build_grid_headers()
        self.load_rows()

    def _build_grid_headers(self) -> None:
        period_code = self.admin.period_code
        q_slots = self.admin.visible_quarter_slots
        total_slots = self.admin._total_slot_count()

        self.period_header_label = tk.Label(
            self.table,
            text=f"Period  {period_code}",
            font=_TITLE_FONT,
            bg=FESTO_BLUE,
            fg="#FFFFFF",
            relief="flat",
            anchor="center",
        )
        self.period_header_label.grid(row=0, column=0, columnspan=_NUM_FIXED, sticky="nsew", padx=1, pady=1)

        tk.Label(
            self.table,
            text="HAKEDİLEN PRİM",
            font=_TITLE_FONT,
            bg=EXCEL["header_green"],
            fg="#FFFFFF",
            relief="flat",
        ).grid(
            row=0,
            column=_SLOT_COL_START,
            columnspan=total_slots + 2,
            sticky="nsew",
            padx=1,
            pady=1,
        )

        # Kullanıcı bilgi başlıkları: satır 1–2 birleşik (boş gri alan yok)
        for col, label in enumerate(_FIXED_LABELS):
            if col == 1:
                self.dept_header_label = tk.Label(
                    self.table,
                    text="Bölüm",
                    font=_CELL_FONT_BOLD,
                    bg=EXCEL["header"],
                    fg=EXCEL["text"],
                    relief="flat",
                    anchor="center",
                    padx=10,
                    cursor="hand2",
                )
                self.dept_header_label.grid(
                    row=1, column=col, rowspan=2, sticky="nsew", padx=1, pady=1
                )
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
                padx=10,
            ).grid(row=1, column=col, rowspan=2, sticky="nsew", padx=1, pady=1)

        if q_slots > 0:
            tk.Label(
                self.table,
                text="Çeyreklerde Ödenecek",
                font=_CELL_FONT_BOLD,
                bg=EXCEL["header_green_light"],
                fg=EXCEL["text"],
                relief="flat",
            ).grid(
                row=1,
                column=_SLOT_COL_START,
                columnspan=q_slots,
                sticky="nsew",
                padx=1,
                pady=1,
            )

        if GRID_YEAR_END_TARGETS > 0:
            tk.Label(
                self.table,
                text="Yıl Sonu Ödenecek",
                font=_CELL_FONT_BOLD,
                bg=EXCEL["header_blue"],
                fg=EXCEL["text"],
                relief="flat",
            ).grid(
                row=1,
                column=_SLOT_COL_START + q_slots,
                columnspan=GRID_YEAR_END_TARGETS,
                sticky="nsew",
                padx=1,
                pady=1,
            )

        tk.Label(
            self.table,
            text="Toplam",
            font=_CELL_FONT_BOLD,
            bg=EXCEL["header_green_light"],
            fg=EXCEL["text"],
            relief="flat",
        ).grid(row=1, column=self._total_col(), sticky="nsew", padx=1, pady=1)

        self.period_payout_header = tk.Label(
            self.table,
            text=f"{period_code} Ödenecek",
            font=_CELL_FONT_BOLD,
            bg=EXCEL["header_green_light"],
            fg=EXCEL["text"],
            relief="flat",
        )
        self.period_payout_header.grid(row=1, column=self._payout_col(), sticky="nsew", padx=1, pady=1)

        header_row = 2
        self.topic_headers = []
        for slot in range(total_slots):
            col = self._slot_col(slot)
            year_end = self.admin._is_year_end_slot(slot)
            bg = EXCEL["header_blue"] if year_end else EXCEL["header_green_light"]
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

        tk.Label(
            self.table,
            text="Toplam Hak Edilen",
            font=_CELL_FONT_BOLD,
            bg=EXCEL["header"],
            fg=EXCEL["text"],
            relief="flat",
            wraplength=_W["total"] - 12,
        ).grid(row=header_row, column=self._total_col(), sticky="nsew", padx=1, pady=1)

        self.payout_col_header = tk.Label(
            self.table,
            text=f"{period_code} Ödenecek",
            font=_CELL_FONT_BOLD,
            bg=EXCEL["header"],
            fg=EXCEL["text"],
            relief="flat",
            wraplength=_W["payout"] - 12,
        )
        self.payout_col_header.grid(row=header_row, column=self._payout_col(), sticky="nsew", padx=1, pady=1)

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
        if self.period_header_label is not None:
            self.period_header_label.configure(text=f"Period  {self.admin.period_code}")
        if self.period_payout_header is not None:
            self.period_payout_header.configure(text=f"{self.admin.period_code} Ödenecek")
        if self.payout_col_header is not None:
            self.payout_col_header.configure(text=f"{self.admin.period_code} Ödenecek")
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
            font=_NAME_FONT,
            bg=bg,
            fg=FESTO_BLUE,
            anchor="w",
            padx=12,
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
                padx=8,
                relief="flat",
            ).grid(row=row_idx, column=col, sticky="nsew", padx=1, pady=1)

        widgets["name"] = name_lbl
        widgets["earned"] = []

        for slot in range(self.admin._total_slot_count()):
            col = self._slot_col(slot)
            year_end = self.admin._is_year_end_slot(slot)
            cell_bg = EXCEL["header_blue"] if year_end and index % 2 == 0 else bg
            if year_end and index % 2:
                cell_bg = "#F2F8FC"
            lbl = tk.Label(
                self.table,
                text="—",
                font=_CELL_FONT,
                bg=cell_bg,
                fg=EXCEL["text"],
                anchor="e",
                padx=10,
                relief="flat",
            )
            lbl.grid(row=row_idx, column=col, sticky="nsew", padx=1, pady=1)
            widgets["earned"].append(lbl)

        total_lbl = tk.Label(
            self.table,
            text="—",
            font=_CELL_FONT_BOLD,
            bg=bg,
            fg=EXCEL["text"],
            anchor="e",
            padx=10,
            relief="flat",
        )
        total_lbl.grid(row=row_idx, column=self._total_col(), sticky="nsew", padx=1, pady=1)

        payout_lbl = tk.Label(
            self.table,
            text="—",
            font=_CELL_FONT_BOLD,
            bg=bg,
            fg=EXCEL["success"],
            anchor="e",
            padx=10,
            relief="flat",
        )
        payout_lbl.grid(row=row_idx, column=self._payout_col(), sticky="nsew", padx=1, pady=1)

        widgets["total"] = total_lbl
        widgets["payout"] = payout_lbl
        self.table.grid_rowconfigure(row_idx, minsize=_DATA_H, weight=0)
        return widgets

    def _populate_row(self, row: dict, employee_id: int, period_code: str) -> None:
        targets = get_employee_bonus_targets(employee_id, period_code)
        target_by_no = {int(t["target_no"]): t for t in targets}
        achievements = {
            int(item["target_no"]): item for item in list_achievement_rows(employee_id, period_code)
        }

        calc_entries: list[tuple[float, str, float | None, str]] = []

        for slot in range(self.admin._total_slot_count()):
            target_no = self.admin._slot_target_no(slot)
            earned_lbl = row["earned"][slot]
            target = target_by_no.get(target_no)
            amount = float(target["target_amount"]) if target and target.get("target_amount") else 0.0
            ach = achievements.get(target_no)
            rate = float(ach["achievement_rate"]) if ach and ach.get("achievement_rate") is not None else None

            if amount <= 0 or rate is None:
                earned_lbl.configure(text="—", fg=EXCEL["text_muted"])
                continue

            bonus_type = target.get("bonus_type") or self.admin._meta_for_slot(slot)["bonus_type"]
            payment = target.get("payment_period") or self.admin._meta_for_slot(slot)["payment_period"]
            earned = calculate_bonus(amount, rate, bonus_type, period_code)
            earned_lbl.configure(
                text=format_money(earned),
                fg=EXCEL["text"] if earned else EXCEL["text_muted"],
            )
            calc_entries.append((amount, payment, rate, bonus_type))

        summary = compute_earned_summary(calc_entries, period_code)
        if summary["has_achievements"]:
            row["total"].configure(text=format_money(float(summary["total_earned"])), fg=EXCEL["text"])
            row["payout"].configure(
                text=format_money(float(summary["quarter_period_payout"])),
                fg=EXCEL["success"],
            )
        else:
            row["total"].configure(text="—", fg=EXCEL["text_muted"])
            row["payout"].configure(text="—", fg=EXCEL["text_muted"])

    def _ensure_body_spacer(self) -> None:
        spacer_row = _DATA_ROW_START + len(self.employee_rows)
        if self._body_spacer is not None:
            self._body_spacer.grid_forget()
        self._body_spacer = tk.Frame(self.table, bg=EXCEL["bg"])
        self._body_spacer.grid(row=spacer_row, column=0, columnspan=self._num_cols(), sticky="nsew")
        self.table.grid_rowconfigure(spacer_row, weight=1)
