"""Splash / yükleme ekranı."""

from __future__ import annotations

from pathlib import Path
from typing import Callable

import customtkinter as ctk
from PIL import Image

from constants import SPLASH_FADE_INTERVAL_MS, SPLASH_FADE_STEPS


def _fit_size(
    original_width: int,
    original_height: int,
    max_width: int,
    max_height: int,
    *,
    allow_upscale: bool = False,
) -> tuple[int, int]:
    """Görseli en-boy oranını koruyarak verilen alana sığdırır."""
    scale = min(max_width / original_width, max_height / original_height)
    if not allow_upscale:
        scale = min(scale, 1.0)
    return max(1, int(original_width * scale)), max(1, int(original_height * scale))


def _window_size(widget, *, fullscreen: bool = False) -> tuple[int, int]:
    widget.update_idletasks()
    window_w = widget.winfo_width()
    window_h = widget.winfo_height()

    if fullscreen:
        root = widget.winfo_toplevel()
        root.update_idletasks()
        window_w = root.winfo_width()
        window_h = root.winfo_height()
        if window_w <= 1:
            window_w = widget.winfo_screenwidth()
        if window_h <= 1:
            window_h = widget.winfo_screenheight()
    elif window_w <= 1 or window_h <= 1:
        window_w, window_h = 1100, 700

    return max(window_w, 1), max(window_h, 1)


MAX_DISPLAY_SIZE = 1600


def _cap_display_size(width: int, height: int) -> tuple[int, int]:
    longest = max(width, height)
    if longest <= MAX_DISPLAY_SIZE:
        return width, height
    scale = MAX_DISPLAY_SIZE / longest
    return max(1, int(width * scale)), max(1, int(height * scale))


def _load_fitted_image(widget, image_path: Path) -> tuple[Image.Image, tuple[int, int]]:
    """Görseli pencereye mümkün olduğunca büyük sığdırır."""
    pil_image = Image.open(image_path).convert("RGB")
    window_w, window_h = _window_size(widget)
    display_w, display_h = _fit_size(pil_image.width, pil_image.height, window_w, window_h)

    if (display_w, display_h) != pil_image.size:
        pil_image = pil_image.resize((display_w, display_h), Image.Resampling.LANCZOS)

    return pil_image, (display_w, display_h)


def _load_cover_image(widget, image_path: Path) -> tuple[Image.Image, tuple[int, int]]:
    """Görseli alanı tamamen kaplayacak şekilde ölçekler (cover)."""
    pil_image = Image.open(image_path).convert("RGB")
    window_w, window_h = _window_size(widget, fullscreen=True)

    scale = max(window_w / pil_image.width, window_h / pil_image.height)
    scaled_w = max(1, int(pil_image.width * scale))
    scaled_h = max(1, int(pil_image.height * scale))
    resized = pil_image.resize((scaled_w, scaled_h), Image.Resampling.LANCZOS)

    left = max(0, (scaled_w - window_w) // 2)
    top = max(0, (scaled_h - window_h) // 2)
    cropped = resized.crop((left, top, left + window_w, top + window_h))
    display_w, display_h = _cap_display_size(window_w, window_h)
    if (display_w, display_h) != cropped.size:
        cropped = cropped.resize((display_w, display_h), Image.Resampling.LANCZOS)
    return cropped, (display_w, display_h)


def _smoothstep(value: float) -> float:
    value = max(0.0, min(1.0, value))
    return value * value * (3 - 2 * value)


def _opacity_fade(
    image: Image.Image,
    progress: float,
    *,
    background: tuple[int, int, int] = (255, 255, 255),
) -> Image.Image:
    """Orijinal görseli değiştirmeden yalnızca opaklıkla fade-in uygular."""
    if progress >= 1.0:
        return image

    eased = _smoothstep(progress)
    alpha = int(255 * eased)
    foreground = image.convert("RGBA")
    foreground.putalpha(alpha)
    bg = Image.new("RGBA", image.size, (*background, 255))
    return Image.alpha_composite(bg, foreground).convert("RGB")


class SplashFrame(ctk.CTkFrame):
    """Ana pencere içinde gösterilen splash ekranı."""

    def __init__(
        self,
        master,
        image_path: Path,
        *,
        show_status: bool = False,
        animate_entry: bool = False,
        fullscreen: bool = False,
    ) -> None:
        super().__init__(master, fg_color="#ffffff")
        self._fullscreen = fullscreen
        self._fade_bg = (255, 255, 255)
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
        size_widget = self if self._fullscreen else self.master

        if image_path.exists():
            loader = _load_cover_image if self._fullscreen else _load_fitted_image
            self._base_image, self._display_size = loader(size_widget, image_path)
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
                self, image=self._image_ref, text="", fg_color="#ffffff"
            )
            self._image_label.place(relx=0.5, rely=0.5, anchor="center")

            if animate_entry:
                self.after(SPLASH_FADE_INTERVAL_MS, self._run_entry_animation)
        else:
            ctk.CTkLabel(
                self,
                text=f"{image_path.name}\nGörsel bulunamadı.",
                font=ctk.CTkFont(size=16),
                text_color="gray",
            ).place(relx=0.5, rely=0.5, anchor="center")

        if show_status:
            self._status_label = ctk.CTkLabel(
                self,
                text="",
                font=ctk.CTkFont(size=16, weight="bold"),
                text_color="#0091DC",
                fg_color="#ffffff",
            )
            self._status_label.place(relx=0.5, rely=0.97, anchor="s")
            self._status_label.lift()

    def _run_entry_animation(self) -> None:
        if (
            not self.winfo_exists()
            or self._base_image is None
            or self._image_label is None
        ):
            return

        progress = self._animation_step / SPLASH_FADE_STEPS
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
            self._status_label.lift()


class SplashScreen:
    """Giriş sonrası tam sayfa splash."""

    def __init__(self, master, image_path: Path) -> None:
        self.master = master
        self.frame = SplashFrame(
            master,
            image_path,
            animate_entry=False,
            fullscreen=True,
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
