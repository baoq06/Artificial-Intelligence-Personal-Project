"""RBFS (Recursive Best-First Search) - chép nguyên văn từng cell của notebook 24110080_BTTL_Buoi9.ipynb.

Đệ quy theo f(n) = g(n) + h(n): đi vào node con có f nhỏ nhất với giới hạn f_limit = min(f_limit, f nhỏ thứ hai),
khi quay lui thì cập nhật (back up) f của node con; trả về (đường đi, chi phí).
Chạy thử giống notebook:  python rbfs.py
Bản chạy từng bước + highlight dòng code cho app nằm trong stepper.py.
"""


# ============================== Cell 0 ==============================
# class khởi tạo Problem
class Problem:
  def __init__(self, initial_state, goal_condition, actions, result, step_cost = None, heuristic = None):
      self.initial_state = initial_state
      self.goal_condition = goal_condition
      self.actions = actions
      self.result = result
      # chi phí một bước đi, mặc định mỗi hành động tốn 1
      self.step_cost = step_cost or (lambda state, action: 1)
      # h(n): ước lượng chi phí từ trạng thái tới goal, mặc định bằng 0
      self.heuristic = heuristic or (lambda state: 0)


# ============================== Cell 1 ==============================
# class khởi tạo Node
class Node:
  def __init__(self, state, parent = None, action = None, path_cost = 0):
      self.state = state
      self.parent = parent
      self.action = action
      self.path_cost = path_cost  # g(n): chi phí từ start tới node
      self.f = 0                  # giá trị f của node, có thể được cập nhật (backed-up) trong RBFS


# ============================== Cell 2 ==============================
# hàm check trạng thái hiện tại có phải là goal hay không
def is_goal(problem, state):
    if callable(problem.goal_condition):
        return problem.goal_condition(state)
    return state == problem.goal_condition


# ============================== Cell 3 ==============================
# hàm tạo node con của một node
def child_node(problem, parent, action):
  new_state = problem.result(parent.state, action)
  new_cost = parent.path_cost + problem.step_cost(parent.state, action)
  return Node(state=new_state, parent=parent, action=action, path_cost=new_cost)


# ============================== Cell 4 ==============================
# hàm trả về các bước từ start tới goal
def solution(node):
    trace = []
    while node is not None:
        trace.append(node.state)
        node = node.parent
    trace.reverse()
    return trace


# ============================== Cell 5 ==============================
# hàm mở rộng node: trả về danh sách các node con
def expand(problem, node):
    successors = []
    for action in problem.actions(node.state):
        successors.append(child_node(problem, node, action))
    return successors


# ============================== Cell 6 ==============================
# hàm h(n): ước lượng chi phí từ node tới goal
def h(problem, node):
    return problem.heuristic(node.state)

# hàm f(n) = g(n) + h(n)
def f(problem, node):
    return node.path_cost + h(problem, node)


# ============================== Cell 7 ==============================
# hàm đệ quy RBFS, trả về (node goal hoặc None nếu thất bại, giá trị f mới)
def RBFS_recursive(problem, node, f_limit):
    if is_goal(problem, node.state):
        return node, node.f

    successors = expand(problem, node)
    if len(successors) == 0:
        return None, float("inf")

    for child in successors:
        child.f = max(f(problem, child), node.f)

    while True:
        successors.sort(key=lambda n: n.f)
        best = successors[0]  # successor có f nhỏ nhất
        if best.f > f_limit:
            return None, best.f

        # f nhỏ thứ hai trong các successor
        if len(successors) > 1:
            alternative = successors[1].f
        else:
            alternative = float("inf")

        result, best.f = RBFS_recursive(problem, best, min(f_limit, alternative))

        if result is not None:
            return result, best.f


# ============================== Cell 8 ==============================
# hàm thuật toán RBFS (Recursive Best First Search)
def RBFS(problem):
    node = Node(problem.initial_state)
    node.f = f(problem, node)
    result, _ = RBFS_recursive(problem, node, float("inf"))
    if result is None:
        return None, None
    return solution(result), result.path_cost


# ============================== Cell 9 ==============================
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

# hàm chi phí 8-puzzle: Up/Down tốn 1, Left/Right tốn 2
def step_cost_puzzle(state, action):
    if action in ("Up", "Down"):
        return 1
    return 2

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


# ============================== Cell 10 ==============================
# 8-puzzle

def print_state(state):
    for row in state:
        print("[" + " ".join(map(str, row)) + "]")
    print()


if __name__ == "__main__":
    initial = ((1, 2, 3), (4, 0, 6), (7, 5, 8))
    goal = ((1, 2, 3), (4, 5, 6), (7, 8, 0))
    problem = Problem(initial, goal, actions_puzzle, result_puzzle, step_cost_puzzle, heuristic_puzzle)

    path, cost = RBFS(problem)
    if path is None:
        print("No solution")
    else:
        for i, state in enumerate(path):
            print(f"Step {i}: h = {heuristic_puzzle(state)}")
            print_state(state)
        print(f"Total cost: {cost}")


# ============================== Cell 11 ==============================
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

# hàm chi phí vacuum robot: Suck tốn 1, Left/Right tốn 2
def step_cost_vacuum(state, action):
    if action == "Suck":
        return 1
    return 2

# hàm heuristic vacuum robot: số phòng còn bẩn (mỗi phòng bẩn cần ít nhất 1 lần Suck)
def heuristic_vacuum(state):
    _, rooms = state
    return rooms.count("Dirty")


# ============================== Cell 12 ==============================
def print_state(state):
    loc, (rA, rB) = state
    print(f"Current position: Room {loc} | Room A: {rA} | Room B: {rB}")
    print()

if __name__ == "__main__":
    initial = ("A", ("Dirty", "Dirty"))
    goal = lambda s: s[1] == ("Clean", "Clean")

    problem = Problem(initial, goal, actions_vacuum, result_vacuum, step_cost_vacuum, heuristic_vacuum)

    path, cost = RBFS(problem)
    if path is None:
        print("No solution")
    else:
        for i, state in enumerate(path):
            print(f"Step {i}: h = {heuristic_vacuum(state)}")
            print_state(state)
        print(f"Total cost: {cost}")
