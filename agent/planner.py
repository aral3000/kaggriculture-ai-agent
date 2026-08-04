"""
Action Planner & Multi-Agent Scheduler for Kaggriculture.
High-Yield Dual-Tile (0,0) + (1,0) Carrot Engine.
"""
from typing import Dict, List, Any, Tuple
from agent.state import GameState, PRODUCT_TYPES

CARROT_MAX_YIELD_DAY = 3


class AgentPlanner:
    """High-yield Dual-Tile Farm Manager for Kaggriculture."""

    def __init__(self, state: GameState):
        self.state = state

    def plan_turn(self) -> Dict[str, Any]:
        """Returns action dictionary for current turn."""
        market_orders = self.plan_market_orders()
        farmer_actions = self.plan_farmer_action()

        return {
            "farmer": farmer_actions,
            "hands": [],
            "market": market_orders
        }

    def plan_market_orders(self) -> List[List[Any]]:
        """Generates market queue (sell produce, buy seeds)."""
        orders = []

        # 1. Sell any harvest sitting in shed
        for item in PRODUCT_TYPES:
            qty = self.state.shed.get(item, 0)
            if qty > 0:
                orders.append(["SELL", item, qty])

        # 2. Maintain 2 Carrot seeds stock
        carrot_seeds = self.state.seeds.get("CARROT", 0)
        if carrot_seeds < 2 and self.state.money >= 20:
            needed = 2 - carrot_seeds
            orders.append(["BUY_SEED", "CARROT", needed])

        return orders[:10]

    def plan_farmer_action(self) -> List[str]:
        """Farmer manages spawn tile (0,0) and adjacent tile (1,0)."""
        fx, fy = self.state.farmer_pos
        day = self.state.day
        seeds = self.state.seeds.get("CARROT", 0)

        tile00 = self.state.get_tile(0, 0)
        tile10 = self.state.get_tile(1, 0)

        # Priority 1: Handle current standing tile
        if (fx, fy) == (0, 0):
            if isinstance(tile00, dict) and tile00.get("kind") == "WEED":
                return ["DIG"]
            if tile00 is None and seeds > 0:
                return ["PLANT", "CARROT"]
            if isinstance(tile00, dict) and tile00.get("kind") == "PLANT" and tile00.get("crop") == "CARROT":
                age = day - tile00.get("planted_day", 0)
                if age >= CARROT_MAX_YIELD_DAY:
                    return ["HARVEST"]
                if not tile00.get("watered_today", False):
                    return ["WATER"]

            # If tile00 is done for today, move to (1,0) if (1,0) needs work
            needs_work_10 = False
            if tile10 is None and seeds > 0:
                needs_work_10 = True
            elif isinstance(tile10, dict) and tile10.get("kind") == "WEED":
                needs_work_10 = True
            elif isinstance(tile10, dict) and tile10.get("kind") == "PLANT":
                age10 = day - tile10.get("planted_day", 0)
                if age10 >= CARROT_MAX_YIELD_DAY or not tile10.get("watered_today", False):
                    needs_work_10 = True

            if needs_work_10:
                return ["EAST"]

        elif (fx, fy) == (1, 0):
            if isinstance(tile10, dict) and tile10.get("kind") == "WEED":
                return ["DIG"]
            if tile10 is None and seeds > 0:
                return ["PLANT", "CARROT"]
            if isinstance(tile10, dict) and tile10.get("kind") == "PLANT" and tile10.get("crop") == "CARROT":
                age = day - tile10.get("planted_day", 0)
                if age >= CARROT_MAX_YIELD_DAY:
                    return ["HARVEST"]
                if not tile10.get("watered_today", False):
                    return ["WATER"]

            # Return to (0,0) when done
            return ["WEST"]

        else:
            # Move towards (0,0) if misplaced
            return ["WEST"] if fx > 0 else (["NORTH"] if fy > 0 else ["PASS"])

        return ["PASS"]

    def plan_hand_action(self, hand_index: int) -> List[str]:
        """Stub for hand actions."""
        return ["PASS"]
