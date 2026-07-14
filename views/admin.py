"""Yönetici arayüzü — Excel şablonu ile uyumlu tek sayfa veri girişi."""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import customtkinter as ctk
from PIL import Image, ImageEnhance

from bonus_calculator import calculate_bonus, compute_plan_totals, is_year_end_payment
from constants import (
    ACHIEVEMENT_PERIODS,
    BONUS_TYPES,
    DEFAULT_BONUS_TYPE,
    DEFAULT_VISIBLE_TARGET_SLOTS,
    FESTO_START_IMAGE,
    GRID_QUARTER_TARGETS,
    GRID_YEAR_END_TARGETS,
    NONE_TOPIC_LABEL,
    PAYMENT_PERIODS,
    PERIOD_QUARTER,
    PERIOD_YEAR_END,
)
from db import (
    add_employee_with_user,
    deactivate_employee,
    employee_has_stored_data,
    get_employee_bonus_profile,
    get_employee_bonus_summary,
    get_employee_bonus_targets,
    get_employee_record,
    list_achievement_rows,
    list_all_achievement_rows,
    list_employee_bonus_history,
    list_employees,
    list_inactive_employees,
    list_topics,
    save_bonus_result_from_achievement,
    save_employee_bonus_plan,
)
from views.admin_achievement_grid import AchievementGridPanel
from views.admin_earned_grid import EarnedGridPanel
from views.admin_topics import TopicsPanel
from excel_import import import_bonus_excel
from utils import (
    format_decimal_input,
    format_money,
    format_percent,
    parse_decimal,
)
from views.common import department_label, make_entry
from views.splash import resolve_asset
from views.theme import (
    COLORS,
    EXCEL,
    FESTO_BLUE,
    FESTO_NAVY,
    FONTS,
    NOTEBOOK_STYLE,
    TREEVIEW_STYLE,
    _TTK_COMBO,
    festo_bordered_frame,
    FestoDropdownButton,
    festo_nav_separator,
    festo_stat_tile,
    festo_toolbar_tab,
    ghost_button,
    primary_button,
    set_toolbar_tab_active,
    show_festo_dropdown,
    show_festo_popup_menu,
    toolbar_button,
)

_CELL_FONT = ("Segoe UI", 10)
_CELL_FONT_BOLD = ("Segoe UI", 10, "bold")
_CELL_H = 28
_META_H = 26
_DATA_H = 28

_W = {
    "name": 120,
    "dept": 58,
    "func": 58,
    "total": 86,
    "q_bonus": 96,
    "y_bonus": 86,
}
_FIXED_KEYS = ("name", "dept", "func", "total", "q_bonus", "y_bonus")
_FIXED_LABELS = ("Ad", "Bölüm", "Function", "Toplam Prim", "Çeyreklerde Prim", "Yılsonu Prim")
_NUM_FIXED = len(_FIXED_KEYS)
_SLOT_COL_START = _NUM_FIXED
_DEPARTMENT_FILTER_ALL = "Hepsi"


class _EmployeeAddDialog(ctk.CTkToplevel):
    def __init__(self, parent: tk.Misc, on_added) -> None:
        super().__init__(parent)
        self.on_added = on_added
        self.title("Çalışan Ekle")
        self.geometry("460x300")
        self.resizable(False, False)
        self.transient(parent.winfo_toplevel())
        self.grab_set()

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=24, pady=20)

        fields = (
            ("Ad Soyad", "name"),
            ("Bölüm", "department"),
            ("Function", "position"),
            ("Kullanıcı Adı", "username"),
            ("Geçici Şifre", "password"),
        )
        self.entries: dict[str, ctk.CTkEntry] = {}
        for row, (label, key) in enumerate(fields):
            ctk.CTkLabel(body, text=label, font=FONTS["small"], text_color=COLORS["text_muted"]).grid(
                row=row, column=0, sticky="w", pady=5
            )
            entry = make_entry(body, width=250, height=32, show="*" if key == "password" else None)
            entry.grid(row=row, column=1, sticky="ew", pady=5)
            self.entries[key] = entry
        body.grid_columnconfigure(1, weight=1)

        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.pack(fill="x", padx=24, pady=(0, 18))
        ghost_button(actions, text="İptal", width=90, command=self.destroy).pack(side="right", padx=(6, 0))
        primary_button(actions, text="Ekle", width=90, command=self._save).pack(side="right")

    def _save(self) -> None:
        try:
            add_employee_with_user(
                self.entries["name"].get(),
                self.entries["department"].get(),
                self.entries["position"].get(),
                self.entries["username"].get(),
                self.entries["password"].get(),
            )
            self.on_added()
            self.destroy()
            messagebox.showinfo("Başarılı", "Çalışan eklendi.")
        except Exception as exc:
            messagebox.showerror("Hata", str(exc))


class _ArchivedEmployeesDialog(ctk.CTkToplevel):
    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent)
        self.title("Arşivlenmiş Çalışanlar")
        self.geometry("720x460")
        self.minsize(600, 380)
        self.transient(parent.winfo_toplevel())
        self.grab_set()
        self.configure(fg_color=EXCEL["bg"])

        title_bar = tk.Frame(self, bg=EXCEL["toolbar_top"], height=40)
        title_bar.pack(fill="x")
        title_bar.pack_propagate(False)
        tk.Label(
            title_bar,
            text="ARŞİVLENMİŞ ÇALIŞANLAR",
            font=("Segoe UI", 9, "bold"),
            fg=EXCEL["text_muted"],
            bg=EXCEL["toolbar_top"],
        ).pack(side="left", padx=16, pady=10)
        tk.Frame(title_bar, bg=FESTO_BLUE, height=2).pack(side=tk.BOTTOM, fill=tk.X)

        content = tk.Frame(self, bg=EXCEL["bg"])
        content.pack(fill="both", expand=True, padx=16, pady=12)

        hint = tk.Label(
            content,
            text="Listeden çıkarılan çalışanların prim verileri burada saklanır. Detay için satıra çift tıklayın.",
            font=("Segoe UI", 9),
            fg=EXCEL["text_muted"],
            bg=EXCEL["bg"],
            anchor="w",
            wraplength=660,
            justify="left",
        )
        hint.pack(fill="x", pady=(0, 10))

        table_card = festo_bordered_frame(content)
        table_card.pack(fill="both", expand=True)
        table_inner = table_card._festo_inner  # type: ignore[attr-defined]

        cols = {
            "full_name": ("Ad Soyad", 200),
            "department": ("Bölüm", 120),
            "position": ("Function", 120),
            "created_at": ("Kayıt", 140),
            "has_data": ("Veri", 70),
        }
        wrap = tk.Frame(table_inner, bg=EXCEL["border"])
        wrap.pack(fill="both", expand=True, padx=6, pady=6)
        inner = tk.Frame(wrap, bg="#FFFFFF")
        inner.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)

        self.tree = ttk.Treeview(inner, columns=tuple(cols), show="headings", height=12, style=TREEVIEW_STYLE)
        scroll = ttk.Scrollbar(inner, orient="vertical", command=self.tree.yview, style="Festo.Vertical.TScrollbar")
        self.tree.configure(yscrollcommand=scroll.set)
        for key, (label, width) in cols.items():
            anchor = "w" if key == "full_name" else "center"
            self.tree.heading(key, text=label, anchor=anchor)
            self.tree.column(key, width=width, minwidth=width, anchor=anchor, stretch=key == "full_name")
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        self.employees: list[dict] = []
        self._load_rows()
        self.tree.bind("<Double-Button-1>", lambda _e: self._open_selected())
        self.tree.bind("<Return>", lambda _e: self._open_selected())

        footer = tk.Frame(self, bg=EXCEL["toolbar_top"], height=48)
        footer.pack(fill="x", side=tk.BOTTOM)
        footer.pack_propagate(False)
        tk.Frame(footer, bg=EXCEL["border"], height=1).pack(fill=tk.X)
        btn_row = tk.Frame(footer, bg=EXCEL["toolbar_top"])
        btn_row.pack(fill=tk.BOTH, expand=True, padx=16, pady=8)
        ghost_button(btn_row, text="Kapat", width=100, command=self.destroy).pack(side="right")
        primary_button(btn_row, text="Detayı Gör", width=110, command=self._open_selected).pack(side="right", padx=(0, 8))

    def _load_rows(self) -> None:
        self.tree.delete(*self.tree.get_children())
        self.employees = list_inactive_employees()
        for employee in self.employees:
            has_data = employee_has_stored_data(int(employee["id"]))
            self.tree.insert(
                "",
                "end",
                iid=str(employee["id"]),
                values=(
                    employee.get("full_name") or "—",
                    department_label(employee.get("department")),
                    (employee.get("position") or "").strip() or "—",
                    employee.get("created_at") or "—",
                    "Var" if has_data else "—",
                ),
            )

    def _open_selected(self) -> None:
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Bilgi", "Görüntülemek için bir çalışan seçin.")
            return
        employee_id = int(selected[0])
        employee = get_employee_record(employee_id)
        if employee is None:
            messagebox.showerror("Hata", "Çalışan kaydı bulunamadı.")
            return
        _EmployeeDetailDialog(self, employee, focus_period="Q1", archived=True)


