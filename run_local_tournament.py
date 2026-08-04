"""
Local Tournament & Benchmark Harness for Kaggriculture.
Runs full 720-step matches locally against Kaggle baseline agents or self-play,
printing detailed stats: Final Coins, Land Fill Rate, Weed Count, and Total Harvests.
"""
import os
import sys
import json
from kaggle_environments import make

# Ensure agent package is in path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from main import agent as my_agent


def run_local_match(opponent_name: str = "starter", steps: int = 720):
    print("=" * 65)
    print(f"RUNNING LOCAL BENCHMARK MATCH: Agent v11 vs '{opponent_name.upper()}' ({steps} steps)")
    print("=" * 65)

    env = make("kaggriculture", configuration={"episodeSteps": steps, "startingMoney": 3000}, debug=True)

    opp_agent = "starter" if opponent_name == "starter" else ("random" if opponent_name == "random" else "pass")
    
    # Run environment match
    env.run([my_agent, opp_agent])

    state_final = env.steps[-1]
    reward_p0 = state_final[0]["reward"]
    reward_p1 = state_final[1]["reward"]
    status_p0 = state_final[0]["status"]
    status_p1 = state_final[1]["status"]

    obs_final = state_final[0]["observation"]
    farm0 = obs_final.get("farms", [{}, {}])[0]
    farm1 = obs_final.get("farms", [{}, {}])[1]

    money0 = farm0.get("money", 0)
    money1 = farm1.get("money", 0)
    quads0 = farm0.get("unlocked_quadrants", [])
    quads1 = farm1.get("unlocked_quadrants", [])

    # Count tiles for Player 0 (Our Agent)
    planted_count = 0
    weed_count = 0
    empty_count = 0
    for row in farm0.get("tiles", []):
        for t in row:
            if isinstance(t, dict):
                if t.get("kind") == "PLANT":
                    planted_count += 1
                elif t.get("kind") == "WEED":
                    weed_count += 1
            elif t is None:
                empty_count += 1

    total_unlocked_tiles = len(quads0) * 25
    fill_rate = (planted_count / total_unlocked_tiles) * 100 if total_unlocked_tiles > 0 else 0

    print(f"\nFINAL MATCH RESULTS:")
    print(f"  * Player 0 (Agent v11): ${money0:10.1f} Coins | Status: {status_p0}")
    print(f"  * Player 1 ({opponent_name:9s}): ${money1:10.1f} Coins | Status: {status_p1}")
    print("-" * 65)
    print(f"AGENT PERFORMANCE METRICS:")
    print(f"  * Unlocked Quadrants: {quads0}")
    print(f"  * Active Planted Crops: {planted_count} tiles")
    print(f"  * Weeds (Unwatered Deaths): {weed_count} tiles (Target: 0)")
    print(f"  * Quadrant Fill Rate: {fill_rate:.1f}%")
    print("-" * 65)

    if reward_p0 > reward_p1:
        print(f"WINNER: Player 0 (Agent v11) with a margin of +${reward_p0 - reward_p1:.1f} Coins!")
    elif reward_p0 < reward_p1:
        print(f"WINNER: Player 1 ({opponent_name})")
    else:
        print("MATCH DRAW!")

    # Save replay JSON
    os.makedirs("replays", exist_ok=True)
    replay_path = f"replays/local_match_vs_{opponent_name}.json"
    with open(replay_path, "w") as f:
        json.dump(env.toJSON(), f)

    print(f"\nReplay saved to: {replay_path}")
    print("=" * 65)


if __name__ == "__main__":
    opp = sys.argv[1] if len(sys.argv) > 1 else "starter"
    num_steps = int(sys.argv[2]) if len(sys.argv) > 2 else 720
    run_local_match(opp, num_steps)
