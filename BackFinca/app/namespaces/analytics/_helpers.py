"""Funciones matemáticas compartidas para todos los módulos de analytics."""
from __future__ import annotations


def _round(val, precision: int = 0) -> float:
    if val is None:
        return 0.0
    try:
        if precision == 0:
            return round(float(val))
        factor = 10 ** precision
        return round(float(val) * factor) / float(factor)
    except (ValueError, TypeError):
        return 0.0


def calculate_percentage_change(current_value, previous_value, cap: float = 999.0) -> float:
    current = current_value or 0
    previous = previous_value or 0
    if previous == 0:
        return 100.0 if current > 0 else 0.0
    try:
        change = ((float(current) - float(previous)) / float(previous)) * 100
    except Exception:
        return 0.0
    if cap is not None:
        change = max(-float(cap), min(float(cap), change))
    return _round(change, 1)


def safe_percentage(part, whole, precision: int = 1) -> float:
    if not whole:
        return 0.0
    try:
        return _round((float(part) / float(whole)) * 100, precision)
    except Exception:
        return 0.0


def percentage_point_delta(current_value, previous_value) -> float:
    return _round(float(current_value or 0) - float(previous_value or 0), 1)
