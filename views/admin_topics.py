"""Konu (hedef) tanımlama paneli."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

import customtkinter as ctk

from db import add_topic, deactivate_topic, list_topics
from views.common import make_entry
from views.theme import EXCEL, TREEVIEW_STYLE, ghost_button, primary_button

_COLUMNS = {
    "id": ("ID", 60),
    "name": ("Konu Adı", 320),
    "created_at": ("Oluşturulma", 160),
}


class TopicsPanel(ctk.CTkFrame):
  def __init__(self, parent: tk.Misc, *, on_change=None) -> None:
    super().__init__(parent, fg_color=EXCEL["bg"])
    self.on_change = on_change
    self.grid(row=0, column=0, sticky="nsew")
    self.grid_columnconfigure(0, weight=1)
    self.grid_rowconfigure(1, weight=1)
    self._build()

  def _build(self) -> None:
    header = tk.Frame(self, bg="#FFFFFF", height=48)
    header.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 0))
    header.grid_propagate(False)
    tk.Label(
      header,
      text="Konu Tanımları",
      font=("Segoe UI", 12, "bold"),
      fg=EXCEL["text"],
      bg="#FFFFFF",
      anchor="w",
    ).pack(side="left", padx=12, pady=12)
    tk.Label(
      header,
      text="Prim planında seçilecek hedef konularını burada oluşturun.",
      font=("Segoe UI", 10),
      fg=EXCEL["text_muted"],
      bg="#FFFFFF",
    ).pack(side="left", padx=8)

    body = tk.Frame(self, bg=EXCEL["bg"])
    body.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
    body.grid_columnconfigure(0, weight=1)
    body.grid_rowconfigure(1, weight=1)

    form = tk.Frame(body, bg="#FFFFFF", bd=1, relief=tk.SOLID)
    form.grid(row=0, column=0, sticky="ew", pady=(0, 10))
    inner = tk.Frame(form, bg="#FFFFFF")
    inner.pack(fill="x", padx=16, pady=14)

    tk.Label(inner, text="Yeni Konu", font=_CELL_FONT_BOLD, bg="#FFFFFF", fg=EXCEL["text"]).pack(
      side="left", padx=(0, 12)
    )
    self.name_entry = make_entry(inner, width=280, height=32, placeholder_text="Örn. Satış Hedefi")
    self.name_entry.pack(side="left", padx=(0, 8))
    primary_button(inner, text="Ekle", width=90, height=32, command=self._on_add).pack(side="left", padx=4)
    ghost_button(inner, text="Sil", width=80, height=32, command=self._on_remove).pack(side="left", padx=4)

    table_wrap = tk.Frame(body, bg=EXCEL["border"], bd=1, relief=tk.SOLID)
    table_wrap.grid(row=1, column=0, sticky="nsew")
    table_wrap.grid_rowconfigure(0, weight=1)
    table_wrap.grid_columnconfigure(0, weight=1)

    self.tree = ttk.Treeview(
      table_wrap,
      columns=tuple(_COLUMNS),
      show="headings",
      height=12,
      style=TREEVIEW_STYLE,
    )
    for key, (label, width) in _COLUMNS.items():
      anchor = "w" if key == "name" else "center"
      self.tree.heading(key, text=label, anchor=anchor)
      self.tree.column(key, width=width, minwidth=width, anchor=anchor, stretch=key == "name")
    self.tree.grid(row=0, column=0, sticky="nsew", padx=1, pady=1)

    self.count_label = tk.Label(
      body,
      text="",
      font=("Segoe UI", 9),
      fg=EXCEL["text_muted"],
      bg=EXCEL["bg"],
      anchor="w",
    )
    self.count_label.grid(row=2, column=0, sticky="w", pady=(8, 0))

    self.refresh()

  def refresh(self) -> None:
    for item in self.tree.get_children():
      self.tree.delete(item)
    topics = list_topics()
    for topic in topics:
      self.tree.insert(
        "",
        "end",
        iid=str(topic["id"]),
        values=(topic["id"], topic["name"], topic.get("created_at") or "—"),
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
    name = self.tree.item(selected[0], "values")[1]
    if not messagebox.askyesno("Onay", f"'{name}' konusu silinsin mi?"):
      return
    try:
      deactivate_topic(topic_id)
      self.refresh()
      if self.on_change:
        self.on_change()
    except Exception as exc:
      messagebox.showerror("Hata", str(exc))


_CELL_FONT_BOLD = ("Segoe UI", 10, "bold")
