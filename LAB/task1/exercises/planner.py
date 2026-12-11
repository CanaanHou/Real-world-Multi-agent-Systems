"""Your A* planner for the Nav2 global costmap."""

from __future__ import annotations

import heapq
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from nav2_msgs.msg import Costmap


def a_star_impl(
    *,
    nav2_cost_map: Costmap,
    start_point: tuple[int, int],
    goal_point: tuple[int, int],
) -> list[tuple[int, int]]:
    """Find a route across Nav2's current global costmap.

    Inputs:
        ``nav2_cost_map`` is the live costmap, not the saved house PGM.
        ``start_point`` and ``goal_point`` are (column, row) cell indices.
        The adapter validates the map and endpoints before calling A*.
        Assume a well-formed map and in-bounds, traversable endpoints.

    Grid layout:
        ``metadata.size_x`` and ``metadata.size_y`` give its width and height.
        ``data[row * metadata.size_x + column]`` gives one cell's cost.
        Keep both indices within the grid.

    Costs:
        0 is free; 1–252 increase nearer obstacles. Nav2 uses 253 for the
        inflated obstacle boundary, 254 for an obstacle and 255 for unknown
        space. Do not enter cells with costs 253–255.
        Minimise steps first, then the sum of entered-cell costs
        (excluding the start cell) among equally short routes.

    Return:
        Four-connected (column, row) cells, including start and goal.
        Diagonal movement is outside the core assessed implementation.
        Return [] if no route exists; [start_point] if start equals goal.
    """
    width = nav2_cost_map.metadata.size_x
    height = nav2_cost_map.metadata.size_y
    data = nav2_cost_map.data

    if start_point == goal_point:
        return [start_point]

    # Manhattan distance
    def heuristic(point):
        return (
            abs(point[0] - goal_point[0])
            + abs(point[1] - goal_point[1])
        )

    # Four-connected neighbours
    directions = [(1, 0), (-1, 0), (0, 1), (0, -1)]

    # Priority: (steps + heuristic, accumulated cost, steps, point)
    pq = [(heuristic(start_point), 0, 0, start_point)]

    # Best (steps, accumulated cost) for each cell
    best = {start_point: (0, 0)}

    # Predecessors for path reconstruction
    parent = {}

    while pq:
        f, cost, steps, current = heapq.heappop(pq)

        # Ignore outdated entries
        if (steps, cost) != best[current]:
            continue

        if current == goal_point:
            path = []
            while current in parent:
                path.append(current)
                current = parent[current]

            path.append(start_point)
            path.reverse()
            return path

        x, y = current

        for dx, dy in directions:
            nx, ny = x + dx, y + dy

            # Check map boundaries
            if not (0 <= nx < width and 0 <= ny < height):
                continue

            cell_cost = data[ny * width + nx]

            # 253, 254, 255 are blocked
            if cell_cost >= 253:
                continue

            neighbour = (nx, ny)
            new_steps = steps + 1
            new_cost = cost + cell_cost
            new_best = (new_steps, new_cost)

            # Minimise steps first, then accumulated cost
            if neighbour not in best or new_best < best[neighbour]:
                best[neighbour] = new_best
                parent[neighbour] = current

                priority = new_steps + heuristic(neighbour)

                heapq.heappush(
                    pq,
                    (priority, new_cost, new_steps, neighbour)
                )

    # No valid route exists
    return []
