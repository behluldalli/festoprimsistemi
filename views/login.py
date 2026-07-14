"""Giriş ekranı — Festo kurumsal kimlik."""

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
from views.common import make_entry
from views.splash import resolve_asset
from views.theme import COLORS, EXCEL, FESTO_BLUE, FESTO_NAVY, FONTS, get_font, primary_button


class LoginView(ctk.CTkFrame):
    def __init__(self, master, on_success: Callable) -> None:
        super().__init__(master, fg_color=EXCEL["toolbar_cmd"])
        self.on_success = on_success
        self._logo_image: ctk.CTkImage | None = None
        self.pack(fill="both", expand=True)
        self._build()

    def _build(self) -> None:
        self._build_top_bar()

        center = ctk.CTkFrame(self, fg_color="transparent")
        center.place(relx=0.5, rely=0.52, anchor="center")

        card = ctk.CTkFrame(
            center,
            fg_color="#FFFFFF",
            corner_radius=4,
            border_width=1,
            border_color=EXCEL["border"],
            width=420,
            height=400,
        )
        card.pack()
        card.pack_propagate(False)

        ctk.CTkFrame(card, height=4, fg_color=FESTO_BLUE, corner_radius=0).pack(fill="x")

        form = ctk.CTkFrame(card, fg_color="transparent")
        form.pack(fill="both", expand=True, padx=40, pady=32)

        ctk.CTkLabel(form, text="Giriş Yapın", font=FONTS["title"], text_color=FESTO_NAVY).pack(anchor="w")
        ctk.CTkLabel(
            form,
            text="Prim Yönetim Sistemi",
            font=FONTS["subtitle"],
            text_color=COLORS["text_muted"],
        ).pack(anchor="w", pady=(2, 24))

        ctk.CTkLabel(form, text="Kullanıcı Adı", font=FONTS["small"], text_color=COLORS["text_muted"]).pack(
            anchor="w", pady=(0, 4)
        )
        self.username_entry = make_entry(form, placeholder_text="Kullanıcı adı", height=34)
        self.username_entry.pack(fill="x", pady=(0, 14))
        self.username_entry.insert(0, DEFAULT_ADMIN_USERNAME)

        ctk.CTkLabel(form, text="Şifre", font=FONTS["small"], text_color=COLORS["text_muted"]).pack(
            anchor="w", pady=(0, 4)
        )
        self.password_entry = make_entry(form, placeholder_text="Şifre", show="*", height=34)
        self.password_entry.pack(fill="x", pady=(0, 22))
        self.password_entry.insert(0, DEFAULT_ADMIN_PASSWORD)

        primary_button(form, text="Giriş Yap", height=34, corner_radius=3, command=self._login).pack(fill="x")

        ctk.CTkLabel(
            form,
            text=f"Demo: {DEFAULT_ADMIN_USERNAME} / {DEFAULT_ADMIN_PASSWORD}",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
        ).pack(pady=(16, 0))

        self.password_entry.bind("<Return>", lambda _event: self._login())
        self.username_entry.bind("<Return>", lambda _event: self.password_entry.focus())

    def _build_top_bar(self) -> None:
        bar = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=0, height=52)
        bar.pack(fill="x")
        bar.pack_propagate(False)

        inner = ctk.CTkFrame(bar, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=24)

        ctk.CTkLabel(
            inner,
            text="Prim Yönetim",
            font=get_font("section"),
            text_color=COLORS["text_muted"],
        ).pack(side="left", pady=14)

        logo_wrap = ctk.CTkFrame(inner, fg_color="transparent")
        logo_wrap.pack(side="right", pady=10)
        self._load_logo(logo_wrap)
        if self._logo_image is None:
            ctk.CTkLabel(
                logo_wrap,
                text="FESTO",
                font=get_font("brand"),
                text_color=FESTO_BLUE,
            ).pack()

        ctk.CTkFrame(self, height=1, fg_color=EXCEL["border"]).pack(fill="x")

    def _load_logo(self, parent: ctk.CTkFrame) -> None:
        logo_path = resolve_asset(FESTO_START_IMAGE)
        if not logo_path.exists():
            return
        pil_image = Image.open(logo_path)
        if pil_image.mode == "P":
            pil_image = pil_image.convert("RGBA" if "transparency" in pil_image.info else "RGB")
        elif pil_image.mode not in ("RGB", "RGBA"):
            pil_image = pil_image.convert("RGBA")
        # Oranı koru — sıkıştırma / bozma yok
        pil_image.thumbnail((140, 42), Image.Resampling.LANCZOS)
        if pil_image.mode == "RGBA":
            bg = Image.new("RGBA", pil_image.size, (255, 255, 255, 255))
            pil_image = Image.alpha_composite(bg, pil_image).convert("RGB")
        self._logo_image = ctk.CTkImage(
            light_image=pil_image,
            dark_image=pil_image,
            size=pil_image.size,
        )
        ctk.CTkLabel(parent, image=self._logo_image, text="", fg_color="transparent").pack()

    def _login(self) -> None:
        user = authenticate_user(self.username_entry.get(), self.password_entry.get())
        if user is None:
            messagebox.showerror("Giriş Başarısız", "Kullanıcı adı veya şifre hatalı.")
            return
        self.on_success(user)


if __name__ == "__main__":
    from app import main

    main()
