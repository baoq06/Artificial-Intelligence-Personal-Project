"""Hill Climbing (leo đồi) - chép nguyên văn từng cell của notebook 24110080_BTTL_Buoi10_HillClimbing.ipynb.

Tìm kiếm cục bộ: mỗi vòng đi tới successor có VALUE lớn nhất, dừng khi không còn successor tốt hơn
(có thể kẹt ở cực đại địa phương); trả về (trạng thái dừng, các trạng thái đã đi qua).
Chạy thử giống notebook:  python hill_climbing.py
Bản chạy từng bước + highlight dòng code cho app nằm trong stepper.py.
"""


# ============================== Cell 0 ==============================
# class khởi tạo Problem
class Problem:
  def __init__(self, initial_state, goal_condition, actions, result, value):
      self.initial_state = initial_state
      self.goal_condition = goal_condition
      self.actions = actions
      self.result = result
      # VALUE(state): giá trị của trạng thái, càng lớn càng tốt
      self.value = value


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
# hàm thuật toán Hill Climbing
# trả về trạng thái dừng và các trạng thái đã đi qua (để in ra từng bước)
def HILL_CLIMBING(problem):
    current = problem.initial_state
    path = [current]

    while True:
        # successor có VALUE lớn nhất
        neighbor = max(successors(problem, current), key=problem.value)

        if problem.value(neighbor) <= problem.value(current):
            return current, path

        current = neighbor
        path.append(current)


# ============================== Cell 4 ==============================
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


# ============================== Cell 5 ==============================
# 8-puzzle

def print_state(state):
    for row in state:
        print("[" + " ".join(map(str, row)) + "]")
    print()

if __name__ == "__main__":
    initial = ((1, 2, 3), (4, 0, 6), (7, 5, 8))
    goal = ((1, 2, 3), (4, 5, 6), (7, 8, 0))
    problem = Problem(initial, goal, actions_puzzle, result_puzzle, value_puzzle)

    state, path = HILL_CLIMBING(problem)
    for i, s in enumerate(path):
        print(f"Step {i}: VALUE = {value_puzzle(s)}")
        print_state(s)

    if is_goal(problem, state):
        print("Reached goal")
    else:
        print("Stuck at local maximum (không tới được goal)")


# ============================== Cell 6 ==============================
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


# ============================== Cell 7 ==============================
def print_state(state):
    loc, (rA, rB) = state
    print(f"Current position: Room {loc} | Room A: {rA} | Room B: {rB}")
    print()

if __name__ == "__main__":
    initial = ("A", ("Dirty", "Dirty"))
    goal = lambda s: s[1] == ("Clean", "Clean")

    problem = Problem(initial, goal, actions_vacuum, result_vacuum, value_vacuum)

    state, path = HILL_CLIMBING(problem)
    for i, s in enumerate(path):
        print(f"Step {i}: VALUE = {value_vacuum(s)}")
        print_state(s)

    if is_goal(problem, state):
        print("Reached goal")
    else:
        print("Stuck at local maximum (không tới được goal)")
