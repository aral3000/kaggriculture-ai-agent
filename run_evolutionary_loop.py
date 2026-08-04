"""
Automated 100-Iteration Evolutionary Tournament with JIT Seed Optimization.
Enforces Just-In-Time seed purchasing (max 1-2 seeds cap in inventory) across all mutations.
"""
import os
import sys
import json
import random
from copy import deepcopy
from kaggle_environments import make

# Parameter variations for evolutionary mutations with JIT Seed Caps
GENOME_MUTATIONS = {
    "jit_seed_cap": [1, 2, 3],  # Max seeds held in inventory
    "sell_threshold": [0.00, 0.60, 0.70, 0.80],  # 0.00 = instant liquidation
    "max_quad1_hands": [3, 4, 5],
    "harvest_first": [True, False],
    "preferred_crops": [
        ["STRAWBERRY", "MELON", "CARROT", "WHEAT"],
        ["CARROT", "WHEAT", "STRAWBERRY", "MELON"],
        ["STRAWBERRY", "CARROT", "MELON", "WHEAT"],
    ]
}


def build_agent_from_genome(genome):
    def agent_func(obs, config=None):
        from main import GameState, MARKET_PARAMS, CROP_MATURITY_DAYS, TOWN_SHOP_DEMANDS, PRODUCT_TYPES
        state = GameState(obs)
        money = state.money
        day = state.day
        step = state.step
        seeds = dict(state.seeds)

        orders = []
        sell_thresh = genome["sell_threshold"]
        is_shop_tick = (step % 4 == 0)

        # 1. Sell Orders (Instant Liquidation or Threshold)
        for item in PRODUCT_TYPES:
            qty_shed = state.shed.get(item, 0)
            if qty_shed > 0:
                price = state.market_prices.get(item, 1)
                base = MARKET_PARAMS.get(item, {}).get("base", 20)
                if sell_thresh == 0.0 or price >= (base * sell_thresh) or is_shop_tick or day >= 28:
                    orders.append(["SELL", item, qty_shed])

        # 2. Daily HIRE Fleet
        max_h = genome["max_quad1_hands"] if len(state.unlocked_quadrants) == 1 else 5
        if state.hires_today < max_h and money >= 20:
            orders.append(["HIRE"])

        # 3. Just-In-Time (JIT) Seed Purchasing Strategy (STRICT MAX CAP)
        cap = genome["jit_seed_cap"]
        straw_s = seeds.get("STRAWBERRY", 0)
        melon_s = seeds.get("MELON", 0)
        carrot_s = seeds.get("CARROT", 0)
        wheat_s = seeds.get("WHEAT", 0)

        if day <= 22:
            if straw_s <= 1 and money >= 200:
                orders.append(["BUY_SEED", "STRAWBERRY", min(cap, 2)])
            if melon_s == 0 and money >= 160:
                orders.append(["BUY_SEED", "MELON", min(cap, 1)])
            if carrot_s <= 1 and money >= 80:
                orders.append(["BUY_SEED", "CARROT", min(cap, 2)])
            if wheat_s <= 1 and money >= 50:
                orders.append(["BUY_SEED", "WHEAT", min(cap, 2)])

        # 4. Land Expansion Safeguard
        unlocked_quads = len(state.unlocked_quadrants)
        active_planted_crops = sum(
            1 for row in state.tiles for t in row
            if isinstance(t, dict) and t.get("kind") == "PLANT"
        )
        if unlocked_quads == 1 and active_planted_crops >= 18 and money >= 1800 and day <= 15:
            orders.append(["BUY_LAND"])

        # Column Logic
        def execute_col(pos, col_x):
            ux, uy = pos
            col_tiles = [(col_x, y) for y in range(5)]

            # Check Harvest First
            if genome["harvest_first"]:
                for tx, ty in col_tiles:
                    t = state.get_tile(tx, ty)
                    if isinstance(t, dict) and t.get("kind") == "PLANT":
                        crop = t.get("crop", "CARROT")
                        max_age = CROP_MATURITY_DAYS.get(crop, 3)
                        age = day - t.get("planted_day", 0)
                        if t.get("yield_units", 0) > 0 or age >= max_age:
                            if (ux, uy) == (tx, ty): return ["HARVEST"]
                            return get_step((ux, uy), (tx, ty))

            # Check Water
            for tx, ty in col_tiles:
                t = state.get_tile(tx, ty)
                if isinstance(t, dict) and t.get("kind") == "PLANT":
                    if not t.get("watered_today", False):
                        if (ux, uy) == (tx, ty): return ["WATER"]
                        return get_step((ux, uy), (tx, ty))

            # Check Dig Weed
            curr = state.get_tile(ux, uy)
            if isinstance(curr, dict) and curr.get("kind") == "WEED":
                return ["DIG"]

            # Plant
            if (ux, uy) in col_tiles and curr is None:
                for c in genome["preferred_crops"]:
                    if seeds.get(c, 0) > 0:
                        seeds[c] -= 1
                        return ["PLANT", c]

            for tx, ty in col_tiles:
                if (tx, ty) == (ux, uy): continue
                t = state.get_tile(tx, ty)
                if t is None and sum(seeds.values()) > 0:
                    return get_step((ux, uy), (tx, ty))

            return ["PASS"]

        def get_step(s, t):
            if s == t: return ["PASS"]
            sx, sy = s; tx, ty = t
            if tx > sx: return ["EAST"]
            elif tx < sx: return ["WEST"]
            elif ty > sy: return ["SOUTH"]
            elif ty < sy: return ["NORTH"]
            return ["PASS"]

        farmer_act = execute_col(state.farmer_pos, 0)
        hand_acts = [execute_col(h_pos, idx + 1) for idx, h_pos in enumerate(state.hands_pos)]

        return {"farmer": farmer_act, "hands": hand_acts, "market": orders[:10]}

    return agent_func


