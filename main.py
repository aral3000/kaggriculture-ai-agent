"""
Kaggriculture AI Agent - Self-Contained Single File Submission for Kaggle.
Agent v2.1: Adversarial & Dynamic Arbitrage Engine.
High-Yield Dual-Tile Zero-Waste Carrot Engine with Market Sniping.
"""
import sys
import os
import math
from typing import Dict, List, Tuple, Optional, Any

# =============================================================================
# CONSTANTS & MAPS
# =============================================================================
CROP_TYPES = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON"]
ANIMAL_TYPES = ["GOOSE", "COW", "SHEEP"]
PRODUCT_TYPES = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL", "FERTILIZER"]

CARROT_MAX_YIELD_DAY = 3
WHEAT_MAX_YIELD_DAY = 4

TOWN_SHOP_DEMANDS = {
    "BAKERY": ["EGG", "WHEAT"],
    "PIZZA_SHOP": ["MILK", "TOMATO", "WHEAT"],
    "BRUNCH_SPOT": ["EGG", "WHEAT", "STRAWBERRY"],
    "YARN_STORE": ["WOOL"],
    "ICE_CREAM_SHOP": ["STRAWBERRY", "MILK", "WHEAT"],
    "PET_CAFE": ["CARROT"],
    "SMOOTHIE_SHOP": ["STRAWBERRY", "MILK"],
    "FARMERS_MARKET": ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY"]
}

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


# =============================================================================
# GAME STATE PARSER
# =============================================================================
class GameState:
    """Parses observation dictionary passed by kaggle-environments."""

    def __init__(self, obs: Dict[str, Any]):
        self.raw_obs = obs
        self.player_id: int = obs.get("player", 0)
        self.opponent_id: int = 1 - self.player_id
        self.day: int = obs.get("day", 0)
        self.hour: int = obs.get("hour", 0)
        self.step: int = obs.get("step", self.day * 24 + self.hour)

        # Farms
        farms = obs.get("farms", [{}, {}])
        self.my_farm = farms[self.player_id] if len(farms) > self.player_id else {}
        self.opp_farm = farms[self.opponent_id] if len(farms) > self.opponent_id else {}

        self.money: float = float(self.my_farm.get("money", 0.0))
        self.tiles: List[List[Any]] = self.my_farm.get("tiles", [])
        self.opp_tiles: List[List[Any]] = self.opp_farm.get("tiles", [])

        self.farmer_pos: Tuple[int, int] = tuple(self.my_farm.get("farmer", [0, 0]))
        self.hands_pos: List[Tuple[int, int]] = [tuple(h) for h in self.my_farm.get("hands", [])]
        self.unlocked_quadrants: List[str] = self.my_farm.get("unlocked_quadrants", ["NW"])
        self.hires_today: int = self.my_farm.get("hires_today", 0)

        # Market
        market = obs.get("market", {})
        self.market_inventory: Dict[str, int] = market.get("inventory", {})
        self.market_prices: Dict[str, int] = market.get("prices", {})

        # Town
        town = obs.get("town", {})
        self.unlocked_shops: List[str] = town.get("unlocked_shops", [])

        # Private
        private = obs.get("private", {})
        self.shed: Dict[str, int] = private.get("shed", {})
        self.seeds: Dict[str, int] = private.get("seeds", {})
        self.inventories: List[Dict[str, int]] = private.get("inventories", [{}])

        self.farmer_inventory = self.inventories[0] if len(self.inventories) > 0 else {}

    def total_shed_count(self) -> int:
        return sum(self.shed.values())

    def get_tile(self, x: int, y: int) -> Any:
        if 0 <= y < len(self.tiles) and 0 <= x < len(self.tiles[y]):
            return self.tiles[y][x]
        return "LOCKED"

    def get_opponent_animal_count(self) -> int:
        count = 0
        for row in self.opp_tiles:
            for t in row:
                if isinstance(t, dict) and t.get("kind") in ("COOP", "PASTURE") and t.get("animal") is not None:
                    count += 1
        return count

    def get_opponent_maturing_crop_count(self, crop_name: str) -> int:
        count = 0
        for row in self.opp_tiles:
            for t in row:
                if isinstance(t, dict) and t.get("kind") == "PLANT" and t.get("crop") == crop_name:
                    age = self.day - t.get("planted_day", 0)
                    if age >= 2 or t.get("yield_units", 0) > 0:
                        count += 1
        return count


# =============================================================================
# ECONOMY & PRICING HELPER
# =============================================================================
def should_sell_now(item: str, current_price: int, market_inv: int) -> bool:
    if item not in MARKET_PARAMS:
        return True
    base = MARKET_PARAMS[item]["base"]
    threshold = base * 0.70
    if item in ("WHEAT", "EGG"):
        return current_price >= 15
    return current_price >= threshold


