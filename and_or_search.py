"""AND-OR Search (môi trường không xác định) - chép nguyên văn từng cell của notebook 24110080_BTTL_Buoi11_AndOrSearch.ipynb.

results(state, action) trả về DANH SÁCH kết quả có thể xảy ra; OR_SEARCH chọn 1 hành động, AND_SEARCH đòi
mọi kết quả đều có kế hoạch; trả về kế hoạch có điều kiện [action, {trạng thái: kế hoạch con}] hoặc None.
Chạy thử giống notebook:  python and_or_search.py
Bản chạy từng bước + highlight dòng code cho app nằm trong stepper.py.
"""


# ============================== Cell 0 ==============================
# class khởi tạo Problem
# results(state, action) trả về DANH SÁCH các trạng thái có thể xảy ra (hành động không xác định)
class Problem:
  def __init__(self, initial_state, goal_condition, actions, results):
      self.initial_state = initial_state
      self.goal_condition = goal_condition
      self.actions = actions
      self.results = results


# ============================== Cell 1 ==============================
# hàm check trạng thái hiện tại có phải là goal hay không
def is_goal(problem, state):
    if callable(problem.goal_condition):
        return problem.goal_condition(state)
    return state == problem.goal_condition


# ============================== Cell 2 ==============================
# hàm OR-SEARCH: robot được chọn hành động, chỉ cần 1 hành động thành công
# kế hoạch có dạng: [] nếu đã tới goal, hoặc [action, {trạng thái kết quả: kế hoạch con}]
def OR_SEARCH(problem, state, path):
    # S2: trạng thái hiện tại là goal thì không cần làm gì
    if is_goal(problem, state):
        return []
    # quay lại trạng thái đã đi qua -> vòng lặp -> thất bại
    if state in path:
        return None

    # S3: thử lần lượt các hành động
    for action in problem.actions(state):
        # S4: tập tất cả trạng thái kết quả của hành động
        plan = AND_SEARCH(problem, problem.results(state, action), [state] + path)
        # S6: mọi kết quả đều giải được -> chấp nhận hành động
        if plan is not None:
            return [action, plan]
        # S7: có kết quả không giải được -> thử hành động khác

    # S8: không hành động nào thỏa mãn
    return None


# ============================== Cell 3 ==============================
# hàm AND-SEARCH: môi trường chọn kết quả, MỌI kết quả đều phải có kế hoạch
def AND_SEARCH(problem, states, path):
    plans = {}
    # S5: tìm kế hoạch cho từng trạng thái kết quả
    for s in states:
        plan = OR_SEARCH(problem, s, path)
        if plan is None:
            return None
        plans[s] = plan
    return plans


# ============================== Cell 4 ==============================
# hàm thuật toán AND-OR Search
def AND_OR_SEARCH(problem):
    # S1: bắt đầu từ trạng thái ban đầu
    return OR_SEARCH(problem, problem.initial_state, [])


# ============================== Cell 5 ==============================
# hàm in kế hoạch có điều kiện dạng cây if
def format_state(state):
    loc, (rA, rB) = state
    return f"(Room {loc}, A: {rA}, B: {rB})"

def print_plan(plan, indent = 0):
    pad = "    " * indent
    if plan == []:
        print(pad + "Goal")
        return
    action, branches = plan
    print(pad + action)
    for state, sub_plan in branches.items():
        print(pad + "if " + format_state(state) + ":")
        print_plan(sub_plan, indent + 1)


# ============================== Cell 6 ==============================
# hàm thực thi kế hoạch: môi trường chọn ngẫu nhiên một kết quả, robot đi theo nhánh if tương ứng
import random

def execute_plan(problem, plan):
    state = problem.initial_state
    print("Start: " + format_state(state))
    while plan != []:
        action, branches = plan
        state = random.choice(problem.results(state, action))
        print(f"{action} -> " + format_state(state))
        plan = branches[state]
    print("Reached goal" if is_goal(problem, state) else "Not reached goal")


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

# hàm results cho vacuum robot thất thường (erratic vacuum):
# - Suck ở phòng bẩn: phòng đó sạch, đôi khi phòng bên cạnh cũng sạch luôn
# - Suck ở phòng sạch: đôi khi làm bẩn lại phòng đó
# - Left / Right: luôn xác định
def results_erratic_vacuum(state, action):
    loc, (rA, rB) = state

    if action == "Left":
        return [("A", (rA, rB))]
    elif action == "Right":
        return [("B", (rA, rB))]
    elif action == "Suck":
        if loc == "A":
            if rA == "Dirty":
                return [("A", ("Clean", rB)), ("A", ("Clean", "Clean"))]
            return [("A", (rA, rB)), ("A", ("Dirty", rB))]
        else:
            if rB == "Dirty":
                return [("B", (rA, "Clean")), ("B", ("Clean", "Clean"))]
            return [("B", (rA, rB)), ("B", (rA, "Dirty"))]

    return [state]


# ============================== Cell 8 ==============================
# vacuum robot thất thường

if __name__ == "__main__":
    initial = ("A", ("Dirty", "Dirty"))
    goal = lambda s: s[1] == ("Clean", "Clean")

    problem = Problem(initial, goal, actions_vacuum, results_erratic_vacuum)

    plan = AND_OR_SEARCH(problem)
    if plan is None:
        print("No solution")
    else:
        print("Conditional plan:")
        print_plan(plan)
        print()

        random.seed(24110080)  # cố định seed để mỗi lần chạy ra cùng kết quả
        for i in range(1, 4):
            print(f"=== Run {i} ===")
            execute_plan(problem, plan)
            print()


# ============================== Cell 9 ==============================
# hàm results cho vacuum robot theo slide: Suck ở phòng bẩn có thể hút hỏng, phòng vẫn bẩn
# Result((A,D,D), Suck) = {(A,C,D), (A,D,D)}
def results_slide_vacuum(state, action):
    loc, (rA, rB) = state

    if action == "Left":
        return [("A", (rA, rB))]
    elif action == "Right":
        return [("B", (rA, rB))]
    elif action == "Suck":
        if loc == "A":
            return [("A", ("Clean", rB)), ("A", (rA, rB))]
        else:
            return [("B", (rA, "Clean")), ("B", (rA, rB))]

    return [state]


# ============================== Cell 10 ==============================
# vacuum robot theo slide: kết quả hút hỏng quay lại đúng trạng thái cũ -> vòng lặp
# AND-OR Search cơ bản không tìm được kế hoạch không có vòng lặp nào chắc chắn thành công

if __name__ == "__main__":
    initial = ("A", ("Dirty", "Dirty"))
    goal = lambda s: s[1] == ("Clean", "Clean")

    problem = Problem(initial, goal, actions_vacuum, results_slide_vacuum)

    plan = AND_OR_SEARCH(problem)
    if plan is None:
        print("No solution (mọi kế hoạch đều có thể bị lặp do Suck hút hỏng)")
    else:
        print("Conditional plan:")
        print_plan(plan)
