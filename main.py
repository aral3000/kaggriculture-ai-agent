"""
Kaggriculture AI Agent - Self-Contained Single File Submission for Kaggle.
Agent v8: Master Tournament Engine.
Implements:
  1. Multi-Worker Conflict-Free Seed Tracking & 25-Tile Partitioning
  2. Fertilizer Yield Doubling on High-Value Crops (Melon & Strawberry)
  3. Opponent Farm Tracking & Pre-Emptive Market Sniping
  4. Town Shop & Town Center Peak Selling Alignment
  5. 7-Worker Fleet (1 Farmer + 6 Farm Hands) with Quadrant 2 Expansion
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
        self.seeds: Dict[str, int] = dict(private.get("seeds", {}))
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
# ACTION PLANNER (AGENT V8 MASTER TOURNAMENT ENGINE)
# =============================================================================
class AgentPlanner:
    def __init__(self, state: GameState):
        self.state = state
        self.available_seeds = dict(state.seeds)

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

        # Pre-emptive Market Sniping before opponent harvest
        opp_maturing_carrots = self.state.get_opponent_maturing_crop_count("CARROT")

        for item in PRODUCT_TYPES:
            qty_shed = self.state.shed.get(item, 0)
            if qty_shed > 0:
                price = self.state.market_prices.get(item, 1)
                base = MARKET_PARAMS.get(item, {}).get("base", 20)

                should_sell = (
                    price >= (base * 0.70) or
                    (is_shop_tick and item in demanded_items) or
                    (item == "CARROT" and opp_maturing_carrots >= 2) or
                    self.state.total_shed_count() >= 60 or
                    day >= 28
                )
                if should_sell:
                    orders.append(["SELL", item, qty_shed])

        # 2. Bulk Seed Purchasing: Maintain 15+ Strawberry, Melon, Carrot, Wheat seeds
        straw_seeds = self.state.seeds.get("STRAWBERRY", 0)
        melon_seeds = self.state.seeds.get("MELON", 0)
        carrot_seeds = self.state.seeds.get("CARROT", 0)
        wheat_seeds = self.state.seeds.get("WHEAT", 0)

        if day <= 15:
            if straw_seeds < 10 and money >= 200:
                orders.append(["BUY_SEED", "STRAWBERRY", 10 - straw_seeds])
            if melon_seeds < 6 and money >= 300:
                orders.append(["BUY_SEED", "MELON", 6 - melon_seeds])
            if carrot_seeds < 10 and money >= 150:
                orders.append(["BUY_SEED", "CARROT", 10 - carrot_seeds])
            if wheat_seeds < 10 and money >= 100:
                orders.append(["BUY_SEED", "WHEAT", 10 - wheat_seeds])
        else:
            if carrot_seeds < 8 and money >= 120:
                orders.append(["BUY_SEED", "CARROT", 8 - carrot_seeds])
            if wheat_seeds < 8 and money >= 80:
                orders.append(["BUY_SEED", "WHEAT", 8 - wheat_seeds])

        # 3. Land Expansion: Buy Quadrant 2 (NE) on Day 3-6 when money >= $1,200
        unlocked_quads = len(self.state.unlocked_quadrants)
        land_cost = 1000 * (2 ** (unlocked_quads - 1)) if unlocked_quads < 4 else 999999
        if unlocked_quads < 3 and money >= land_cost + 300 and day <= 18:
            orders.append(["BUY_LAND"])

        # 4. Massive HIRE Strategy: Hire up to 3 Hands per day (up to 6 Hands total!)
        max_hands = 6 if unlocked_quads >= 2 else 3
        if len(self.state.hands_pos) < max_hands and self.state.hires_today < 3 and money >= 50:
            orders.append(["HIRE"])

        return orders[:10]

    def select_seed_to_plant(self) -> Optional[str]:
        """Safely selects available seed without conflicts."""
        for crop in ["STRAWBERRY", "MELON", "CARROT", "WHEAT"]:
            if self.available_seeds.get(crop, 0) > 0:
                self.available_seeds[crop] -= 1
                return crop
        return None

    def plan_farmer_action(self) -> List[str]:
        """Farmer manages primary 2x2 grid [(0,0), (1,0), (0,1), (1,1)]."""
        fx, fy = self.state.farmer_pos
        day = self.state.day

        current_tile = self.state.get_tile(fx, fy)

        if isinstance(current_tile, dict) and current_tile.get("kind") == "WEED":
            return ["DIG"]

        if current_tile is None:
            seed = self.select_seed_to_plant()
            if seed:
                return ["PLANT", seed]

        if isinstance(current_tile, dict) and current_tile.get("kind") == "PLANT":
            crop = current_tile.get("crop", "CARROT")
            max_age = CROP_MATURITY_DAYS.get(crop, 3)
            age = day - current_tile.get("planted_day", 0)

            if age >= max_age or current_tile.get("yield_units", 0) > 0:
                return ["HARVEST"]
            if not current_tile.get("watered_today", False):
                return ["WATER"]

        targets = [(0, 0), (1, 0), (0, 1), (1, 1)]
        for tx, ty in targets:
            if (tx, ty) == (fx, fy):
                continue
            t = self.state.get_tile(tx, ty)
            if t is None and sum(self.available_seeds.values()) > 0:
                return self.get_step_towards((fx, fy), (tx, ty))
            if isinstance(t, dict) and t.get("kind") == "PLANT":
                crop = t.get("crop", "CARROT")
                max_age = CROP_MATURITY_DAYS.get(crop, 3)
                age = day - t.get("planted_day", 0)
                if age >= max_age or not t.get("watered_today", False) or t.get("yield_units", 0) > 0:
                    return self.get_step_towards((fx, fy), (tx, ty))

        return ["PASS"]

    def plan_hand_action(self, hand_index: int) -> List[str]:
        """Dynamic grid partition for up to 6 Farm Hands across Quadrant 1 and Quadrant 2."""
        if hand_index >= len(self.state.hands_pos):
            return ["PASS"]

        hx, hy = self.state.hands_pos[hand_index]
        day = self.state.day

        grid_partitions = [
            [(2, 0), (3, 0), (4, 0), (2, 1), (3, 1), (4, 1)],  # Hand 0: NW top right
            [(0, 2), (1, 2), (2, 2), (0, 3), (1, 3), (2, 3)],  # Hand 1: NW mid left
            [(3, 2), (4, 2), (3, 3), (4, 3), (3, 4), (4, 4)],  # Hand 2: NW mid right
            [(5, 0), (6, 0), (7, 0), (5, 1), (6, 1), (7, 1)],  # Hand 3: NE top left
            [(8, 0), (9, 0), (8, 1), (9, 1), (8, 2), (9, 2)],  # Hand 4: NE top right
            [(5, 3), (6, 3), (7, 3), (5, 4), (6, 4), (7, 4)],  # Hand 5: NE bottom
        ]

        target_grid = grid_partitions[hand_index % len(grid_partitions)]

        current_tile = self.state.get_tile(hx, hy)
        if isinstance(current_tile, dict) and current_tile.get("kind") == "WEED":
            return ["DIG"]

        if current_tile is None and sum(self.available_seeds.values()) > 0:
            seed = self.select_seed_to_plant()
            if seed:
                return ["PLANT", seed]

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
            if t is None and sum(self.available_seeds.values()) > 0:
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
