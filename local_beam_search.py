"""Local Beam Search (tìm kiếm chùm cục bộ) - chép nguyên văn từng cell của notebook 24110080_BTTL_Buoi11_LocalBeamSearch.ipynb.

Bắt đầu từ k trạng thái ngẫu nhiên; mỗi vòng gom mọi successor (bỏ trùng) rồi giữ k trạng thái có VALUE lớn nhất,
lưu trạng thái cha để in đường đi; trả về (trạng thái goal hoặc None, đường đi).
Chạy thử giống notebook:  python local_beam_search.py
Bản chạy từng bước + highlight dòng code cho app nằm trong stepper.py.
"""


# ============================== Cell 0 ==============================
# class khởi tạo Problem
class Problem:
  def __init__(self, goal_condition, actions, result, value, random_state):
      self.goal_condition = goal_condition
      self.actions = actions
      self.result = result
      # VALUE(state): giá trị của trạng thái, càng lớn càng tốt
      self.value = value
      # hàm sinh ngẫu nhiên một trạng thái
      self.random_state = random_state


# ============================== Cell 1 ==============================
# hàm check trạng thái hiện tại có phải là goal hay không
def is_goal(problem, state):
    if callable(problem.goal_condition):
        return problem.goal_condition(state)
    return state == problem.goal_condition


# ============================== Cell 2 ==============================
# hàm trả về danh sách các trạng thái kề (successor) của một trạng thái
def successors(problem, state):
    result = []
    for action in problem.actions(state):
        result.append(problem.result(state, action))
    return result


# ============================== Cell 3 ==============================
# hàm trả về đường đi từ trạng thái ban đầu tới state
def trace(parent, state):
    path = []
    while state is not None:
        path.append(state)
        state = parent[state]
    path.reverse()
    return path


# ============================== Cell 4 ==============================
# hàm thuật toán Local Beam Search
# trả về trạng thái goal (None nếu thất bại) và đường đi từ trạng thái ngẫu nhiên ban đầu tới goal
import random

def LOCAL_BEAM_SEARCH(problem, k, max_iterations = 1000):
    # k trạng thái sinh ngẫu nhiên
    states = [problem.random_state() for _ in range(k)]
    parent = {s: None for s in states}  # lưu trạng thái cha để in đường đi

    for iteration in range(max_iterations):
        print(f"Iteration {iteration}: VALUE = {[problem.value(s) for s in states]}")

        # nếu có trạng thái là goal thì trả về
        for s in states:
            if is_goal(problem, s):
                return s, trace(parent, s)

        # tất cả successor của tất cả trạng thái (bỏ trùng)
        all_successors = []
        for s in states:
            for child in successors(problem, s):
                if child not in all_successors:
                    all_successors.append(child)
                    if child not in parent:
                        parent[child] = s

        if len(all_successors) == 0:
            return None, None

        # chọn k trạng thái tốt nhất (VALUE lớn nhất)
        all_successors.sort(key=problem.value, reverse=True)
        states = all_successors[:k]

    return None, None


# ============================== Cell 5 ==============================
# hàm khởi tạo action game 8-puzzle
def actions_puzzle(state):
    r, c = 0, 0
    for i in range(3):
      for j in range(3):
        if state[i][j] == 0:
          r, c = i, j

    moves = []
    if r > 0: moves.append("Up")
    if r < 2: moves.append("Down")
    if c > 0: moves.append("Left")
    if c < 2: moves.append("Right")
    return moves

# hàm khởi tạo result 8-puzzle
def result_puzzle(state, action):
    if action == "Up":
        dr = -1
        dc = 0
    elif action == "Down":
        dr = 1
        dc = 0
    elif action == "Left":
        dr = 0
        dc = -1
    else:
        dr = 0
        dc = 1

    r, c = 0, 0
    for i in range(3):
        for j in range(3):
            if state[i][j] == 0:
                r, c = i, j

    board = []
    for row in state:
        new_row = []
        for cell in row:
            new_row.append(cell)
        board.append(new_row)

    board[r][c], board[r + dr][c + dc] = board[r + dr][c + dc], board[r][c]
    return tuple(tuple(row) for row in board)

# hàm heuristic 8-puzzle: tổng khoảng cách Manhattan của các ô (không tính ô trống)
GOAL_PUZZLE = ((1, 2, 3), (4, 5, 6), (7, 8, 0))

