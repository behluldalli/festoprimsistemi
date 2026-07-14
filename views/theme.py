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
    "header_green": "#70AD47",
    "header_green_light": "#C6E0B4",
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


def festo_nav_separator(parent: tk.Misc) -> tk.Frame:
    """Dikey ayırıcı — Festo web navigasyonu."""
    return tk.Frame(parent, bg=EXCEL["border"], width=1)


_active_festo_dropdown: tk.Toplevel | None = None
_dropdown_close_job: str | None = None
_dropdown_close_popup: tk.Toplevel | None = None


def _cancel_dropdown_close() -> None:
    global _dropdown_close_job, _dropdown_close_popup
    if (
        _dropdown_close_job is not None
        and _dropdown_close_popup is not None
        and _dropdown_close_popup.winfo_exists()
    ):
        try:
            _dropdown_close_popup.after_cancel(_dropdown_close_job)
        except tk.TclError:
            pass
    _dropdown_close_job = None
    _dropdown_close_popup = None


def _schedule_dropdown_close(popup: tk.Toplevel, ms: int = 220) -> None:
    global _dropdown_close_job, _dropdown_close_popup

    def _close() -> None:
        global _active_festo_dropdown, _dropdown_close_job, _dropdown_close_popup
        if popup.winfo_exists():
            popup.destroy()
        if _active_festo_dropdown is popup:
            _active_festo_dropdown = None
        _dropdown_close_job = None
        _dropdown_close_popup = None

    _cancel_dropdown_close()
    _dropdown_close_popup = popup
    _dropdown_close_job = popup.after(ms, _close)


def festo_toolbar_tab(
    parent: tk.Misc,
    text: str,
    command=None,
    *,
    width: int | None = None,
) -> tk.Button:
    """İlk araç çubuğu görünümü — düz sekme butonu."""
    options: dict = {
        "text": text,
        "font": ("Segoe UI", 9, "bold"),
        "relief": "flat",
        "bd": 0,
        "padx": 10,
        "pady": 2,
        "cursor": "hand2",
        "bg": EXCEL["toolbar_cmd"],
        "fg": EXCEL["text"],
        "activebackground": EXCEL["border_light"],
        "activeforeground": EXCEL["text"],
        "command": command,
    }
    if width is not None:
        options["width"] = width
    btn = tk.Button(parent, **options)
    btn.pack(side="left", padx=1)
    return btn


def set_toolbar_tab_active(btn: tk.Button, active: bool) -> None:
    if active:
        btn.configure(bg=FESTO_BLUE, fg="#FFFFFF", activebackground=FESTO_NAVY)
    else:
        btn.configure(
            bg=EXCEL["toolbar_cmd"],
            fg=EXCEL["text"],
            activebackground=EXCEL["border_light"],
        )


class FestoDropdownButton:
    """Yenile/Excel tarzı buton — hover veya tık ile Festo mega menü açar."""

    def __init__(
        self,
        parent: tk.Misc,
        text: str,
        get_menu,
        *,
        menu_parent: tk.Misc,
        hover_delay_ms: int = 220,
    ) -> None:
        self.get_menu = get_menu
        self.menu_parent = menu_parent
        self.hover_delay_ms = hover_delay_ms
        self._hover_job: str | None = None

        self.button = ghost_button(
            parent,
            text=text,
            command=self.open_menu,
            height=26,
            corner_radius=2,
            fg_color="#FFFFFF",
        )
        self.button.pack(side="left", padx=2)

        self.button.bind("<Enter>", self._on_enter, add="+")
        self.button.bind("<Leave>", self._on_leave, add="+")

    def _on_enter(self, _event: tk.Event) -> None:
        self._cancel_hover_job()
        self._hover_job = self.button.after(self.hover_delay_ms, self.open_menu)

    def _on_leave(self, _event: tk.Event) -> None:
        self._cancel_hover_job()

    def _cancel_hover_job(self) -> None:
        if self._hover_job is not None:
            try:
                self.button.after_cancel(self._hover_job)
            except tk.TclError:
                pass
            self._hover_job = None

    def open_menu(self) -> None:
        self._cancel_hover_job()
        title, items = self.get_menu()
        show_festo_dropdown(self.menu_parent, self.button, title, items, hover_mode=True)


