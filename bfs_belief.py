"""BFS trên không gian belief state (Partially Observable / Sensorless) - chép nguyên văn từng cell của
notebook 24110080_BTTL_Buoi12_BFS.ipynb.

State của node là một belief: tuple các trạng thái mà agent cho là có thể.
Chạy thử giống notebook:  python bfs_belief.py
Bản chạy từng bước + highlight dòng code cho app nằm trong stepper.py.
"""


# ============================== Cell 0 ==============================
# hàm tạo belief state: tuple đã sắp xếp, không trùng, để so sánh và đưa vào set được
def make_belief(states):
    return tuple(sorted(set(states)))


# ============================== Cell 1 ==============================
# class khởi tạo Problem trong môi trường không quan sát đầy đủ
# initial_state là initial belief state: tuple các trạng thái mà agent cho là có thể
# percept(state) trả về những gì agent cảm nhận được; percept = None là fully sensorless
class Problem:
  def __init__(self, initial_state, goal_condition, actions, result, percept = None):
      self.initial_state = make_belief(initial_state)
      self.goal_condition = goal_condition
      self.actions = actions
      self.result = result
      self.percept = percept


# ============================== Cell 2 ==============================
# class khởi tạo Node, state của node là một belief state
class Node:
  def __init__(self, state, parent = None, action = None, percept = None):
      self.state = state
      self.parent = parent
      self.action = action
      self.percept = percept  # percept nhận được sau action (None nếu sensorless)


# ============================== Cell 3 ==============================
# hàm check một trạng thái vật lý có phải là goal hay không
def is_goal_state(problem, state):
    if callable(problem.goal_condition):
        return problem.goal_condition(state)
    return state == problem.goal_condition

# belief state là goal khi MỌI trạng thái trong belief đều là goal
def is_goal(problem, belief):
    for state in belief:
        if not is_goal_state(problem, state):
            return False
    return True


# ============================== Cell 4 ==============================
# hàm trả về các action của belief state: hợp các action của mọi trạng thái trong belief
def belief_actions(problem, belief):
    moves = []
    for state in belief:
        for action in problem.actions(state):
            if action not in moves:
                moves.append(action)
    return moves


# ============================== Cell 5 ==============================
# hàm PREDICT: áp dụng action cho mọi trạng thái trong belief
# nếu action không làm được ở trạng thái nào thì trạng thái đó giữ nguyên
def predict(problem, belief, action):
    new_states = []
    for state in belief:
        if action in problem.actions(state):
            new_states.append(problem.result(state, action))
        else:
            new_states.append(state)
    return make_belief(new_states)


# ============================== Cell 6 ==============================
# hàm UPDATE: chỉ giữ lại các trạng thái khớp với percept nhận được
def update(problem, belief, percept):
    return make_belief([s for s in belief if problem.percept(s) == percept])

# hàm RESULTS của belief state, trả về danh sách (percept, belief mới)
# - fully sensorless: chỉ có PREDICT, ra đúng 1 belief
# - partially observable: PREDICT rồi tách theo từng percept có thể nhận được
def belief_results(problem, belief, action):
    predicted = predict(problem, belief, action)
    if problem.percept is None:
        return [(None, predicted)]

    percepts = []
    for state in predicted:
        p = problem.percept(state)
        if p not in percepts:
            percepts.append(p)
    return [(p, update(problem, predicted, p)) for p in percepts]


# ============================== Cell 7 ==============================
# hàm tạo các node con của một node (mỗi percept có thể nhận được cho ra 1 node con)
def child_nodes(problem, parent, action):
    children = []
    for percept, belief in belief_results(problem, parent.state, action):
        children.append(Node(state=belief, parent=parent, action=action, percept=percept))
    return children


# ============================== Cell 8 ==============================
# hàm trả về các bước từ initial belief tới goal belief
def solution(node):
    trace = []
    while node is not None:
        trace.append(node)
        node = node.parent
    trace.reverse()
    return trace


# ============================== Cell 9 ==============================
# hàm khởi tạo queue
def Queue():
  return []

# hàm push vào queue
def enqueue(queue, item):
    queue.append(item)

# hàm kiểm tra queue có rỗng hay không
def is_empty(queue):
    return len(queue) == 0

# hàm pop phần tử đầu của queue ra (phải kiểm tra queue có rỗng không)
def dequeue(queue):
  if is_empty(queue):
    return None
  node = queue[0]
  del queue[0]
  return node


# ============================== Cell 10 ==============================
# hàm thuật toán BFS trên không gian belief state
def BFS(problem):
    node = Node(problem.initial_state)
    if is_goal(problem, node.state):
        return solution(node)

    frontier = Queue()
    enqueue(frontier, node)
    explored = set()

    while not is_empty(frontier):
        node = dequeue(frontier)
        explored.add(node.state)
        for action in belief_actions(problem, node.state):
            for child in child_nodes(problem, node, action):
                if child.state not in explored and all(n.state != child.state for n in frontier):
                    if is_goal(problem, child.state):
                        return solution(child)
                    enqueue(frontier, child)

    return None