def mutate_genome(parent_genome):
    child = deepcopy(parent_genome)
    gene_to_mutate = random.choice(list(GENOME_MUTATIONS.keys()))
    possible_values = GENOME_MUTATIONS[gene_to_mutate]
    current_val = child[gene_to_mutate]
    valid_options = [v for v in possible_values if v != current_val]
    if valid_options:
        child[gene_to_mutate] = random.choice(valid_options)
    return child


def run_evolutionary_tournament(max_iterations: int = 100):
    print("=" * 70)
    print(f"STARTING 100-ITERATION JIT SEED OPTIMIZED TOURNAMENT")
    print("=" * 70)

    champion_genome = {
        "jit_seed_cap": 2,
        "sell_threshold": 0.00,
        "max_quad1_hands": 4,
        "harvest_first": True,
        "preferred_crops": ["STRAWBERRY", "MELON", "CARROT", "WHEAT"],
    }
    champion_score = 0.0
    victories = 0
    history = []

    for iteration in range(1, max_iterations + 1):
        challenger_genome = mutate_genome(champion_genome)

        champ_agent = build_agent_from_genome(champion_genome)
        chall_agent = build_agent_from_genome(challenger_genome)

        env = make("kaggriculture", configuration={"episodeSteps": 720, "startingMoney": 3000})
        env.run([champ_agent, chall_agent])

        final_step = env.steps[-1]
        money_champ = final_step[0]["observation"]["farms"][0].get("money", 0)
        money_chall = final_step[1]["observation"]["farms"][1].get("money", 0)

        if money_chall > money_champ:
            victories += 1
            diff = money_chall - money_champ
            print(f"  * Iter {iteration:3d}/100: NEW CHAMPION CROWNED! Challenger ${money_chall:.1f} > Champion ${money_champ:.1f} (+${diff:.1f})")
            champion_genome = challenger_genome
            champion_score = money_chall
            history.append({"iter": iteration, "score": money_chall, "genome": challenger_genome})
        else:
            if iteration % 10 == 0:
                print(f"  * Iter {iteration:3d}/100: Champion Defended! Champion ${money_champ:.1f} >= Challenger ${money_chall:.1f}")

    print("=" * 70)
    print(f"100-ITERATION EVOLUTIONARY TOURNAMENT COMPLETE!")
    print(f"  * Total Title Defenses / Defeats: {victories} New Champions Crowned!")
    print(f"  * Ultimate JIT Grandmaster Genome:")
    for k, v in champion_genome.items():
        print(f"    - {k}: {v}")
    print("=" * 70)

    # Save summary report to JSON
    with open("replays/tournament_100_summary.json", "w") as f:
        json.dump({"victories": victories, "ultimate_genome": champion_genome, "history": history}, f, indent=2)

    update_main_with_genome(champion_genome)


