"""Splash / yükleme ekranı — görsel bozulmadan, profesyonel açılış."""

from __future__ import annotations

from pathlib import Path
from typing import Callable

import customtkinter as ctk
from PIL import Image

from constants import SPLASH_FADE_INTERVAL_MS, SPLASH_FADE_STEPS
from views.theme import FESTO_BLUE, FESTO_NAVY

# Açılış arka planı — nötr, kurumsal
_SPLASH_BG = "#F4F6F8"
_SPLASH_BG_RGB = (244, 246, 248)
# Logonun pencere içinde kaplayabileceği en fazla alan (kenar boşluğu bırakır)
_LOGO_MAX_RATIO = 0.62
_LOGO_SIDE_PAD = 80


def _fit_size(
    original_width: int,
    original_height: int,
    max_width: int,
    max_height: int,
    *,
    allow_upscale: bool = False,
) -> tuple[int, int]:
    """En-boy oranını koruyarak alana sığdırır; asla sıkıştırmaz veya kırpmaz."""
    if original_width <= 0 or original_height <= 0:
        return 1, 1
    scale = min(max_width / original_width, max_height / original_height)
    if not allow_upscale:
        scale = min(scale, 1.0)
    return max(1, int(round(original_width * scale))), max(1, int(round(original_height * scale)))


def _window_size(widget) -> tuple[int, int]:
    widget.update_idletasks()
    window_w = widget.winfo_width()
    window_h = widget.winfo_height()
    root = widget.winfo_toplevel()
    root.update_idletasks()
    if window_w <= 1:
        window_w = root.winfo_width()
    if window_h <= 1:
        window_h = root.winfo_height()
    if window_w <= 1:
        window_w = widget.winfo_screenwidth()
    if window_h <= 1:
        window_h = widget.winfo_screenheight()
    return max(window_w, 400), max(window_h, 300)


def _open_image(image_path: Path) -> Image.Image:
    """Kaynak görseli kalite kaybı olmadan açar (şeffaflık korunur)."""
    image = Image.open(image_path)
    if image.mode == "P":
        image = image.convert("RGBA" if "transparency" in image.info else "RGB")
    elif image.mode in ("LA", "RGBa"):
        image = image.convert("RGBA")
    elif image.mode not in ("RGB", "RGBA"):
        image = image.convert("RGBA")
    return image


def _composite_on_background(
    image: Image.Image,
    background: tuple[int, int, int] = _SPLASH_BG_RGB,
) -> Image.Image:
    """RGBA logoyu arka plana oturtur; kenarlarda bozulma / siyah hale olmaz."""
    if image.mode == "RGBA":
        base = Image.new("RGBA", image.size, (*background, 255))
        return Image.alpha_composite(base, image).convert("RGB")
    return image.convert("RGB")


def _load_splash_logo(
    widget,
    image_path: Path,
    *,
    max_ratio: float = _LOGO_MAX_RATIO,
) -> tuple[Image.Image, tuple[int, int]]:
    """
    Logoyu pencereye oran koruyarak yerleştirir.

    - Kırpma (crop) yok
    - En-boy bozulması yok
    - Gereksiz büyütme yok (orijinalden büyük yapılmaz)
    """
    source = _open_image(image_path)
    window_w, window_h = _window_size(widget)

    max_w = max(120, int(window_w * max_ratio) - _LOGO_SIDE_PAD)
    max_h = max(80, int(window_h * max_ratio) - _LOGO_SIDE_PAD)
    display_w, display_h = _fit_size(source.width, source.height, max_w, max_h, allow_upscale=False)

    if (display_w, display_h) != source.size:
        source = source.resize((display_w, display_h), Image.Resampling.LANCZOS)

    display = _composite_on_background(source)
    return display, (display_w, display_h)


def _smoothstep(value: float) -> float:
    value = max(0.0, min(1.0, value))
    return value * value * (3.0 - 2.0 * value)


def _opacity_fade(
    image: Image.Image,
    progress: float,
    *,
    background: tuple[int, int, int] = _SPLASH_BG_RGB,
) -> Image.Image:
    """Orijinal pikselleri değiştirmeden yalnızca opaklıkla fade-in."""
    if progress >= 1.0:
        return image

    eased = _smoothstep(progress)
    alpha = int(255 * eased)
    foreground = image.convert("RGBA")
    foreground.putalpha(alpha)
    bg = Image.new("RGBA", image.size, (*background, 255))
    return Image.alpha_composite(bg, foreground).convert("RGB")


