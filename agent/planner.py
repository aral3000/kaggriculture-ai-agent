"""
Action Planner & Multi-Agent Scheduler for Kaggriculture.
Agent v2: Adversarial & Dynamic Arbitrage Engine.
Implements:
  1. Market Sniping (Preemptive price crashing before opponent harvest)
  2. Feed Starvation (Draining Wheat market when opponent owns livestock)
  3. Uncorrelated Portfolio (Adaptive crop switching based on price decay)
  4. Town Shop Pre-Emption (Pre-selling on shop consumption ticks every 4/12 turns)
"""
from typing import Dict, List, Any, Tuple
from agent.state import GameState, PRODUCT_TYPES, TOWN_SHOP_DEMANDS
from agent.economy import should_sell_now, predict_price

CARROT_MAX_YIELD_DAY = 3
WHEAT_MAX_YIELD_DAY = 4


class AgentPlanner:
    """Agent v2: Adversarial & Dynamic Arbitrage Engine."""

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
        """Generates market queue incorporating Adversarial & Pre-Emptive Tactics."""
        orders = []
        money = self.state.money
        step = self.state.step
        day = self.state.day

        # ---------------------------------------------------------------------
        # TACTIC 4: TOWN SHOP PRE-EMPTION
        # Shops consume items every 4 turns (step % 4 == 0)
        # Town center consumes items every 12 turns (step % 12 == 0)
        # ---------------------------------------------------------------------
        is_shop_tick = (step % 4 == 0)
        demanded_items = set()

        for shop in self.state.unlocked_shops:
            if shop in TOWN_SHOP_DEMANDS:
                demanded_items.update(TOWN_SHOP_DEMANDS[shop])

        # ---------------------------------------------------------------------
        # TACTIC 1: MARKET SNIPING (Preemptive Sell Before Opponent Harvest)
        # ---------------------------------------------------------------------
        opp_maturing_carrots = self.state.get_opponent_maturing_crop_count("CARROT")

        # Process Sell Orders
        for item in PRODUCT_TYPES:
            qty_shed = self.state.shed.get(item, 0)
            if qty_shed > 0:
                current_price = self.state.market_prices.get(item, 1)
                current_inv = self.state.market_inventory.get(item, 10000)

                # Sell condition:
                # A) Item demanded by unlocked shop on a shop tick
                # B) Opponent is about to harvest (Market Sniping)
                # C) Price is favorable (should_sell_now)
                # D) Shed near capacity (80+)
                should_sell = (
                    (is_shop_tick and item in demanded_items) or
                    (item == "CARROT" and opp_maturing_carrots >= 2) or
                    should_sell_now(item, current_price, current_inv) or
                    self.state.total_shed_count() >= 80
                )

                if should_sell:
                    orders.append(["SELL", item, qty_shed])

        # ---------------------------------------------------------------------
        # TACTIC 2: FEED STARVATION (Draining Wheat Market when Opponent has Animals)
        # ---------------------------------------------------------------------
        opp_animals = self.state.get_opponent_animal_count()
        wheat_price = self.state.market_prices.get("WHEAT", 25)

        if opp_animals > 0 and money >= 150 and wheat_price <= 35:
            # Buy 1 Wheat to drive up wheat price and starve opponent livestock
            orders.append(["BUY_PRODUCT", "WHEAT", 1])

        # ---------------------------------------------------------------------
        # TACTIC 3: UNCORRELATED PORTFOLIO (Dynamic Seed Purchasing)
        # ---------------------------------------------------------------------
        carrot_price = self.state.market_prices.get("CARROT", 35)
        carrot_seeds = self.state.seeds.get("CARROT", 0)
        wheat_seeds = self.state.seeds.get("WHEAT", 0)

        # Prefer Carrot if price >= $20, otherwise pivot to Wheat
        preferred_crop = "CARROT" if carrot_price >= 20 else "WHEAT"

        if preferred_crop == "CARROT" and carrot_seeds < 2 and money >= 20:
            orders.append(["BUY_SEED", "CARROT", 2 - carrot_seeds])
        elif preferred_crop == "WHEAT" and wheat_seeds < 2 and money >= 10:
            orders.append(["BUY_SEED", "WHEAT", 2 - wheat_seeds])

        # Backup Carrot seed
        if carrot_seeds == 0 and money >= 20:
            orders.append(["BUY_SEED", "CARROT", 1])

        return orders[:10]

    def plan_farmer_action(self) -> List[str]:
        """Farmer manages spawn tile (0,0) and (1,0) adaptively."""
        fx, fy = self.state.farmer_pos
        day = self.state.day
        seeds = self.state.seeds

        carrot_price = self.state.market_prices.get("CARROT", 35)
        active_crop = "CARROT" if carrot_price >= 20 else "WHEAT"

        tile00 = self.state.get_tile(0, 0)
        tile10 = self.state.get_tile(1, 0)

        # Priority 1: Handle current standing tile (0,0)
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

            # Check if tile (1,0) needs work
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

        # Priority 2: Handle tile (1,0)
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

            # Return to (0,0) when done
            return ["WEST"]

        else:
            return ["WEST"] if fx > 0 else (["NORTH"] if fy > 0 else ["PASS"])

        return ["PASS"]

    def plan_hand_action(self, hand_index: int) -> List[str]:
        """Stub for hand actions."""
        return ["PASS"]
