"""Backtracking Search cho bài toán thỏa mãn ràng buộc (CSP) - viết theo slide trên lớp.

Chưa có notebook cho phần này: code dưới đây bám từng dòng mã giả trên slide, theo phong cách các notebook trước.
- BACKTRACKING_SEARCH: thuật toán quay lui cơ bản
- BACKTRACKING_SEARCH_INFERENCE: bản cải thiện, thêm bước INFERENCE (Forward Checking hoặc MAC)
Lớp CSP, AC-3 và bài toán tô màu bản đồ Úc nằm trong ac3.py.
Chạy thử:  python backtracking.py
Bản chạy từng dòng + highlight cho app nằm trong stepper.py.
"""
from ac3 import AC_3, copy_csp, map_coloring

failure = None


# ============================== Hàm phụ ==============================
# hàm kiểm tra mọi biến đã được gán giá trị hay chưa
def is_complete(assignment, csp):
    return len(assignment) == len(csp.variables)


# hàm chọn biến chưa gán: lấy theo thứ tự trong csp.variables
def SELECT_UNASSIGNED_VARIABLE(csp, assignment):
    for var in csp.variables:
        if var not in assignment:
            return var


# hàm sắp thứ tự giá trị để thử: giữ thứ tự trong domain
def ORDER_DOMAIN_VALUES(csp, var, assignment):
    return list(csp.domains[var])


# hàm kiểm tra var = value có thỏa ràng buộc với các biến đã gán hay không
def is_consistent(csp, var, value, assignment):
    return all(csp.constraint(var, value, X, assignment[X])
               for X in csp.neighbors[var] if X in assignment)


# ============================== Backtracking Search ==============================
# hàm thuật toán Backtracking Search
def BACKTRACKING_SEARCH(csp):
    return BACKTRACK({}, csp)


def BACKTRACK(assignment, csp):
    if is_complete(assignment, csp):
        return assignment

    var = SELECT_UNASSIGNED_VARIABLE(csp, assignment)
    for value in ORDER_DOMAIN_VALUES(csp, var, assignment):
        if is_consistent(csp, var, value, assignment):
            assignment[var] = value
            result = BACKTRACK(assignment, csp)
            if result != failure:
                return result
            del assignment[var]

    return failure


# ============================== Backtracking Search + INFERENCE ==============================
# hàm Backtracking Search cải thiện: sau mỗi lần gán thì suy luận để thu hẹp domain của các biến khác
# INFERENCE trả về domains đã thu hẹp (inferences), hoặc failure nếu có domain rỗng
def BACKTRACKING_SEARCH_INFERENCE(csp, INFERENCE):
    return BACKTRACK_INFERENCE({}, csp, INFERENCE)


def BACKTRACK_INFERENCE(assignment, csp, INFERENCE):
    if is_complete(assignment, csp):
        return assignment

    var = SELECT_UNASSIGNED_VARIABLE(csp, assignment)
    for value in ORDER_DOMAIN_VALUES(csp, var, assignment):
        if is_consistent(csp, var, value, assignment):
            assignment[var] = value
            domains = csp.domains
            inferences = INFERENCE(csp, var, value)
            if inferences != failure:
                csp.domains = inferences
                result = BACKTRACK_INFERENCE(assignment, csp,
                                             INFERENCE)
                if result != failure:
                    return result
            # xóa var = value và inferences
            del assignment[var]
            csp.domains = domains

    return failure


# ============================== INFERENCE ==============================
# Forward Checking: xóa các giá trị xung đột với var = value khỏi domain của các biến kề
def FORWARD_CHECKING(csp, var, value):
    new = copy_csp(csp)
    new.domains[var] = [value]
    for Xk in csp.neighbors[var]:
        new.domains[Xk] = [y for y in new.domains[Xk]
                           if csp.constraint(var, value, Xk, y)]
        if new.domains[Xk] == []:
            return failure
    return new.domains


# MAC (Maintaining Arc Consistency): chạy AC-3, queue ban đầu là các cung (Xk, var)
def MAC(csp, var, value):
    new = copy_csp(csp)
    new.domains[var] = [value]
    AC_3(new, [(Xk, var) for Xk in csp.neighbors[var]])
    if any(new.domains[X] == [] for X in csp.variables):
        return failure
    return new.domains


# ============================== Chạy thử ==============================
def print_solution(assignment):
    if assignment == failure:
        print("No solution")
    else:
        for var in assignment:
            print(f"{var} = {assignment[var]}")


if __name__ == "__main__":
    # thứ tự biến này làm thuật toán phải quay lui nhiều lần
    order = ["WA", "NSW", "T", "NT", "V", "Q", "SA"]

    print("=== Backtracking Search ===")
    print_solution(BACKTRACKING_SEARCH(map_coloring(order)))
    print()

    print("=== Backtracking Search + Forward Checking ===")
    print_solution(BACKTRACKING_SEARCH_INFERENCE(map_coloring(order), FORWARD_CHECKING))
    print()

    print("=== Backtracking Search + MAC (AC-3) ===")
    print_solution(BACKTRACKING_SEARCH_INFERENCE(map_coloring(order), MAC))
    print()

    print("=== Only 2 colors ===")
    print_solution(BACKTRACKING_SEARCH(map_coloring(order, ["Red", "Green"])))
