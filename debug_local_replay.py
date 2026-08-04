"""
Inspect end game steps of Agent v12.
"""
import json

with open("replays/local_match_vs_starter.json", "r") as f:
    data = json.load(f)

steps = data['steps']
for i in range(0, len(steps), 48):
    p0 = steps[i][0]
    obs = p0.get("observation", {})
    farms = obs.get("farms", [{}, {}])
    p0_farm = farms[0] if len(farms) > 0 else {}
    action = p0.get("action", {})
    market_orders = action.get("market", [])
    print(f"Step {i:3d} (Day {i//24:2d}): Money=${p0_farm.get('money', 0):7.1f}, Farmer={p0_farm.get('farmer')}, Hands={len(p0_farm.get('hands', []))}, Market={market_orders}")

p0_last = steps[-1][0]
obs_last = p0_last.get("observation", {})
farms_last = obs_last.get("farms", [{}, {}])
shed = obs_last.get("private", {}).get("shed", {})
print(f"\nFinal Shed Contents at Day 30: {shed}")
