"""Excel prim şablonundan veri içe aktarma."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from bonus_calculator import calculate_bonus
from constants import BONUS_TYPES, DEFAULT_BONUS_TYPE, PERIOD_QUARTER, PERIOD_YEAR_END
from db import (
    find_employee_by_name,
    get_or_create_topic,
    save_bonus_result_from_achievement,
    save_employee_bonus_plan,
)

# Bonus_Bertay.xlsx — Q1 şablonu sütun eşlemesi
_QUARTER_AMOUNT_COLS = tuple(range(8, 15))   # H-N: Hedef 1-7 tutarları
_YEAR_END_AMOUNT_COLS = (16, 17)             # P-Q: yıl sonu hedef tutarları
_QUARTER_ACHIEVEMENT_COLS = tuple(range(18, 25))  # R-X
_YEAR_END_ACHIEVEMENT_COLS = (26, 27)        # Z-AA

_HEADER_ROW = 5
_META_PAYMENT_ROW = 3
_META_TYPE_ROW = 4
_DATA_START_ROW = 6


def _normalize_payment(value: Any) -> str:
    text = str(value or "").strip().lower()
    if "yıl" in text or "sonu" in text:
        return PERIOD_YEAR_END
    return PERIOD_QUARTER


def _normalize_bonus_type(value: Any) -> str:
    text = str(value or "").strip()
    if text in BONUS_TYPES:
        return text
    return DEFAULT_BONUS_TYPE


def _is_template_name(name: str) -> bool:
    lowered = name.strip().lower()
    return not lowered or lowered.startswith("ad ")


def _read_period_code(ws) -> str:
    period = ws["H1"].value
    if period is None:
        return "Q1"
    return str(period).strip().upper()


def _target_name(ws, col: int, target_no: int) -> str:
    name = ws.cell(_HEADER_ROW, col).value
    if name is None or str(name).strip() == "":
        return f"Hedef {target_no}"
    return str(name).strip()


def _parse_targets_for_row(ws, row_idx: int) -> list[dict[str, Any]]:
    targets: list[dict[str, Any]] = []

    for offset, col in enumerate(_QUARTER_AMOUNT_COLS):
        amount = ws.cell(row_idx, col).value
        amount_f = float(amount or 0)
        if amount_f <= 0:
            continue
        target_no = offset + 1
        ach_col = _QUARTER_ACHIEVEMENT_COLS[offset]
        targets.append(
            {
                "target_no": target_no,
                "target_name": _target_name(ws, col, target_no),
                "payment_period": _normalize_payment(ws.cell(_META_PAYMENT_ROW, col).value),
                "target_amount": amount_f,
                "bonus_type": _normalize_bonus_type(ws.cell(_META_TYPE_ROW, col).value),
                "achievement_rate": _optional_rate(ws.cell(row_idx, ach_col).value),
            }
        )

    year_end_start = len(_QUARTER_AMOUNT_COLS) + 1
    for offset, col in enumerate(_YEAR_END_AMOUNT_COLS):
        amount = ws.cell(row_idx, col).value
        amount_f = float(amount or 0)
        if amount_f <= 0:
            continue
        target_no = year_end_start + offset
        ach_col = _YEAR_END_ACHIEVEMENT_COLS[offset] if offset < len(_YEAR_END_ACHIEVEMENT_COLS) else None
        targets.append(
            {
                "target_no": target_no,
                "target_name": _target_name(ws, col, target_no),
                "payment_period": _normalize_payment(ws.cell(_META_PAYMENT_ROW, col).value),
                "target_amount": amount_f,
                "bonus_type": _normalize_bonus_type(ws.cell(_META_TYPE_ROW, col).value),
                "achievement_rate": _optional_rate(ws.cell(row_idx, ach_col).value) if ach_col else None,
            }
        )

    return targets


def _optional_rate(value: Any) -> float | None:
    if value is None or value == "":
        return None
    rate = float(value)
    if rate > 1.5:
        rate = rate / 100.0
    return rate


def import_bonus_excel(
    file_path: str | Path,
    *,
    import_achievements: bool = True,
) -> dict[str, Any]:
    """
    Excel prim şablonunu içe aktarır.

    Hak edilen prim Excel'den okunmaz; gerçekleşme varsa Python'da hesaplanır.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Dosya bulunamadı: {path}")

    wb = load_workbook(path, data_only=True)
    ws = wb[wb.sheetnames[0]]
    period_code = _read_period_code(ws)

    summary = {
        "period_code": period_code,
        "employees_imported": 0,
        "targets_imported": 0,
        "achievements_saved": 0,
        "skipped_rows": 0,
        "errors": [],
    }

    for row_idx in range(_DATA_START_ROW, ws.max_row + 1):
        full_name = ws.cell(row_idx, 1).value
        if full_name is None:
            continue
        full_name = str(full_name).strip()
        if _is_template_name(full_name):
            summary["skipped_rows"] += 1
            continue

        department = str(ws.cell(row_idx, 2).value or "").strip()
        position = str(ws.cell(row_idx, 3).value or "").strip()

        employee = find_employee_by_name(full_name)
        if employee is None:
            summary["errors"].append(f"Çalışan bulunamadı: {full_name}")
            summary["skipped_rows"] += 1
            continue

        targets = _parse_targets_for_row(ws, row_idx)
        if not targets:
            summary["skipped_rows"] += 1
            continue

        plan_targets = []
        for t in targets:
            topic_id = None
            try:
                topic_id = get_or_create_topic(t["target_name"])
            except ValueError:
                summary["errors"].append(f"Konu atlanamadı: {t['target_name']}")
            plan_targets.append(
                {
                    "target_no": t["target_no"],
                    "topic_id": topic_id,
                    "target_name": t["target_name"],
                    "payment_period": t["payment_period"],
                    "target_amount": t["target_amount"],
                    "bonus_type": t["bonus_type"],
                }
            )

        if not plan_targets:
            summary["skipped_rows"] += 1
            continue

        total_bonus = sum(t["target_amount"] for t in plan_targets)

        save_employee_bonus_plan(
            employee["id"],
            total_bonus,
            {period_code: plan_targets},
        )
        summary["employees_imported"] += 1
        summary["targets_imported"] += len(plan_targets)

        if import_achievements:
            for target in targets:
                rate = target.get("achievement_rate")
                if rate is None:
                    continue
                earned = calculate_bonus(
                    target["target_amount"],
                    rate,
                    target["bonus_type"],
                    period_code,
                )
                save_bonus_result_from_achievement(
                    employee["id"],
                    period_code,
                    target["target_no"],
                    target["target_name"],
                    target["payment_period"],
                    target["target_amount"],
                    rate,
                    target["bonus_type"],
                    earned,
                )
                summary["achievements_saved"] += 1

    return summary
