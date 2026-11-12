"""
Pathfinding and Grid Movement Utilities for Kaggriculture Simulation Agent.
Implements Manhattan distance heuristics, orthogonal directional stepping,
and Breadth-First Search (BFS) pathfinding with obstacle avoidance.
"""
from typing import Tuple, List, Optional, Set
from collections import deque

# Direction mapping from delta (dx, dy) to game command string
DIRECTIONS = {
    (0, -1): "NORTH",
    (0, 1): "SOUTH",
    (1, 0): "EAST",
    (-1, 0): "WEST"
}

REVERSE_DIRECTIONS = {v: k for k, v in DIRECTIONS.items()}


def manhattan_distance(p1: Tuple[int, int], p2: Tuple[int, int]) -> int:
    """Calculates Manhattan (L1) distance between two grid points."""
    return abs(p1[0] - p2[0]) + abs(p1[1] - p2[1])


def is_adjacent(p1: Tuple[int, int], p2: Tuple[int, int]) -> bool:
    """Checks if two points are orthogonally adjacent on the grid."""
    return manhattan_distance(p1, p2) == 1


def get_next_step(start: Tuple[int, int], target: Tuple[int, int], grid_size: int = 10) -> str:
    """
    Returns the next movement direction (NORTH, SOUTH, EAST, WEST, or PASS)
    from start towards target on a 2D grid using greedy Manhattan heuristic.
    """
    if start == target:
        return "PASS"

    sx, sy = start
    tx, ty = target

    dx = tx - sx
    dy = ty - sy

    candidates: List[Tuple[int, int]] = []
    if dx > 0:
        candidates.append((1, 0))
    elif dx < 0:
        candidates.append((-1, 0))

    if dy > 0:
        candidates.append((0, 1))
    elif dy < 0:
        candidates.append((0, -1))

    # Pick first candidate within grid boundary
    for step_x, step_y in candidates:
        nx, ny = sx + step_x, sy + step_y
        if 0 <= nx < grid_size and 0 <= ny < grid_size:
            return DIRECTIONS[(step_x, step_y)]

    return "PASS"


def bfs_shortest_path(
    start: Tuple[int, int],
    target: Tuple[int, int],
    obstacles: Optional[Set[Tuple[int, int]]] = None,
    grid_size: int = 10
) -> List[Tuple[int, int]]:
    """
    Computes shortest path between start and target on a 2D grid avoiding obstacles
    using Breadth-First Search (BFS).
    
    Args:
        start: (x, y) starting coordinate.
        target: (x, y) target coordinate.
        obstacles: Set of (x, y) coordinates that cannot be traversed.
        grid_size: Dimension of the square grid (default 10x10).
        
    Returns:
        List of coordinates from start to target inclusive, or empty list if unreachable.
    """
    if start == target:
        return [start]

    if obstacles is None:
        obstacles = set()

    queue: deque = deque([(start, [start])])
    visited: Set[Tuple[int, int]] = {start}

    while queue:
        (cx, cy), path = queue.popleft()

        for (dx, dy) in [(0, -1), (0, 1), (1, 0), (-1, 0)]:
            nx, ny = cx + dx, cy + dy
            next_pos = (nx, ny)

            if 0 <= nx < grid_size and 0 <= ny < grid_size:
                if next_pos not in visited and next_pos not in obstacles:
                    if next_pos == target:
                        return path + [next_pos]
                    visited.add(next_pos)
                    queue.append((next_pos, path + [next_pos]))

    return []
