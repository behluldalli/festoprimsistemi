"""Ortak arayüz bileşenleri."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

import customtkinter as ctk

from views.theme import COLORS, FONTS, FESTO_BLUE, _TREE_STYLE, danger_button, ghost_button, primary_button

# Geriye dönük uyumluluk — eski excel header kaldırıldı


def create_treeview(
    parent: tk.Misc,
    columns: dict[str, tuple[str, int]],
    *,
    height: int,
    stretch_last: bool = False,
    center_columns: frozenset[str] | None = None,
) -> ttk.Treeview:
    tree = ttk.Treeview(
        parent,
        columns=tuple(columns),
        show="headings",
        height=height,
        style=_TREE_STYLE,
    )
    numeric_center = {"id", "q1", "q2", "q3", "q4", "target_no"}
    numeric_right = {"achievement_rate", "earned_bonus", "target_bonus", "total_bonus"}
    centered = center_columns if center_columns is not None else numeric_center | numeric_right

    col_keys = list(columns.keys())
    for index, (key, (label, width)) in enumerate(columns.items()):
        if key in numeric_center:
            anchor = "center"
        elif key in numeric_right:
            anchor = "e"
        elif key in centered:
            anchor = "center"
        else:
            anchor = "w"
        stretch = stretch_last and index == len(col_keys) - 1
        tree.heading(key, text=label, anchor=anchor)
        tree.column(
            key,
            width=width,
            minwidth=width,
            anchor=anchor,
            stretch=stretch,
        )
    return tree


def clear_treeview(tree: ttk.Treeview) -> None:
    for row in tree.get_children():
        tree.delete(row)


def department_label(department: str | None) -> str:
    return department.strip() if department and department.strip() else "Belirtilmemiş"


def employee_option_label(employee: dict) -> str:
    return f'{employee["id"]} - {employee["full_name"]}'


class Card(ctk.CTkFrame):
    """Kenarlıklı içerik kartı."""

    def __init__(self, parent: tk.Misc, **kwargs) -> None:
        super().__init__(
            parent,
            fg_color=COLORS["card"],
            border_width=1,
            border_color=COLORS["card_border"],
            corner_radius=12,
            **kwargs,
        )


class PageHeader(ctk.CTkFrame):
    """Sayfa başlığı ve aksiyon çubuğu."""

    def __init__(
        self,
        parent: tk.Misc,
        title: str,
        subtitle: str = "",
        *,
        on_logout=None,
    ) -> None:
        super().__init__(parent, fg_color="transparent")
        self.pack(fill="x", padx=24, pady=(20, 0))

        left = ctk.CTkFrame(self, fg_color="transparent")
        left.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(left, text=title, font=FONTS["title"], anchor="w").pack(anchor="w")
        if subtitle:
            ctk.CTkLabel(
                left,
                text=subtitle,
                font=FONTS["subtitle"],
                text_color=COLORS["text_muted"],
                anchor="w",
            ).pack(anchor="w", pady=(2, 0))

        if on_logout:
            ghost_button(self, text="Çıkış Yap", width=110, command=on_logout).pack(side="right")


def build_header(parent: tk.Misc, title: str, subtitle: str, on_logout) -> PageHeader:
    return PageHeader(parent, title, subtitle, on_logout=on_logout)


def build_section_title(parent: tk.Misc, text: str) -> ctk.CTkLabel:
    return ctk.CTkLabel(parent, text=text, font=FONTS["section"], anchor="w")


class PageToolbar(ctk.CTkFrame):
    """Sayfa üst araç çubuğu."""

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent, fg_color="transparent")
        self.pack(fill="x", padx=24, pady=(16, 8))

        self.left = ctk.CTkFrame(self, fg_color="transparent")
        self.left.pack(side="left", fill="x", expand=True)
        self.right = ctk.CTkFrame(self, fg_color="transparent")
        self.right.pack(side="right")


class FilterBar(Card):
    """Filtre alanı — departman, çalışan vb."""

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent)
        self.pack(fill="x", padx=24, pady=(0, 12))
        self.inner = ctk.CTkFrame(self, fg_color="transparent")
        self.inner.pack(fill="x", padx=16, pady=14)


def labeled_field(parent: tk.Misc, label: str, widget: tk.Misc, *, row: int, col: int) -> None:
    ctk.CTkLabel(
        parent,
        text=label,
        font=FONTS["small"],
        text_color=COLORS["text_muted"],
        anchor="w",
    ).grid(row=row, column=col, padx=(0, 8), pady=(0, 4), sticky="w")
    widget.grid(row=row + 1, column=col, padx=(0, 12), pady=(0, 4), sticky="ew")


def make_option_menu(parent: tk.Misc, values: list[str], **kwargs) -> ctk.CTkOptionMenu:
    return ctk.CTkOptionMenu(
        parent,
        values=values,
        height=28,
        corner_radius=3,
        font=FONTS["body"],
        dropdown_font=FONTS["body"],
        fg_color="#FFFFFF",
        button_color=FESTO_BLUE,
        button_hover_color=FESTO_BLUE_HOVER,
        **kwargs,
    )


def make_entry(parent: tk.Misc, **kwargs) -> ctk.CTkEntry:
    from views.theme import EXCEL

    options = {
        "height": 32,
        "corner_radius": 3,
        "font": FONTS["body"],
        "border_color": EXCEL["border"],
        "border_width": 1,
        "fg_color": "#FFFFFF",
    }
    options.update(kwargs)
    return ctk.CTkEntry(parent, **options)


def stat_card(parent: tk.Misc, label: str, value: str = "-") -> ctk.CTkLabel:
    card = Card(parent)
    card.pack(side="left", padx=(0, 12))
    inner = ctk.CTkFrame(card, fg_color="transparent")
    inner.pack(padx=20, pady=14)
    ctk.CTkLabel(inner, text=label, font=FONTS["small"], text_color=COLORS["text_muted"]).pack(anchor="w")
    value_label = ctk.CTkLabel(inner, text=value, font=FONTS["stat"])
    value_label.pack(anchor="w", pady=(4, 0))
    return value_label


class TableCard(Card):
    """Treeview içeren tablo kartı."""

    def __init__(self, parent: tk.Misc, *, auto_pack: bool = True) -> None:
        super().__init__(parent)
        if auto_pack:
            self.pack(fill="both", expand=True, padx=24, pady=(0, 24))
        self.table_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.table_frame.pack(fill="both", expand=True, padx=12, pady=12)


def empty_state(parent: tk.Misc, message: str) -> ctk.CTkLabel:
    label = ctk.CTkLabel(
        parent,
        text=message,
        font=FONTS["body"],
        text_color=COLORS["text_muted"],
    )
    label.pack(expand=True, pady=40)
    return label