_DETAIL_COLUMNS = {
    "target_no": ("#", 40),
    "target_name": ("Hedef", 200),
    "payment_period": ("Ödeme", 80),
    "target_amount": ("Tutar", 100),
    "bonus_type": ("Prim Tipi", 160),
    "achievement_rate": ("Gerçekleşme", 100),
    "earned_bonus": ("Hak Edilen", 110),
}

_HISTORY_COLUMNS = {
    "period": ("Dönem", 80),
    "target_name": ("Hedef", 180),
    "target_bonus": ("Hedef Prim", 100),
    "achievement_rate": ("Gerçekleşme", 100),
    "bonus_type": ("Prim Tipi", 150),
    "earned_bonus": ("Hak Edilen", 110),
    "created_at": ("Kayıt", 140),
}


class _EmployeeDetailDialog(ctk.CTkToplevel):
    def __init__(
        self,
        parent: tk.Misc,
        employee: dict,
        *,
        focus_period: str,
        archived: bool = False,
    ) -> None:
        super().__init__(parent)
        self.employee = employee
        self.focus_period = focus_period
        self.archived = archived or not bool(employee.get("is_active", 1))
        suffix = " (Arşiv)" if self.archived else ""
        self.title(f"Çalışan Detayı — {employee['full_name']}{suffix}")
        self.geometry("980x600")
        self.minsize(840, 500)
        self.transient(parent.winfo_toplevel())
        self.grab_set()
        self.configure(fg_color=EXCEL["bg"])
        self._build()
        focus_idx = (
            list(ACHIEVEMENT_PERIODS).index(focus_period) if focus_period in ACHIEVEMENT_PERIODS else 0
        )
        self.after(50, lambda: self.notebook.select(focus_idx))

    def _build(self) -> None:
        employee_id = int(self.employee["id"])
        profile = get_employee_bonus_profile(employee_id)
        summary = get_employee_bonus_summary(employee_id)
        total_bonus = float(profile["total_bonus"]) if profile and profile.get("total_bonus") else 0.0

        title_bar = tk.Frame(self, bg=EXCEL["toolbar_top"], height=40)
        title_bar.pack(fill="x")
        title_bar.pack_propagate(False)
        tk.Label(
            title_bar,
            text="ÇALIŞAN DETAYI",
            font=("Segoe UI", 9, "bold"),
            fg=EXCEL["text_muted"],
            bg=EXCEL["toolbar_top"],
        ).pack(side="left", padx=(16, 8), pady=10)
        tk.Label(title_bar, text="|", fg=EXCEL["border"], bg=EXCEL["toolbar_top"]).pack(side="left")
        tk.Label(
            title_bar,
            text=self.employee["full_name"],
            font=("Segoe UI", 10, "bold"),
            fg=EXCEL["text"],
            bg=EXCEL["toolbar_top"],
        ).pack(side="left", padx=10)
        if self.archived:
            tk.Label(
                title_bar,
                text="ARŞİV",
                font=("Segoe UI", 8, "bold"),
                fg="#FFFFFF",
                bg=EXCEL["text_muted"],
                padx=6,
                pady=1,
            ).pack(side="left", padx=(0, 8))
        tk.Frame(title_bar, bg=FESTO_BLUE, height=2).pack(side=tk.BOTTOM, fill=tk.X)

        content = tk.Frame(self, bg=EXCEL["bg"])
        content.pack(fill="both", expand=True, padx=16, pady=12)

        if self.archived:
            tk.Label(
                content,
                text="Bu çalışan listeden çıkarılmıştır. Prim planı ve geçmiş kayıtları arşivde saklanmaktadır.",
                font=("Segoe UI", 9),
                fg=EXCEL["text_muted"],
                bg=EXCEL["bg"],
                anchor="w",
                wraplength=900,
                justify="left",
            ).pack(fill="x", pady=(0, 8))

        summary_card = festo_bordered_frame(content)
        summary_card.pack(fill="x", pady=(0, 10))
        summary_inner = summary_card._festo_inner  # type: ignore[attr-defined]

        info_row = tk.Frame(summary_inner, bg="#FFFFFF")
        info_row.pack(fill="x", padx=14, pady=12)
        meta = (
            ("Bölüm", department_label(self.employee.get("department"))),
            ("Function", (self.employee.get("position") or "").strip() or "—"),
            (
                "Kullanıcı",
                self._display_username(self.employee.get("username")),
            ),
        )
        for idx, (label, value) in enumerate(meta):
            cell = tk.Frame(info_row, bg="#FFFFFF")
            cell.grid(row=0, column=idx, sticky="w", padx=(0, 28))
            tk.Label(cell, text=label, font=("Segoe UI", 9), fg=EXCEL["text_muted"], bg="#FFFFFF").pack(
                anchor="w"
            )
            tk.Label(cell, text=value, font=("Segoe UI", 10, "bold"), fg=EXCEL["text"], bg="#FFFFFF").pack(
                anchor="w", pady=(2, 0)
            )

        stats_row = tk.Frame(summary_inner, bg="#FFFFFF")
        stats_row.pack(fill="x", padx=14, pady=(0, 12))
        for col, (label, value, highlight) in enumerate(
            (
                ("Toplam Prim Planı", format_money(total_bonus) if total_bonus else "—", False),
                ("Toplam Hak Edilen", format_money(summary["total_earned"]), True),
                ("Kayıt Sayısı", str(summary["record_count"]), False),
            )
        ):
            festo_stat_tile(stats_row, label, value, highlight=highlight).grid(
                row=0, column=col, sticky="ew", padx=(0, 8 if col < 2 else 0)
            )
            stats_row.grid_columnconfigure(col, weight=1)

        table_card = festo_bordered_frame(content)
        table_card.pack(fill="both", expand=True)
        table_inner = table_card._festo_inner  # type: ignore[attr-defined]

        self.notebook = ttk.Notebook(table_inner, style=NOTEBOOK_STYLE)
        self.notebook.pack(fill="both", expand=True, padx=8, pady=8)

        self._period_trees: dict[str, ttk.Treeview] = {}
        for period in ACHIEVEMENT_PERIODS:
            frame = tk.Frame(self.notebook, bg="#FFFFFF")
            self.notebook.add(frame, text=period)
            tree = self._make_tree(frame)
            self._period_trees[period] = tree
            self._fill_period_tree(tree, employee_id, period)

        all_frame = tk.Frame(self.notebook, bg="#FFFFFF")
        self.notebook.add(all_frame, text="Tüm Dönemler")
        all_tree = self._make_tree(all_frame)
        for row in list_all_achievement_rows(employee_id):
            self._insert_target_row(all_tree, row)

        hist_frame = tk.Frame(self.notebook, bg="#FFFFFF")
        self.notebook.add(hist_frame, text="Prim Geçmişi")
        hist_tree = self._make_tree(hist_frame, _HISTORY_COLUMNS)
        for result in list_employee_bonus_history(employee_id):
            hist_tree.insert(
                "",
                "end",
                values=(
                    result.get("period") or "—",
                    result.get("target_name") or "—",
                    format_money(result.get("target_bonus")),
                    format_percent(float(result["achievement_rate"]))
                    if result.get("achievement_rate") is not None
                    else "—",
                    result.get("bonus_type") or "—",
                    format_money(result.get("earned_bonus")),
                    result.get("created_at") or "—",
                ),
            )

        footer = tk.Frame(self, bg=EXCEL["toolbar_top"], height=48)
        footer.pack(fill="x", side=tk.BOTTOM)
        footer.pack_propagate(False)
        tk.Frame(footer, bg=EXCEL["border"], height=1).pack(fill=tk.X)
        btn_row = tk.Frame(footer, bg=EXCEL["toolbar_top"])
        btn_row.pack(fill=tk.BOTH, expand=True, padx=16, pady=8)
        primary_button(btn_row, text="Kapat", width=100, command=self.destroy).pack(side="right")

    @staticmethod
    def _display_username(username: str | None) -> str:
        value = (username or "").strip()
        if not value or "__inactive__" in value:
            return "— (pasif)"
        return value

    def _make_tree(
        self,
        parent: tk.Misc,
        columns: dict[str, tuple[str, int]] | None = None,
    ) -> ttk.Treeview:
        cols = columns or _DETAIL_COLUMNS
        wrap = tk.Frame(parent, bg=EXCEL["border"])
        wrap.pack(fill="both", expand=True, padx=6, pady=6)
        inner = tk.Frame(wrap, bg="#FFFFFF")
        inner.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)

        tree = ttk.Treeview(inner, columns=tuple(cols), show="headings", height=12, style=TREEVIEW_STYLE)
        scroll = ttk.Scrollbar(inner, orient="vertical", command=tree.yview, style="Festo.Vertical.TScrollbar")
        tree.configure(yscrollcommand=scroll.set)
        for key, (label, width) in cols.items():
            anchor = "w" if key in {"target_name", "bonus_type"} else "center"
            tree.heading(key, text=label, anchor=anchor)
            tree.column(key, width=width, minwidth=width, anchor=anchor, stretch=key == "target_name")
        tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        return tree

    def _fill_period_tree(self, tree: ttk.Treeview, employee_id: int, period_code: str) -> None:
        rows = list_achievement_rows(employee_id, period_code)
        if not rows:
            targets = get_employee_bonus_targets(employee_id, period_code)
            for target in targets:
                if float(target.get("target_amount") or 0) <= 0:
                    continue
                rows.append(
                    {
                        "target_no": int(target["target_no"]),
                        "target_name": target["target_name"],
                        "payment_period": target["payment_period"],
                        "target_amount": float(target["target_amount"] or 0),
                        "bonus_type": target["bonus_type"],
                        "achievement_rate": None,
                        "earned_bonus": None,
                    }
                )
        for row in rows:
            self._insert_target_row(tree, row)

    @staticmethod
    def _insert_target_row(tree: ttk.Treeview, row: dict) -> None:
        rate = row.get("achievement_rate")
        earned = row.get("earned_bonus")
        tree.insert(
            "",
            "end",
            values=(
                row.get("target_no"),
                row.get("target_name") or "—",
                row.get("payment_period") or "—",
                format_money(row.get("target_amount")) if row.get("target_amount") else "—",
                row.get("bonus_type") or "—",
                format_percent(float(rate)) if rate is not None else "—",
                format_money(earned) if earned is not None else "—",
            ),
        )


