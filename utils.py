"""Yardımcı dönüşüm ve biçimlendirme fonksiyonları."""


def parse_decimal(value: str) -> float:
    """Türkçe sayı formatını (1.234,56 veya 95,5) float'a çevirir."""
    return float(value.strip().replace(".", "").replace(",", "."))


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
