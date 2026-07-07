"""Uygulama geneli tasarım sistemi."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

import customtkinter as ctk

# Renk paleti — kurumsal koyu tema
COLORS = {
    "bg": ("#F4F6F9", "#0F1117"),
    "sidebar": ("#FFFFFF", "#161B22"),
    "card": ("#FFFFFF", "#1C2128"),
    "card_border": ("#E2E8F0", "#30363D"),
    "surface": ("#F8FAFC", "#21262D"),
    "primary": ("#2563EB", "#3B82F6"),
    "primary_hover": ("#1D4ED8", "#2563EB"),
    "danger": ("#DC2626", "#EF4444"),
    "danger_hover": ("#B91C1C", "#DC2626"),
    "text": ("#0F172A", "#E6EDF3"),
    "text_muted": ("#64748B", "#8B949E"),
    "accent": ("#0EA5E9", "#58A6FF"),
    "nav_active": ("#EFF6FF", "#1F2937"),
    "nav_hover": ("#F1F5F9", "#262C36"),
    "table_head": ("#E2E8F0", "#21262D"),
    "table_row_alt": ("#F8FAFC", "#161B22"),
    "table_row": ("#FFFFFF", "#1C2128"),
    "input_bg": ("#FFFFFF", "#0D1117"),
}

_FONT_SPECS: dict[str, dict] = {
    "title": {"size": 22, "weight": "bold"},
    "subtitle": {"size": 13},
    "section": {"size": 15, "weight": "bold"},
    "body": {"size": 13},
    "small": {"size": 11},
    "nav": {"size": 13, "weight": "bold"},
    "stat": {"size": 20, "weight": "bold"},
}

_font_cache: dict[str, ctk.CTkFont] = {}


def get_font(name: str) -> ctk.CTkFont:
    """CTkFont nesnelerini kök pencere oluştuktan sonra üretir."""
    if name not in _font_cache:
        if name not in _FONT_SPECS:
            raise KeyError(f"Bilinmeyen font: {name}")
        _font_cache[name] = ctk.CTkFont(**_FONT_SPECS[name])
    return _font_cache[name]


class _FontProxy:
    """FONTS['body'] sözdizimini koruyan gecikmeli font erişimi."""

    def __getitem__(self, name: str) -> ctk.CTkFont:
        return get_font(name)


FONTS = _FontProxy()

NAV_ITEMS = (
    "Çalışan Yönetimi",
    "Konular",
    "Prim Planı",
    "Gerçekleşme Girişi",
    "Tüm Sonuçlar",
)

_TREE_STYLE = "Prim.Treeview"


def apply_app_theme(root: tk.Misc) -> None:
    """Uygulama temasını ve ttk stillerini yapılandırır."""
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")

    for name in _FONT_SPECS:
        get_font(name)

    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure(
        _TREE_STYLE,
        background="#1C2128",
        foreground="#E6EDF3",
        fieldbackground="#1C2128",
        borderwidth=0,
        rowheight=32,
        font=("Segoe UI", 10),
    )
    style.configure(
        f"{_TREE_STYLE}.Heading",
        background="#21262D",
        foreground="#8B949E",
        borderwidth=0,
        relief="flat",
        font=("Segoe UI", 10, "bold"),
    )
    style.map(
        _TREE_STYLE,
        background=[("selected", "#2563EB")],
        foreground=[("selected", "#FFFFFF")],
    )
    style.map(
        f"{_TREE_STYLE}.Heading",
        background=[("active", "#30363D")],
    )


def primary_button(parent: tk.Misc, **kwargs) -> ctk.CTkButton:
    return ctk.CTkButton(
        parent,
        fg_color=COLORS["primary"],
        hover_color=COLORS["primary_hover"],
        height=36,
        corner_radius=8,
        font=get_font("body"),
        **kwargs,
    )


def danger_button(parent: tk.Misc, **kwargs) -> ctk.CTkButton:
    return ctk.CTkButton(
        parent,
        fg_color=COLORS["danger"],
        hover_color=COLORS["danger_hover"],
        height=36,
        corner_radius=8,
        font=get_font("body"),
        **kwargs,
    )


def ghost_button(parent: tk.Misc, **kwargs) -> ctk.CTkButton:
    return ctk.CTkButton(
        parent,
        fg_color="transparent",
        border_width=1,
        border_color=COLORS["card_border"],
        text_color=COLORS["text"],
        hover_color=COLORS["nav_hover"],
        height=36,
        corner_radius=8,
        font=get_font("body"),
        **kwargs,
    )
