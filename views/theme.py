"""Festo kurumsal tasarım sistemi — Automation Suite / web sitesi referanslı."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

import customtkinter as ctk

# Festo marka renkleri
FESTO_BLUE = "#0091DC"
FESTO_NAVY = "#005596"
FESTO_BLUE_LIGHT = "#E5F4FB"
FESTO_BLUE_HOVER = "#007BB5"

# Excel tablo renkleri
EXCEL = {
    "bg": "#FFFFFF",
    "toolbar_top": "#E6E6E6",
    "toolbar_cmd": "#F0F0F0",
    "header": "#F0F0F0",
    "header_yellow": "#FFF59D",
    "header_blue": "#E5F4FB",
    "border": "#C8C8C8",
    "border_light": "#E0E0E0",
    "row": "#FFFFFF",
    "row_alt": "#FAFAFA",
    "row_hover": "#E5F4FB",
    "text": "#333333",
    "text_muted": "#666666",
    "accent": FESTO_BLUE,
    "accent_dark": FESTO_NAVY,
    "success": "#1A7F37",
    "frozen_bg": "#F0F0F0",
    "selection": "#CCE8F7",
}

COLORS = {
    "bg": ("#F0F0F0", "#F0F0F0"),
    "sidebar": ("#FFFFFF", "#FFFFFF"),
    "card": ("#FFFFFF", "#FFFFFF"),
    "card_border": ("#C8C8C8", "#C8C8C8"),
    "surface": ("#F0F0F0", "#F0F0F0"),
    "primary": (FESTO_BLUE, FESTO_BLUE),
    "primary_hover": (FESTO_BLUE_HOVER, FESTO_BLUE_HOVER),
    "danger": ("#CF222E", "#CF222E"),
    "danger_hover": ("#A40E26", "#A40E26"),
    "text": ("#333333", "#333333"),
    "text_muted": ("#666666", "#666666"),
    "accent": (FESTO_BLUE, FESTO_BLUE),
    "nav_active": (FESTO_BLUE_LIGHT, FESTO_BLUE_LIGHT),
    "nav_hover": ("#F0F0F0", "#F0F0F0"),
    "table_head": ("#F0F0F0", "#F0F0F0"),
    "table_row_alt": ("#FAFAFA", "#FAFAFA"),
    "table_row": ("#FFFFFF", "#FFFFFF"),
    "input_bg": ("#FFFFFF", "#FFFFFF"),
    "success": ("#1A7F37", "#1A7F37"),
    "period_q1": (FESTO_BLUE, FESTO_BLUE),
    "period_q2": ("#1A7F37", "#1A7F37"),
    "period_q3": ("#BF8700", "#BF8700"),
    "period_q4": ("#8250DF", "#8250DF"),
}

_FONT_SPECS: dict[str, dict] = {
    "title": {"size": 17, "weight": "bold"},
    "subtitle": {"size": 11},
    "section": {"size": 11, "weight": "bold"},
    "body": {"size": 11},
    "small": {"size": 10},
    "nav": {"size": 11, "weight": "bold"},
    "stat": {"size": 15, "weight": "bold"},
    "cell": {"size": 10},
    "cell_bold": {"size": 10, "weight": "bold"},
    "brand": {"size": 20, "weight": "bold"},
}

_font_cache: dict[str, ctk.CTkFont] = {}


def get_font(name: str) -> ctk.CTkFont:
    if name not in _font_cache:
        if name not in _FONT_SPECS:
            raise KeyError(f"Bilinmeyen font: {name}")
        _font_cache[name] = ctk.CTkFont(family="Segoe UI", **_FONT_SPECS[name])
    return _font_cache[name]


class _FontProxy:
    def __getitem__(self, name: str) -> ctk.CTkFont:
        return get_font(name)


FONTS = _FontProxy()

_TREE_STYLE = "Prim.Treeview"
_TTK_COMBO = "Festo.TCombobox"
_TTK_NOTEBOOK = "Festo.TNotebook"

TREEVIEW_STYLE = _TREE_STYLE
NOTEBOOK_STYLE = _TTK_NOTEBOOK


def apply_app_theme(root: tk.Misc) -> None:
    ctk.set_appearance_mode("light")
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
        background="#FFFFFF",
        foreground="#333333",
        fieldbackground="#FFFFFF",
        borderwidth=1,
        rowheight=26,
        font=("Segoe UI", 10),
    )
    style.configure(
        f"{_TREE_STYLE}.Heading",
        background="#F0F0F0",
        foreground="#666666",
        borderwidth=1,
        relief="flat",
        font=("Segoe UI", 10, "bold"),
    )
    style.map(
        _TREE_STYLE,
        background=[("selected", FESTO_BLUE_LIGHT)],
        foreground=[("selected", FESTO_NAVY)],
    )

    style.configure(
        _TTK_COMBO,
        fieldbackground="#FFFFFF",
        background="#F0F0F0",
        borderwidth=1,
        arrowsize=14,
        font=("Segoe UI", 9),
    )
    style.map(_TTK_COMBO, fieldbackground=[("readonly", "#FFFFFF")])

    style.configure("Festo.Vertical.TScrollbar", background="#E6E6E6", troughcolor="#F0F0F0")
    style.configure("Festo.Horizontal.TScrollbar", background="#E6E6E6", troughcolor="#F0F0F0")

    style.configure(_TTK_NOTEBOOK, background=EXCEL["bg"], borderwidth=0, tabmargins=[2, 4, 2, 0])
    style.configure(
        f"{_TTK_NOTEBOOK}.Tab",
        padding=[14, 6],
        font=("Segoe UI", 10, "bold"),
        background=EXCEL["toolbar_cmd"],
        foreground=EXCEL["text_muted"],
    )
    style.map(
        f"{_TTK_NOTEBOOK}.Tab",
        background=[("selected", FESTO_BLUE), ("active", FESTO_BLUE_LIGHT)],
        foreground=[("selected", "#FFFFFF"), ("active", FESTO_NAVY)],
    )


def festo_popup_menu(parent: tk.Misc) -> tk.Menu:
    """Festo tarzı açılır menü."""
    return tk.Menu(
        parent,
        tearoff=0,
        font=("Segoe UI", 10),
        bg="#FFFFFF",
        fg=EXCEL["text"],
        activebackground=FESTO_BLUE,
        activeforeground="#FFFFFF",
        selectcolor=FESTO_BLUE,
        relief="solid",
        borderwidth=1,
    )


def show_festo_popup_menu(
    parent: tk.Misc,
    anchor: tk.Misc,
    items: list[tuple[str, object | None]],
) -> None:
    """anchor altında Festo stilinde menü gösterir. ('---', None) ayırıcıdır."""
    menu = festo_popup_menu(parent)
    for label, command in items:
        if label == "---":
            menu.add_separator()
        elif command is None:
            menu.add_command(label=label, state="disabled")
        else:
            menu.add_command(label=label, command=command)
    try:
        menu.tk_popup(anchor.winfo_rootx(), anchor.winfo_rooty() + anchor.winfo_height())
    finally:
        menu.grab_release()


def festo_bordered_frame(parent: tk.Misc, *, bg: str = "#FFFFFF") -> tk.Frame:
    """İnce kenarlıklı Festo kart çerçevesi; iç frame döner."""
    wrap = tk.Frame(parent, bg=EXCEL["border"], bd=0)
    inner = tk.Frame(wrap, bg=bg)
    inner.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)
    wrap._festo_inner = inner  # type: ignore[attr-defined]
    return wrap


def festo_stat_tile(parent: tk.Misc, label: str, value: str, *, highlight: bool = False) -> tk.Frame:
    """Özet bilgi kutucuğu."""
    bg = FESTO_BLUE_LIGHT if highlight else "#FFFFFF"
    wrap = festo_bordered_frame(parent, bg=bg)
    inner = wrap._festo_inner  # type: ignore[attr-defined]
    tk.Label(inner, text=label, font=("Segoe UI", 9), fg=EXCEL["text_muted"], bg=bg, anchor="w").pack(
        fill="x", padx=12, pady=(10, 0)
    )
    tk.Label(
        inner,
        text=value,
        font=("Segoe UI", 12, "bold"),
        fg=FESTO_NAVY if highlight else EXCEL["text"],
        bg=bg,
        anchor="w",
    ).pack(fill="x", padx=12, pady=(2, 10))
    return wrap


def primary_button(parent: tk.Misc, **kwargs) -> ctk.CTkButton:
    options = {
        "fg_color": FESTO_BLUE,
        "hover_color": FESTO_BLUE_HOVER,
        "text_color": "#FFFFFF",
        "height": 28,
        "corner_radius": 3,
        "font": get_font("body"),
    }
    options.update(kwargs)
    return ctk.CTkButton(parent, **options)


def danger_button(parent: tk.Misc, **kwargs) -> ctk.CTkButton:
    options = {
        "fg_color": COLORS["danger"],
        "hover_color": COLORS["danger_hover"],
        "height": 28,
        "corner_radius": 3,
        "font": get_font("body"),
    }
    options.update(kwargs)
    return ctk.CTkButton(parent, **options)


def ghost_button(parent: tk.Misc, **kwargs) -> ctk.CTkButton:
    options = {
        "fg_color": "#FFFFFF",
        "border_width": 1,
        "border_color": EXCEL["border"],
        "text_color": COLORS["text"],
        "hover_color": EXCEL["toolbar_cmd"],
        "height": 28,
        "corner_radius": 3,
        "font": get_font("body"),
    }
    options.update(kwargs)
    return ctk.CTkButton(parent, **options)


def toolbar_button(parent: tk.Misc, text: str, command=None, *, primary: bool = False) -> ctk.CTkButton:
    """Automation Suite tarzı kompakt araç çubuğu butonu."""
    if primary:
        return primary_button(parent, text=text, command=command, height=26, corner_radius=2)
    return ghost_button(parent, text=text, command=command, height=26, corner_radius=2, fg_color=EXCEL["toolbar_cmd"])
