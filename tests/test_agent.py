"""
Unit Tests for Kaggriculture Autonomous Agent.
Validates grid pathfinding, BFS traversal, non-linear pricing logic, and action planning.
"""
import unittest
import sys
import os

# Ensure repo root is in python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from agent.pathfinding import (
    manhattan_distance,
    is_adjacent,
    get_next_step,
    bfs_shortest_path
)
from agent.economy import predict_price, should_sell_now, MARKET_PARAMS
from agent.state import GameState
from agent.planner import AgentPlanner


class TestPathfinding(unittest.TestCase):
    """Test suite for grid movement and BFS algorithms."""

    def test_manhattan_distance(self):
        self.assertEqual(manhattan_distance((0, 0), (3, 4)), 7)
        self.assertEqual(manhattan_distance((2, 2), (2, 2)), 0)
        self.assertEqual(manhattan_distance((1, 5), (4, 1)), 7)

    def test_is_adjacent(self):
        self.assertTrue(is_adjacent((2, 2), (2, 3)))
        self.assertTrue(is_adjacent((2, 2), (1, 2)))
        self.assertFalse(is_adjacent((2, 2), (3, 3)))  # Diagonal is not adjacent
        self.assertFalse(is_adjacent((2, 2), (2, 4)))

    def test_get_next_step(self):
        self.assertEqual(get_next_step((0, 0), (0, 0)), "PASS")
        self.assertEqual(get_next_step((2, 2), (5, 2)), "EAST")
        self.assertEqual(get_next_step((5, 2), (2, 2)), "WEST")
        self.assertEqual(get_next_step((2, 2), (2, 5)), "SOUTH")
        self.assertEqual(get_next_step((2, 5), (2, 2)), "NORTH")

    def test_bfs_shortest_path_simple(self):
        start = (0, 0)
        target = (0, 3)
        path = bfs_shortest_path(start, target)
        self.assertEqual(path, [(0, 0), (0, 1), (0, 2), (0, 3)])

    def test_bfs_with_obstacle_avoidance(self):
        start = (0, 0)
        target = (2, 0)
        # Block direct path at (1, 0)
        obstacles = {(1, 0)}
        path = bfs_shortest_path(start, target, obstacles=obstacles)
        self.assertTrue(len(path) > 0)
        self.assertEqual(path[0], start)
        self.assertEqual(path[-1], target)
        self.assertNotIn((1, 0), path)


class TestEconomy(unittest.TestCase):
    """Test suite for market non-linear pricing and arbitrage heuristics."""

    def test_base_price_at_equilibrium(self):
        # At inventory I0 (10000), price equals base
        wheat_base = MARKET_PARAMS["WHEAT"]["base"]
        price = predict_price("WHEAT", current_inv=10000, delta_sell=0)
        self.assertEqual(price, wheat_base)

    def test_scarcity_price_increase(self):
        # When inventory is depleted below I0, price rises
        wheat_base = MARKET_PARAMS["WHEAT"]["base"]
        price_scarce = predict_price("WHEAT", current_inv=9000, delta_sell=0)
        self.assertGreater(price_scarce, wheat_base)

    def test_surplus_price_decay(self):
        # When inventory exceeds I0, price drops
        wheat_base = MARKET_PARAMS["WHEAT"]["base"]
        price_surplus = predict_price("WHEAT", current_inv=11000, delta_sell=0)
        self.assertLess(price_surplus, wheat_base)

    def test_should_sell_now_threshold(self):
        wheat_base = MARKET_PARAMS["WHEAT"]["base"]
        self.assertTrue(should_sell_now("WHEAT", current_price=wheat_base, market_inv=10000))
        # Melon threshold test
        melon_base = MARKET_PARAMS["MELON"]["base"]
        self.assertFalse(should_sell_now("MELON", current_price=int(melon_base * 0.5), market_inv=12000))


class TestGameStateAndPlanner(unittest.TestCase):
    """Test suite for observation state parsing and action planner."""

    def setUp(self):
        self.sample_obs = {
            "player": 0,
            "day": 1,
            "hour": 5,
            "step": 29,
            "farms": [
                {
                    "money": 150.0,
                    "farmer": [1, 1],
                    "hands": [],
                    "unlocked_quadrants": ["NW"],
                    "tiles": [[{"kind": "EMPTY"} for _ in range(10)] for _ in range(10)]
                },
                {
                    "money": 100.0,
                    "farmer": [0, 0],
                    "hands": [],
                    "tiles": [[{"kind": "EMPTY"} for _ in range(10)] for _ in range(10)]
                }
            ],
            "market": {
                "inventory": {"WHEAT": 10000, "CARROT": 10000},
                "prices": {"WHEAT": 25, "CARROT": 35}
            },
            "town": {"unlocked_shops": ["BAKERY"]},
            "private": {
                "shed": {"WHEAT": 10},
                "seeds": {"WHEAT": 5},
                "inventories": [{}]
            }
        }

    def test_state_parsing(self):
        state = GameState(self.sample_obs)
        self.assertEqual(state.player_id, 0)
        self.assertEqual(state.money, 150.0)
        self.assertEqual(state.farmer_pos, (1, 1))
        self.assertEqual(state.shed.get("WHEAT"), 10)
        self.assertEqual(state.total_shed_count(), 10)

    def test_planner_generates_valid_actions(self):
        state = GameState(self.sample_obs)
        planner = AgentPlanner(state)
        turn_plan = planner.plan_turn()

        self.assertIn("farmer", turn_plan)
        self.assertIn("hands", turn_plan)
        self.assertIn("market", turn_plan)
        self.assertIsInstance(turn_plan["market"], list)


if __name__ == "__main__":
    unittest.main()
