"""A* (A-star Search) - chép nguyên văn từng cell của notebook 24110080_BTTL_Buoi8_AStar.ipynb.

Priority Queue theo f(n) = g(n) + h(n), kiểm tra goal khi LẤY node ra; node con tốt hơn thì thay node cũ trong frontier.
Chạy thử giống notebook:  python astar.py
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


# ============================== Cell 2 ==============================
# hàm check trạng thái hiện tại có phải là goal hay không
def is_goal(problem, state):
    if callable(problem.goal_condition):
        return problem.goal_condition(state)
    return state == problem.goal_condition


# ============================== Cell 3 ==============================
# hàm khởi tạo priority queue, mỗi phần tử là (độ ưu tiên, node)
def PriorityQueue():
  return []


# ============================== Cell 4 ==============================
# hàm insert node vào priority queue
def insert(queue, node, priority):
    queue.append((priority, node))


# ============================== Cell 5 ==============================
# hàm kiểm tra priority queue có rỗng hay không
def is_empty(queue):
    return len(queue) == 0


# ============================== Cell 6 ==============================
# hàm lấy node có độ ưu tiên nhỏ nhất ra (phải kiểm tra queue có rỗng không)
# nếu bằng nhau thì node vào trước ra trước
def pop(queue):
  if is_empty(queue):
      return None
  best = 0
  for i in range(1, len(queue)):
      if queue[i][0] < queue[best][0]:
          best = i
  return queue.pop(best)[1]


# ============================== Cell 7 ==============================
# hàm tìm node trong frontier có cùng state, không có thì trả về None
def find(queue, state):
    for priority, node in queue:
        if node.state == state:
            return node
    return None

# hàm kiểm tra state có nằm trong frontier hay không
def in_frontier(queue, state):
    return find(queue, state) is not None

# hàm xóa một node khỏi frontier
def remove(queue, node):
    for i in range(len(queue)):
        if queue[i][1] is node:
            queue.pop(i)
            return


# ============================== Cell 8 ==============================
# hàm tạo node con của một node
def child_node(problem, parent, action):
  new_state = problem.result(parent.state, action)
  new_cost = parent.path_cost + problem.step_cost(parent.state, action)
  return Node(state=new_state, parent=parent, action=action, path_cost=new_cost)


# ============================== Cell 9 ==============================
# hàm trả về các bước từ start tới goal
def solution(node):
    trace = []
    while node is not None:
        trace.append(node.state)
        node = node.parent
    trace.reverse()
    return trace


# ============================== Cell 10 ==============================
# hàm h(n): ước lượng chi phí từ node tới goal
def h(problem, node):
    return problem.heuristic(node.state)

# hàm f(n) = g(n) + h(n)
def f(problem, node):
    return node.path_cost + h(problem, node)


# ============================== Cell 11 ==============================
# hàm thuật toán A*
def A_star(problem):
    node = Node(problem.initial_state)
    frontier = PriorityQueue()  # sắp xếp theo f(n) = g(n) + h(n)
    insert(frontier, node, f(problem, node))
    explored = set()

    while not is_empty(frontier):
        node = pop(frontier)  # f(n) nhỏ nhất
        if is_goal(problem, node.state):
            return solution(node), node.path_cost

        explored.add(node.state)
        for action in problem.actions(node.state):
            child = child_node(problem, node, action)
            if child.state not in explored and not in_frontier(frontier, child.state):
                insert(frontier, child, f(problem, child))
            elif in_frontier(frontier, child.state):
                existing = find(frontier, child.state)
                if f(problem, child) < f(problem, existing):
                    remove(frontier, existing)
                    insert(frontier, child, f(problem, child))

    return None, None


# ============================== Cell 12 ==============================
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


# ============================== Cell 13 ==============================
# 8-puzzle

def print_state(state):
    for row in state:
        print("[" + " ".join(map(str, row)) + "]")
    print()


if __name__ == "__main__":
    initial = ((1, 2, 3), (4, 0, 6), (7, 5, 8))
    goal = ((1, 2, 3), (4, 5, 6), (7, 8, 0))
    problem = Problem(initial, goal, actions_puzzle, result_puzzle, step_cost_puzzle, heuristic_puzzle)

    path, cost = A_star(problem)
    if path is None:
        print("No solution")
    else:
        for i, state in enumerate(path):
            print(f"Step {i}: h = {heuristic_puzzle(state)}")
            print_state(state)
        print(f"Total cost: {cost}")


# ============================== Cell 14 ==============================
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


# ============================== Cell 15 ==============================
def print_state(state):
    loc, (rA, rB) = state
    print(f"Current position: Room {loc} | Room A: {rA} | Room B: {rB}")
    print()

if __name__ == "__main__":
    initial = ("A", ("Dirty", "Dirty"))
    goal = lambda s: s[1] == ("Clean", "Clean")

    problem = Problem(initial, goal, actions_vacuum, result_vacuum, step_cost_vacuum, heuristic_vacuum)

    path, cost = A_star(problem)
    if path is None:
        print("No solution")
    else:
        for i, state in enumerate(path):
            print(f"Step {i}: h = {heuristic_vacuum(state)}")
            print_state(state)
        print(f"Total cost: {cost}")
