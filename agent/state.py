"""
State Parser and Helper Utilities for Kaggriculture Simulation.
Includes Opponent Tracking & Public Farm Inspection.
"""
from typing import Dict, List, Tuple, Optional, Any

CROP_TYPES = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON"]
ANIMAL_TYPES = ["GOOSE", "COW", "SHEEP"]
PRODUCT_TYPES = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL", "FERTILIZER"]

CROP_SEED_COST = {
    "WHEAT": 10,
    "CARROT": 20,
    "TOMATO": 50,
    "STRAWBERRY": 100,
    "MELON": 80
}

CROP_BASE_PRICE = {
    "WHEAT": 25,
    "CARROT": 35,
    "TOMATO": 60,
    "STRAWBERRY": 120,
    "MELON": 250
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


class GameState:
    """Parses and holds the state of a single turn in Kaggriculture."""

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
        self.opp_money: float = float(self.opp_farm.get("money", 0.0))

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
        self.hands_inventory = self.inventories[1:] if len(self.inventories) > 1 else []

    def total_shed_count(self) -> int:
        """Returns total non-seed items in shed."""
        return sum(self.shed.values())

    def get_tile(self, x: int, y: int) -> Any:
        """Safe tile lookup for own farm."""
        if 0 <= y < len(self.tiles) and 0 <= x < len(self.tiles[y]):
            return self.tiles[y][x]
        return "LOCKED"

    def get_opponent_animal_count(self) -> int:
        """Counts total animals on opponent's farm."""
        count = 0
        for row in self.opp_tiles:
            for t in row:
                if isinstance(t, dict) and t.get("kind") in ("COOP", "PASTURE") and t.get("animal") is not None:
                    count += 1
        return count

    def get_opponent_maturing_crop_count(self, crop_name: str) -> int:
        """Counts how many crops of crop_name on opponent's farm are ripe or near ripe."""
        count = 0
        for row in self.opp_tiles:
            for t in row:
                if isinstance(t, dict) and t.get("kind") == "PLANT" and t.get("crop") == crop_name:
                    age = self.day - t.get("planted_day", 0)
                    if age >= 2 or t.get("yield_units", 0) > 0:
                        count += 1
        return count
