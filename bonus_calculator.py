"""Prim hesaplama motoru — Bonus_Bertay.xlsx formüllerinin Python karşılığı."""

from __future__ import annotations

from constants import (
    ACHIEVEMENT_FULL,
    ACHIEVEMENT_MIN,
    BASE_EARN_RATIO,
    CAP_MULTIPLIER_QUARTER,
    CAP_MULTIPLIER_YEAR_END,
    OVERACHIEVE_DENOMINATOR_QUARTER,
    OVERACHIEVE_DENOMINATOR_YEAR_END,
    YEAR_END_PERIOD_CODES,
    VARIABLE_EARN_RATIO,
)


def uses_year_end_caps(period_code: str) -> bool:
    """Excel $H$1='Year End' ise tavan 2x ve aşım paydası %30 kullanılır."""
    normalized = period_code.strip().upper().replace("İ", "I").replace(" ", "")
    return normalized in YEAR_END_PERIOD_CODES


def calculate_bonus(
    target_bonus: float,
    achievement_rate: float,
    bonus_type: str,
    period_code: str,
) -> float:
    """
    Hedef prim, gerçekleşme oranı ve prim tipine göre hak edilen tutarı hesaplar.

    Excel'deki her konu/hedef sütunu için ayrı formül uygulanır; tavan ve aşım
    paydası sayfa dönemine (Q1–Q4 veya Year End) göre belirlenir, ödeme perioduna değil.

    Args:
        target_bonus: Hedef prim tutarı (örn. 10_000).
        achievement_rate: Gerçekleşme oranı, 0-1+ arası (örn. %95 için 0.95, %130 için 1.3).
        bonus_type: Prim hesaplama modeli.
        period_code: Gerçekleşme dönemi (Q1, Q2, Q3, Q4 veya Year End).

    Returns:
        Hak edilen prim tutarı, iki ondalık basamağa yuvarlanmış.
    """
    target_bonus = float(target_bonus or 0)
    achievement_rate = float(achievement_rate or 0)

    if target_bonus <= 0:
        return 0.0

    calculators = {
        "90-100-130 Linear": _calculate_linear_130,
        "90-100 Linear Cap": _calculate_linear_cap,
        "100 Threshold": _calculate_threshold,
    }

    calculator = calculators.get(bonus_type)
    if calculator is None:
        raise ValueError(f"Bilinmeyen prim tipi: {bonus_type}")

    earned = calculator(target_bonus, achievement_rate, period_code)
    return round(max(0.0, earned), 2)


def _earn_between_90_and_100(target_bonus: float, achievement_rate: float) -> float:
    """%90-%100 aralığında lineer kazanç: %35 taban + kalan %65 oransal artış."""
    progress = (achievement_rate - ACHIEVEMENT_MIN) / (ACHIEVEMENT_FULL - ACHIEVEMENT_MIN)
    ratio = BASE_EARN_RATIO + progress * VARIABLE_EARN_RATIO
    return target_bonus * ratio


def _calculate_linear_130(target_bonus: float, achievement_rate: float, period_code: str) -> float:
    """90-100-130 Linear: %90 altı sıfır, %90-100 lineer, %100+ ek artış, dönemsel tavan."""
    year_end_sheet = uses_year_end_caps(period_code)
    cap_multiplier = CAP_MULTIPLIER_YEAR_END if year_end_sheet else CAP_MULTIPLIER_QUARTER
    cap_amount = target_bonus * cap_multiplier

    if achievement_rate < ACHIEVEMENT_MIN:
        earned = 0.0
    elif achievement_rate <= ACHIEVEMENT_FULL:
        earned = _earn_between_90_and_100(target_bonus, achievement_rate)
    else:
        denominator = (
            OVERACHIEVE_DENOMINATOR_YEAR_END
            if year_end_sheet
            else OVERACHIEVE_DENOMINATOR_QUARTER
        )
        earned = target_bonus * (1 + (achievement_rate - ACHIEVEMENT_FULL) / denominator)

    return min(cap_amount, earned)


def _calculate_linear_cap(target_bonus: float, achievement_rate: float, period_code: str) -> float:
    """90-100 Linear Cap: %90 altı sıfır, %90-100 lineer, %100+ tam hedef prim (tavan)."""
    del period_code  # Excel'de ödeme/dönem farkı yok

    if achievement_rate < ACHIEVEMENT_MIN:
        earned = 0.0
    elif achievement_rate <= ACHIEVEMENT_FULL:
        earned = _earn_between_90_and_100(target_bonus, achievement_rate)
    else:
        earned = target_bonus

    return min(target_bonus, earned)


def _calculate_threshold(target_bonus: float, achievement_rate: float, period_code: str) -> float:
    """100 Threshold: %100 ve üzeri tam prim, altında sıfır."""
    del period_code
    return target_bonus if achievement_rate >= ACHIEVEMENT_FULL else 0.0
