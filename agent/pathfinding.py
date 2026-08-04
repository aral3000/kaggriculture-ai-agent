"""
Pathfinding and Grid Movement Utilities for Kaggriculture.
"""
from typing import Tuple, List, Optional
from collections import deque

# Directions maps delta (dx, dy) to command string
DIRECTIONS = {
    (0, -1): "NORTH",
    (0, 1): "SOUTH",
    (1, 0): "EAST",
    (-1, 0): "WEST"
}


def manhattan_distance(p1: Tuple[int, int], p2: Tuple[int, int]) -> int:
    """Calculates Manhattan distance between two points."""
    return abs(p1[0] - p2[0]) + abs(p1[1] - p2[1])


def is_adjacent(p1: Tuple[int, int], p2: Tuple[int, int]) -> bool:
    """Checks if two points are orthogonally adjacent."""
    return manhattan_distance(p1, p2) == 1


def get_next_step(start: Tuple[int, int], target: Tuple[int, int], grid_size: int = 10) -> str:
    """
    Returns the next movement direction (NORTH, SOUTH, EAST, WEST, or PASS)
    from start towards target on a 2D grid.
    """
    if start == target:
        return "PASS"

    sx, sy = start
    tx, ty = target

    # Prefer move along axis with largest distance
    dx = tx - sx
    dy = ty - sy

    candidates = []
    if dx > 0:
        candidates.append((1, 0))
    elif dx < 0:
        candidates.append((-1, 0))

    if dy > 0:
        candidates.append((0, 1))
    elif dy < 0:
        candidates.append((0, -1))

    # Pick first valid candidate within grid bounds
    for step_x, step_y in candidates:
        nx, ny = sx + step_x, sy + step_y
        if 0 <= nx < grid_size and 0 <= ny < grid_size:
            return DIRECTIONS[(step_x, step_y)]

    return "PASS"
