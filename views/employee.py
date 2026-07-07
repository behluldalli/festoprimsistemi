"""Çalışan arayüzü — sadece prim hakediş detayları."""

from __future__ import annotations

import customtkinter as ctk

from db import get_employee_bonus_summary, get_employee_by_id, list_bonus_results_for_employee
from utils import format_money, format_percent
from views.common import Card, PageHeader, TableCard, clear_treeview, create_treeview, stat_card
from views.theme import COLORS, FONTS, ghost_button

_BONUS_COLUMNS = {
    "period": ("Dönem", 100),
    "target_name": ("Hedef", 160),
    "target_bonus": ("Hedef Prim", 120),
    "achievement_rate": ("Gerçekleşme %", 120),
    "bonus_type": ("Prim Tipi", 170),
    "earned_bonus": ("Hak Edilen Prim", 130),
    "created_at": ("Kayıt Tarihi", 150),
}


class EmployeeView(ctk.CTkFrame):
    def __init__(self, master, user, on_logout) -> None:
        super().__init__(master, fg_color=COLORS["bg"])
        self.user = user
        self.on_logout = on_logout
        self.employee = get_employee_by_id(user["employee_id"])
        self.pack(fill="both", expand=True)
        self._build()
        self.refresh()

    def _build(self) -> None:
        if self.employee is None:
            PageHeader(self, "Erişim Hatası", "", on_logout=self.on_logout)
            ctk.CTkLabel(
                self,
                text="Çalışan kaydınız bulunamadı. Lütfen yöneticinize başvurun.",
                font=FONTS["body"],
                text_color=COLORS["text_muted"],
            ).pack(padx=24, pady=24)
            return

        name = self.employee["full_name"]
        dept = self.employee["department"] or ""
        pos = self.employee["position"] or ""
        subtitle = " · ".join(part for part in (dept, pos) if part)

        PageHeader(self, f"Hoş geldiniz, {name}", subtitle, on_logout=self.on_logout)

        summary = ctk.CTkFrame(self, fg_color="transparent")
        summary.pack(fill="x", padx=24, pady=(8, 16))

        self.total_label = stat_card(summary, "Toplam Hak Edilen Prim", "-")
        self.count_label = stat_card(summary, "Kayıt Sayısı", "-")

        ghost_button(summary, text="Yenile", width=100, command=self.refresh).pack(
            side="right", padx=(0, 0), pady=8
        )

        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=24, pady=(0, 24))

        list_card = TableCard(content, auto_pack=False)
        list_card.pack(side="left", fill="both", expand=True, padx=(0, 8))

        ctk.CTkLabel(
            list_card,
            text="Prim Hakediş Kayıtları",
            font=FONTS["section"],
        ).pack(anchor="w", padx=16, pady=(12, 0))

        self.bonus_tree = create_treeview(list_card.table_frame, _BONUS_COLUMNS, height=14)
        self.bonus_tree.pack(fill="both", expand=True)
        self.bonus_tree.bind("<<TreeviewSelect>>", self._on_select)

        detail_card = Card(content, width=300)
        detail_card.pack(side="right", fill="y")
        detail_card.pack_propagate(False)

        ctk.CTkLabel(
            detail_card,
            text="Kayıt Detayı",
            font=FONTS["section"],
        ).pack(anchor="w", padx=16, pady=(16, 8))

        self.detail_box = ctk.CTkTextbox(
            detail_card,
            font=FONTS["body"],
            fg_color=COLORS["surface"],
            border_color=COLORS["card_border"],
            corner_radius=8,
        )
        self.detail_box.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        self.detail_box.configure(state="disabled")
        self._set_detail_text("Detay görmek için listeden bir kayıt seçin.")

        self._results_cache: list = []

    def refresh(self) -> None:
        if self.employee is None:
            return

        summary = get_employee_bonus_summary(self.employee["id"])
        self.total_label.configure(text=f"{format_money(summary['total_earned'])} TL")
        self.count_label.configure(text=str(summary["record_count"]))

        self._results_cache = list_bonus_results_for_employee(self.employee["id"])
        clear_treeview(self.bonus_tree)

        for result in self._results_cache:
            self.bonus_tree.insert(
                "",
                "end",
                iid=str(result["id"]),
                values=(
                    result["period"],
                    result["target_name"],
                    format_money(result["target_bonus"]),
                    format_percent(result["achievement_rate"]),
                    result["bonus_type"],
                    format_money(result["earned_bonus"]),
                    result["created_at"],
                ),
            )

        self._set_detail_text("Detay görmek için listeden bir kayıt seçin.")

    def _on_select(self, _event) -> None:
        selected = self.bonus_tree.selection()
        if not selected:
            return

        result_id = int(selected[0])
        result = next((row for row in self._results_cache if row["id"] == result_id), None)
        if result is None:
            return

        detail = (
            f"Dönem: {result['period']}\n"
            f"Hedef: {result['target_name']}\n"
            f"Hedef Prim: {format_money(result['target_bonus'])} TL\n"
            f"Gerçekleşme: {format_percent(result['achievement_rate'])}%\n"
            f"Prim Tipi: {result['bonus_type']}\n"
            f"Hak Edilen Prim: {format_money(result['earned_bonus'])} TL\n"
            f"Kayıt Tarihi: {result['created_at']}\n"
        )
        self._set_detail_text(detail)

    def _set_detail_text(self, text: str) -> None:
        self.detail_box.configure(state="normal")
        self.detail_box.delete("1.0", "end")
        self.detail_box.insert("1.0", text)
        self.detail_box.configure(state="disabled")
