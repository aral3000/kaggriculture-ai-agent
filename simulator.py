"""
Local Tournament Simulator and Evaluator for Kaggriculture Agents.
Runs matches between our agent and built-in baselines (random, pass, starter).
"""
import sys
import os
import json
from typing import Dict, Any

try:
    from kaggle_environments import make
except ImportError:
    print("Error: kaggle-environments package is not installed.")
    print("Run: pip install -U kaggle-environments")
    sys.exit(1)

from main import agent as my_agent


def run_match(opponent: str = "random", steps: int = 720, debug: bool = False) -> Dict[str, Any]:
    """Runs a single episode between my_agent and an opponent."""
    env = make("kaggriculture", configuration={"episodeSteps": steps}, debug=debug)
    
    # Run episode
    env.run([my_agent, opponent])
    
    # Extract results
    last_step = env.steps[-1]
    player0_reward = last_step[0].get("reward", 0.0)
    player1_reward = last_step[1].get("reward", 0.0)
    
    status0 = last_step[0].get("status", "DONE")
    status1 = last_step[1].get("status", "DONE")
    
    winner = "Player 0 (Our Agent)" if player0_reward > player1_reward else ("Player 1 (" + opponent + ")" if player1_reward > player0_reward else "Tie")
    
    print("=" * 60)
    print(f"Match Result vs {opponent.upper()} ({steps} steps):")
    print(f"Our Agent Reward: {player0_reward} (Status: {status0})")
    print(f"Opponent  Reward: {player1_reward} (Status: {status1})")
    print(f"Winner: {winner}")
    print("=" * 60)

    # Save replay JSON
    os.makedirs("replays", exist_ok=True)
    replay_path = f"replays/match_vs_{opponent}.json"
    with open(replay_path, "w") as f:
        json.dump(env.toJSON(), f)
    print(f"Replay saved to: {replay_path}")

    return {
        "our_reward": player0_reward,
        "opp_reward": player1_reward,
        "winner": winner
    }


if __name__ == "__main__":
    print("Starting Kaggriculture Local Simulation Test...")
    opponent_name = sys.argv[1] if len(sys.argv) > 1 else "random"
    num_steps = int(sys.argv[2]) if len(sys.argv) > 2 else 720
    run_match(opponent=opponent_name, steps=num_steps, debug=True)
