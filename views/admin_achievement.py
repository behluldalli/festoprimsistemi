"""Admin — Gerçekleşme Girişi sekmesi (konu seç → oran gir)."""

from __future__ import annotations

from tkinter import messagebox

import customtkinter as ctk

from bonus_calculator import calculate_bonus
from constants import ACHIEVEMENT_PERIODS, PERIOD_QUARTER
from db import list_achievement_rows, list_employees, save_bonus_result_from_achievement
from utils import format_achievement_input, format_money, parse_achievement_rate
from views.common import (
    Card,
    FilterBar,
    PageToolbar,
    department_label,
    employee_option_label,
    labeled_field,
    make_entry,
    make_option_menu,
)
from views.theme import COLORS, FONTS, ghost_button, primary_button

_TOPIC_PLACEHOLDER = "Konu seçin"


class AchievementTab:
    def __init__(self, parent: ctk.CTkFrame) -> None:
        self.parent = parent
        self.employees_cache: list = []
        self.current_rows: list[dict] = []
        self.topic_targets: dict[str, dict] = {}
        self._build()
        self.refresh_employees()

    def _build(self) -> None:
        toolbar = PageToolbar(self.parent)
        ctk.CTkLabel(
            toolbar.left,
            text="1) Çalışan ve dönem seçin  →  2) Konu seçin  →  3) Gerçekleşme % girin ve kaydedin.",
            font=FONTS["body"],
            text_color=COLORS["text_muted"],
            wraplength=760,
            justify="left",
        ).pack(side="left")

        filter_card = FilterBar(self.parent)
        filter_card.inner.grid_columnconfigure((0, 1), weight=1)

        self.department_option = make_option_menu(
            filter_card.inner,
            ["Departman seçin"],
            command=self._on_department_changed,
            width=220,
        )
        self.employee_option = make_option_menu(
            filter_card.inner,
            ["Önce departman seçin"],
            command=self._on_employee_changed,
            width=260,
        )
        self.period_option = make_option_menu(
            filter_card.inner,
            list(ACHIEVEMENT_PERIODS),
            command=self._on_period_changed,
            width=120,
        )
        self.period_option.set(ACHIEVEMENT_PERIODS[0])

        labeled_field(filter_card.inner, "Departman", self.department_option, row=0, col=0)
        labeled_field(filter_card.inner, "Çalışan", self.employee_option, row=0, col=1)
        labeled_field(filter_card.inner, "Periyod", self.period_option, row=0, col=2)
        ghost_button(filter_card.inner, text="Yenile", width=90, command=self.refresh_employees).grid(
            row=1, column=3, padx=(0, 0), pady=(18, 0), sticky="s"
        )

        self.status_label = ctk.CTkLabel(
            self.parent,
            text="Önce departman ve çalışan seçin.",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
            anchor="w",
        )
        self.status_label.pack(anchor="w", padx=24, pady=(0, 8))

        self.entry_card = Card(self.parent)
        self.entry_card.pack(fill="x", padx=24, pady=(0, 12))
        entry_inner = ctk.CTkFrame(self.entry_card, fg_color="transparent")
        entry_inner.pack(fill="x", padx=20, pady=20)
        entry_inner.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            entry_inner,
            text="Konu seçimi ve gerçekleşme girişi",
            font=FONTS["section"],
        ).grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 12))

        self.topic_option = make_option_menu(
            entry_inner,
            [_TOPIC_PLACEHOLDER],
            command=self._on_topic_changed,
            width=320,
            state="disabled",
        )
        labeled_field(entry_inner, "Konu", self.topic_option, row=1, col=0)

        meta = ctk.CTkFrame(entry_inner, fg_color=COLORS["surface"], corner_radius=8)
        meta.grid(row=1, column=1, columnspan=2, sticky="ew", padx=(0, 12), pady=(18, 0))
        meta_inner = ctk.CTkFrame(meta, fg_color="transparent")
        meta_inner.pack(fill="x", padx=14, pady=12)
        self.meta_label = ctk.CTkLabel(
            meta_inner,
            text="Konu seçildiğinde hedef tutarı ve prim tipi burada görünür.",
            font=FONTS["body"],
            text_color=COLORS["text_muted"],
            justify="left",
            anchor="w",
        )
        self.meta_label.pack(anchor="w")

        rate_frame = ctk.CTkFrame(entry_inner, fg_color="transparent")
        rate_frame.grid(row=1, column=3, sticky="e", pady=(18, 0))
        ctk.CTkLabel(
            rate_frame,
            text="Gerçekleşme %",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
        ).pack(anchor="w")
        self.achievement_entry = make_entry(
            rate_frame,
            width=140,
            placeholder_text="Örn: 95",
            state="disabled",
        )
        self.achievement_entry.configure(
            height=44,
            font=FONTS["section"],
            border_color=COLORS["accent"],
            border_width=2,
            fg_color=("#FFFDE7", "#1A2332"),
        )
        self.achievement_entry.pack(pady=(4, 0))
        self.achievement_entry.bind("<KeyRelease>", self._on_rate_changed)

        preview_row = ctk.CTkFrame(entry_inner, fg_color="transparent")
        preview_row.grid(row=2, column=0, columnspan=4, sticky="ew", pady=(16, 0))
        self.earned_preview = ctk.CTkLabel(
            preview_row,
            text="Hak edilen: —",
            font=FONTS["stat"],
        )
        self.earned_preview.pack(side="left")
        self.save_topic_btn = primary_button(
            preview_row,
            text="Bu konuyu kaydet",
            width=150,
            state="disabled",
            command=self._on_save_current_topic,
        )
        self.save_topic_btn.pack(side="right")

        self.list_card = Card(self.parent)
        self.list_card.pack(fill="both", expand=True, padx=24, pady=(0, 12))
        list_header = ctk.CTkFrame(self.list_card, fg_color="transparent")
        list_header.pack(fill="x", padx=12, pady=(12, 4))
        ctk.CTkLabel(
            list_header,
            text="Tüm konular özeti",
            font=FONTS["section"],
        ).pack(side="left")
        ctk.CTkLabel(
            list_header,
            text="Birden fazla konu için üstten konu değiştirerek giriş yapın.",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
        ).pack(side="left", padx=(12, 0))

        header = ctk.CTkFrame(self.list_card, fg_color=COLORS["surface"], corner_radius=8)
        header.pack(fill="x", padx=12, pady=(4, 4))
        for col, (text, width) in enumerate(
            [
                ("#", 36),
                ("Konu", 180),
                ("Hedef Tutar", 100),
                ("Prim Tipi", 140),
                ("Gerçekleşme %", 110),
                ("Hak Edilen", 100),
            ]
        ):
            ctk.CTkLabel(
                header,
                text=text,
                width=width,
                font=FONTS["small"],
                text_color=COLORS["text_muted"],
                anchor="w" if col == 1 else "center",
            ).grid(row=0, column=col, padx=6, pady=8, sticky="w" if col == 1 else "ew")

        self.rows_scroll = ctk.CTkScrollableFrame(self.list_card, fg_color="transparent", height=160)
        self.rows_scroll.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        self.empty_label = ctk.CTkLabel(
            self.rows_scroll,
            text="Planlanmış konu yok. Önce Prim Planı sekmesinden konu ve hedef ekleyin.",
            font=FONTS["body"],
            text_color=COLORS["text_muted"],
        )
        self.empty_label.pack(pady=24)

        action = ctk.CTkFrame(self.parent, fg_color="transparent")
        action.pack(fill="x", padx=24, pady=(0, 24))
        totals = ctk.CTkFrame(action, fg_color="transparent")
        totals.pack(side="left", fill="x", expand=True)
        self.total_label = ctk.CTkLabel(totals, text="Toplam hak edilen: —", font=FONTS["stat"])
        self.total_label.pack(anchor="w")
        self.quarter_pay_label = ctk.CTkLabel(
            totals,
            text="Çeyrekte ödenecek (Excel: toplam/4): —",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
        )
        self.quarter_pay_label.pack(anchor="w", pady=(4, 0))

    @staticmethod
    def _topic_key(data: dict) -> str:
        return f"{data['target_no']} · {data['target_name']}"

    def refresh_employees(self) -> None:
        self.employees_cache = list_employees()
        departments = sorted(
            {department_label(emp["department"]) for emp in self.employees_cache}
        )
        if departments:
            self.department_option.configure(values=["Departman seçin", *departments])
        else:
            self.department_option.configure(values=["Departman seçin"])
        self.department_option.set("Departman seçin")
        self.employee_option.configure(values=["Önce departman seçin"])
        self.employee_option.set("Önce departman seçin")
        self._clear_form()
        self.status_label.configure(text="Önce departman ve çalışan seçin.")

    def _on_department_changed(self, department: str) -> None:
        if department == "Departman seçin":
            self.employee_option.configure(values=["Önce departman seçin"])
            self.employee_option.set("Önce departman seçin")
            self._clear_form()
            return

        employees = [
            emp
            for emp in self.employees_cache
            if department_label(emp["department"]) == department
        ]
        options = [employee_option_label(emp) for emp in employees]
        if options:
            self.employee_option.configure(values=["Çalışan seçin", *options])
            self.employee_option.set("Çalışan seçin")
        else:
            self.employee_option.configure(values=["Bu departmanda çalışan yok"])
            self.employee_option.set("Bu departmanda çalışan yok")
        self._clear_form()

    def _on_employee_changed(self, _selection: str) -> None:
        self._load_rows()

    def _on_period_changed(self, _selection: str) -> None:
        self._load_rows()

    def _parse_employee_id(self) -> int | None:
        selection = self.employee_option.get()
        if selection in ("Önce departman seçin", "Çalışan seçin", "Bu departmanda çalışan yok"):
            return None
        if " - " not in selection:
            return None
        return int(selection.split(" - ", 1)[0])

    def _get_selected_employee(self) -> dict | None:
        employee_id = self._parse_employee_id()
        if employee_id is None:
            return None
        for emp in self.employees_cache:
            if emp["id"] == employee_id:
                return emp
        return None

    def _disable_topic_entry(self) -> None:
        self.topic_option.configure(values=[_TOPIC_PLACEHOLDER], state="disabled")
        self.topic_option.set(_TOPIC_PLACEHOLDER)
        self.achievement_entry.configure(state="disabled")
        self.achievement_entry.delete(0, "end")
        self.save_topic_btn.configure(state="disabled")
        self.meta_label.configure(
            text="Konu seçildiğinde hedef tutarı ve prim tipi burada görünür."
        )
        self.earned_preview.configure(text="Hak edilen: —")

    def _clear_form(self) -> None:
        for child in self.rows_scroll.winfo_children():
            child.destroy()
        self.empty_label = ctk.CTkLabel(
            self.rows_scroll,
            text="Planlanmış konu yok. Önce Prim Planı sekmesinden konu ve hedef ekleyin.",
            font=FONTS["body"],
            text_color=COLORS["text_muted"],
        )
        self.empty_label.pack(pady=24)
        self.current_rows.clear()
        self.topic_targets.clear()
        self._disable_topic_entry()
        self.total_label.configure(text="Toplam hak edilen: —")
        self.quarter_pay_label.configure(text="Çeyrekte ödenecek (Excel: toplam/4): —")

    def _get_selected_topic_data(self) -> dict | None:
        selection = self.topic_option.get()
        if selection == _TOPIC_PLACEHOLDER:
            return None
        return self.topic_targets.get(selection)

    def _on_topic_changed(self, selection: str) -> None:
        if selection == _TOPIC_PLACEHOLDER:
            self.achievement_entry.configure(state="disabled")
            self.achievement_entry.delete(0, "end")
            self.save_topic_btn.configure(state="disabled")
            self.meta_label.configure(
                text="Konu seçildiğinde hedef tutarı ve prim tipi burada görünür."
            )
            self.earned_preview.configure(text="Hak edilen: —")
            return

        data = self.topic_targets.get(selection)
        if data is None:
            return

        self.achievement_entry.configure(state="normal")
        self.achievement_entry.delete(0, "end")
        if data.get("achievement_rate") is not None:
            self.achievement_entry.insert(
                0, format_achievement_input(float(data["achievement_rate"]))
            )

        self.meta_label.configure(
            text=(
                f"Hedef tutar: {format_money(data['target_amount'])}  ·  "
                f"Ödeme: {data['payment_period']}  ·  "
                f"Prim tipi: {data['bonus_type']}"
            )
        )
        self.save_topic_btn.configure(state="normal")
        self._on_rate_changed()

    def _on_rate_changed(self, _event=None) -> None:
        data = self._get_selected_topic_data()
        raw = self.achievement_entry.get().strip()
        if data is None or not raw:
            self.earned_preview.configure(text="Hak edilen: —")
            return

        try:
            achievement_rate = parse_achievement_rate(raw)
            earned = calculate_bonus(
                float(data["target_amount"]),
                achievement_rate,
                data["bonus_type"],
                self.period_option.get(),
            )
            self.earned_preview.configure(text=f"Hak edilen: {format_money(earned)}")
        except Exception:
            self.earned_preview.configure(text="Hak edilen: geçersiz oran")

    def _refresh_totals(self) -> None:
        earned_values: list[float] = []
        quarter_total = 0.0
        for row in self.current_rows:
            bonus = row.get("saved_bonus")
            if bonus is None:
                continue
            earned_values.append(bonus)
            if row["data"]["payment_period"] == PERIOD_QUARTER:
                quarter_total += bonus

        if not earned_values:
            self.total_label.configure(text="Toplam hak edilen: —")
            self.quarter_pay_label.configure(text="Çeyrekte ödenecek (Excel: toplam/4): —")
            return

        total = sum(earned_values)
        self.total_label.configure(text=f"Toplam hak edilen: {format_money(total)}")
        self.quarter_pay_label.configure(
            text=f"Çeyrekte ödenecek (Excel: toplam/4): {format_money(quarter_total / 4)}"
        )

    def _rebuild_summary_list(self) -> None:
        for child in self.rows_scroll.winfo_children():
            child.destroy()
        self.current_rows.clear()

        if not self.topic_targets:
            self.empty_label = ctk.CTkLabel(
                self.rows_scroll,
                text="Planlanmış konu yok. Önce Prim Planı sekmesinden konu ve hedef ekleyin.",
                font=FONTS["body"],
                text_color=COLORS["text_muted"],
            )
            self.empty_label.pack(pady=24)
            return

        for index, (key, data) in enumerate(self.topic_targets.items()):
            saved_bonus = (
                float(data["earned_bonus"])
                if data.get("earned_bonus") is not None
                else None
            )
            rate_text = (
                format_achievement_input(float(data["achievement_rate"]))
                if data.get("achievement_rate") is not None
                else "—"
            )
            earned_text = format_money(saved_bonus) if saved_bonus is not None else "—"

            row_card = ctk.CTkFrame(
                self.rows_scroll,
                fg_color=COLORS["surface"] if index % 2 == 0 else "transparent",
                corner_radius=8,
            )
            row_card.pack(fill="x", pady=2)
            ctk.CTkLabel(row_card, text=str(data["target_no"]), width=36).grid(
                row=0, column=0, padx=6, pady=10
            )
            ctk.CTkLabel(row_card, text=data["target_name"], width=180, anchor="w").grid(
                row=0, column=1, padx=6, pady=10, sticky="w"
            )
            ctk.CTkLabel(
                row_card, text=format_money(data["target_amount"]), width=100
            ).grid(row=0, column=2, padx=6, pady=10)
            ctk.CTkLabel(row_card, text=data["bonus_type"], width=140, anchor="w").grid(
                row=0, column=3, padx=6, pady=10, sticky="w"
            )
            ctk.CTkLabel(row_card, text=rate_text, width=110).grid(
                row=0, column=4, padx=6, pady=10
            )
            ctk.CTkLabel(row_card, text=earned_text, width=100).grid(
                row=0, column=5, padx=6, pady=10
            )
            self.current_rows.append({"data": data, "key": key, "saved_bonus": saved_bonus})

    def _load_rows(self) -> None:
        self._clear_form()
        employee = self._get_selected_employee()
        period_code = self.period_option.get()

        if employee is None:
            return

        rows = list_achievement_rows(employee["id"], period_code)
        if not rows:
            self.status_label.configure(
                text=(
                    f"{period_code} için planlı konu yok. "
                    "Prim Planı → çalışanı düzenle → Q1 sekmesinden konu ve tutar ekleyin."
                )
            )
            return

        self.topic_targets = {self._topic_key(data): data for data in rows}
        topic_options = list(self.topic_targets.keys())

        self.status_label.configure(
            text=f"{employee['full_name']} · {period_code} — aşağıdan konu seçip gerçekleşme % girin."
        )
        self.topic_option.configure(values=[_TOPIC_PLACEHOLDER, *topic_options], state="normal")
        self.topic_option.set(topic_options[0])
        self._on_topic_changed(topic_options[0])
        self._rebuild_summary_list()
        self._refresh_totals()

    def _save_topic(self, data: dict, achievement_rate: float, earned_bonus: float) -> None:
        employee = self._get_selected_employee()
        if employee is None:
            raise ValueError("Çalışan seçili değil.")

        period_code = self.period_option.get()
        save_bonus_result_from_achievement(
            employee["id"],
            period_code,
            data["target_no"],
            data["target_name"],
            data["payment_period"],
            float(data["target_amount"]),
            achievement_rate,
            data["bonus_type"],
            earned_bonus,
        )
        data["achievement_rate"] = achievement_rate
        data["earned_bonus"] = earned_bonus

    def _on_save_current_topic(self) -> None:
        data = self._get_selected_topic_data()
        if data is None:
            messagebox.showwarning("Uyarı", "Önce konu seçin.")
            return

        raw = self.achievement_entry.get().strip()
        if not raw:
            messagebox.showwarning("Uyarı", "Gerçekleşme oranı girin.")
            return

        try:
            achievement_rate = parse_achievement_rate(raw)
            earned_bonus = calculate_bonus(
                float(data["target_amount"]),
                achievement_rate,
                data["bonus_type"],
                self.period_option.get(),
            )
            self._save_topic(data, achievement_rate, earned_bonus)
            self.earned_preview.configure(text=f"Hak edilen: {format_money(earned_bonus)}")
            self._rebuild_summary_list()
            self._refresh_totals()
            messagebox.showinfo(
                "Başarılı",
                f"'{data['target_name']}' için gerçekleşme kaydedildi.\n"
                f"Hak edilen: {format_money(earned_bonus)}",
            )
        except Exception as exc:
            messagebox.showerror("Hata", str(exc))
