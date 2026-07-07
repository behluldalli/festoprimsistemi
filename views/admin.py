"""Yönetici arayüzü — sidebar navigasyon."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk

from db import add_employee_with_user, deactivate_employee, list_bonus_results_for_employee, list_employees
from utils import format_money, format_percent
from views.admin_achievement import AchievementTab
from views.admin_bonus_plan import BonusPlanTab
from views.admin_topics import TopicsTab
from views.common import (
    Card,
    FilterBar,
    PageHeader,
    PageToolbar,
    TableCard,
    clear_treeview,
    create_treeview,
    department_label,
    employee_option_label,
    labeled_field,
    make_entry,
    make_option_menu,
)
from views.theme import COLORS, FONTS, NAV_ITEMS, danger_button, ghost_button, primary_button

_EMPLOYEE_COLUMNS = {
    "id": ("ID", 50),
    "name": ("Ad Soyad", 200),
    "department": ("Departman", 140),
    "position": ("Pozisyon", 140),
    "username": ("Kullanıcı Adı", 140),
}

_RESULTS_COLUMNS = {
    "employee": ("Çalışan", 160),
    "period": ("Dönem", 90),
    "target_name": ("Hedef", 140),
    "target_bonus": ("Hedef Prim", 110),
    "achievement_rate": ("Gerçekleşme %", 110),
    "bonus_type": ("Prim Tipi", 150),
    "earned_bonus": ("Hak Edilen", 110),
    "created_at": ("Tarih", 130),
}


class AdminView(ctk.CTkFrame):
    def __init__(self, master, user, on_logout) -> None:
        super().__init__(master, fg_color=COLORS["bg"])
        self.user = user
        self.on_logout = on_logout
        self.employees_cache: list = []
        self._nav_buttons: dict[str, ctk.CTkButton] = {}
        self._pages: dict[str, ctk.CTkFrame] = {}
        self._current_page = ""

        self.pack(fill="both", expand=True)
        self._build_shell(on_logout)
        self._build_pages()
        self._show_page(NAV_ITEMS[0])
        self.refresh_all()

    def _build_shell(self, on_logout) -> None:
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True)

        self.sidebar = ctk.CTkFrame(
            body,
            width=220,
            fg_color=COLORS["sidebar"],
            corner_radius=0,
            border_width=0,
        )
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        brand = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        brand.pack(fill="x", padx=16, pady=(24, 20))
        ctk.CTkLabel(brand, text="Festo", font=FONTS["title"], text_color=COLORS["accent"]).pack(anchor="w")
        ctk.CTkLabel(brand, text="Prim Yönetimi", font=FONTS["section"]).pack(anchor="w", pady=(2, 0))
        ctk.CTkLabel(
            brand,
            text=f"Admin · {self.user['username']}",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
        ).pack(anchor="w", pady=(4, 0))

        nav = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        nav.pack(fill="both", expand=True, padx=10)

        for item in NAV_ITEMS:
            btn = ctk.CTkButton(
                nav,
                text=item,
                anchor="w",
                height=40,
                corner_radius=8,
                font=FONTS["nav"],
                fg_color="transparent",
                text_color=COLORS["text"],
                hover_color=COLORS["nav_hover"],
                command=lambda name=item: self._show_page(name),
            )
            btn.pack(fill="x", pady=2)
            self._nav_buttons[item] = btn

        ghost_button(self.sidebar, text="Çıkış Yap", command=on_logout).pack(
            fill="x", padx=16, pady=20
        )

        self.content = ctk.CTkFrame(body, fg_color="transparent")
        self.content.pack(side="right", fill="both", expand=True)

    def _build_pages(self) -> None:
        builders = {
            "Çalışan Yönetimi": self._build_employee_page,
            "Konular": self._build_topics_page,
            "Prim Planı": self._build_bonus_plan_page,
            "Gerçekleşme Girişi": self._build_achievement_page,
            "Tüm Sonuçlar": self._build_results_page,
        }
        for name, builder in builders.items():
            page = ctk.CTkFrame(self.content, fg_color="transparent")
            builder(page)
            self._pages[name] = page

    def _show_page(self, name: str) -> None:
        if self._current_page:
            self._pages[self._current_page].pack_forget()

        for nav_name, btn in self._nav_buttons.items():
            if nav_name == name:
                btn.configure(fg_color=COLORS["nav_active"], text_color=COLORS["accent"])
            else:
                btn.configure(fg_color="transparent", text_color=COLORS["text"])

        self._pages[name].pack(fill="both", expand=True)
        self._current_page = name

    def _build_employee_page(self, parent: ctk.CTkFrame) -> None:
        PageHeader(parent, "Çalışan Yönetimi", "Çalışan ekleyin ve giriş hesaplarını yönetin.")

        toolbar = PageToolbar(parent)
        ctk.CTkLabel(
            toolbar.left,
            text="Yeni çalışan bilgilerini girin ve listeye ekleyin.",
            font=FONTS["body"],
            text_color=COLORS["text_muted"],
        ).pack(side="left")

        form_card = Card(parent)
        form_card.pack(fill="x", padx=24, pady=(0, 12))
        form = ctk.CTkFrame(form_card, fg_color="transparent")
        form.pack(fill="x", padx=16, pady=16)

        fields = (
            ("Ad Soyad", "name"),
            ("Departman", "department"),
            ("Pozisyon", "position"),
            ("Kullanıcı Adı", "username"),
            ("Geçici Şifre", "password"),
        )
        self.employee_entries: dict[str, ctk.CTkEntry] = {}

        for col, (label, key) in enumerate(fields):
            ctk.CTkLabel(
                form,
                text=label,
                font=FONTS["small"],
                text_color=COLORS["text_muted"],
            ).grid(row=0, column=col, padx=(0, 8), pady=(0, 4), sticky="w")
            entry = make_entry(form, width=130, show="*" if key == "password" else None)
            entry.grid(row=1, column=col, padx=(0, 8), pady=(0, 4), sticky="ew")
            self.employee_entries[key] = entry

        btn_col = len(fields)
        primary_button(form, text="Ekle", width=90, command=self._on_add_employee).grid(
            row=1, column=btn_col, padx=(4, 4)
        )
        danger_button(form, text="Çıkar", width=90, command=self._on_remove_employee).grid(
            row=1, column=btn_col + 1, padx=(4, 0)
        )

        table_card = TableCard(parent)
        self.employee_tree = create_treeview(table_card.table_frame, _EMPLOYEE_COLUMNS, height=14)
        self.employee_tree.pack(fill="both", expand=True)

    def _build_topics_page(self, parent: ctk.CTkFrame) -> None:
        PageHeader(parent, "Konular", "Prim hedeflerinde kullanılacak konu tanımları.")
        self.topics_view = TopicsTab(parent, on_change=self._on_topics_changed)

    def _build_bonus_plan_page(self, parent: ctk.CTkFrame) -> None:
        PageHeader(parent, "Prim Planı", "Çalışanlara dönemsel konu ve hedef prim ataması.")
        self.bonus_plan_view = BonusPlanTab(parent)

    def _build_achievement_page(self, parent: ctk.CTkFrame) -> None:
        PageHeader(
            parent,
            "Gerçekleşme Girişi",
            "Çalışan ve dönem seçin; konu listesinden hedefi seçip gerçekleşme % girin.",
        )
        self.achievement_view = AchievementTab(parent)

    def _build_results_page(self, parent: ctk.CTkFrame) -> None:
        PageHeader(parent, "Tüm Sonuçlar", "Hesaplanan prim kayıtlarını görüntüleyin.")

        filter_card = FilterBar(parent)
        filter_card.inner.grid_columnconfigure((0, 1), weight=1)

        self.results_department_option = make_option_menu(
            filter_card.inner,
            ["Departman seçin"],
            command=self._on_results_department_changed,
            width=240,
        )
        self.results_employee_option = make_option_menu(
            filter_card.inner,
            ["Önce departman seçin"],
            command=self._on_results_employee_changed,
            width=300,
        )
        labeled_field(filter_card.inner, "Departman", self.results_department_option, row=0, col=0)
        labeled_field(filter_card.inner, "Çalışan", self.results_employee_option, row=0, col=1)

        ghost_button(filter_card.inner, text="Temizle", width=90, command=self._clear_results_filters).grid(
            row=1, column=2, padx=(0, 8), pady=(18, 0), sticky="s"
        )
        ghost_button(filter_card.inner, text="Yenile", width=90, command=self.refresh_results).grid(
            row=1, column=3, pady=(18, 0), sticky="s"
        )

        self.results_count_label = ctk.CTkLabel(
            parent,
            text="Kayıtları görmek için filtre seçin.",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
            anchor="w",
        )
        self.results_count_label.pack(anchor="w", padx=24, pady=(0, 4))

        table_card = TableCard(parent)
        self.results_tree = create_treeview(table_card.table_frame, _RESULTS_COLUMNS, height=16)
        self.results_tree.pack(fill="both", expand=True)

    def _on_topics_changed(self) -> None:
        if hasattr(self, "bonus_plan_view"):
            self.bonus_plan_view.refresh()

    def _refresh_results_filters(self) -> None:
        departments = sorted(
            {department_label(emp["department"]) for emp in self.employees_cache}
        )
        if departments:
            self.results_department_option.configure(values=["Departman seçin", *departments])
        else:
            self.results_department_option.configure(values=["Departman seçin"])

        self.results_department_option.set("Departman seçin")
        self.results_employee_option.configure(values=["Önce departman seçin"])
        self.results_employee_option.set("Önce departman seçin")
        clear_treeview(self.results_tree)
        self.results_count_label.configure(text="Kayıtları görmek için filtre seçin.")

    def _on_results_department_changed(self, department: str) -> None:
        if department == "Departman seçin":
            self.results_employee_option.configure(values=["Önce departman seçin"])
            self.results_employee_option.set("Önce departman seçin")
            clear_treeview(self.results_tree)
            self.results_count_label.configure(text="Kayıtları görmek için filtre seçin.")
            return

        employees = [
            emp
            for emp in self.employees_cache
            if department_label(emp["department"]) == department
        ]
        options = [employee_option_label(emp) for emp in employees]
        if options:
            self.results_employee_option.configure(values=["Çalışan seçin", *options])
            self.results_employee_option.set("Çalışan seçin")
        else:
            self.results_employee_option.configure(values=["Bu departmanda çalışan yok"])
            self.results_employee_option.set("Bu departmanda çalışan yok")

        clear_treeview(self.results_tree)
        self.results_count_label.configure(text="Çalışan seçin.")

    def _on_results_employee_changed(self, _selection: str) -> None:
        self.refresh_results()

    def _clear_results_filters(self) -> None:
        self._refresh_results_filters()

    def _parse_results_employee_id(self) -> int | None:
        selection = self.results_employee_option.get()
        if selection in ("Önce departman seçin", "Çalışan seçin", "Bu departmanda çalışan yok"):
            return None
        if " - " not in selection:
            return None
        return int(selection.split(" - ", 1)[0])

    def refresh_all(self) -> None:
        self.refresh_employees()

    def refresh_employees(self) -> None:
        self.employees_cache = list_employees()
        clear_treeview(self.employee_tree)

        for emp in self.employees_cache:
            self.employee_tree.insert(
                "",
                "end",
                iid=str(emp["id"]),
                values=(
                    emp["id"],
                    emp["full_name"],
                    emp["department"],
                    emp["position"],
                    emp["username"] or "-",
                ),
            )

        if hasattr(self, "results_department_option"):
            self._refresh_results_filters()
        if hasattr(self, "bonus_plan_view"):
            self.bonus_plan_view.refresh()
        if hasattr(self, "achievement_view"):
            self.achievement_view.refresh_employees()

    def refresh_results(self) -> None:
        clear_treeview(self.results_tree)
        employee_id = self._parse_results_employee_id()

        if employee_id is None:
            self.results_count_label.configure(text="Kayıtları görmek için filtre seçin.")
            return

        results = list_bonus_results_for_employee(employee_id)
        for result in results:
            self.results_tree.insert(
                "",
                "end",
                values=(
                    result["full_name"],
                    result["period"],
                    result["target_name"],
                    format_money(result["target_bonus"]),
                    format_percent(result["achievement_rate"]),
                    result["bonus_type"],
                    format_money(result["earned_bonus"]),
                    result["created_at"],
                ),
            )

        employee_name = self.results_employee_option.get().split(" - ", 1)[-1]
        self.results_count_label.configure(
            text=f"{employee_name} · {len(results)} kayıt"
        )

    def _on_add_employee(self) -> None:
        try:
            add_employee_with_user(
                self.employee_entries["name"].get(),
                self.employee_entries["department"].get(),
                self.employee_entries["position"].get(),
                self.employee_entries["username"].get(),
                self.employee_entries["password"].get(),
            )
            for entry in self.employee_entries.values():
                entry.delete(0, tk.END)
            self.refresh_employees()
            messagebox.showinfo("Başarılı", "Çalışan ve giriş hesabı oluşturuldu.")
        except Exception as exc:
            messagebox.showerror("Hata", str(exc))

    def _on_remove_employee(self) -> None:
        selected = self.employee_tree.selection()
        if not selected:
            messagebox.showwarning("Uyarı", "Çıkarmak için bir çalışan seçin.")
            return

        employee_id = int(selected[0])
        employee_name = self.employee_tree.item(selected[0], "values")[1]
        if not messagebox.askyesno(
            "Onay",
            f"{employee_name} adlı çalışanı ve giriş hesabını pasifleştirmek istiyor musunuz?",
        ):
            return

        try:
            deactivate_employee(employee_id)
            self.refresh_employees()
            messagebox.showinfo("Başarılı", "Çalışan pasifleştirildi.")
        except Exception as exc:
            messagebox.showerror("Hata", str(exc))