_DATA_ROW_START = 4


class AdminView(ctk.CTkFrame):
    """Excel Bonus_Bertay şablonu düzeninde profesyonel prim tablosu."""

    def __init__(self, master, user, on_logout) -> None:
        super().__init__(master, fg_color=EXCEL["bg"])
        self.user = user
        self.on_logout = on_logout
        self.period_code = ACHIEVEMENT_PERIODS[0]
        self.current_page = "plan"
        self.visible_quarter_slots = DEFAULT_VISIBLE_TARGET_SLOTS
        self.quarter_slot_floor = DEFAULT_VISIBLE_TARGET_SLOTS
        self.topic_labels: list[str] = [NONE_TOPIC_LABEL]
        self.topic_id_by_label: dict[str, int | None] = {NONE_TOPIC_LABEL: None}
        self.employee_rows: list[dict] = []
        self.all_employees: list[dict] = []
        self.department_filter = _DEPARTMENT_FILTER_ALL
        self.meta_widgets: dict[str, list] = {
            "payment": [],
            "bonus_type": [],
            "topic": [],
            "topic_header": [],
        }

        self.pack(fill="both", expand=True)
        self.grid_rowconfigure(3, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self.period_tab_buttons: dict[str, tk.Button] = {}
        self.nav_tab_buttons: dict[str, tk.Button] = {}
        self._logo_image: ctk.CTkImage | None = None
        self._reload_topic_catalog()
        self._build_title_bar()
        self._build_command_bar()
        self._build_breadcrumb()
        self._build_content_area()
        self._build_status_bar()
        self.show_page("plan")
        self.load_period(self.period_code)

    def _total_slot_count(self) -> int:
        return self.visible_quarter_slots + GRID_YEAR_END_TARGETS

    def _is_year_end_slot(self, slot: int) -> bool:
        return slot >= self.visible_quarter_slots

    def _slot_target_no(self, slot: int) -> int:
        q = self.visible_quarter_slots
        if slot < q:
            return slot + 1
        return q + (slot - q) + 1

    def _target_no_slot(self, target_no: int) -> int | None:
        q = self.visible_quarter_slots
        if 1 <= target_no <= q:
            return target_no - 1
        year_end_no = target_no - q
        if 1 <= year_end_no <= GRID_YEAR_END_TARGETS:
            return q + year_end_no - 1
        return None

    def _slot_label(self, slot: int) -> str:
        if self._is_year_end_slot(slot):
            return f"YS{slot - self.visible_quarter_slots + 1}"
        return f"Hedef {slot + 1}"

    def _num_cols(self) -> int:
        return _NUM_FIXED + self._total_slot_count()

    def _department_options(self) -> list[str]:
        departments = sorted(
            {department_label(emp.get("department")) for emp in self.all_employees}
        )
        return [_DEPARTMENT_FILTER_ALL, *departments]

    def _filtered_employees(self) -> list[dict]:
        if self.department_filter == _DEPARTMENT_FILTER_ALL:
            return list(self.all_employees)
        return [
            emp
            for emp in self.all_employees
            if department_label(emp.get("department")) == self.department_filter
        ]

    def _update_dept_header_label(self) -> None:
        if not hasattr(self, "dept_header_label"):
            return
        if self.department_filter == _DEPARTMENT_FILTER_ALL:
            self.dept_header_label.configure(
                text="Bölüm",
                bg=EXCEL["header"],
                fg=EXCEL["text"],
            )
        else:
            self.dept_header_label.configure(
                text=self.department_filter,
                bg=FESTO_BLUE,
                fg="#FFFFFF",
            )

    def _pick_department_filter(self) -> None:
        items = [(dept, lambda d=dept: self._set_department_filter(d)) for dept in self._department_options()]
        show_festo_popup_menu(self, self.dept_header_label, items)

    def _set_department_filter(self, department: str) -> None:
        self.department_filter = department
        self._update_dept_header_label()
        if hasattr(self, "achievement_panel"):
            self.achievement_panel._update_dept_header_label()
        if hasattr(self, "earned_panel"):
            self.earned_panel._update_dept_header_label()
        self._reload_employee_rows()

    def _reload_employee_rows(self) -> None:
        employees = self._filtered_employees()
        self._clear_rows()
        for index, employee in enumerate(employees):
            row = self._build_employee_row(employee, index)
            self._populate_row(row, employee["id"], self.period_code)
            self.employee_rows.append(row)
        self._ensure_body_spacer()
        self._sync_achievement_grid()
        self._update_status_for_view(len(employees))

    def _update_status_for_view(self, shown_count: int) -> None:
        if self.current_page == "topics":
            return
        if self.current_page == "achievement":
            shown_count = len(self.achievement_panel.employee_rows)
        elif self.current_page == "earned":
            shown_count = len(self.earned_panel.employee_rows)
        self._update_breadcrumb(self.period_code, shown_count)
        page_hints = {
            "achievement": "Gerçekleşme",
            "earned": "Hakedilen Prim",
        }
        page_hint = page_hints.get(self.current_page, "Hazır")
        if self.department_filter == _DEPARTMENT_FILTER_ALL:
            status = (
                f"{page_hint}  ·  {self.period_code}  ·  {shown_count} çalışan  ·  {self.user['username']}"
            )
        else:
            total = len(self.all_employees)
            status = (
                f"{page_hint}  ·  {self.period_code}  ·  {shown_count}/{total} çalışan  ·  "
                f"{self.department_filter}  ·  {self.user['username']}"
            )
        self.status_label.configure(text=status)

    def _reload_topic_catalog(self) -> None:
        topics = list_topics()
        self.topic_id_by_label = {NONE_TOPIC_LABEL: None}
        for topic in topics:
            self.topic_id_by_label[topic["name"]] = int(topic["id"])
        self.topic_labels = [NONE_TOPIC_LABEL] + [topic["name"] for topic in topics]

    def _refresh_topic_headers(self) -> None:
        for slot, header in enumerate(self.meta_widgets.get("topic_header", [])):
            if self._is_year_end_slot(slot):
                header.configure(text=self._slot_label(slot))
                continue
            selected = self.meta_widgets["topic"][slot]
            if selected and selected != NONE_TOPIC_LABEL and selected in self.topic_labels:
                header.configure(text=selected)
            else:
                self.meta_widgets["topic"][slot] = NONE_TOPIC_LABEL
                header.configure(text=self._slot_label(slot))
        if hasattr(self, "achievement_panel"):
            self.achievement_panel.refresh_headers()
        if hasattr(self, "earned_panel"):
            self.earned_panel.refresh_headers()

    def _pick_topic_for_slot(self, slot: int) -> None:
        if self._is_year_end_slot(slot):
            return
        topics = [name for name in self.topic_labels if name != NONE_TOPIC_LABEL]
        items: list[tuple[str, object | None]] = [
            (f"{self._slot_label(slot)} — seçimi temizle", lambda: self._assign_slot_topic(slot, NONE_TOPIC_LABEL)),
        ]
        if topics:
            items.append(("---", None))
            items.extend((name, lambda n=name: self._assign_slot_topic(slot, n)) for name in topics)
        else:
            items.append(("---", None))
            items.append(("Önce Konular sekmesinde konu ekleyin", None))
        header = self.meta_widgets["topic_header"][slot]
        show_festo_popup_menu(self, header, items)

    def _hedef_menu_content(self) -> tuple[str, list[tuple[str, object | None]]]:
        min_slots = self._min_quarter_slots()
        can_remove = self.visible_quarter_slots > min_slots
        can_add = self.visible_quarter_slots < GRID_QUARTER_TARGETS
        items: list[tuple[str, object | None]] = [
            (
                f"Hedef Sütunu Ekle  ({self.visible_quarter_slots}/{GRID_QUARTER_TARGETS})",
                self._add_target_column if can_add else None,
            ),
            (
                f"Hedef Sütunu Sil  (min. {min_slots})",
                self._remove_target_column if can_remove else None,
            ),
        ]
        return "Hedef Sütunları", items

    def _calisan_menu_content(self) -> tuple[str, list[tuple[str, object | None]]]:
        employees = self._filtered_employees()
        archived_count = len(list_inactive_employees())
        items: list[tuple[str, object | None]] = [
            ("Çalışan Ekle", self._open_add_employee),
            ("---", None),
            (
                "Çalışanı listeden çıkar",
                self._pick_remove_employee_menu if employees else None,
            ),
            ("---", None),
            (
                f"Arşivlenmiş Çalışanlar  ({archived_count})",
                self._open_archived_employees if archived_count else None,
            ),
        ]
        return "Çalışan Yönetimi", items

    def _pick_remove_employee_menu(self) -> None:
        employees = self._filtered_employees()
        if not employees:
            messagebox.showinfo("Bilgi", "Listeden çıkarılacak çalışan yok.")
            return
        items = [
            (emp["full_name"], lambda e=emp: self._deactivate_employee(e))
            for emp in employees
        ]
        show_festo_dropdown(
            self,
            self.calisan_menu_btn.button,
            "Çalışanı Çıkar",
            items,
            hover_mode=True,
        )

    def _deactivate_employee(self, employee: dict) -> None:
        employee_id = int(employee["id"])
        has_data = employee_has_stored_data(employee_id)
        message = f"{employee['full_name']} aktif listeden çıkarılacak."
        if has_data:
            message += (
                "\n\nBu çalışanın prim planı, gerçekleşme ve geçmiş kayıtları arşivde saklanır. "
                "Arşivlenmiş Çalışanlar menüsünden görüntüleyebilirsiniz."
            )
        else:
            message += "\n\nÇalışan kaydı pasif hale getirilecektir."
        message += "\n\nDevam etmek istiyor musunuz?"
        if not messagebox.askyesno("Onay", message):
            return
        try:
            deactivate_employee(employee_id)
            self.reload()
            if has_data:
                messagebox.showinfo(
                    "Başarılı",
                    f"{employee['full_name']} listeden çıkarıldı.\nVeriler arşivde saklandı.",
                )
            else:
                messagebox.showinfo("Başarılı", f"{employee['full_name']} listeden çıkarıldı.")
        except Exception as exc:
            messagebox.showerror("Hata", str(exc))

    def _open_archived_employees(self) -> None:
        _ArchivedEmployeesDialog(self)

    def _assign_slot_topic(self, slot: int, topic_name: str) -> None:
        if self._is_year_end_slot(slot):
            return
        self.meta_widgets["topic"][slot] = topic_name
        header = self.meta_widgets["topic_header"][slot]
        if topic_name and topic_name != NONE_TOPIC_LABEL:
            header.configure(text=topic_name)
        else:
            header.configure(text=self._slot_label(slot))

    def _slot_col(self, slot: int) -> int:
        return _SLOT_COL_START + slot

    def _configure_table_columns(self, parent: tk.Misc) -> None:
        for col, key in enumerate(_FIXED_KEYS):
            parent.grid_columnconfigure(col, minsize=_W[key], weight=0)
        for slot in range(self._total_slot_count()):
            parent.grid_columnconfigure(self._slot_col(slot), minsize=76, weight=1)

    @staticmethod
    def _grid_border(parent: tk.Misc, row: int, col: int, *, colspan: int = 1, rowspan: int = 1) -> tk.Frame:
        wrap = tk.Frame(parent, bg=EXCEL["border"], bd=0)
        wrap.grid(row=row, column=col, columnspan=colspan, rowspan=rowspan, sticky="nsew", padx=0, pady=0)
        inner = tk.Frame(wrap, bg=EXCEL["row"])
        inner.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)
        return inner

    @staticmethod
    def _cell_label(
        parent: tk.Misc,
        text: str,
        *,
        width: int,
        height: int = _CELL_H,
        bg: str = EXCEL["header"],
        fg: str = EXCEL["text"],
        bold: bool = False,
        anchor: str = "center",
    ) -> tk.Label:
        return tk.Label(
            parent,
            text=text,
            width=1,
            font=_CELL_FONT_BOLD if bold else _CELL_FONT,
            bg=bg,
            fg=fg,
            anchor=anchor,
            padx=6,
            pady=0,
            relief="solid",
            borderwidth=1,
            highlightthickness=0,
        )

    @staticmethod
    def _cell_entry(
        parent: tk.Misc,
        *,
        width: int,
        height: int = _CELL_H,
        justify: str = "right",
        bg: str = EXCEL["row"],
    ) -> tk.Entry:
        return tk.Entry(
            parent,
            font=_CELL_FONT,
            bg=bg,
            fg=EXCEL["text"],
            relief="solid",
            borderwidth=1,
            highlightthickness=0,
            justify=justify,
            width=max(4, width // 9),
        )

    def _build_title_bar(self) -> None:
        """Automation Suite üst başlık çubuğu."""
        bar = tk.Frame(self, bg=EXCEL["toolbar_top"], height=40)
        bar.grid(row=0, column=0, sticky="ew")
        bar.grid_propagate(False)

        tk.Label(
            bar,
            text="PRIM YÖNETİM",
            font=("Segoe UI", 10, "bold"),
            fg=EXCEL["text_muted"],
            bg=EXCEL["toolbar_top"],
        ).pack(side="left", padx=(14, 8), pady=10)

        tk.Label(bar, text="|", fg=EXCEL["border"], bg=EXCEL["toolbar_top"]).pack(side="left")

        self.project_label = tk.Label(
            bar,
            text="Prim Planı Tablosu",
            font=("Segoe UI", 10),
            fg=EXCEL["text"],
            bg=EXCEL["toolbar_top"],
        )
        self.project_label.pack(side="left", padx=10)

        right = tk.Frame(bar, bg=EXCEL["toolbar_top"])
        right.pack(side="right", padx=12)

        tk.Label(
            right,
            text=self.user["username"],
            font=("Segoe UI", 9),
            fg=EXCEL["text_muted"],
            bg=EXCEL["toolbar_top"],
        ).pack(side="right", padx=(12, 0))

        tk.Label(right, text="|", fg=EXCEL["border"], bg=EXCEL["toolbar_top"]).pack(side="right", padx=8)

        logo_path = resolve_asset(FESTO_START_IMAGE)
        if logo_path.exists():
            pil = Image.open(logo_path).convert("RGBA")
            pil.thumbnail((155, 44), Image.Resampling.LANCZOS)
            red, green, blue, alpha = pil.split()
            rgb = ImageEnhance.Contrast(Image.merge("RGB", (red, green, blue))).enhance(1.25)
            rgb = ImageEnhance.Color(rgb).enhance(1.15)
            red, green, blue = rgb.split()
            pil = Image.merge("RGBA", (red, green, blue, alpha))
            self._logo_image = ctk.CTkImage(light_image=pil, dark_image=pil, size=pil.size)
            ctk.CTkLabel(
                right,
                image=self._logo_image,
                text="",
                fg_color=EXCEL["toolbar_top"],
            ).pack(side="right", padx=(0, 6), pady=2)
        else:
            tk.Label(
                right,
                text="FESTO",
                font=("Segoe UI", 18, "bold"),
                fg=FESTO_BLUE,
                bg=EXCEL["toolbar_top"],
            ).pack(side="right", padx=(0, 6), pady=2)

        tk.Frame(bar, bg=EXCEL["border"], height=1).pack(side=tk.BOTTOM, fill=tk.X)

    def _build_command_bar(self) -> None:
        """İlk ekran görüntüsündeki araç çubuğu — mega menü hover/tık ile açılır."""
        bar = tk.Frame(self, bg=EXCEL["toolbar_cmd"], height=36)
        bar.grid(row=1, column=0, sticky="ew")
        bar.grid_propagate(False)

        nav = tk.Frame(bar, bg=EXCEL["toolbar_cmd"])
        nav.pack(side="left", padx=(10, 0), pady=4)
        for page_id, label in (
            ("plan", "Prim Planı"),
            ("achievement", "Gerçekleşme"),
            ("earned", "Hakedilen Prim"),
            ("topics", "Konular"),
        ):
            btn = festo_toolbar_tab(nav, label, command=lambda p=page_id: self.show_page(p))
            self.nav_tab_buttons[page_id] = btn

        festo_nav_separator(bar).pack(side="left", fill="y", padx=10, pady=6)

        self.period_tabs_frame = tk.Frame(bar, bg=EXCEL["toolbar_cmd"])
        self.period_tabs_frame.pack(side="left", pady=4)
        for period in ACHIEVEMENT_PERIODS:
            btn = festo_toolbar_tab(
                self.period_tabs_frame,
                period,
                command=lambda p=period: self.load_period(p),
                width=4,
            )
            self.period_tab_buttons[period] = btn

        festo_nav_separator(bar).pack(side="left", fill="y", padx=12, pady=6)

        self.toolbar_actions_frame = ctk.CTkFrame(bar, fg_color="transparent")
        self.toolbar_actions_frame.pack(side="left", pady=4)
        toolbar_button(
            self.toolbar_actions_frame, text="Kaydet", command=self._save_all, primary=True
        ).pack(side="left", padx=2)
        toolbar_button(self.toolbar_actions_frame, text="Yenile", command=self.reload).pack(side="left", padx=2)

        self.earned_actions_frame = ctk.CTkFrame(bar, fg_color="transparent")
        toolbar_button(self.earned_actions_frame, text="Yenile", command=self.reload).pack(side="left", padx=2)

        self.plan_only_actions_frame = ctk.CTkFrame(bar, fg_color="transparent")
        self.plan_only_actions_frame.pack(side="left", pady=4)
        toolbar_button(self.plan_only_actions_frame, text="Excel İçe Aktar", command=self._import_excel).pack(
            side="left", padx=2
        )
        self.calisan_menu_btn = FestoDropdownButton(
            self.plan_only_actions_frame,
            "Çalışan",
            self._calisan_menu_content,
            menu_parent=self,
        )
        self.hedef_menu_btn = FestoDropdownButton(
            self.plan_only_actions_frame,
            "Hedef",
            self._hedef_menu_content,
            menu_parent=self,
        )

        tk.Button(
            bar,
            text="Çıkış",
            font=("Segoe UI", 9),
            bg="#FFFFFF",
            fg=EXCEL["text"],
            relief="solid",
            bd=1,
            padx=10,
            pady=1,
            cursor="hand2",
            command=self.on_logout,
        ).pack(side="right", padx=10, pady=4)

        tk.Frame(bar, bg=EXCEL["border_light"], height=1).pack(side=tk.BOTTOM, fill=tk.X)

    def _build_breadcrumb(self) -> None:
        crumb = tk.Frame(self, bg="#FFFFFF", height=26)
        crumb.grid(row=2, column=0, sticky="ew")
        crumb.grid_propagate(False)

        self.breadcrumb_label = tk.Label(
            crumb,
            text="",
            font=("Segoe UI", 9),
            fg=EXCEL["text_muted"],
            bg="#FFFFFF",
            anchor="w",
        )
        self.breadcrumb_label.pack(fill="x", padx=14, pady=4)

        tk.Frame(crumb, bg=EXCEL["border_light"], height=1).pack(side=tk.BOTTOM, fill=tk.X)

    def _build_status_bar(self) -> None:
        wrap = tk.Frame(self, bg=EXCEL["toolbar_top"], height=25)
        wrap.grid(row=4, column=0, sticky="ew")
        wrap.grid_propagate(False)

        tk.Frame(wrap, bg=EXCEL["border"], height=1).pack(fill=tk.X)

        bar = tk.Frame(wrap, bg=EXCEL["toolbar_top"])
        bar.pack(fill=tk.BOTH, expand=True)

        self.status_label = tk.Label(
            bar,
            text="",
            font=("Segoe UI", 9),
            fg=EXCEL["text_muted"],
            bg=EXCEL["toolbar_top"],
            anchor="w",
        )
        self.status_label.pack(side="left", padx=14, pady=3)

        tk.Label(
            bar,
            text="Prim Yönetim v1.0",
            font=("Segoe UI", 9),
            fg=EXCEL["text_muted"],
            bg=EXCEL["toolbar_top"],
        ).pack(side="right", padx=14, pady=3)

    def _highlight_period_tab(self, period_code: str) -> None:
        for period, btn in self.period_tab_buttons.items():
            set_toolbar_tab_active(btn, period == period_code)

    def _highlight_nav_tab(self, page_id: str) -> None:
        for page, btn in self.nav_tab_buttons.items():
            set_toolbar_tab_active(btn, page == page_id)

    def show_page(self, page_id: str) -> None:
        self.current_page = page_id
        self._highlight_nav_tab(page_id)
        self.plan_shell.grid_remove()
        self.achievement_shell.grid_remove()
        self.earned_shell.grid_remove()
        self.topics_panel.grid_remove()
        self.period_tabs_frame.pack_forget()
        self.toolbar_actions_frame.pack_forget()
        self.earned_actions_frame.pack_forget()
        self.plan_only_actions_frame.pack_forget()

        if page_id == "plan":
            self.plan_shell.grid()
            self.period_tabs_frame.pack(side="left", pady=4)
            self.toolbar_actions_frame.pack(side="left", pady=4)
            self.plan_only_actions_frame.pack(side="left", pady=4)
            self._update_breadcrumb(self.period_code, len(self.employee_rows))
        elif page_id == "achievement":
            self.achievement_shell.grid()
            self.period_tabs_frame.pack(side="left", pady=4)
            self.toolbar_actions_frame.pack(side="left", pady=4)
            self.achievement_panel.load_rows()
            self._update_breadcrumb(self.period_code, len(self.achievement_panel.employee_rows))
        elif page_id == "earned":
            self.earned_shell.grid()
            self.period_tabs_frame.pack(side="left", pady=4)
            self.earned_actions_frame.pack(side="left", pady=4)
            self.earned_panel.load_rows()
            self._update_breadcrumb(self.period_code, len(self.earned_panel.employee_rows))
        else:
            self.topics_panel.grid()
            self.breadcrumb_label.configure(text="Konular  /  Hedef tanımları")
            self.project_label.configure(text="Konu Yönetimi")
            self.topics_panel.refresh()
            self.status_label.configure(
                text=f"Konu yönetimi  ·  {len(list_topics())} konu  ·  {self.user['username']}"
            )

    def _update_breadcrumb(self, period_code: str, employee_count: int) -> None:
        if self.current_page == "topics":
            return
        page_labels = {
            "plan": "Prim Planı",
            "achievement": "Gerçekleşme",
            "earned": "Hakedilen Prim",
        }
        page_label = page_labels.get(self.current_page, "Prim Planı")
        parts = [page_label, period_code]
        if self.department_filter != _DEPARTMENT_FILTER_ALL:
            parts.append(self.department_filter)
        parts.append(f"{employee_count} çalışan")
        self.breadcrumb_label.configure(text="  /  ".join(parts))
        self.project_label.configure(text=f"{page_label} — {period_code}")

    # ------------------------------------------------------------------
    # Tablo — scrollbar yok, tam genişlik grid
    # ------------------------------------------------------------------

    def _build_content_area(self) -> None:
        self.content_frame = tk.Frame(self, bg=EXCEL["bg"])
        self.content_frame.grid(row=3, column=0, sticky="nsew", padx=10, pady=6)
        self.content_frame.grid_rowconfigure(0, weight=1)
        self.content_frame.grid_columnconfigure(0, weight=1)

        self.plan_shell = tk.Frame(self.content_frame, bg=EXCEL["border"], bd=1, relief=tk.SOLID)
        self.plan_shell.grid(row=0, column=0, sticky="nsew")
        self.plan_shell.grid_rowconfigure(0, weight=1)
        self.plan_shell.grid_columnconfigure(0, weight=1)

        self.table = tk.Frame(self.plan_shell, bg=EXCEL["bg"])
        self.table.grid(row=0, column=0, sticky="nsew")
        self._configure_table_columns(self.table)
        for r in range(_DATA_ROW_START):
            self.table.grid_rowconfigure(r, minsize=_META_H if r < 3 else _CELL_H, weight=0)
        self._build_grid_headers()

        self.topics_panel = TopicsPanel(
            self.content_frame,
            on_change=self._on_topics_changed,
        )
        self.topics_panel.grid(row=0, column=0, sticky="nsew")
        self.topics_panel.grid_remove()

        self.achievement_shell = tk.Frame(self.content_frame, bg=EXCEL["border"], bd=1, relief=tk.SOLID)
        self.achievement_shell.grid(row=0, column=0, sticky="nsew")
        self.achievement_shell.grid_rowconfigure(0, weight=1)
        self.achievement_shell.grid_columnconfigure(0, weight=1)
        self.achievement_panel = AchievementGridPanel(self.achievement_shell, self)
        self.achievement_panel.pack(fill="both", expand=True)
        self.achievement_shell.grid_remove()

        self.earned_shell = tk.Frame(self.content_frame, bg=EXCEL["border"], bd=1, relief=tk.SOLID)
        self.earned_shell.grid(row=0, column=0, sticky="nsew")
        self.earned_shell.grid_rowconfigure(0, weight=1)
        self.earned_shell.grid_columnconfigure(0, weight=1)
        self.earned_panel = EarnedGridPanel(self.earned_shell, self)
        self.earned_panel.pack(fill="both", expand=True)
        self.earned_shell.grid_remove()

    def _sync_achievement_grid(self, *, rebuild: bool = False) -> None:
        if not hasattr(self, "achievement_panel"):
            return
        if rebuild:
            self.achievement_panel.rebuild_and_load()
        else:
            self.achievement_panel.refresh_headers()
            self.achievement_panel.load_rows()
        self._sync_earned_grid(rebuild=rebuild)

    def _sync_earned_grid(self, *, rebuild: bool = False) -> None:
        if not hasattr(self, "earned_panel"):
            return
        if rebuild:
            self.earned_panel.rebuild_and_load()
        else:
            self.earned_panel.refresh_headers()
            self.earned_panel.load_rows()

    def _on_topics_changed(self) -> None:
        self._reload_topic_catalog()
        self._refresh_topic_headers()

    def _rebuild_grid(self) -> None:
        self._clear_rows()
        for child in list(self.table.winfo_children()):
            child.destroy()
        self.meta_widgets = {"payment": [], "bonus_type": [], "topic": [], "topic_header": []}
        self._configure_table_columns(self.table)
        for r in range(_DATA_ROW_START):
            self.table.grid_rowconfigure(r, minsize=_META_H if r < 3 else _CELL_H, weight=0)
        self._build_grid_headers()
        self._refresh_topic_headers()
        self._sync_achievement_grid(rebuild=True)

    def _add_target_column(self) -> None:
        if self.visible_quarter_slots >= GRID_QUARTER_TARGETS:
            messagebox.showinfo(
                "Bilgi",
                f"En fazla {GRID_QUARTER_TARGETS} çeyrek hedef sütunu eklenebilir.",
            )
            return
        self.quarter_slot_floor = self.visible_quarter_slots + 1
        self.visible_quarter_slots = self.quarter_slot_floor
        self._rebuild_grid()
        self._reload_period_rows()

    def _min_quarter_slots(self) -> int:
        needed = self._compute_visible_quarter_slots(self.all_employees, self.period_code)
        return max(DEFAULT_VISIBLE_TARGET_SLOTS, needed)

    def _quarter_slot_has_data(self, slot: int) -> bool:
        if slot < len(self.employee_rows):
            for row in self.employee_rows:
                if slot >= len(row["amounts"]):
                    continue
                if row["amounts"][slot].get().strip():
                    return True
        target_no = self._slot_target_no(slot)
        for employee in self.all_employees:
            for target in get_employee_bonus_targets(employee["id"], self.period_code):
                if int(target["target_no"]) != target_no:
                    continue
                if float(target.get("target_amount") or 0) > 0:
                    return True
        return False

    def _remove_target_column(self) -> None:
        min_slots = self._min_quarter_slots()
        if self.visible_quarter_slots <= min_slots:
            messagebox.showinfo(
                "Bilgi",
                f"En az {min_slots} çeyrek hedef sütunu kalmalıdır.",
            )
            return

        last_slot = self.visible_quarter_slots - 1
        if self._quarter_slot_has_data(last_slot):
            label = self._slot_label(last_slot)
            if not messagebox.askyesno(
                "Onay",
                f"{label} sütununda veri var. Silmek istediğinize emin misiniz?\n"
                "İlgili hedef kayıtları kaldırılacaktır.",
            ):
                return
            self._delete_period_target_no(self._slot_target_no(last_slot))

        self.quarter_slot_floor = self.visible_quarter_slots - 1
        self.visible_quarter_slots = self.quarter_slot_floor
        self._rebuild_grid()
        self._reload_period_rows()

    def _target_row_to_plan(self, target: dict) -> dict:
        return {
            "target_no": int(target["target_no"]),
            "topic_id": target.get("topic_id"),
            "target_name": target["target_name"],
            "payment_period": target["payment_period"],
            "target_amount": float(target["target_amount"] or 0),
            "bonus_type": target["bonus_type"],
        }

    def _delete_period_target_no(self, target_no: int) -> None:
        for employee in self.all_employees:
            targets = get_employee_bonus_targets(employee["id"], self.period_code)
            remaining = [self._target_row_to_plan(t) for t in targets if int(t["target_no"]) != target_no]
            if len(remaining) == len(targets):
                continue
            total_bonus = sum(t["target_amount"] for t in remaining)
            save_employee_bonus_plan(employee["id"], total_bonus, {self.period_code: remaining})

    def _resolve_visible_quarter_slots(self, period_code: str) -> int:
        needed = self._compute_visible_quarter_slots(self.all_employees, period_code)
        return min(max(self.quarter_slot_floor, needed), GRID_QUARTER_TARGETS)

    def _reload_period_rows(self) -> None:
        self._clear_rows()
        self._load_column_meta(self.all_employees, self.period_code)
        employees = self._filtered_employees()
        for index, employee in enumerate(employees):
            row = self._build_employee_row(employee, index)
            self._populate_row(row, employee["id"], self.period_code)
            self.employee_rows.append(row)
        self._ensure_body_spacer()
        self._update_dept_header_label()
        self._sync_achievement_grid()
        self._update_status_for_view(len(employees))

    def _compute_visible_quarter_slots(self, employees: list[dict], period_code: str) -> int:
        max_quarter = DEFAULT_VISIBLE_TARGET_SLOTS
        for employee in employees:
            targets = get_employee_bonus_targets(employee["id"], period_code)
            quarter_targets = 0
            for target in targets:
                if is_year_end_payment(target.get("payment_period", "")):
                    continue
                quarter_targets += 1
                max_quarter = max(max_quarter, int(target["target_no"]))
            max_quarter = max(max_quarter, quarter_targets)
        return min(max_quarter, GRID_QUARTER_TARGETS)

    def _build_grid_headers(self) -> None:
        self.period_header_label = tk.Label(
            self.table,
            text=f"Period  {self.period_code}",
            font=_CELL_FONT_BOLD,
            bg=FESTO_BLUE,
            fg="#FFFFFF",
            relief="flat",
            anchor="center",
        )
        self.period_header_label.grid(
            row=0, column=0, columnspan=_NUM_FIXED, sticky="nsew", padx=1, pady=1
        )

        tk.Label(
            self.table,
            text="PRİM ORANLARI",
            font=_CELL_FONT_BOLD,
            bg=EXCEL["header_yellow"],
            fg=EXCEL["text"],
            relief="flat",
        ).grid(
            row=0,
            column=_SLOT_COL_START,
            columnspan=self.visible_quarter_slots,
            sticky="nsew",
            padx=1,
            pady=1,
        )

        tk.Label(
            self.table,
            text="Yıl SONU",
            font=_CELL_FONT_BOLD,
            bg=EXCEL["header_blue"],
            fg=EXCEL["text"],
            relief="flat",
        ).grid(
            row=0,
            column=_SLOT_COL_START + self.visible_quarter_slots,
            columnspan=GRID_YEAR_END_TARGETS,
            sticky="nsew",
            padx=1,
            pady=1,
        )

        meta_labels = ("Ödeme Periodu", "Hedef Tipi")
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

        self.meta_widgets = {"payment": [], "bonus_type": [], "topic": [], "topic_header": []}
        for slot in range(self._total_slot_count()):
            col = self._slot_col(slot)
            year_end = self._is_year_end_slot(slot)
            bg = EXCEL["header_blue"] if year_end else EXCEL["header_yellow"]

            pay = ttk.Combobox(
                self.table,
                values=[PERIOD_YEAR_END] if year_end else list(PAYMENT_PERIODS),
                state="readonly",
                font=_CELL_FONT,
                style=_TTK_COMBO,
            )
            pay.set(PERIOD_YEAR_END if year_end else PERIOD_QUARTER)
            pay.bind("<<ComboboxSelected>>", lambda _e: self._recalc_all_rows())
            pay.grid(row=1, column=col, sticky="nsew", padx=2, pady=2)
            self.meta_widgets["payment"].append(pay)

            btype = ttk.Combobox(
                self.table,
                values=list(BONUS_TYPES),
                state="readonly",
                font=_CELL_FONT,
                style=_TTK_COMBO,
            )
            btype.set(DEFAULT_BONUS_TYPE)
            btype.bind("<<ComboboxSelected>>", lambda _e: self._recalc_all_rows())
            btype.grid(row=2, column=col, sticky="nsew", padx=2, pady=2)
            self.meta_widgets["bonus_type"].append(btype)

            self.meta_widgets["topic"].append(None if year_end else NONE_TOPIC_LABEL)
            header_lbl = tk.Label(
                self.table,
                text=self._slot_label(slot),
                font=_CELL_FONT_BOLD,
                bg=bg,
                fg=EXCEL["text"],
                relief="flat",
                cursor="" if year_end else "hand2",
            )
            header_lbl.grid(row=header_row, column=col, sticky="nsew", padx=1, pady=1)
            if not year_end:
                header_lbl.bind("<Button-1>", lambda _e, s=slot: self._pick_topic_for_slot(s))
            self.meta_widgets["topic_header"].append(header_lbl)

    def _open_employee_detail(self, row: dict) -> None:
        employee = next((emp for emp in self.all_employees if emp["id"] == row["employee_id"]), None)
        if not employee:
            return
        _EmployeeDetailDialog(self, employee, focus_period=self.period_code)

    def _build_employee_row(self, employee: dict, index: int) -> dict:
        bg = EXCEL["row_alt"] if index % 2 else EXCEL["row"]
        row = _DATA_ROW_START + index
        widgets: dict = {"employee_id": employee["id"], "grid_row": row}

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
        name_lbl.grid(row=row, column=0, sticky="nsew", padx=1, pady=1)
        name_lbl.bind("<Button-1>", lambda _e, r=widgets: self._open_employee_detail(r))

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
            ).grid(row=row, column=col, sticky="nsew", padx=1, pady=1)

        total_lbl = tk.Label(
            self.table,
            text="—",
            font=_CELL_FONT,
            bg=bg,
            fg=EXCEL["text"],
            anchor="e",
            padx=6,
            relief="flat",
        )
        total_lbl.grid(row=row, column=3, sticky="nsew", padx=1, pady=1)

        q_bonus_lbl = tk.Label(
            self.table,
            text="—",
            font=_CELL_FONT,
            bg=bg,
            fg=EXCEL["text_muted"],
            anchor="e",
            padx=6,
            relief="flat",
        )
        q_bonus_lbl.grid(row=row, column=4, sticky="nsew", padx=1, pady=1)

        y_bonus_lbl = tk.Label(
            self.table,
            text="—",
            font=_CELL_FONT,
            bg=bg,
            fg=EXCEL["text_muted"],
            anchor="e",
            padx=6,
            relief="flat",
        )
        y_bonus_lbl.grid(row=row, column=5, sticky="nsew", padx=1, pady=1)

        widgets.update({"name": name_lbl, "total": total_lbl, "q_bonus": q_bonus_lbl, "y_bonus": y_bonus_lbl})
        widgets["amounts"] = []
        widgets["achievement_rates"] = []

        for slot in range(self._total_slot_count()):
            col = self._slot_col(slot)
            cell = self._grid_border(self.table, row, col)
            cell.configure(bg=bg)

            amount_e = self._cell_entry(cell, width=8, bg=bg, height=22)
            amount_e.pack(fill=tk.X, padx=2, pady=3)
            amount_e.bind("<KeyRelease>", lambda _e, r=widgets: self._recalc_row(r))

            widgets["amounts"].append(amount_e)
            widgets["achievement_rates"].append(None)

        self.table.grid_rowconfigure(row, minsize=_DATA_H, weight=0)
        return widgets

    def _ensure_body_spacer(self) -> None:
        spacer_row = _DATA_ROW_START + len(self.employee_rows)
        if getattr(self, "_body_spacer", None) is not None:
            self._body_spacer.grid_forget()
        self._body_spacer = tk.Frame(self.table, bg=EXCEL["bg"])
        self._body_spacer.grid(row=spacer_row, column=0, columnspan=self._num_cols(), sticky="nsew")
        self.table.grid_rowconfigure(spacer_row, weight=1)

    @staticmethod
    def _dim_if_empty(entry: tk.Entry) -> None:
        if not entry.get().strip():
            entry.configure(fg=EXCEL["text_muted"])

    # ------------------------------------------------------------------
    # Veri
    # ------------------------------------------------------------------

    def _on_period_changed(self, period: str) -> None:
        self.load_period(period)

    def load_period(self, period_code: str) -> None:
        self.period_code = period_code
        self._highlight_period_tab(period_code)
        if hasattr(self, "period_header_label"):
            self.period_header_label.configure(text=f"Period  {period_code}")

        self.all_employees = list_employees()
        if self.department_filter != _DEPARTMENT_FILTER_ALL:
            if self.department_filter not in self._department_options():
                self.department_filter = _DEPARTMENT_FILTER_ALL

        needed_slots = self._resolve_visible_quarter_slots(period_code)
        if needed_slots != self.visible_quarter_slots:
            self.visible_quarter_slots = needed_slots
            self._rebuild_grid()

        self._clear_rows()
        self._load_column_meta(self.all_employees, period_code)

        employees = self._filtered_employees()
        for index, employee in enumerate(employees):
            row = self._build_employee_row(employee, index)
            self._populate_row(row, employee["id"], period_code)
            self.employee_rows.append(row)

        self._ensure_body_spacer()
        self._update_dept_header_label()
        self._sync_achievement_grid()
        self._update_status_for_view(len(employees))

    def reload(self) -> None:
        self.load_period(self.period_code)

    def _clear_rows(self) -> None:
        if getattr(self, "_body_spacer", None) is not None:
            self._body_spacer.destroy()
            self._body_spacer = None
        for child in list(self.table.winfo_children()):
            info = child.grid_info()
            if info and int(info.get("row", 0)) >= _DATA_ROW_START:
                child.destroy()
        self.employee_rows.clear()

    def _load_column_meta(self, employees: list[dict], period_code: str) -> None:
        for slot in range(self._total_slot_count()):
            year_end = self._is_year_end_slot(slot)
            self.meta_widgets["payment"][slot].set(PERIOD_YEAR_END if year_end else PERIOD_QUARTER)
            self.meta_widgets["bonus_type"][slot].set(DEFAULT_BONUS_TYPE)
            if not year_end:
                self._assign_slot_topic(slot, NONE_TOPIC_LABEL)

        for employee in employees:
            targets = get_employee_bonus_targets(employee["id"], period_code)
            if not targets:
                continue
            for target in targets:
                slot = self._target_no_slot(int(target["target_no"]))
                if slot is None:
                    continue
                self.meta_widgets["payment"][slot].set(target["payment_period"])
                self.meta_widgets["bonus_type"][slot].set(target["bonus_type"])
                if self._is_year_end_slot(slot):
                    continue
                topic_id = target.get("topic_id")
                target_name = (target.get("target_name") or "").strip()
                topic_name = NONE_TOPIC_LABEL
                if topic_id:
                    for label, tid in self.topic_id_by_label.items():
                        if tid == int(topic_id):
                            topic_name = label
                            break
                elif target_name in self.topic_labels:
                    topic_name = target_name
                if topic_name != NONE_TOPIC_LABEL:
                    self._assign_slot_topic(slot, topic_name)
            break

    def _populate_row(self, row: dict, employee_id: int, period_code: str) -> None:
        targets = get_employee_bonus_targets(employee_id, period_code)
        target_by_no = {int(t["target_no"]): t for t in targets}
        achievements = {
            int(item["target_no"]): item for item in list_achievement_rows(employee_id, period_code)
        }

        for slot in range(self._total_slot_count()):
            target_no = self._slot_target_no(slot)
            amount_e = row["amounts"][slot]
            amount_e.delete(0, tk.END)
            row["achievement_rates"][slot] = None

            target = target_by_no.get(target_no)
            if target and float(target.get("target_amount") or 0) > 0:
                amount_e.insert(0, format_decimal_input(target["target_amount"]))

            ach = achievements.get(target_no)
            if ach and ach.get("achievement_rate") is not None:
                row["achievement_rates"][slot] = float(ach["achievement_rate"])

        self._recalc_row(row)

    def _meta_for_slot(self, slot: int) -> dict:
        if self._is_year_end_slot(slot):
            ys_no = slot - self.visible_quarter_slots + 1
            return {
                "target_name": f"Yıl Sonu {ys_no}",
                "topic_id": None,
                "payment_period": PERIOD_YEAR_END,
                "bonus_type": self.meta_widgets["bonus_type"][slot].get(),
            }

        label = self.meta_widgets["topic"][slot]
        topic_id = self.topic_id_by_label.get(label)
        target_name = label if label and label != NONE_TOPIC_LABEL else f"Hedef {slot + 1}"
        return {
            "target_name": target_name,
            "topic_id": topic_id,
            "payment_period": self.meta_widgets["payment"][slot].get(),
            "bonus_type": self.meta_widgets["bonus_type"][slot].get(),
        }

    def _parse_optional_decimal(self, text: str) -> float | None:
        raw = text.strip()
        if not raw:
            return None
        try:
            return parse_decimal(raw)
        except ValueError:
            return None

    def _recalc_all_rows(self) -> None:
        for row in self.employee_rows:
            self._recalc_row(row)

    def _recalc_row(self, row: dict) -> None:
        # Excel D/E/F: plan tutarları (hak edilen değil)
        plan_entries: list[tuple[float, str]] = []
        slot_count = min(len(row["amounts"]), self._total_slot_count())

        for slot in range(slot_count):
            amount = self._parse_optional_decimal(row["amounts"][slot].get())
            if amount is None or amount <= 0:
                continue
            meta = self._meta_for_slot(slot)
            plan_entries.append((amount, meta["payment_period"]))

        plan = compute_plan_totals(plan_entries)
        row["total"].configure(text=format_money(plan["total"]) if plan["total"] else "—")
        row["q_bonus"].configure(text=format_money(plan["quarter"]) if plan["quarter"] else "—")
        row["y_bonus"].configure(text=format_money(plan["year_end"]) if plan["year_end"] else "—")

    def _collect_row_targets(self, row: dict) -> tuple[list[dict], list[str]]:
        targets: list[dict] = []
        errors: list[str] = []
        employee_name = row["name"].cget("text")

        for slot in range(self._total_slot_count()):
            raw_amount = row["amounts"][slot].get().strip()
            if not raw_amount:
                continue
            try:
                amount = parse_decimal(raw_amount)
            except ValueError:
                errors.append(f"{employee_name} · {self._slot_label(slot)}: geçersiz tutar")
                continue
            if amount <= 0:
                continue

            meta = self._meta_for_slot(slot)
            if not meta["topic_id"] and not self._is_year_end_slot(slot):
                errors.append(f"{employee_name} · {self._slot_label(slot)}: konu seçin")
                continue

            targets.append(
                {
                    "target_no": self._slot_target_no(slot),
                    "topic_id": meta["topic_id"],
                    "target_name": meta["target_name"],
                    "payment_period": meta["payment_period"],
                    "target_amount": amount,
                    "bonus_type": meta["bonus_type"],
                }
            )
        return targets, errors

    def _save_all(self) -> None:
        if self.current_page == "achievement":
            summary, errors = self.achievement_panel.save_all()
            self.status_label.configure(text=summary)
            if errors:
                messagebox.showwarning("Kayıt tamamlandı", summary + "\n\n" + "\n".join(errors[:10]))
            elif "0 çalışan" in summary:
                messagebox.showinfo("Bilgi", "Kaydedilecek gerçekleşme oranı yok.")
            else:
                messagebox.showinfo("Başarılı", summary)
            return

        saved_employees = 0
        saved_targets = 0
        saved_achievements = 0
        errors: list[str] = []

        for row in self.employee_rows:
            targets, row_errors = self._collect_row_targets(row)
            errors.extend(row_errors)
            if not targets:
                continue

            employee_id = row["employee_id"]
            total_bonus = sum(t["target_amount"] for t in targets)

            try:
                save_employee_bonus_plan(employee_id, total_bonus, {self.period_code: targets})
                saved_employees += 1
                saved_targets += len(targets)
            except Exception as exc:
                errors.append(f"{row['name'].cget('text')}: {exc}")
                continue

            for slot in range(self._total_slot_count()):
                rate = row["achievement_rates"][slot] if slot < len(row["achievement_rates"]) else None
                amount = self._parse_optional_decimal(row["amounts"][slot].get())
                if rate is None or amount is None or amount <= 0:
                    continue
                target_no = self._slot_target_no(slot)
                meta = self._meta_for_slot(slot)
                try:
                    earned = calculate_bonus(amount, rate, meta["bonus_type"], self.period_code)
                    save_bonus_result_from_achievement(
                        employee_id,
                        self.period_code,
                        target_no,
                        meta["target_name"],
                        meta["payment_period"],
                        amount,
                        rate,
                        meta["bonus_type"],
                        earned,
                    )
                    saved_achievements += 1
                except Exception as exc:
                    errors.append(f"{row['name'].cget('text')} hedef {target_no}: {exc}")

            self._recalc_row(row)

        summary = f"{self.period_code} kaydedildi — {saved_employees} çalışan, {saved_targets} hedef"
        if saved_achievements:
            summary += f", {saved_achievements} gerçekleşme"
        self.status_label.configure(text=summary)

        if errors:
            messagebox.showwarning("Kayıt tamamlandı", summary + "\n\n" + "\n".join(errors[:10]))
        elif saved_employees == 0:
            messagebox.showinfo("Bilgi", "Kaydedilecek hedef yok. Tutar alanlarını doldurun.")
        else:
            messagebox.showinfo("Başarılı", summary)

    def _open_add_employee(self) -> None:
        _EmployeeAddDialog(self, on_added=self.reload)

    def _import_excel(self) -> None:
        path = filedialog.askopenfilename(
            title="Excel prim şablonu seçin",
            filetypes=[("Excel", "*.xlsx"), ("Tüm dosyalar", "*.*")],
        )
        if not path:
            return
        try:
            summary = import_bonus_excel(path)
            imported_period = summary.get("period_code", "Q1")
            self.load_period(imported_period if imported_period in ACHIEVEMENT_PERIODS else "Q1")
            messagebox.showinfo(
                "İçe aktarma tamamlandı",
                (
                    f"Dönem: {summary['period_code']}\n"
                    f"Çalışan: {summary['employees_imported']}\n"
                    f"Hedef: {summary['targets_imported']}\n"
                    f"Gerçekleşme: {summary['achievements_saved']}"
                ),
            )
        except Exception as exc:
            messagebox.showerror("İçe aktarma hatası", str(exc))