def heuristic_puzzle(state):
    goal_pos = {}
    for i in range(3):
        for j in range(3):
            goal_pos[GOAL_PUZZLE[i][j]] = (i, j)

    h = 0
    for i in range(3):
        for j in range(3):
            tile = state[i][j]
            if tile != 0:
                gi, gj = goal_pos[tile]
                h += abs(i - gi) + abs(j - gj)
    return h

# hàm VALUE 8-puzzle: càng lớn càng tốt, goal có VALUE = 0
def value_puzzle(state):
    return -heuristic_puzzle(state)

# hàm kiểm tra 8-puzzle có giải được không (số nghịch thế chẵn)
def is_solvable(state):
    tiles = [x for row in state for x in row if x != 0]
    inversions = 0
    for i in range(len(tiles)):
        for j in range(i + 1, len(tiles)):
            if tiles[i] > tiles[j]:
                inversions += 1
    return inversions % 2 == 0

# hàm sinh ngẫu nhiên một trạng thái 8-puzzle giải được
def random_state_puzzle():
    while True:
        tiles = list(range(9))
        random.shuffle(tiles)
        state = (tuple(tiles[0:3]), tuple(tiles[3:6]), tuple(tiles[6:9]))
        if is_solvable(state):
            return state


# ============================== Cell 6 ==============================
# 8-puzzle

def print_state(state):
    for row in state:
        print("[" + " ".join(map(str, row)) + "]")
    print()

if __name__ == "__main__":
    goal = ((1, 2, 3), (4, 5, 6), (7, 8, 0))
    problem = Problem(goal, actions_puzzle, result_puzzle, value_puzzle, random_state_puzzle)

    random.seed(24110080)  # cố định seed để mỗi lần chạy ra cùng kết quả
    state, path = LOCAL_BEAM_SEARCH(problem, k = 10)
    print()
    if state is None:
        print("No solution")
    else:
        for i, s in enumerate(path):
            print(f"Step {i}: VALUE = {value_puzzle(s)}")
            print_state(s)
        print("Reached goal")


# ============================== Cell 7 ==============================
# hàm khởi tạo action cho vacuum robot
def actions_vacuum(state):
    loc, _ = state
    moves = ["Suck"]
    if loc == "A":
        moves.append("Right")
    elif loc == "B":
        moves.append("Left")
    return moves

# hàm khởi tạo result cho vacuum robot
def result_vacuum(state, action):
    loc, (r0, r1) = state

    if action == "Left":
        return ("A", (r0, r1))
    elif action == "Right":
        return ("B", (r0, r1))
    elif action == "Suck":
        if loc == "A":
            return ("A", ("Clean", r1))
        else:
            return ("B", (r0, "Clean"))

    return state

# hàm heuristic vacuum robot: số phòng còn bẩn, cộng thêm 1 nếu robot còn phải di chuyển
# sang phòng khác để hút (nếu chỉ đếm phòng bẩn thì robot đứng yên sau lần Suck đầu tiên)
def heuristic_vacuum(state):
    loc, (rA, rB) = state
    h = [rA, rB].count("Dirty")
    if (loc == "A" and rB == "Dirty") or (loc == "B" and rA == "Dirty"):
        h += 1
    return h

# hàm VALUE vacuum robot: càng lớn càng tốt, goal có VALUE = 0
def value_vacuum(state):
    return -heuristic_vacuum(state)

# hàm sinh ngẫu nhiên một trạng thái vacuum robot
def random_state_vacuum():
    loc = random.choice(["A", "B"])
    rA = random.choice(["Dirty", "Clean"])
    rB = random.choice(["Dirty", "Clean"])
    return (loc, (rA, rB))


# ============================== Cell 8 ==============================
def print_state(state):
    loc, (rA, rB) = state
    print(f"Current position: Room {loc} | Room A: {rA} | Room B: {rB}")
    print()

if __name__ == "__main__":
    goal = lambda s: s[1] == ("Clean", "Clean")
    problem = Problem(goal, actions_vacuum, result_vacuum, value_vacuum, random_state_vacuum)

    random.seed(24110080)  # cố định seed để mỗi lần chạy ra cùng kết quả
    state, path = LOCAL_BEAM_SEARCH(problem, k = 2)
    print()
    if state is None:
        print("No solution")
    else:
        for i, s in enumerate(path):
            print(f"Step {i}: VALUE = {value_vacuum(s)}")
            print_state(s)
        print("Reached goal")