# ============================== Cell 11 ==============================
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

# hàm percept 8-puzzle (partially observable): agent chỉ nhìn thấy hàng chứa ô trống
def percept_puzzle(state):
    for row in state:
        if 0 in row:
            return row


# ============================== Cell 12 ==============================
def print_belief(belief):
    # in các trạng thái trong belief nằm cạnh nhau
    for i in range(3):
        print("   ".join("[" + " ".join(map(str, s[i])) + "]" for s in belief))
    print()

def print_path(path):
    for i, node in enumerate(path):
        if node.action is None:
            print(f"Step {i}: initial belief ({len(node.state)} states)")
        elif node.percept is None:
            print(f"Step {i}: {node.action} ({len(node.state)} states)")
        else:
            print(f"Step {i}: {node.action}, percept = {node.percept} ({len(node.state)} states)")
        print_belief(node.state)


# ============================== Cell 13 ==============================
# 8-puzzle: Partially Observable

if __name__ == "__main__":
    # agent thấy hàng giữa (4 0 6) nhưng không biết hàng dưới là (7 5 8) hay (5 7 8)
    initial = (((1, 2, 3), (4, 0, 6), (7, 5, 8)),
               ((1, 2, 3), (4, 0, 6), (5, 7, 8)))
    goal = ((1, 2, 3), (4, 5, 6), (7, 8, 0))
    problem = Problem(initial, goal, actions_puzzle, result_puzzle, percept_puzzle)

    path = BFS(problem)
    if path is None:
        print("No solution")
    else:
        print_path(path)
        print("Actions:", [node.action for node in path[1:]])


# ============================== Cell 14 ==============================
# 8-puzzle: Fully Sensorless

if __name__ == "__main__":
    # agent không cảm nhận được gì, chỉ biết ô trống nằm ở hàng dưới cùng, cột 0 hoặc cột 1
    initial = (((1, 2, 3), (4, 5, 6), (7, 0, 8)),
               ((1, 2, 3), (4, 5, 6), (0, 7, 8)))
    goal = ((1, 2, 3), (4, 5, 6), (7, 8, 0))
    problem = Problem(initial, goal, actions_puzzle, result_puzzle)

    path = BFS(problem)
    if path is None:
        print("No solution")
    else:
        print_path(path)
        print("Actions:", [node.action for node in path[1:]])


# ============================== Cell 15 ==============================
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

# hàm percept vacuum robot (partially observable): biết mình ở phòng nào và phòng đó bẩn hay sạch
def percept_vacuum(state):
    loc, (rA, rB) = state
    if loc == "A":
        return (loc, rA)
    return (loc, rB)


# ============================== Cell 16 ==============================
def print_belief(belief):
    for loc, (rA, rB) in belief:
        print(f"  Current position: Room {loc} | Room A: {rA} | Room B: {rB}")
    print()

def print_path(path):
    for i, node in enumerate(path):
        if node.action is None:
            print(f"Step {i}: initial belief ({len(node.state)} states)")
        elif node.percept is None:
            print(f"Step {i}: {node.action} ({len(node.state)} states)")
        else:
            print(f"Step {i}: {node.action}, percept = {node.percept} ({len(node.state)} states)")
        print_belief(node.state)


# ============================== Cell 17 ==============================
# Vacuum robot: Partially Observable

if __name__ == "__main__":
    # percept ban đầu (A, Dirty): biết đang ở phòng A và phòng A bẩn, không biết phòng B
    initial = (("A", ("Dirty", "Dirty")),
               ("A", ("Dirty", "Clean")))
    goal = lambda s: s[1] == ("Clean", "Clean")
    problem = Problem(initial, goal, actions_vacuum, result_vacuum, percept_vacuum)

    path = BFS(problem)
    if path is None:
        print("No solution")
    else:
        print_path(path)
        print("Actions:", [node.action for node in path[1:]])


# ============================== Cell 18 ==============================
# Vacuum robot: Fully Sensorless

if __name__ == "__main__":
    # agent không cảm nhận được gì: có thể ở bất kỳ 1 trong 8 trạng thái
    initial = tuple((loc, (rA, rB)) for loc in ["A", "B"]
                                    for rA in ["Dirty", "Clean"]
                                    for rB in ["Dirty", "Clean"])
    goal = lambda s: s[1] == ("Clean", "Clean")
    problem = Problem(initial, goal, actions_vacuum, result_vacuum)

    path = BFS(problem)
    if path is None:
        print("No solution")
    else:
        print_path(path)
        print("Actions:", [node.action for node in path[1:]])
