"""Prim hesaplama masaüstü uygulaması — giriş noktası."""

from __future__ import annotations

import queue
import threading
import traceback

import customtkinter as ctk
from tkinter import messagebox
import tkinter as tk

from constants import (
    FESTO_LOGIN_IMAGE,
    FESTO_START_IMAGE,
    ROLE_ADMIN,
    ROLE_EMPLOYEE,
    SPLASH_DURATION_MS,
)
from db import init_db
from views.admin import AdminView
from views.employee import EmployeeView
from views.login import LoginView
from views.splash import SplashFrame, SplashScreen, resolve_asset
from views.theme import apply_app_theme


class PrimApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()

        apply_app_theme(self)

        self.title("Festo — Prim Yönetim")
        self.geometry("1366x800")
        self.minsize(1200, 720)
        try:
            self.state("zoomed")
        except tk.TclError:
            pass

        self.current_view = None
        self._startup_splash: SplashFrame | None = None
        self._pending_user = None
        self._db_queue: queue.Queue = queue.Queue()
        self._db_ready = False
        self._splash_min_time_passed = False
        self._login_splash: SplashScreen | None = None

        self._show_startup_splash()
        self._poll_database_queue()
        self.after(SPLASH_DURATION_MS, self._on_splash_min_time_elapsed)

        threading.Thread(target=self._connect_database, daemon=True).start()

    def _show_startup_splash(self) -> None:
        self._startup_splash = SplashFrame(
            self,
            resolve_asset(FESTO_START_IMAGE),
            show_status=True,
            animate_entry=True,
        )
        self.update()

    def _connect_database(self) -> None:
        try:
            init_db()
            self._db_queue.put(("ok", None))
        except Exception as exc:
            self._db_queue.put(("error", exc))

    def _poll_database_queue(self) -> None:
        try:
            status, payload = self._db_queue.get_nowait()
        except queue.Empty:
            self.after(100, self._poll_database_queue)
            return

        if status == "ok":
            self._db_ready = True
            if self._startup_splash is not None and self._startup_splash.winfo_exists():
                self._startup_splash.set_status_message("Database Connection Ok")
            self._try_finish_startup()
        else:
            self._on_database_error(payload)

    def _on_splash_min_time_elapsed(self) -> None:
        self._splash_min_time_passed = True
        self._try_finish_startup()

    def _try_finish_startup(self) -> None:
        if not self._db_ready or not self._splash_min_time_passed:
            return

        if self._startup_splash is not None and self._startup_splash.winfo_exists():
            self._startup_splash.destroy()
            self._startup_splash = None
        self._show_login()

    def _on_database_error(self, exc: Exception) -> None:
        if self._startup_splash is not None and self._startup_splash.winfo_exists():
            self._startup_splash.destroy()
            self._startup_splash = None
        messagebox.showerror("Veritabanı Hatası", str(exc))
        self.destroy()

    def _clear_view(self) -> None:
        if self.current_view is not None:
            self.current_view.destroy()
            self.current_view = None

    def _show_login(self) -> None:
        self._clear_view()
        self.current_view = LoginView(self, on_success=self._on_login_success)

    def _on_login_success(self, user) -> None:
        self._pending_user = user
        self._clear_view()
        self.update_idletasks()
        self._start_login_splash()

    def _start_login_splash(self) -> None:
        self._login_splash = SplashScreen(self, resolve_asset(FESTO_LOGIN_IMAGE))
        self._login_splash.close_after(SPLASH_DURATION_MS, self._end_login_splash)

    def _end_login_splash(self) -> None:
        if self._login_splash is not None:
            self._login_splash.close()
            self._login_splash = None

        self.update_idletasks()
        self._show_role_view()
        self.update()

    def _show_role_view(self) -> None:
        user = self._pending_user
        self._pending_user = None

        if user is None:
            self._show_login()
            return

        try:
            if user["role"] == ROLE_ADMIN:
                self.current_view = AdminView(self, user=user, on_logout=self._show_login)
            elif user["role"] == ROLE_EMPLOYEE:
                self.current_view = EmployeeView(self, user=user, on_logout=self._show_login)
            else:
                self._show_login()
        except Exception as exc:
            messagebox.showerror("Arayüz Hatası", str(exc))
            self._show_login()


def main() -> None:
    try:
        app = PrimApp()
        app.mainloop()
    except Exception:
        traceback.print_exc()
        messagebox.showerror("Uygulama Hatası", traceback.format_exc())


if __name__ == "__main__":
    main()
