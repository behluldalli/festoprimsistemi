"""Yardımcı dönüşüm ve biçimlendirme fonksiyonları."""


def parse_decimal(value: str) -> float:
    """Türkçe sayı formatlarını okur: 85.000, 8.500.000, 85000.0, 85.000,00"""
    text = value.strip().replace(" ", "")
    if not text:
        raise ValueError("Sayı boş olamaz.")
    if "," in text:
        return float(text.replace(".", "").replace(",", "."))
    if "." in text:
        parts = text.split(".")
        if len(parts) > 2 and all(part.isdigit() for part in parts):
            return float("".join(parts))
        if (
            len(parts) == 2
            and parts[0].isdigit()
            and parts[1].isdigit()
            and len(parts[1]) == 3
        ):
            return float(parts[0] + parts[1])
    return float(text)


def format_decimal_input(value: float | int | str) -> str:
    """Form alanlarında gösterilecek sayı metni."""
    number = float(value or 0)
    if abs(number - round(number)) < 0.00001:
        return str(int(round(number)))
    return f"{number:.2f}".replace(".", ",")


def format_money(amount: float) -> str:
    """Para tutarını binlik ayraçlı metne dönüştürür."""
    return f"{amount:,.2f}"


def format_percent(rate: float) -> str:
    """0-1 arası oranı yüzde metnine dönüştürür."""
    return f"{rate * 100:.2f}"


def parse_achievement_rate(value: str) -> float:
    """
    Gerçekleşme oranını Excel ile uyumlu okur.

    95 veya 95% → 0.95; 1 veya 1.3 → %100 / %130 (Excel ondalık formatı).
    """
    text = value.strip().replace("%", "").strip()
    if not text:
        raise ValueError("Gerçekleşme oranı boş olamaz.")
    rate = parse_decimal(text)
    if rate > 1.5:
        rate = rate / 100.0
    return rate


def format_achievement_input(rate: float) -> str:
    """Kayıtlı gerçekleşme oranını giriş kutusunda göstermek için biçimlendirir."""
    percent = rate * 100
    if abs(percent - round(percent)) < 0.001:
        return str(int(round(percent)))
    return f"{percent:.2f}".replace(".", ",")
