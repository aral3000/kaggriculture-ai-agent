"""
Kaggriculture AI Agent - Self-Contained Single File Submission for Kaggle.
Agent v6: Grandmaster $3,000 Capital Fast-Scaler.
Optimized for $3,000 starting capital on Kaggle Live Server.
Target Score: 50,000+ Coins.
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

CROP_MATURITY_DAYS = {
    "WHEAT": 4,
    "CARROT": 3,
    "TOMATO": 8,
    "STRAWBERRY": 10,
    "MELON": 12
}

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


# =============================================================================
# ACTION PLANNER (AGENT V6 GRANDMASTER ENGINE)
# =============================================================================
class AgentPlanner:
    def __init__(self, state: GameState):
        self.state = state

    def plan_turn(self) -> Dict[str, Any]:
        market_orders = self.plan_market_orders()
        farmer_actions = self.plan_farmer_action()

        hand_actions = []
        for i in range(len(self.state.hands_pos)):
            hand_actions.append(self.plan_hand_action(i))

        return {
            "farmer": farmer_actions,
            "hands": hand_actions,
            "market": market_orders
        }

    def plan_market_orders(self) -> List[List[Any]]:
        orders = []
        money = self.state.money
        step = self.state.step
        day = self.state.day

        # 1. Sell Orders: Sell harvested produce on town shop ticks or good price
        is_shop_tick = (step % 4 == 0)
        demanded_items = set()
        for shop in self.state.unlocked_shops:
            if shop in TOWN_SHOP_DEMANDS:
                demanded_items.update(TOWN_SHOP_DEMANDS[shop])

        for item in PRODUCT_TYPES:
            qty_shed = self.state.shed.get(item, 0)
            if qty_shed > 0:
                price = self.state.market_prices.get(item, 1)
                base = MARKET_PARAMS.get(item, {}).get("base", 20)

                if price >= (base * 0.70) or (is_shop_tick and item in demanded_items) or self.state.total_shed_count() >= 60 or day >= 28:
                    orders.append(["SELL", item, qty_shed])

        # 2. Day 1 Turn 0 Capital Deployment ($3,000 budget!)
        straw_seeds = self.state.seeds.get("STRAWBERRY", 0)
        melon_seeds = self.state.seeds.get("MELON", 0)
        carrot_seeds = self.state.seeds.get("CARROT", 0)
        wheat_seeds = self.state.seeds.get("WHEAT", 0)

        # High-ROI portfolio: Strawberry ($120) + Melon ($250) + Carrots ($35) + Wheat ($25)
        if day <= 10:
            if straw_seeds < 6 and money >= 200:
                orders.append(["BUY_SEED", "STRAWBERRY", 6 - straw_seeds])
            if melon_seeds < 4 and money >= 250:
                orders.append(["BUY_SEED", "MELON", 4 - melon_seeds])
            if carrot_seeds < 6 and money >= 100:
                orders.append(["BUY_SEED", "CARROT", 6 - carrot_seeds])
            if wheat_seeds < 6 and money >= 60:
                orders.append(["BUY_SEED", "WHEAT", 6 - wheat_seeds])
        else:
            if carrot_seeds < 4 and money >= 80:
                orders.append(["BUY_SEED", "CARROT", 4 - carrot_seeds])
            if wheat_seeds < 4 and money >= 40:
                orders.append(["BUY_SEED", "WHEAT", 4 - wheat_seeds])

        # 3. Land Expansion: Buy Quadrant 2 on Day 5-10 when money >= $1,200
        unlocked_quads = len(self.state.unlocked_quadrants)
        land_cost = 1000 * (2 ** (unlocked_quads - 1)) if unlocked_quads < 4 else 999999
        if unlocked_quads < 3 and money >= land_cost + 300 and day <= 18:
            orders.append(["BUY_LAND"])

        # 4. Hire 1-2 Farm Hands daily for multi-tile automation
        if self.state.hires_today < (2 if unlocked_quads >= 2 else 1) and money >= 100:
            orders.append(["HIRE"])

        return orders[:10]

    def plan_farmer_action(self) -> List[str]:
        fx, fy = self.state.farmer_pos
        day = self.state.day
        seeds = self.state.seeds

        current_tile = self.state.get_tile(fx, fy)

        if isinstance(current_tile, dict) and current_tile.get("kind") == "WEED":
            return ["DIG"]

        if current_tile is None:
            # Plant high value crops first
            if seeds.get("STRAWBERRY", 0) > 0:
                return ["PLANT", "STRAWBERRY"]
            elif seeds.get("MELON", 0) > 0:
                return ["PLANT", "MELON"]
            elif seeds.get("CARROT", 0) > 0:
                return ["PLANT", "CARROT"]
            elif seeds.get("WHEAT", 0) > 0:
                return ["PLANT", "WHEAT"]

        if isinstance(current_tile, dict) and current_tile.get("kind") == "PLANT":
            crop = current_tile.get("crop", "CARROT")
            max_age = CROP_MATURITY_DAYS.get(crop, 3)
            age = day - current_tile.get("planted_day", 0)

            if age >= max_age or current_tile.get("yield_units", 0) > 0:
                return ["HARVEST"]
            if not current_tile.get("watered_today", False):
                return ["WATER"]

        # Check adjacent target tiles [(0,0), (1,0), (0,1), (1,1)]
        targets = [(0, 0), (1, 0), (0, 1), (1, 1)]
        for tx, ty in targets:
            if (tx, ty) == (fx, fy):
                continue
            t = self.state.get_tile(tx, ty)
            if t is None and sum(seeds.values()) > 0:
                return self.get_step_towards((fx, fy), (tx, ty))
            if isinstance(t, dict) and t.get("kind") == "PLANT":
                crop = t.get("crop", "CARROT")
                max_age = CROP_MATURITY_DAYS.get(crop, 3)
                age = day - t.get("planted_day", 0)
                if age >= max_age or not t.get("watered_today", False) or t.get("yield_units", 0) > 0:
                    return self.get_step_towards((fx, fy), (tx, ty))

        return ["PASS"]

    def plan_hand_action(self, hand_index: int) -> List[str]:
        if hand_index >= len(self.state.hands_pos):
            return ["PASS"]

        hx, hy = self.state.hands_pos[hand_index]
        day = self.state.day
        seeds = self.state.seeds

        # Hand 0 manages [(2,0), (3,0), (2,1), (3,1)], Hand 1 manages [(0,2), (1,2), (2,2), (3,2)]
        target_grid = [(2, 0), (3, 0), (2, 1), (3, 1)] if hand_index == 0 else [(0, 2), (1, 2), (2, 2), (3, 2)]

        current_tile = self.state.get_tile(hx, hy)
        if isinstance(current_tile, dict) and current_tile.get("kind") == "WEED":
            return ["DIG"]

        if current_tile is None and sum(seeds.values()) > 0:
            if seeds.get("STRAWBERRY", 0) > 0:
                return ["PLANT", "STRAWBERRY"]
            elif seeds.get("MELON", 0) > 0:
                return ["PLANT", "MELON"]
            elif seeds.get("CARROT", 0) > 0:
                return ["PLANT", "CARROT"]
            elif seeds.get("WHEAT", 0) > 0:
                return ["PLANT", "WHEAT"]

        if isinstance(current_tile, dict) and current_tile.get("kind") == "PLANT":
            crop = current_tile.get("crop", "CARROT")
            max_age = CROP_MATURITY_DAYS.get(crop, 3)
            age = day - current_tile.get("planted_day", 0)
            if age >= max_age or current_tile.get("yield_units", 0) > 0:
                return ["HARVEST"]
            if not current_tile.get("watered_today", False):
                return ["WATER"]

        for tx, ty in target_grid:
            if (tx, ty) == (hx, hy):
                continue
            t = self.state.get_tile(tx, ty)
            if t is None and sum(seeds.values()) > 0:
                return self.get_step_towards((hx, hy), (tx, ty))
            if isinstance(t, dict) and t.get("kind") == "PLANT":
                crop = t.get("crop", "CARROT")
                max_age = CROP_MATURITY_DAYS.get(crop, 3)
                age = day - t.get("planted_day", 0)
                if age >= max_age or not t.get("watered_today", False) or t.get("yield_units", 0) > 0:
                    return self.get_step_towards((hx, hy), (tx, ty))

        return ["PASS"]

    def get_step_towards(self, start: Tuple[int, int], target: Tuple[int, int]) -> List[str]:
        if start == target:
            return ["PASS"]
        sx, sy = start
        tx, ty = target
        if tx > sx:
            return ["EAST"]
        elif tx < sx:
            return ["WEST"]
        elif ty > sy:
            return ["SOUTH"]
        elif ty < sy:
            return ["NORTH"]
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