# =============================================================================
# ACTION PLANNER (AGENT V2.1 ENGINE)
# =============================================================================
class AgentPlanner:
    def __init__(self, state: GameState):
        self.state = state

    def plan_turn(self) -> Dict[str, Any]:
        market_orders = self.plan_market_orders()
        farmer_actions = self.plan_farmer_action()
        return {
            "farmer": farmer_actions,
            "hands": [],
            "market": market_orders
        }

    def plan_market_orders(self) -> List[List[Any]]:
        orders = []
        money = self.state.money
        step = self.state.step

        # Tactic 4: Town Shop Pre-Emption
        is_shop_tick = (step % 4 == 0)
        demanded_items = set()
        for shop in self.state.unlocked_shops:
            if shop in TOWN_SHOP_DEMANDS:
                demanded_items.update(TOWN_SHOP_DEMANDS[shop])

        # Tactic 1: Market Sniping
        opp_maturing_carrots = self.state.get_opponent_maturing_crop_count("CARROT")

        # Process Sell Orders
        for item in PRODUCT_TYPES:
            qty_shed = self.state.shed.get(item, 0)
            if qty_shed > 0:
                current_price = self.state.market_prices.get(item, 1)
                current_inv = self.state.market_inventory.get(item, 10000)

                should_sell = (
                    (is_shop_tick and item in demanded_items) or
                    (item == "CARROT" and opp_maturing_carrots >= 2) or
                    should_sell_now(item, current_price, current_inv) or
                    self.state.total_shed_count() >= 80
                )
                if should_sell:
                    orders.append(["SELL", item, qty_shed])

        # Tactic 2: Feed Starvation
        opp_animals = self.state.get_opponent_animal_count()
        wheat_price = self.state.market_prices.get("WHEAT", 25)
        if opp_animals > 0 and money >= 150 and wheat_price <= 35:
            orders.append(["BUY_PRODUCT", "WHEAT", 1])

        # Tactic 3: Uncorrelated Portfolio / Seed Purchasing
        carrot_price = self.state.market_prices.get("CARROT", 35)
        carrot_seeds = self.state.seeds.get("CARROT", 0)
        wheat_seeds = self.state.seeds.get("WHEAT", 0)

        preferred_crop = "CARROT" if carrot_price >= 20 else "WHEAT"
        if preferred_crop == "CARROT" and carrot_seeds < 2 and money >= 20:
            orders.append(["BUY_SEED", "CARROT", 2 - carrot_seeds])
        elif preferred_crop == "WHEAT" and wheat_seeds < 2 and money >= 10:
            orders.append(["BUY_SEED", "WHEAT", 2 - wheat_seeds])

        if carrot_seeds == 0 and money >= 20:
            orders.append(["BUY_SEED", "CARROT", 1])

        return orders[:10]

    def plan_farmer_action(self) -> List[str]:
        fx, fy = self.state.farmer_pos
        day = self.state.day
        seeds = self.state.seeds

        carrot_price = self.state.market_prices.get("CARROT", 35)
        active_crop = "CARROT" if carrot_price >= 20 else "WHEAT"

        tile00 = self.state.get_tile(0, 0)
        tile10 = self.state.get_tile(1, 0)

        if (fx, fy) == (0, 0):
            if isinstance(tile00, dict) and tile00.get("kind") == "WEED":
                return ["DIG"]
            if tile00 is None and seeds.get(active_crop, 0) > 0:
                return ["PLANT", active_crop]
            elif tile00 is None and sum(seeds.values()) > 0:
                avail = "CARROT" if seeds.get("CARROT", 0) > 0 else "WHEAT"
                return ["PLANT", avail]

            if isinstance(tile00, dict) and tile00.get("kind") == "PLANT":
                crop00 = tile00.get("crop", "CARROT")
                max_age00 = WHEAT_MAX_YIELD_DAY if crop00 == "WHEAT" else CARROT_MAX_YIELD_DAY
                age00 = day - tile00.get("planted_day", 0)
                if age00 >= max_age00:
                    return ["HARVEST"]
                if not tile00.get("watered_today", False):
                    return ["WATER"]

            needs_work_10 = False
            if tile10 is None and sum(seeds.values()) > 0:
                needs_work_10 = True
            elif isinstance(tile10, dict) and tile10.get("kind") == "WEED":
                needs_work_10 = True
            elif isinstance(tile10, dict) and tile10.get("kind") == "PLANT":
                crop10 = tile10.get("crop", "CARROT")
                max_age10 = WHEAT_MAX_YIELD_DAY if crop10 == "WHEAT" else CARROT_MAX_YIELD_DAY
                age10 = day - tile10.get("planted_day", 0)
                if age10 >= max_age10 or not tile10.get("watered_today", False):
                    needs_work_10 = True

            if needs_work_10:
                return ["EAST"]

        elif (fx, fy) == (1, 0):
            if isinstance(tile10, dict) and tile10.get("kind") == "WEED":
                return ["DIG"]
            if tile10 is None and seeds.get(active_crop, 0) > 0:
                return ["PLANT", active_crop]
            elif tile10 is None and sum(seeds.values()) > 0:
                avail = "CARROT" if seeds.get("CARROT", 0) > 0 else "WHEAT"
                return ["PLANT", avail]

            if isinstance(tile10, dict) and tile10.get("kind") == "PLANT":
                crop10 = tile10.get("crop", "CARROT")
                max_age10 = WHEAT_MAX_YIELD_DAY if crop10 == "WHEAT" else CARROT_MAX_YIELD_DAY
                age10 = day - tile10.get("planted_day", 0)
                if age10 >= max_age10:
                    return ["HARVEST"]
                if not tile10.get("watered_today", False):
                    return ["WATER"]

            return ["WEST"]

        else:
            return ["WEST"] if fx > 0 else (["NORTH"] if fy > 0 else ["PASS"])

        return ["PASS"]


# =============================================================================
# MAIN KAGGLE ENTRYPOINT FUNCTION
# =============================================================================
def agent(obs, config=None):
    """
    Main agent entrypoint called by kaggle-environments engine each turn.
    """
    try:
        state = GameState(obs)
        planner = AgentPlanner(state)
        return planner.plan_turn()
    except Exception as e:
        return {
            "farmer": ["PASS"],
            "hands": [],
            "market": []
        }