def update_main_with_genome(genome):
    print("Saving Ultimate JIT Grandmaster Champion to main.py & rebuilding submission.tar.gz...")
    cap = genome["jit_seed_cap"]
    thresh_val = genome["sell_threshold"]
    max_h_val = genome["max_quad1_hands"]
    h_first = genome["harvest_first"]
    pref_crops = json.dumps(genome["preferred_crops"])

    code = f'''"""
Kaggriculture AI Agent - Self-Contained Single File Submission for Kaggle.
Ultimate JIT Grandmaster Champion (Evolved via 100-Iteration Evolutionary Tournament).
Genome:
  - JIT Seed Cap: {cap}
  - Sell Threshold: {thresh_val}
  - Max Quad1 Hands: {max_h_val}
  - Harvest First: {h_first}
  - Preferred Crops: {pref_crops}
"""
import sys
import os
import math
from typing import Dict, List, Tuple, Optional, Any

CROP_TYPES = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON"]
PRODUCT_TYPES = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL", "FERTILIZER"]

CROP_MATURITY_DAYS = {{"WHEAT": 4, "CARROT": 3, "TOMATO": 8, "STRAWBERRY": 10, "MELON": 12}}
TOWN_SHOP_DEMANDS = {{
    "BAKERY": ["EGG", "WHEAT"], "PIZZA_SHOP": ["MILK", "TOMATO", "WHEAT"],
    "BRUNCH_SPOT": ["EGG", "WHEAT", "STRAWBERRY"], "YARN_STORE": ["WOOL"],
    "ICE_CREAM_SHOP": ["STRAWBERRY", "MILK", "WHEAT"], "PET_CAFE": ["CARROT"],
    "SMOOTHIE_SHOP": ["STRAWBERRY", "MILK"], "FARMERS_MARKET": ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY"]
}}
MARKET_PARAMS = {{
    "WHEAT":      {{"base": 25,  "I0": 10000, "T": 400}},
    "CARROT":     {{"base": 35,  "I0": 10000, "T": 450}},
    "TOMATO":     {{"base": 60,  "I0": 10000, "T": 200}},
    "STRAWBERRY": {{"base": 120, "I0": 10000, "T": 100}},
    "MELON":      {{"base": 250, "I0": 10000, "T": 300}},
}}

class GameState:
    def __init__(self, obs: Dict[str, Any]):
        self.raw_obs = obs
        self.player_id: int = obs.get("player", 0)
        self.opponent_id: int = 1 - self.player_id
        self.day: int = obs.get("day", 0)
        self.hour: int = obs.get("hour", 0)
        self.step: int = obs.get("step", self.day * 24 + self.hour)
        farms = obs.get("farms", [{{}}, {{}}])
        self.my_farm = farms[self.player_id] if len(farms) > self.player_id else {{}}
        self.opp_farm = farms[self.opponent_id] if len(farms) > self.opponent_id else {{}}
        self.money: float = float(self.my_farm.get("money", 0.0))
        self.tiles: List[List[Any]] = self.my_farm.get("tiles", [])
        self.farmer_pos: Tuple[int, int] = tuple(self.my_farm.get("farmer", [0, 0]))
        self.hands_pos: List[Tuple[int, int]] = [tuple(h) for h in self.my_farm.get("hands", [])]
        self.unlocked_quadrants: List[str] = self.my_farm.get("unlocked_quadrants", ["NW"])
        self.hires_today: int = self.my_farm.get("hires_today", 0)
        market = obs.get("market", {{}})
        self.market_prices: Dict[str, int] = market.get("prices", {{}})
        town = obs.get("town", {{}})
        self.unlocked_shops: List[str] = town.get("unlocked_shops", [])
        private = obs.get("private", {{}})
        self.shed: Dict[str, int] = private.get("shed", {{}})
        self.seeds: Dict[str, int] = dict(private.get("seeds", {{}}))

    def get_tile(self, x: int, y: int) -> Any:
        if 0 <= y < len(self.tiles) and 0 <= x < len(self.tiles[y]):
            return self.tiles[y][x]
        return "LOCKED"

class AgentPlanner:
    def __init__(self, state: GameState):
        self.state = state
        self.available_seeds = dict(state.seeds)

    def plan_turn(self) -> Dict[str, Any]:
        market_orders = self.plan_market_orders()
        farmer_actions = self.plan_farmer_action()
        hand_actions = [self.plan_hand_action(i) for i in range(len(self.state.hands_pos))]
        return {{"farmer": farmer_actions, "hands": hand_actions, "market": market_orders}}

    def plan_market_orders(self) -> List[List[Any]]:
        orders = []
        money = self.state.money
        step = self.state.step
        day = self.state.day
        is_shop_tick = (step % 4 == 0)

        for item in PRODUCT_TYPES:
            qty = self.state.shed.get(item, 0)
            if qty > 0:
                price = self.state.market_prices.get(item, 1)
                base = MARKET_PARAMS.get(item, {{}}).get("base", 20)
                if {thresh_val} == 0.0 or price >= (base * {thresh_val}) or is_shop_tick or day >= 28:
                    orders.append(["SELL", item, qty])

        max_h = {max_h_val} if len(self.state.unlocked_quadrants) == 1 else 5
        if self.state.hires_today < max_h and money >= 20:
            orders.append(["HIRE"])

        straw_s = self.state.seeds.get("STRAWBERRY", 0)
        melon_s = self.state.seeds.get("MELON", 0)
        carrot_s = self.state.seeds.get("CARROT", 0)
        wheat_s = self.state.seeds.get("WHEAT", 0)

        if day <= 22:
            if straw_s <= 1 and money >= 200:
                orders.append(["BUY_SEED", "STRAWBERRY", min({cap}, 2)])
            if melon_s == 0 and money >= 160:
                orders.append(["BUY_SEED", "MELON", min({cap}, 1)])
            if carrot_s <= 1 and money >= 80:
                orders.append(["BUY_SEED", "CARROT", min({cap}, 2)])
            if wheat_s <= 1 and money >= 50:
                orders.append(["BUY_SEED", "WHEAT", min({cap}, 2)])

        unlocked_quads = len(self.state.unlocked_quadrants)
        active_planted_crops = sum(1 for row in self.state.tiles for t in row if isinstance(t, dict) and t.get("kind") == "PLANT")
        if unlocked_quads == 1 and active_planted_crops >= 18 and money >= 1800 and day <= 15:
            orders.append(["BUY_LAND"])

        return orders[:10]

    def execute_col(self, pos: Tuple[int, int], col_x: int) -> List[str]:
        ux, uy = pos
        day = self.state.day
        col_tiles = [(col_x, y) for y in range(5)]

        if {h_first}:
            for tx, ty in col_tiles:
                t = self.state.get_tile(tx, ty)
                if isinstance(t, dict) and t.get("kind") == "PLANT":
                    crop = t.get("crop", "CARROT")
                    max_age = CROP_MATURITY_DAYS.get(crop, 3)
                    age = day - t.get("planted_day", 0)
                    if t.get("yield_units", 0) > 0 or age >= max_age:
                        if (ux, uy) == (tx, ty): return ["HARVEST"]
                        return self.get_step((ux, uy), (tx, ty))

        for tx, ty in col_tiles:
            t = self.state.get_tile(tx, ty)
            if isinstance(t, dict) and t.get("kind") == "PLANT":
                if not t.get("watered_today", False):
                    if (ux, uy) == (tx, ty): return ["WATER"]
                    return self.get_step((ux, uy), (tx, ty))

        curr = self.state.get_tile(ux, uy)
        if isinstance(curr, dict) and curr.get("kind") == "WEED":
            return ["DIG"]

        if (ux, uy) in col_tiles and curr is None:
            for c in {pref_crops}:
                if self.available_seeds.get(c, 0) > 0:
                    self.available_seeds[c] -= 1
                    return ["PLANT", c]

        for tx, ty in col_tiles:
            if (tx, ty) == (ux, uy): continue
            t = self.state.get_tile(tx, ty)
            if t is None and sum(self.available_seeds.values()) > 0:
                return self.get_step((ux, uy), (tx, ty))

        return ["PASS"]

    def plan_farmer_action(self) -> List[str]:
        return self.execute_col(self.state.farmer_pos, 0)

    def plan_hand_action(self, hand_index: int) -> List[str]:
        if hand_index >= len(self.state.hands_pos): return ["PASS"]
        return self.execute_col(self.state.hands_pos[hand_index], hand_index + 1)

    def get_step(self, s: Tuple[int, int], t: Tuple[int, int]) -> List[str]:
        if s == t: return ["PASS"]
        sx, sy = s; tx, ty = t
        if tx > sx: return ["EAST"]
        elif tx < sx: return ["WEST"]
        elif ty > sy: return ["SOUTH"]
        elif ty < sy: return ["NORTH"]
        return ["PASS"]

def agent(obs, config=None):
    try:
        state = GameState(obs)
        planner = AgentPlanner(state)
        return planner.plan_turn()
    except Exception:
        return {{"farmer": ["PASS"], "hands": [], "market": []}}
'''

    with open("main.py", "w") as f:
        f.write(code)

    os.system("tar -czf submission.tar.gz main.py")
    os.system("git add . && git commit -m 'Deploy Ultimate JIT Grandmaster Champion evolved from 100-iteration tournament' && git push origin main")
    print("SUCCESS: main.py & submission.tar.gz updated with Ultimate JIT Champion and pushed to GitHub!")


if __name__ == "__main__":
    iters = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    run_evolutionary_tournament(iters)
