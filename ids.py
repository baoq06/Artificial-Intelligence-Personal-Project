"""IDS (Iterative Deepening Search) - chép nguyên văn từng cell của notebook 24110080_BTTL_Buoi8_IDS.ipynb.

Tăng dần giới hạn độ sâu, mỗi lần gọi lại DLS đệ quy; trả về (đường đi, depth).
Chạy thử giống notebook:  python ids.py
Bản chạy từng bước + highlight dòng code cho app nằm trong stepper.py.
"""


# ============================== Cell 0 ==============================
# class khởi tạo Problem
class Problem:
  def __init__(self, initial_state, goal_condition, actions, result):
      self.initial_state = initial_state
      self.goal_condition = goal_condition
      self.actions = actions
      self.result = result


# ============================== Cell 1 ==============================
# class khởi tạo Node
class Node:
  def __init__(self, state, parent = None, action = None, depth = 0):
      self.state = state
      self.parent = parent
      self.action = action
      self.depth = depth  # độ sâu của node tính từ start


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
  return Node(state=new_state, parent=parent, action=action, depth=parent.depth + 1)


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
# hàm đệ quy tìm kiếm giới hạn độ sâu
def recursive_DLS(node, problem, limit):
    if is_goal(problem, node.state):
        return solution(node)
    elif limit == 0:
        return "cutoff"
    else:
        cutoff_occurred = False
        for action in problem.actions(node.state):
            child = child_node(problem, node, action)
            result = recursive_DLS(child, problem, limit - 1)
            if result == "cutoff":
                cutoff_occurred = True
            elif result is not None:
                return result
        if cutoff_occurred:
            return "cutoff"
        else:
            return None


# ============================== Cell 6 ==============================
# hàm thuật toán DLS (Depth-Limited Search)
def DLS(problem, limit):
    node = Node(problem.initial_state)
    return recursive_DLS(node, problem, limit)


# ============================== Cell 7 ==============================
# hàm thuật toán IDS (Iterative Deepening Search)
# tăng dần giới hạn độ sâu, mỗi lần gọi lại DLS
def IDS(problem, max_depth = 50):
    for depth in range(max_depth + 1):
        result = DLS(problem, depth)
        if result != "cutoff":
            # tìm được lời giải, hoặc None nghĩa là chắc chắn không có lời giải
            return result, depth
    return None, max_depth


# ============================== Cell 8 ==============================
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


# ============================== Cell 9 ==============================
# 8-puzzle

def print_state(state):
    for row in state:
        print("[" + " ".join(map(str, row)) + "]")
    print()


if __name__ == "__main__":
    initial = ((1, 2, 3), (4, 0, 6), (7, 5, 8))
    goal = ((1, 2, 3), (4, 5, 6), (7, 8, 0))
    problem = Problem(initial, goal, actions_puzzle, result_puzzle)

    path, depth = IDS(problem)
    if path is None:
        print("No solution")
    else:
        print(f"Found at depth = {depth}")
        print()
        for i, state in enumerate(path):
            print(f"Step {i}:")
            print_state(state)


# ============================== Cell 10 ==============================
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


# ============================== Cell 11 ==============================
def print_state(state):
    loc, (rA, rB) = state
    print(f"Current position: Room {loc} | Room A: {rA} | Room B: {rB}")
    print()

if __name__ == "__main__":
    initial = ("A", ("Dirty", "Dirty"))
    goal = lambda s: s[1] == ("Clean", "Clean")

    problem = Problem(initial, goal, actions_vacuum, result_vacuum)

    path, depth = IDS(problem)
    if path is None:
        print("No solution")
    else:
        print(f"Found at depth = {depth}")
        print()
        for i, state in enumerate(path):
            print(f"Step {i}:")
            print_state(state)
