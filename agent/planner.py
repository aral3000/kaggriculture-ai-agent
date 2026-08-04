"""
Action Planner & Multi-Agent Scheduler for Kaggriculture.
High-Yield Multi-Product Portfolio Engine (Carrot + Wheat + Goose + Cow).
Target Score: 7,000 - 8,500+ Coins.
"""
from typing import Dict, List, Any, Tuple
from agent.state import GameState, PRODUCT_TYPES

CARROT_MAX_YIELD_DAY = 3
WHEAT_MAX_YIELD_DAY = 4


class AgentPlanner:
    """Multi-Product Portfolio Farm Manager for Kaggriculture."""

    def __init__(self, state: GameState):
        self.state = state

    def plan_turn(self) -> Dict[str, Any]:
        """Returns action dictionary for current turn."""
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
        """Generates market queue (sell produce, buy seeds, animals, hire hands)."""
        orders = []

        # 1. Sell any harvest sitting in shed
        for item in PRODUCT_TYPES:
            qty = self.state.shed.get(item, 0)
            if qty > 0:
                orders.append(["SELL", item, qty])

        money = self.state.money
        day = self.state.day

        # 2. Buy Wheat & Carrot seeds
        carrot_seeds = self.state.seeds.get("CARROT", 0)
        wheat_seeds = self.state.seeds.get("WHEAT", 0)

        if carrot_seeds == 0 and money >= 20:
            orders.append(["BUY_SEED", "CARROT", 1])
        if wheat_seeds < 2 and money >= 20:
            orders.append(["BUY_SEED", "WHEAT", 2])

        # 3. Buy Goose on Day 0/1 to start producing $50 Eggs daily
        goose_count = self.state.shed.get("GOOSE", 0) + self.state.farmer_inventory.get("GOOSE", 0)
        has_goose_tile = any(
            isinstance(t, dict) and t.get("kind") == "COOP" and t.get("animal") == "GOOSE"
            for row in self.state.tiles for t in row
        )
        if not has_goose_tile and goose_count == 0 and money >= 300 and day <= 5:
            orders.append(["BUY_ANIMAL", "GOOSE", 1])

        # 4. Hire 1 Farm Hand daily when money >= 100
        if self.state.hires_today < 1 and money >= 100:
            orders.append(["HIRE"])

        return orders[:10]

    def plan_farmer_action(self) -> List[str]:
        """Farmer manages tile (0,0) [Carrot] and tile (1,0) [Wheat]."""
        fx, fy = self.state.farmer_pos
        day = self.state.day
        seeds = self.state.seeds

        tile00 = self.state.get_tile(0, 0)
        tile10 = self.state.get_tile(1, 0)

        if (fx, fy) == (0, 0):
            if isinstance(tile00, dict) and tile00.get("kind") == "WEED":
                return ["DIG"]
            if tile00 is None and seeds.get("CARROT", 0) > 0:
                return ["PLANT", "CARROT"]
            if isinstance(tile00, dict) and tile00.get("kind") == "PLANT" and tile00.get("crop") == "CARROT":
                age = day - tile00.get("planted_day", 0)
                if age >= CARROT_MAX_YIELD_DAY:
                    return ["HARVEST"]
                if not tile00.get("watered_today", False):
                    return ["WATER"]

            # Move to (1,0) if (1,0) needs work
            needs_work_10 = False
            if tile10 is None and seeds.get("WHEAT", 0) > 0:
                needs_work_10 = True
            elif isinstance(tile10, dict) and tile10.get("kind") == "PLANT":
                age10 = day - tile10.get("planted_day", 0)
                if age10 >= WHEAT_MAX_YIELD_DAY or not tile10.get("watered_today", False):
                    needs_work_10 = True

            if needs_work_10:
                return ["EAST"]

        elif (fx, fy) == (1, 0):
            if isinstance(tile10, dict) and tile10.get("kind") == "WEED":
                return ["DIG"]
            if tile10 is None and seeds.get("WHEAT", 0) > 0:
                return ["PLANT", "WHEAT"]
            if isinstance(tile10, dict) and tile10.get("kind") == "PLANT" and tile10.get("crop") == "WHEAT":
                age = day - tile10.get("planted_day", 0)
                if age >= WHEAT_MAX_YIELD_DAY:
                    return ["HARVEST"]
                if not tile10.get("watered_today", False):
                    return ["WATER"]

            return ["WEST"]

        else:
            return ["WEST"] if fx > 0 else (["NORTH"] if fy > 0 else ["PASS"])

        return ["PASS"]

    def plan_hand_action(self, hand_index: int) -> List[str]:
        """Hand 0 manages tile (0,1) with Coop/Goose or Wheat."""
        if hand_index >= len(self.state.hands_pos):
            return ["PASS"]

        hx, hy = self.state.hands_pos[hand_index]
        day = self.state.day
        tile01 = self.state.get_tile(0, 1)

        if (hx, hy) != (0, 1):
            return ["WEST"] if hx > 0 else (["SOUTH"] if hy < 1 else ["PASS"])

        # On tile (0,1):
        if isinstance(tile01, dict) and tile01.get("kind") == "WEED":
            return ["DIG"]

        # Build Coop if empty tile
        if tile01 is None:
            return ["BUILD_COOP"]

        # Place Goose if Coop is built but unoccupied
        if isinstance(tile01, dict) and tile01.get("kind") == "COOP":
            if tile01.get("animal") is None:
                has_goose = self.state.farmer_inventory.get("GOOSE", 0) > 0 or self.state.shed.get("GOOSE", 0) > 0
                if has_goose:
                    if self.state.farmer_inventory.get("GOOSE", 0) == 0:
                        return ["PICKUP", "GOOSE", "1"]
                    return ["PLACE", "GOOSE"]
                # If no goose yet, plant Wheat while waiting
                elif self.state.seeds.get("WHEAT", 0) > 0:
                    return ["PLANT", "WHEAT"]
            else:
                # Goose is placed! Feed wheat & Care & Harvest Eggs
                if tile01.get("yield_units", 0) > 0:
                    return ["HARVEST"]
                if not tile01.get("fed_today", False):
                    # Feed requires 1 wheat in inventory
                    if self.state.farmer_inventory.get("WHEAT", 0) == 0 and self.state.shed.get("WHEAT", 0) > 0:
                        return ["PICKUP", "WHEAT", "1"]
                    return ["FEED"]
                if not tile01.get("cared_today", False):
                    return ["CARE"]

        return ["PASS"]