class SplashFrame(ctk.CTkFrame):
    """Kurumsal açılış ekranı — logo bozulmadan, ortalanmış."""

    def __init__(
        self,
        master,
        image_path: Path,
        *,
        show_status: bool = False,
        animate_entry: bool = False,
        fullscreen: bool = False,
        subtitle: str | None = "Prim Yönetim Sistemi",
    ) -> None:
        del fullscreen  # Eski API uyumu; artık cover/kırpma kullanılmıyor
        super().__init__(master, fg_color=_SPLASH_BG)
        self._fade_bg = _SPLASH_BG_RGB
        self._subtitle = subtitle
        self.pack(fill="both", expand=True)
        self.update_idletasks()

        self._image_ref: ctk.CTkImage | None = None
        self._status_label: ctk.CTkLabel | None = None
        self._image_label: ctk.CTkLabel | None = None
        self._base_image: Image.Image | None = None
        self._display_size: tuple[int, int] = (1, 1)
        self._animation_step = 0
        self._build(image_path, show_status=show_status, animate_entry=animate_entry)

    def _build(self, image_path: Path, *, show_status: bool, animate_entry: bool) -> None:
        # Üst ince marka şeridi
        ctk.CTkFrame(self, height=3, fg_color=FESTO_BLUE, corner_radius=0).pack(fill="x", side="top")

        stage = ctk.CTkFrame(self, fg_color="transparent")
        stage.pack(fill="both", expand=True)

        content = ctk.CTkFrame(stage, fg_color="transparent")
        content.place(relx=0.5, rely=0.46, anchor="center")

        if image_path.exists():
            self._base_image, self._display_size = _load_splash_logo(self, image_path)
            start_image = (
                _opacity_fade(self._base_image, 0.0, background=self._fade_bg)
                if animate_entry
                else self._base_image
            )
            self._image_ref = ctk.CTkImage(
                light_image=start_image,
                dark_image=start_image,
                size=self._display_size,
            )
            self._image_label = ctk.CTkLabel(
                content,
                image=self._image_ref,
                text="",
                fg_color="transparent",
            )
            self._image_label.pack()
        else:
            ctk.CTkLabel(
                content,
                text="FESTO",
                font=ctk.CTkFont(family="Segoe UI", size=42, weight="bold"),
                text_color=FESTO_BLUE,
            ).pack()

        # İnce ayırıcı + alt başlık
        accent = ctk.CTkFrame(content, fg_color="transparent")
        accent.pack(pady=(22, 0))
        ctk.CTkFrame(accent, width=56, height=2, fg_color=FESTO_BLUE, corner_radius=1).pack()

        if self._subtitle:
            ctk.CTkLabel(
                content,
                text=self._subtitle,
                font=ctk.CTkFont(family="Segoe UI", size=14),
                text_color=FESTO_NAVY,
            ).pack(pady=(14, 0))

        if show_status:
            self._status_label = ctk.CTkLabel(
                self,
                text="",
                font=ctk.CTkFont(family="Segoe UI", size=12),
                text_color="#6B7280",
                fg_color="transparent",
            )
            self._status_label.place(relx=0.5, rely=0.94, anchor="s")

        if animate_entry and self._base_image is not None:
            self.after(SPLASH_FADE_INTERVAL_MS, self._run_entry_animation)

    def _run_entry_animation(self) -> None:
        if not self.winfo_exists() or self._base_image is None or self._image_label is None:
            return

        progress = self._animation_step / max(SPLASH_FADE_STEPS, 1)
        frame_image = _opacity_fade(self._base_image, progress, background=self._fade_bg)
        self._image_ref = ctk.CTkImage(
            light_image=frame_image,
            dark_image=frame_image,
            size=self._display_size,
        )
        self._image_label.configure(image=self._image_ref)

        if self._animation_step < SPLASH_FADE_STEPS:
            self._animation_step += 1
            self.after(SPLASH_FADE_INTERVAL_MS, self._run_entry_animation)

    def set_status_message(self, message: str) -> None:
        if self._status_label is not None and self._status_label.winfo_exists():
            self._status_label.configure(text=message)


class SplashScreen:
    """Giriş sonrası tam sayfa splash — aynı kaliteli contain yerleşimi."""

    def __init__(self, master, image_path: Path) -> None:
        self.master = master
        self.frame = SplashFrame(
            master,
            image_path,
            animate_entry=True,
            show_status=False,
            subtitle="Yükleniyor…",
        )

    def close(self) -> None:
        if self.frame.winfo_exists():
            self.frame.destroy()

    def close_after(self, duration_ms: int, callback: Callable[[], None] | None = None) -> None:
        def _finish() -> None:
            self.close()
            if callback is not None:
                callback()

        self.master.after(duration_ms, _finish)


def resolve_asset(filename: str) -> Path:
    """Görseli proje kökü veya assets/ altında arar (.png / .jpg)."""
    root = Path(__file__).resolve().parent.parent
    stem = Path(filename).stem
    extensions: list[str] = []
    for ext in (Path(filename).suffix, ".png", ".jpg", ".jpeg"):
        if ext and ext not in extensions:
            extensions.append(ext)

    for folder in (root / "assets", root):
        for ext in extensions:
            candidate = folder / f"{stem}{ext}"
            if candidate.exists():
                return candidate

    return root / filename
