"""Admin — Konular sekmesi."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk

from db import add_topic, deactivate_topic, list_topics
from views.common import Card, PageToolbar, TableCard, clear_treeview, create_treeview, make_entry
from views.theme import COLORS, FONTS, danger_button, ghost_button, primary_button

_TOPIC_COLUMNS = {
    "id": ("ID", 60),
    "name": ("Konu Adı", 360),
    "created_at": ("Oluşturulma", 180),
}


class TopicsTab:
    def __init__(self, parent: ctk.CTkFrame, *, on_change=None) -> None:
        self.parent = parent
        self.on_change = on_change
        self._build()
        self.refresh()

    def _build(self) -> None:
        toolbar = PageToolbar(self.parent)
        ctk.CTkLabel(
            toolbar.left,
            text="Prim hesaplamada kullanılacak konuları tanımlayın.",
            font=FONTS["body"],
            text_color=COLORS["text_muted"],
        ).pack(side="left")
        ghost_button(toolbar.right, text="Yenile", width=90, command=self.refresh).pack(side="right")

        form_card = Card(self.parent)
        form_card.pack(fill="x", padx=24, pady=(0, 12))
        form = ctk.CTkFrame(form_card, fg_color="transparent")
        form.pack(fill="x", padx=16, pady=16)
        form.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(form, text="Yeni Konu", font=FONTS["section"]).grid(
            row=0, column=0, columnspan=4, sticky="w", pady=(0, 10)
        )
        self.name_entry = make_entry(form, placeholder_text="Örn: Satış Hedefi, Müşteri Memnuniyeti")
        self.name_entry.grid(row=1, column=0, columnspan=2, sticky="ew", padx=(0, 12))
        primary_button(form, text="Ekle", width=100, command=self._on_add).grid(row=1, column=2, padx=(0, 8))
        danger_button(form, text="Sil", width=100, command=self._on_remove).grid(row=1, column=3)

        self.count_label = ctk.CTkLabel(
            self.parent,
            text="0 konu",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
            anchor="w",
        )
        self.count_label.pack(anchor="w", padx=24, pady=(0, 4))

        table_card = TableCard(self.parent)
        self.tree = create_treeview(table_card.table_frame, _TOPIC_COLUMNS, height=14)
        self.tree.pack(fill="both", expand=True)

        self.name_entry.bind("<Return>", lambda _e: self._on_add())

    def refresh(self) -> None:
        topics = list_topics()
        clear_treeview(self.tree)
        for topic in topics:
            self.tree.insert(
                "",
                "end",
                iid=str(topic["id"]),
                values=(topic["id"], topic["name"], topic["created_at"]),
            )
        self.count_label.configure(text=f"{len(topics)} konu tanımlı")

    def _on_add(self) -> None:
        try:
            add_topic(self.name_entry.get())
            self.name_entry.delete(0, tk.END)
            self.refresh()
            if self.on_change:
                self.on_change()
            messagebox.showinfo("Başarılı", "Konu eklendi.")
        except Exception as exc:
            messagebox.showerror("Hata", str(exc))

    def _on_remove(self) -> None:
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Uyarı", "Silmek için bir konu seçin.")
            return

        topic_id = int(selected[0])
        topic_name = self.tree.item(selected[0], "values")[1]
        if not messagebox.askyesno("Onay", f"'{topic_name}' konusunu silmek istiyor musunuz?"):
            return

        try:
            deactivate_topic(topic_id)
            self.refresh()
            if self.on_change:
                self.on_change()
            messagebox.showinfo("Başarılı", "Konu silindi.")
        except Exception as exc:
            messagebox.showerror("Hata", str(exc))
