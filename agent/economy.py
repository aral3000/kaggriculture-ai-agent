"""
Dynamic Market Economy & Non-Linear Pricing Engine for Kaggriculture.
Calculates real-time price functions, marginal revenue, and optimal market timing.
"""
import math
from typing import Dict, Any

# Parameters calibrated against competition market curve models
MARKET_PARAMS: Dict[str, Dict[str, Any]] = {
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
    """Evaluates mathematical transformation f(x) for non-linear price damping."""
    if func_name == "linear":
        return x
    elif func_name == "sq":
        return x * x
    elif func_name == "sqrt":
        return math.sqrt(max(0.0, x))
    elif func_name in ("log", "log10"):
        return math.log(1.0 + max(0.0, x))
    return x


def predict_price(resource: str, current_inv: int, delta_sell: int = 0) -> int:
    """
    Predicts market sell price after delta_sell units are injected into market inventory.
    Formula: price(inv) = base + sign * amp * f(|inv - I0|)
    """
    if resource not in MARKET_PARAMS:
        return 1

    p = MARKET_PARAMS[resource]
    base = float(p["base"])
    i0 = float(p["I0"])
    t_val = float(p["T"])

    target_inv = current_inv + delta_sell
    diff = float(target_inv) - i0

    if diff == 0:
        return max(1, round(base))

    if diff < 0:
        func = p["below_func"]
        target = float(p["below_target"])
        x = abs(diff)
        f_val = eval_shape_func(func, x)
        f_t = eval_shape_func(func, t_val)
        amp = (target * base) / f_t if f_t > 0 else 0.0
        price_float = base + amp * f_val
    else:
        func = p["above_func"]
        target = float(p["above_target"])
        x = abs(diff)
        f_val = eval_shape_func(func, x)
        f_t = eval_shape_func(func, t_val)
        amp = (target * base) / f_t if f_t > 0 else 0.0
        price_float = base - amp * f_val

    return max(1, round(price_float))


def should_sell_now(item: str, current_price: int, market_inv: int) -> bool:
    """
    Determines whether to sell immediately or buffer in shed for price recovery.
    Applies asset-specific threshold based on baseline curve elasticity.
    """
    if item not in MARKET_PARAMS:
        return True

    base = MARKET_PARAMS[item]["base"]
    threshold = base * 0.70

    if item in ("WHEAT", "EGG"):
        return current_price >= 15

    return current_price >= threshold
