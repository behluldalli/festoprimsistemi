"""Admin — Prim Planı sekmesi (çoklu hedef / konu seçimi)."""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import customtkinter as ctk

from constants import (
    ACHIEVEMENT_PERIODS,
    BONUS_TYPES,
    DEFAULT_BONUS_TYPE,
    NONE_TOPIC_LABEL,
    PAYMENT_PERIODS,
    PERIOD_LABELS,
)
from db import list_bonus_plan_rows, list_topics, save_employee_bonus_plan
from excel_import import import_bonus_excel
from utils import format_money, parse_decimal
from views.common import FilterBar, PageToolbar, TableCard, clear_treeview, create_treeview, make_entry, make_option_menu
from views.theme import COLORS, FONTS, ghost_button, primary_button

_PLAN_COLUMNS = {
    "name": ("Ad Soyad", 180),
    "department": ("Bölüm", 110),
    "position": ("Function", 100),
    "total_bonus": ("Toplam Prim", 110),
    "q1": ("Q1", 56),
    "q2": ("Q2", 56),
    "q3": ("Q3", 56),
    "q4": ("Q4", 56),
}


class BonusPlanEditDialog(ctk.CTkToplevel):
    def __init__(self, parent: tk.Misc, plan: dict, topics: list[dict], on_saved) -> None:
        super().__init__(parent)
        self.plan = plan
        self.on_saved = on_saved
        self.period_frames: dict[str, ctk.CTkScrollableFrame] = {}
        self.period_rows: dict[str, list[dict]] = {p: [] for p in ACHIEVEMENT_PERIODS}
        self._load_topics(topics)

        self.title(f"Prim Planı — {plan['full_name']}")
        self.geometry("760x660")
        self.resizable(True, True)
        self.transient(parent.winfo_toplevel())
        self.grab_set()
        self._build()
        self.after(100, self.lift)

    def _load_topics(self, topics: list[dict]) -> None:
        self.topic_labels = [NONE_TOPIC_LABEL]
        self.topic_id_by_label: dict[str, int | None] = {NONE_TOPIC_LABEL: None}
        self.topic_label_by_id: dict[int, str] = {}
        for topic in topics:
            label = topic["name"]
            self.topic_labels.append(label)
            self.topic_id_by_label[label] = topic["id"]
            self.topic_label_by_id[topic["id"]] = label

    def _build(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=24, pady=(20, 8))
        ctk.CTkLabel(header, text=self.plan["full_name"], font=FONTS["title"]).pack(anchor="w")
        ctk.CTkLabel(
            header,
            text=f"{self.plan['department'] or '—'} · {self.plan['position'] or '—'}",
            font=FONTS["subtitle"],
            text_color=COLORS["text_muted"],
        ).pack(anchor="w", pady=(4, 0))
        ctk.CTkLabel(
            header,
            text="Konu seçimi isteğe bağlıdır. Gerçekleşme oranları ayrı sekmeden girilir.",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
        ).pack(anchor="w", pady=(6, 0))

        total_row = ctk.CTkFrame(self, fg_color=COLORS["surface"], corner_radius=10)
        total_row.pack(fill="x", padx=24, pady=(0, 12))
        inner = ctk.CTkFrame(total_row, fg_color="transparent")
        inner.pack(fill="x", padx=16, pady=12)
        ctk.CTkLabel(inner, text="Toplam Prim", font=FONTS["section"]).pack(side="left")
        self.total_entry = make_entry(inner, width=140)
        self.total_entry.pack(side="left", padx=(16, 0))
        self.total_entry.insert(0, str(self.plan["total_bonus"] or 0))

        self.period_tabs = ctk.CTkTabview(self)
        self.period_tabs.pack(fill="both", expand=True, padx=24, pady=8)

        for period_code in ACHIEVEMENT_PERIODS:
            tab = self.period_tabs.add(PERIOD_LABELS[period_code])
            self._build_period_tab(period_code, tab)
            self._load_period_targets(period_code)

        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(fill="x", padx=24, pady=(8, 20))
        ghost_button(footer, text="İptal", width=100, command=self.destroy).pack(side="right", padx=(8, 0))
        primary_button(footer, text="Kaydet", width=120, command=self._on_save).pack(side="right")

    def _build_period_tab(self, period_code: str, parent: ctk.CTkFrame) -> None:
        toolbar = ctk.CTkFrame(parent, fg_color="transparent")
        toolbar.pack(fill="x", pady=(8, 8))
        ctk.CTkLabel(
            toolbar,
            text="Konu (isteğe bağlı) · tutar · ödeme · prim tipi",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
        ).pack(side="left")
        primary_button(
            toolbar,
            text="+ Hedef Ekle",
            width=120,
            command=lambda p=period_code: self._add_target_row(p),
        ).pack(side="right")

        frame = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        frame.pack(fill="both", expand=True)
        self.period_frames[period_code] = frame

    def _resolve_topic_label(self, target: dict) -> str:
        topic_id = target.get("topic_id")
        if topic_id and int(topic_id) in self.topic_label_by_id:
            return self.topic_label_by_id[int(topic_id)]
        name = (target.get("target_name") or "").strip()
        if name in self.topic_id_by_label:
            return name
        return NONE_TOPIC_LABEL

    def _load_period_targets(self, period_code: str) -> None:
        targets = self.plan["period_targets"].get(period_code, [])
        if targets:
            for target in targets:
                self._add_target_row(
                    period_code,
                    topic_label=self._resolve_topic_label(target),
                    target_name=target.get("target_name") or "",
                    payment_period=target["payment_period"],
                    target_amount=target["target_amount"],
                    bonus_type=target["bonus_type"],
                    target_no=int(target["target_no"]),
                )
        else:
            self._add_target_row(period_code)

    def _add_target_row(
        self,
        period_code: str,
        *,
        topic_label: str = NONE_TOPIC_LABEL,
        target_name: str = "",
        payment_period: str = PAYMENT_PERIODS[0],
        target_amount: float | str = 0,
        bonus_type: str = DEFAULT_BONUS_TYPE,
        target_no: int | None = None,
    ) -> None:
        frame = self.period_frames[period_code]
        row_no = target_no or (len(self.period_rows[period_code]) + 1)

        card = ctk.CTkFrame(frame, fg_color=COLORS["surface"], corner_radius=8)
        card.pack(fill="x", pady=4)
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=12, pady=10)
        inner.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(inner, text=f"#{row_no}", width=28, font=FONTS["body"]).grid(
            row=0, column=0, rowspan=3, padx=(0, 8), sticky="nw"
        )

        topic_menu = make_option_menu(inner, self.topic_labels, width=220)
        if topic_label not in self.topic_labels:
            topic_label = NONE_TOPIC_LABEL
        topic_menu.set(topic_label)
        topic_menu.grid(row=0, column=1, sticky="ew", pady=2)

        name_entry = make_entry(inner, placeholder_text="Hedef adı (konu yoksa)")
        if topic_label == NONE_TOPIC_LABEL and target_name:
            name_entry.insert(0, target_name)
        elif topic_label == NONE_TOPIC_LABEL:
            name_entry.insert(0, f"Hedef {row_no}")
        name_entry.grid(row=1, column=1, sticky="ew", pady=2)

        amount_entry = make_entry(inner, width=100, placeholder_text="Tutar")
        amount_entry.insert(0, str(target_amount or 0))
        amount_entry.grid(row=0, column=2, padx=(8, 0), pady=2)

        payment_menu = make_option_menu(inner, list(PAYMENT_PERIODS), width=120)
        payment_menu.set(payment_period if payment_period in PAYMENT_PERIODS else PAYMENT_PERIODS[0])
        payment_menu.grid(row=2, column=1, sticky="w", pady=2)

        type_menu = make_option_menu(inner, list(BONUS_TYPES), width=200)
        type_menu.set(bonus_type if bonus_type in BONUS_TYPES else DEFAULT_BONUS_TYPE)
        type_menu.grid(row=2, column=2, padx=(8, 0), pady=2)

        self.period_rows[period_code].append(
            {
                "card": card,
                "target_no": row_no,
                "topic_menu": topic_menu,
                "name_entry": name_entry,
                "amount_entry": amount_entry,
                "payment_menu": payment_menu,
                "type_menu": type_menu,
            }
        )

    def _on_save(self) -> None:
        try:
            period_targets: dict[str, list[dict]] = {}
            for period_code in ACHIEVEMENT_PERIODS:
                targets: list[dict] = []
                for index, row in enumerate(self.period_rows[period_code], start=1):
                    amount = parse_decimal(row["amount_entry"].get())
                    if amount <= 0:
                        continue

                    topic_label = row["topic_menu"].get()
                    topic_id = self.topic_id_by_label.get(topic_label)

                    targets.append(
                        {
                            "target_no": index,
                            "topic_id": topic_id,
                            "target_name": row["name_entry"].get().strip() or f"Hedef {index}",
                            "payment_period": row["payment_menu"].get(),
                            "target_amount": amount,
                            "bonus_type": row["type_menu"].get(),
                        }
                    )
                period_targets[period_code] = targets

            save_employee_bonus_plan(
                self.plan["employee_id"],
                parse_decimal(self.total_entry.get()),
                period_targets,
            )
            self.on_saved()
            self.destroy()
            messagebox.showinfo("Başarılı", "Prim planı kaydedildi.")
        except Exception as exc:
            messagebox.showerror("Hata", str(exc))


