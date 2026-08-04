"""
Action Planner & Multi-Agent Scheduler for Kaggriculture.
Generates turn-by-turn decisions for Farmer, Farm Hands, and Market Queue.
"""
from typing import Dict, List, Any, Tuple
from agent.state import GameState, CROP_SEED_COST, PRODUCT_TYPES
from agent.pathfinding import get_next_step, is_adjacent, manhattan_distance
from agent.economy import evaluate_crop_profitability


class AgentPlanner:
    """Intelligent turn planner for Kaggriculture agent."""

    def __init__(self, state: GameState):
        self.state = state

    def plan_turn(self) -> Dict[str, Any]:
        """Returns action dictionary for current turn."""
        market_orders = self.plan_market_orders()
        farmer_actions = [self.plan_farmer_action()]
        hand_actions = [self.plan_hand_action(i) for i in range(len(self.state.hands_pos))]

        return {
            "farmer": farmer_actions,
            "hands": hand_actions,
            "market": market_orders
        }

    def plan_market_orders(self) -> List[List[Any]]:
        """Generates market queue (buy/sell/hire/buy_land)."""
        orders = []

        # 1. Sell any harvest sitting in shed
        for item in PRODUCT_TYPES:
            qty = self.state.shed.get(item, 0)
            if qty > 0:
                orders.append(["SELL", item, qty])

        # 2. Buy seeds if low and money available
        profitability = evaluate_crop_profitability(self.state.day)

        # Early-Mid game: focus Wheat/Carrot
        total_seeds = sum(self.state.seeds.values())
        unoccupied = len(self.state.find_unoccupied_unlocked_tiles())

        if total_seeds < unoccupied and self.state.money >= 20:
            # Pick highest ROI crop affordable
            best_crop = "WHEAT"
            if self.state.money >= 50 and profitability.get("CARROT", 0) > profitability.get("WHEAT", 0):
                best_crop = "CARROT"

            cost = CROP_SEED_COST.get(best_crop, 10)
            if self.state.money >= cost:
                orders.append(["BUY_SEED", best_crop, 1])

        # 3. Buy land if money >= threshold and day <= 15
        unlocked_quads = len(self.state.unlocked_quadrants)
        land_cost = 1000 * (2 ** (unlocked_quads - 1)) if unlocked_quads < 4 else 999999
        if unlocked_quads < 4 and self.state.money >= land_cost + 500 and self.state.day <= 15:
            orders.append(["BUY_LAND"])

        # Cap orders at max 10
        return orders[:10]

    def plan_farmer_action(self) -> str:
        """Determines action for main Farmer."""
        fx, fy = self.state.farmer_pos
        current_tile = self.state.get_tile(fx, fy)

        # 1. Clear Weed if standing on one
        if isinstance(current_tile, dict) and current_tile.get("kind") == "WEED":
            return "DIG"

        # 2. Manage Plant if standing on one
        if isinstance(current_tile, dict) and current_tile.get("kind") == "PLANT":
            crop_age = self.state.day - current_tile.get("planted_day", 0)
            yield_units = current_tile.get("yield_units", 0)

            # Harvest if ripe
            if crop_age >= 2 or yield_units > 0:
                return "HARVEST"

            # Water if not watered today
            if not current_tile.get("watered_today", False):
                return "WATER"

        # 3. Plant seed if standing on empty tile
        if current_tile is None:
            # Try to plant available seeds
            for crop in ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON"]:
                if self.state.seeds.get(crop, 0) > 0:
                    return f"PLANT {crop}"

        # 4. If nothing immediate, move towards unwatered plant or empty tile
        plant_tiles = self.state.find_plant_tiles()
        for px, py, plant in plant_tiles:
            if not plant.get("watered_today", False):
                return get_next_step((fx, fy), (px, py))

        empty_tiles = self.state.find_unoccupied_unlocked_tiles()
        if empty_tiles:
            # Move towards closest empty tile
            closest = min(empty_tiles, key=lambda t: manhattan_distance((fx, fy), t))
            return get_next_step((fx, fy), closest)

        return "PASS"

    def plan_hand_action(self, hand_index: int) -> str:
        """Determines action for hired farm hand."""
        if hand_index >= len(self.state.hands_pos):
            return "PASS"

        hx, hy = self.state.hands_pos[hand_index]
        current_tile = self.state.get_tile(hx, hy)

        if isinstance(current_tile, dict) and current_tile.get("kind") == "PLANT":
            if not current_tile.get("watered_today", False):
                return "WATER"
            if current_tile.get("yield_units", 0) > 0:
                return "HARVEST"

        return "PASS"
