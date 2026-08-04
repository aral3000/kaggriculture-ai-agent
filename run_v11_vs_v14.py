"""
Head-to-head local match: Agent v11 (Column-Strip) vs Agent v14 (Compact Cluster).
Runs full 720-step match locally to see which strategy wins!
"""
import os
import sys
import json
from kaggle_environments import make

# Define Agent v11 (Column-Strip Engine)
def agent_v11(obs, config=None):
    from main import GameState, MARKET_PARAMS, CROP_MATURITY_DAYS, TOWN_SHOP_DEMANDS, PRODUCT_TYPES
    state = GameState(obs)
    money = state.money
    day = state.day
    step = state.step
    seeds = dict(state.seeds)

    # Market orders
    orders = []
    for item in PRODUCT_TYPES:
        qty_shed = state.shed.get(item, 0)
        if qty_shed > 0:
            orders.append(["SELL", item, qty_shed])

    if state.hires_today < 3 and money >= 20:
        orders.append(["HIRE"])

    if step == 0:
        orders.append(["BUY_SEED", "CARROT", 10])
        orders.append(["BUY_SEED", "WHEAT", 10])
        orders.append(["BUY_SEED", "STRAWBERRY", 6])
        orders.append(["BUY_SEED", "MELON", 4])
    elif day <= 25 and money >= 200:
        if seeds.get("CARROT", 0) <= 2:
            orders.append(["BUY_SEED", "CARROT", 6])
        if seeds.get("WHEAT", 0) <= 2:
            orders.append(["BUY_SEED", "WHEAT", 6])

    # Column logic
    def col_logic(pos, col_x):
        ux, uy = pos
        col_tiles = [(col_x, y) for y in range(5)]
        for tx, ty in col_tiles:
            t = state.get_tile(tx, ty)
            if isinstance(t, dict) and t.get("kind") == "PLANT":
                crop = t.get("crop", "CARROT")
                max_age = CROP_MATURITY_DAYS.get(crop, 3)
                age = day - t.get("planted_day", 0)
                if t.get("yield_units", 0) > 0 or age >= max_age:
                    if (ux, uy) == (tx, ty):
                        return ["HARVEST"]
                    return get_step((ux, uy), (tx, ty))

        for tx, ty in col_tiles:
            t = state.get_tile(tx, ty)
            if isinstance(t, dict) and t.get("kind") == "PLANT":
                if not t.get("watered_today", False):
                    if (ux, uy) == (tx, ty):
                        return ["WATER"]
                    return get_step((ux, uy), (tx, ty))

        curr = state.get_tile(ux, uy)
        if isinstance(curr, dict) and curr.get("kind") == "WEED":
            return ["DIG"]

        if (ux, uy) in col_tiles and curr is None:
            for c in ["CARROT", "WHEAT", "STRAWBERRY", "MELON"]:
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

    farmer_act = col_logic(state.farmer_pos, 0)
    hand_acts = [col_logic(h_pos, idx + 1) for idx, h_pos in enumerate(state.hands_pos)]

    return {"farmer": farmer_act, "hands": hand_acts, "market": orders[:10]}


# Agent v14 (Compact Cluster Engine) from main.py
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from main import agent as agent_v14


def run_head_to_head():
    print("=" * 65)
    print("MATCH BATTLE: AGENT V11 (Column-Strip) VS AGENT V14 (Compact Cluster)")
    print("=" * 65)

    env = make("kaggriculture", configuration={"episodeSteps": 720, "startingMoney": 3000}, debug=True)
    env.run([agent_v11, agent_v14])

    state_final = env.steps[-1]
    r0 = state_final[0]["reward"]
    r1 = state_final[1]["reward"]

    obs_final = state_final[0]["observation"]
    money0 = obs_final["farms"][0].get("money", 0)
    money1 = obs_final["farms"][1].get("money", 0)

    print(f"\nBATTLE RESULTS:")
    print(f"  * Player 0 (Agent v11 - Column-Strip  ): ${money0:10.1f} Coins")
    print(f"  * Player 1 (Agent v14 - Compact Cluster): ${money1:10.1f} Coins")
    print("-" * 65)

    if money0 > money1:
        print(f"WINNER: Agent v11 (Column-Strip Engine) by +${money0 - money1:.1f} Coins!")
    elif money1 > money0:
        print(f"WINNER: Agent v14 (Compact Cluster Engine) by +${money1 - money0:.1f} Coins!")
    else:
        print("MATCH DRAW!")
    print("=" * 65)

    os.makedirs("replays", exist_ok=True)
    with open("replays/battle_v11_vs_v14.json", "w") as f:
        json.dump(env.toJSON(), f)

if __name__ == "__main__":
    run_head_to_head()