def festo_toolbar_action(
    parent: tk.Misc,
    text: str,
    command=None,
    *,
    primary: bool = False,
) -> tk.Button:
    """Festo üst bar aksiyon butonu."""
    if primary:
        return tk.Button(
            parent,
            text=text,
            font=("Segoe UI", 9, "bold"),
            bg=FESTO_BLUE,
            fg="#FFFFFF",
            activebackground=FESTO_NAVY,
            activeforeground="#FFFFFF",
            relief="flat",
            bd=0,
            padx=12,
            pady=4,
            cursor="hand2",
            command=command,
        )
    return tk.Button(
        parent,
        text=text,
        font=("Segoe UI", 9),
        bg="#FFFFFF",
        fg=EXCEL["text"],
        activebackground=EXCEL["border_light"],
        activeforeground=EXCEL["text"],
        relief="solid",
        bd=1,
        highlightbackground=EXCEL["border"],
        highlightthickness=1,
        padx=10,
        pady=3,
        cursor="hand2",
        command=command,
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


def show_festo_dropdown(
    parent: tk.Misc,
    anchor: tk.Misc,
    title: str,
    items: list[tuple[str, object | None]],
    *,
    hover_mode: bool = False,
) -> tk.Toplevel:
    """Festo web sitesi tarzı beyaz açılır menü paneli."""
    global _active_festo_dropdown

    if _active_festo_dropdown is not None and _active_festo_dropdown.winfo_exists():
        _active_festo_dropdown.destroy()

    popup = tk.Toplevel(parent)
    _active_festo_dropdown = popup
    _cancel_dropdown_close()
    popup.withdraw()
    popup.overrideredirect(True)
    popup.configure(bg="#FFFFFF")

    shell = tk.Frame(
        popup,
        bg="#FFFFFF",
        highlightbackground=EXCEL["border"],
        highlightthickness=1,
        bd=0,
    )
    shell.pack(fill="both", expand=True)

    header = tk.Frame(shell, bg="#FFFFFF")
    header.pack(fill="x", padx=14, pady=(12, 8))
    tk.Label(
        header,
        text=title,
        font=("Segoe UI", 10, "bold"),
        bg="#FFFFFF",
        fg=EXCEL["text"],
        anchor="w",
    ).pack(side="left")
    tk.Label(
        header,
        text="▾",
        font=("Segoe UI", 10),
        bg="#FFFFFF",
        fg=FESTO_BLUE,
    ).pack(side="right")

    tk.Frame(shell, bg=EXCEL["border_light"], height=1).pack(fill="x", padx=12)

    body = tk.Frame(shell, bg="#FFFFFF")
    body.pack(fill="both", expand=True, padx=0, pady=4)

    def _close(_event=None) -> None:
        global _active_festo_dropdown
        _cancel_dropdown_close()
        if popup.winfo_exists():
            popup.destroy()
        if _active_festo_dropdown is popup:
            _active_festo_dropdown = None

    def _bind_hover(row: tk.Frame, labels: list[tk.Label]) -> None:
        def on_enter(_e: tk.Event) -> None:
            row.configure(bg=FESTO_BLUE_LIGHT)
            for lbl in labels:
                lbl.configure(bg=FESTO_BLUE_LIGHT)

        def on_leave(_e: tk.Event) -> None:
            row.configure(bg="#FFFFFF")
            for lbl in labels:
                lbl.configure(bg="#FFFFFF")

        row.bind("<Enter>", on_enter)
        row.bind("<Leave>", on_leave)
        for lbl in labels:
            lbl.bind("<Enter>", on_enter)
            lbl.bind("<Leave>", on_leave)

    for label, command in items:
        if label == "---":
            tk.Frame(body, bg=EXCEL["border_light"], height=1).pack(fill="x", padx=8, pady=2)
            continue
        row = tk.Frame(body, bg="#FFFFFF", cursor="hand2" if command else "")
        row.pack(fill="x")
        text_lbl = tk.Label(
            row,
            text=label,
            font=("Segoe UI", 10),
            bg="#FFFFFF",
            fg=EXCEL["text"] if command else EXCEL["text_muted"],
            anchor="w",
            padx=12,
            pady=9,
        )
        text_lbl.pack(side="left", fill="x", expand=True)
        chevron = tk.Label(
            row,
            text="›",
            font=("Segoe UI", 12),
            bg="#FFFFFF",
            fg=EXCEL["text_muted"],
            padx=8,
        )
        chevron.pack(side="right")

        if command is None:
            text_lbl.configure(fg=EXCEL["text_muted"])
            continue

        def on_click(_e: tk.Event, cmd=command) -> None:
            _close()
            cmd()

        _bind_hover(row, [text_lbl, chevron])
        row.bind("<Button-1>", on_click)
        text_lbl.bind("<Button-1>", on_click)
        chevron.bind("<Button-1>", on_click)

    popup.update_idletasks()
    width = max(260, shell.winfo_reqwidth())
    height = shell.winfo_reqheight()
    x = anchor.winfo_rootx()
    y = anchor.winfo_rooty() + anchor.winfo_height()
    popup.geometry(f"{width}x{height}+{x}+{y}")
    shell.configure(width=width, height=height)
    popup.deiconify()
    popup.lift()

    if hover_mode:
        for widget in (popup, shell, header, body):
            widget.bind("<Enter>", lambda _e: _cancel_dropdown_close())
            widget.bind("<Leave>", lambda _e: _schedule_dropdown_close(popup))
        anchor.bind("<Leave>", lambda _e: _schedule_dropdown_close(popup), add="+")
    else:
        popup.focus_set()

        def _on_focus_out(event: tk.Event) -> None:
            if event.widget == popup:
                _close()

        popup.bind("<FocusOut>", _on_focus_out)
        parent.bind("<Button-1>", lambda e: _close(), add="+")

    return popup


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
