"""Giriş ekranı."""

from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    _project_root = Path(__file__).resolve().parent.parent
    if str(_project_root) not in sys.path:
        sys.path.insert(0, str(_project_root))

from tkinter import messagebox
from typing import Callable

import customtkinter as ctk
from PIL import Image

from constants import DEFAULT_ADMIN_PASSWORD, DEFAULT_ADMIN_USERNAME, FESTO_START_IMAGE
from db import authenticate_user
from views.common import Card, make_entry
from views.splash import resolve_asset
from views.theme import COLORS, FONTS, get_font, primary_button

FESTO_BLUE = "#0091DC"


class LoginView(ctk.CTkFrame):
    def __init__(self, master, on_success: Callable) -> None:
        super().__init__(master, fg_color=COLORS["bg"])
        self.on_success = on_success
        self._logo_image: ctk.CTkImage | None = None
        self.pack(fill="both", expand=True)
        self._build()

    def _build(self) -> None:
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.place(relx=0.5, rely=0.5, anchor="center")

        layout = ctk.CTkFrame(container, fg_color="transparent")
        layout.pack()

        self._build_brand_panel(layout)

        card = Card(layout, width=380, height=420)
        card.pack(side="left", padx=(20, 0))
        card.pack_propagate(False)

        form = ctk.CTkFrame(card, fg_color="transparent")
        form.pack(fill="both", expand=True, padx=36, pady=36)

        ctk.CTkLabel(form, text="Hoş Geldiniz", font=FONTS["title"]).pack(anchor="w")
        ctk.CTkLabel(
            form,
            text="Devam etmek için giriş yapın",
            font=FONTS["subtitle"],
            text_color=COLORS["text_muted"],
        ).pack(anchor="w", pady=(4, 28))

        ctk.CTkLabel(
            form,
            text="Kullanıcı Adı",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
        ).pack(anchor="w", pady=(0, 4))
        self.username_entry = make_entry(form, placeholder_text="Kullanıcı adı")
        self.username_entry.pack(fill="x", pady=(0, 16))
        self.username_entry.insert(0, DEFAULT_ADMIN_USERNAME)

        ctk.CTkLabel(
            form,
            text="Şifre",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
        ).pack(anchor="w", pady=(0, 4))
        self.password_entry = make_entry(form, placeholder_text="Şifre", show="*")
        self.password_entry.pack(fill="x", pady=(0, 24))
        self.password_entry.insert(0, DEFAULT_ADMIN_PASSWORD)

        primary_button(form, text="Giriş Yap", command=self._login).pack(fill="x")

        ctk.CTkLabel(
            form,
            text=f"Demo: {DEFAULT_ADMIN_USERNAME} / {DEFAULT_ADMIN_PASSWORD}",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
        ).pack(pady=(20, 0))

        self.password_entry.bind("<Return>", lambda _event: self._login())
        self.username_entry.bind("<Return>", lambda _event: self.password_entry.focus())

    def _build_brand_panel(self, parent: ctk.CTkFrame) -> None:
        brand = Card(parent, width=400, height=420)
        brand.pack(side="left")
        brand.pack_propagate(False)

        ctk.CTkFrame(brand, height=3, fg_color=FESTO_BLUE, corner_radius=0).pack(fill="x")

        inner = ctk.CTkFrame(brand, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=36, pady=32)

        self._load_logo(inner)

        divider = ctk.CTkFrame(inner, height=1, fg_color=COLORS["card_border"])
        divider.pack(fill="x", pady=(20, 20))

        ctk.CTkLabel(
            inner,
            text="Festo",
            font=get_font("title"),
            text_color=FESTO_BLUE,
            anchor="w",
        ).pack(anchor="w")

        ctk.CTkLabel(
            inner,
            text="Prim Yönetim Sistemi",
            font=get_font("section"),
            anchor="w",
        ).pack(anchor="w", pady=(6, 0))

        ctk.CTkLabel(
            inner,
            text="Çalışan prim planları, gerçekleşme takibi\nve hesaplama platformu.",
            font=FONTS["body"],
            text_color=COLORS["text_muted"],
            justify="left",
            anchor="w",
        ).pack(anchor="w", pady=(16, 0))

    def _load_logo(self, parent: ctk.CTkFrame) -> None:
        logo_path = resolve_asset(FESTO_START_IMAGE)
        if not logo_path.exists():
            return

        pil_image = Image.open(logo_path).convert("RGBA")
        max_w, max_h = 200, 72
        pil_image.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
        size = pil_image.size

        self._logo_image = ctk.CTkImage(
            light_image=pil_image,
            dark_image=pil_image,
            size=size,
        )
        ctk.CTkLabel(parent, image=self._logo_image, text="").pack(anchor="w")

    def _login(self) -> None:
        user = authenticate_user(self.username_entry.get(), self.password_entry.get())
        if user is None:
            messagebox.showerror("Giriş Başarısız", "Kullanıcı adı veya şifre hatalı.")
            return

        self.on_success(user)


if __name__ == "__main__":
    from app import main

    main()
