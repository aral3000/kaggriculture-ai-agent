"""
Dynamic Market Economy & Pricing Model for Kaggriculture.
Calculates real-time price functions, crop ROIs, and optimal market actions.
"""
import math
from typing import Dict, List, Tuple, Any


MARKET_PARAMS = {
    "WHEAT":      {"base": 25,  "I0": 10000, "T": 400, "below_func": "sqrt",   "below_target": 0.80, "above_func": "log",    "above_target": 0.20},
    "CARROT":     {"base": 35,  "I0": 10000, "T": 450, "below_func": "log",    "below_target": 0.20, "above_func": "sqrt",   "above_target": 0.70},
    "TOMATO":     {"base": 60,  "I0": 10000, "T": 200, "below_func": "linear", "below_target": 0.40, "above_func": "sqrt",   "above_target": 0.60},
    "STRAWBERRY": {"base": 120, "I0": 10000, "T": 100, "below_func": "sqrt",   "below_target": 0.70, "above_func": "linear", "above_target": 1.60},
    "MELON":      {"base": 250, "I0": 10000, "T": 300, "below_func": "log",    "below_target": 0.20, "above_func": "sq",     "above_target": 3.60},
    "EGG":        {"base": 50,  "I0": 10000, "T": 332, "below_func": "linear", "below_target": 0.40, "above_func": "log",    "above_target": 0.20},
    "MILK":       {"base": 160, "I0": 10000, "T": 122, "below_func": "sqrt",   "below_target": 0.60, "above_func": "linear", "above_target": 1.60},
    "WOOL":       {"base": 200, "I0": 10000, "T": 105, "below_func": "log",    "below_target": 0.20, "above_func": "sq",     "above_target": 3.20},
    "FERTILIZER": {"base": 100, "I0": 10000, "T": 200, "below_func": "linear", "below_target": 0.40, "above_func": "linear", "above_target": 0.40},
}


def eval_shape_func(func_name: str, x: float) -> float:
    """Evaluates shape function f(x)."""
    if func_name == "linear":
        return x
    elif func_name == "sq":
        return x * x
    elif func_name == "sqrt":
        return math.sqrt(max(0.0, x))
    elif func_name == "log" or func_name == "log10":
        return math.log(1.0 + max(0.0, x))
    return x


def calculate_price(resource: str, inventory: int) -> int:
    """
    Computes exact market price for a given resource and inventory level
    according to Kaggriculture pricing formula.
    """
    if resource not in MARKET_PARAMS:
        return 1

    p = MARKET_PARAMS[resource]
    base = float(p["base"])
    I0 = float(p["I0"])
    T = float(p["T"])

    diff = float(inventory) - I0

    if diff == 0:
        return max(1, round(base))

    if diff < 0:
        # Scarcity -> price goes up
        func = p["below_func"]
        target = float(p["below_target"])
        x = abs(diff)
        f_val = eval_shape_func(func, x)
        f_T = eval_shape_func(func, T)
        amp = (target * base) / f_T if f_T > 0 else 0.0
        price_float = base + amp * f_val
    else:
        # Glut -> price goes down
        func = p["above_func"]
        target = float(p["above_target"])
        x = abs(diff)
        f_val = eval_shape_func(func, x)
        f_T = eval_shape_func(func, T)
        amp = (target * base) / f_T if f_T > 0 else 0.0
        price_float = base - amp * f_val

    return max(1, round(price_float))


def evaluate_crop_profitability(day: int, total_days: int = 30) -> Dict[str, float]:
    """
    Estimates profit per tile-day for each crop type based on remaining days.
    """
    remaining_days = total_days - day
    profitability = {}

    # Wheat: 2 days to yield, max yield 6, seed cost 10, base sell 25
    if remaining_days >= 3:
        profitability["WHEAT"] = (6 * 25 - 10) / 4.0
    else:
        profitability["WHEAT"] = -10.0

    # Carrot: 2 days to yield, max yield 4, seed cost 20, base sell 35
    if remaining_days >= 3:
        profitability["CARROT"] = (4 * 35 - 20) / 3.0
    else:
        profitability["CARROT"] = -10.0

    # Tomato: 8 days to yield, ongoing every day, seed cost 50, base sell 60
    if remaining_days >= 9:
        expected_yields = remaining_days - 8
        profitability["TOMATO"] = (expected_yields * 60 - 50) / float(remaining_days)
    else:
        profitability["TOMATO"] = -50.0

    # Strawberry: 10 days to yield, ongoing every 2 days, seed cost 100, base sell 120
    if remaining_days >= 11:
        expected_yields = (remaining_days - 10) // 2
        profitability["STRAWBERRY"] = (expected_yields * 120 - 100) / float(remaining_days)
    else:
        profitability["STRAWBERRY"] = -100.0

    # Melon: 10 days to first yield, 12 to max yield (6), seed cost 80, base sell 250
    if remaining_days >= 12:
        profitability["MELON"] = (6 * 250 - 80) / 12.0
    else:
        profitability["MELON"] = -80.0

    return profitability
