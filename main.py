"""
Main Entrypoint for Kaggle Kaggriculture Competition Submission.
"""
import sys
import os

# Add local directory to path for subpackage imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from agent.state import GameState
from agent.planner import AgentPlanner


def agent(obs, config=None):
    """
    Main agent function called by kaggle-environments engine each turn.
    """
    try:
        state = GameState(obs)
        planner = AgentPlanner(state)
        return planner.plan_turn()
    except Exception as e:
        # Safe fallback in case of unexpected state to prevent timeout/error
        return {
            "farmer": ["PASS"],
            "hands": [],
            "market": []
        }
