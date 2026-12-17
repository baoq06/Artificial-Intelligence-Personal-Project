"""Khởi tạo các bài toán cho app: 8-puzzle và Vacuum robot.

Problem, actions, result, step_cost và heuristic lấy từ astar.py (notebook Buoi8 A*) - bản đầy đủ nhất
(Problem có thêm step_cost và heuristic; actions / result giống hệt các buổi trước). Hàm VALUE (Hill Climbing,
Simulated Annealing) lấy từ hill_climbing.py (notebook Buoi10). File này chỉ thêm phần riêng của app: trạng thái
mặc định, hàm tạo Problem, heuristic / VALUE theo goal đang chọn, xáo trộn ngẫu nhiên và kiểm tra đầu vào.
"""
import random

from astar import (GOAL_PUZZLE, Problem, actions_puzzle, actions_vacuum, heuristic_puzzle, heuristic_vacuum,
                   result_puzzle, result_vacuum, step_cost_puzzle, step_cost_vacuum)
from hill_climbing import value_puzzle, value_vacuum
from local_beam_search import random_state_puzzle, random_state_vacuum

PUZZLE_INIT = ((1, 2, 3), (4, 0, 6), (7, 5, 8))
PUZZLE_GOAL = ((1, 2, 3), (4, 5, 6), (7, 8, 0))
VACUUM_INIT = ("A", ("Dirty", "Dirty"))
VACUUM_GOAL_ROOMS = ("Clean", "Clean")


# ------------------------------------------------------------------ 8-puzzle
def heuristic_puzzle_for(goal):
    """h(n) của 8-puzzle: tổng khoảng cách Manhattan của các ô tới vị trí trong `goal`.

    Notebook tính với GOAL_PUZZLE cố định; app cho đổi goal nên tính theo goal đang chọn
    (goal mặc định -> dùng đúng heuristic_puzzle của notebook)."""
    if goal == GOAL_PUZZLE:
        return heuristic_puzzle
    goal_pos = {goal[i][j]: (i, j) for i in range(3) for j in range(3)}

    def heuristic(state):
        h = 0
        for i in range(3):
            for j in range(3):
                tile = state[i][j]
                if tile != 0:
                    gi, gj = goal_pos[tile]
                    h += abs(i - gi) + abs(j - gj)
        return h
    return heuristic


def value_puzzle_for(goal):
    """VALUE của 8-puzzle (Buoi10): -Manhattan tới goal, càng lớn càng tốt, goal có VALUE = 0.
    Goal mặc định -> dùng đúng value_puzzle của notebook."""
    if goal == GOAL_PUZZLE:
        return value_puzzle
    h = heuristic_puzzle_for(goal)
    return lambda state: -h(state)


def make_puzzle_problem(initial, goal):
    """Giống notebook: Problem(initial, goal, actions_puzzle, result_puzzle, step_cost_puzzle, heuristic_puzzle).
    Thêm problem.value = VALUE (dùng cho Hill Climbing / Simulated Annealing)."""
    problem = Problem(initial, goal, actions_puzzle, result_puzzle, step_cost_puzzle, heuristic_puzzle_for(goal))
    problem.value = value_puzzle_for(goal)
    problem.random_state = random_state_puzzle_for(goal)
    return problem


def random_state_puzzle_for(goal):
    """Sinh ngẫu nhiên 1 trạng thái 8-puzzle giải được (Local Beam Search, Buoi11).
    Goal mặc định -> dùng đúng random_state_puzzle của notebook; goal khác thì cùng cách xáo trộn
    nhưng kiểm tra giải được theo goal đang chọn."""
    if goal == GOAL_PUZZLE:
        return random_state_puzzle

    def random_state():
        while True:
            tiles = list(range(9))
            random.shuffle(tiles)
            state = (tuple(tiles[0:3]), tuple(tiles[3:6]), tuple(tiles[6:9]))
            if puzzle_solvable(state, goal):
                return state
    return random_state


def _inversions(state):
    flat = [v for row in state for v in row if v != 0]
    return sum(1 for i in range(len(flat)) for j in range(i + 1, len(flat)) if flat[i] > flat[j])


def puzzle_solvable(initial, goal):
    return _inversions(initial) % 2 == _inversions(goal) % 2


def random_puzzle(goal, moves=14):
    """Xáo trộn từ goal bằng các nước đi hợp lệ => chắc chắn giải được."""
    state, prev = goal, None
    opposite = {"Up": "Down", "Down": "Up", "Left": "Right", "Right": "Left"}
    for _ in range(moves):
        acts = [a for a in actions_puzzle(state) if a != opposite.get(prev)]
        prev = random.choice(acts)
        state = result_puzzle(state, prev)
    if state == goal:
        return random_puzzle(goal, moves)
    return state


# ------------------------------------------------------------------ Vacuum robot
def heuristic_vacuum_for(goal_rooms):
    """h(n) của Vacuum: số phòng còn bẩn mà goal muốn sạch (mỗi phòng cần ít nhất 1 lần Suck).

    goal mặc định (cả 2 phòng sạch) -> dùng đúng heuristic_vacuum của notebook."""
    if tuple(goal_rooms) == ("Clean", "Clean"):
        return heuristic_vacuum
    want_clean = [g == "Clean" for g in goal_rooms]
    return lambda state: sum(1 for r, w in zip(state[1], want_clean) if w and r == "Dirty")


def value_vacuum_for(goal_rooms):
    """VALUE của Vacuum (Buoi10): -(số phòng còn bẩn + 1 nếu robot còn phải sang phòng kia để hút).
    Goal mặc định (cả 2 phòng sạch) -> dùng đúng value_vacuum của notebook."""
    if tuple(goal_rooms) == ("Clean", "Clean"):
        return value_vacuum
    want_clean = [g == "Clean" for g in goal_rooms]

    def value(state):
        loc, rooms = state
        need = [w and r == "Dirty" for r, w in zip(rooms, want_clean)]
        h = sum(need)
        if need["BA".index(loc)]:          # phòng còn lại (không phải phòng robot đang đứng) cần hút
            h += 1
        return -h
    return value


def make_vacuum_problem(initial, goal_rooms):
    """Giống notebook: goal = lambda s: s[1] == ("Clean", "Clean").
    Thêm problem.value = VALUE (dùng cho Hill Climbing / Simulated Annealing)."""
    goal = lambda s: s[1] == goal_rooms
    problem = Problem(initial, goal, actions_vacuum, result_vacuum, step_cost_vacuum, heuristic_vacuum_for(goal_rooms))
    problem.value = value_vacuum_for(goal_rooms)
    problem.random_state = random_state_vacuum
    return problem


def vacuum_reachable(initial, goal_rooms):
    """Vacuum chỉ có thể làm sạch phòng, không làm bẩn lại."""
    for cur, want in zip(initial[1], goal_rooms):
        if cur == "Clean" and want == "Dirty":
            return False
    return True
