"""Adapt your Lab 6 A* planner to include time and waiting."""

from __future__ import annotations

from heapq import heappop, heappush
from itertools import count
from typing import TYPE_CHECKING

from exercises.supplied.constraints import (
    EdgeConstraint,
    VertexConstraint,
    checked_timed_constraints,
)
from exercises.supplied.grid import Cell, checked_grid, require_cell

if TYPE_CHECKING:
    from nav2_msgs.msg import Costmap


def space_time_a_star(
    *,
    nav2_cost_map: Costmap,
    start_point: Cell,
    goal_point: Cell,
    vertex_constraints: tuple[VertexConstraint, ...] = (),
    edge_constraints: tuple[EdgeConstraint, ...] = (),
) -> list[Cell]:
    """Adapt your Lab 6 A* to plan a route for one robot that can move or wait.

    Imagine a corridor A -- B -- C. Your robot starts at A at step 0.
    Another robot will occupy B at step 1, so [A, B, C] would cause a
    collision. A valid route is [A, A, B, C]. Your robot waits at A for
    one step, enters B at step 2 and reaches C at step 3.

    In Lab 6 you kept the best cost for each cell. That would discard the
    wait at A. Here, (A, 0) and (A, 1) are different search states because
    moving to B is legal on the second visit.

    CBS gives you the constraints for this robot. A vertex constraint
    forbids occupying a cell at a given step, as with B at step 1 above.
    An edge constraint forbids a particular move at its arrival step.
    For example, blocking B to A at step 2 still allows A to B at step 2.
    Blocking A to A at a step forbids waiting there on that step.

    Find the route with the fewest steps. Moving one cell, even diagonally,
    takes one step. Waiting also takes one step. Between equally short
    routes, choose the one with the lowest total cell cost. Start the sum
    at zero. After each move or wait, add the cost of the cell the robot
    now occupies. Return [] if there is no valid route.
    """
    grid = checked_grid(nav2_cost_map)
    require_cell(start_point)
    require_cell(goal_point)
    vertices, edges = checked_timed_constraints(
        grid, vertex_constraints, edge_constraints
    )
    if not grid.passable(start_point) or not grid.passable(goal_point):
        return []
    if VertexConstraint(start_point, 0) in vertices:
        return []

    last_constraint = max((rule.step for rule in (*vertices, *edges)), default=0)
    # Beyond the last constraint, a shortest route visits each free cell at most once.
    horizon = last_constraint + grid.free_count - 1

    # The arrival move is checked separately. Every subsequent goal wait must be legal.
    last_goal_restriction = max(
        max((v.step for v in vertices if v.cell == goal_point), default=0),
        max((e.step for e in edges if e.source == e.target == goal_point), default=0),
    )

    start = (start_point, 0)
    best_cost = {start: 0}
    parent: dict[tuple[Cell, int], tuple[Cell, int]] = {}
    order = count()
    frontier = [(grid.step_distance(start_point, goal_point), 0, next(order), start)]

    while frontier:
        _, cost, _, state = heappop(frontier)
        if cost != best_cost[state]:
            continue
        cell, step = state
        if cell == goal_point and step >= last_goal_restriction:
            route = [cell]
            while state != start:
                state = parent[state]
                route.append(state[0])
            return route[::-1]
        if step == horizon:
            continue

        arrival = step + 1
        for dest in [*grid.neighbours(cell), cell]:
            if VertexConstraint(dest, arrival) in vertices:
                continue
            if EdgeConstraint(cell, dest, arrival) in edges:
                continue
            successor = (dest, arrival)
            new_cost = cost + grid.cost(dest)
            if new_cost >= best_cost.get(successor, float("inf")):
                continue
            best_cost[successor] = new_cost
            parent[successor] = state
            estimated_steps = arrival + grid.step_distance(dest, goal_point)
            heappush(frontier, (estimated_steps, new_cost, next(order), successor))

    return []