class BonusPlanTab:
    def __init__(self, parent: ctk.CTkFrame) -> None:
        self.parent = parent
        self.plans_cache: list[dict] = []
        self.search_var = tk.StringVar()
        self._build()
        self.refresh()

    def _build(self) -> None:
        toolbar = PageToolbar(self.parent)
        ctk.CTkLabel(
            toolbar.left,
            text="Prim planında hedef tutarlarını tanımlayın. Gerçekleşme → ayrı sekme.",
            font=FONTS["body"],
            text_color=COLORS["text_muted"],
        ).pack(side="left")
        ghost_button(toolbar.right, text="Yenile", width=90, command=self.refresh).pack(side="right")
        primary_button(toolbar.right, text="Excel'den İçe Aktar", width=150, command=self._on_import).pack(
            side="right", padx=(0, 8)
        )

        search_card = FilterBar(self.parent)
        search_card.inner.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            search_card.inner,
            text="Çalışan Ara",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
            anchor="w",
        ).grid(row=0, column=0, padx=(0, 12), sticky="w")

        self.search_entry = make_entry(
            search_card.inner,
            textvariable=self.search_var,
            placeholder_text="Ad, bölüm veya function ile arayın...",
        )
        self.search_entry.grid(row=0, column=1, sticky="ew")
        self.search_entry.bind("<KeyRelease>", self._on_search_changed)

        ghost_button(search_card.inner, text="Temizle", width=90, command=self._clear_search).grid(
            row=0, column=2, padx=(12, 0), sticky="e"
        )

        self.info_label = ctk.CTkLabel(
            self.parent,
            text="",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
            anchor="w",
        )
        self.info_label.pack(anchor="w", padx=24, pady=(0, 4))

        table_card = TableCard(self.parent)
        self.tree = create_treeview(
            table_card.table_frame,
            _PLAN_COLUMNS,
            height=14,
            stretch_last=True,
        )
        vsb = ttk.Scrollbar(table_card.table_frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(table_card.table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        table_card.table_frame.grid_rowconfigure(0, weight=1)
        table_card.table_frame.grid_columnconfigure(0, weight=1)

        self.tree.bind("<Double-1>", lambda _e: self._on_edit())
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        action = ctk.CTkFrame(self.parent, fg_color="transparent")
        action.pack(fill="x", padx=24, pady=(0, 16))
        self.edit_btn = primary_button(
            action,
            text="Seçili Planı Düzenle",
            width=180,
            state="disabled",
            command=self._on_edit,
        )
        self.edit_btn.pack(side="left")

    def refresh(self) -> None:
        self.plans_cache = list_bonus_plan_rows()
        self._render_table()

    def _clear_search(self) -> None:
        self.search_var.set("")
        self._render_table()

    def _on_search_changed(self, _event=None) -> None:
        self._render_table()

    def _matches_search(self, plan: dict, query: str) -> bool:
        if not query:
            return True
        haystack = " ".join(
            (
                str(plan.get("full_name") or ""),
                str(plan.get("department") or ""),
                str(plan.get("position") or ""),
            )
        ).lower()
        return query in haystack

    def _render_table(self) -> None:
        query = self.search_var.get().strip().lower()
        clear_treeview(self.tree)
        self.edit_btn.configure(state="disabled")

        if not self.plans_cache:
            self.info_label.configure(text="0 çalışan — önce çalışan ekleyin.")
            return

        shown = 0
        for plan in self.plans_cache:
            if not self._matches_search(plan, query):
                continue

            period_targets = plan["period_targets"]
            self.tree.insert(
                "",
                "end",
                iid=str(plan["employee_id"]),
                values=(
                    plan["full_name"],
                    plan["department"] or "—",
                    plan["position"] or "—",
                    format_money(plan["total_bonus"] or 0),
                    len(period_targets.get("Q1", [])),
                    len(period_targets.get("Q2", [])),
                    len(period_targets.get("Q3", [])),
                    len(period_targets.get("Q4", [])),
                ),
            )
            shown += 1

        if query:
            self.info_label.configure(
                text=f"{shown} / {len(self.plans_cache)} çalışan · arama: “{self.search_var.get().strip()}”"
            )
        else:
            self.info_label.configure(
                text=f"{shown} çalışan · Q1–Q4 sütunları atanmış konu/hedef sayısını gösterir"
            )

        if self.plans_cache and shown == 0:
            self.info_label.configure(text="Arama sonucu bulunamadı.")

    def _on_import(self) -> None:
        path = filedialog.askopenfilename(
            title="Excel Prim Dosyası Seçin",
            filetypes=[("Excel", "*.xlsx"), ("Tüm dosyalar", "*.*")],
        )
        if not path:
            return
        try:
            summary = import_bonus_excel(path, import_achievements=True)
            self.refresh()
            messagebox.showinfo(
                "İçe Aktarma Tamamlandı",
                f"Dönem: {summary['period_code']}\n"
                f"Çalışan: {summary['employees_imported']}\n"
                f"Hedef: {summary['targets_imported']}\n"
                f"Gerçekleşme: {summary['achievements_saved']}\n"
                f"Atlanan satır: {summary['skipped_rows']}",
            )
            if summary["errors"]:
                messagebox.showwarning("Uyarılar", "\n".join(summary["errors"][:10]))
        except Exception as exc:
            messagebox.showerror("İçe Aktarma Hatası", str(exc))

    def _on_select(self, _event=None) -> None:
        self.edit_btn.configure(state="normal" if self.tree.selection() else "disabled")

    def _get_selected_plan(self) -> dict | None:
        selected = self.tree.selection()
        if not selected:
            return None
        employee_id = int(selected[0])
        return next((p for p in self.plans_cache if p["employee_id"] == employee_id), None)

    def _on_edit(self) -> None:
        plan = self._get_selected_plan()
        if plan is None:
            messagebox.showwarning("Uyarı", "Düzenlemek için bir çalışan seçin.")
            return

        topics = list_topics()
        BonusPlanEditDialog(self.parent, plan, topics, on_saved=self.refresh)
