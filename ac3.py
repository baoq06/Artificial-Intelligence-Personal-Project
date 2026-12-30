"""AC-3 (nhất quán cung) cho bài toán thỏa mãn ràng buộc (CSP) - viết theo slide trên lớp (Russell, 2016).

Chưa có notebook cho phần này: code dưới đây bám từng dòng mã giả trên slide, theo phong cách các notebook trước.
File này cũng chứa lớp CSP và bài toán tô màu bản đồ Úc, dùng chung với backtracking.py.
Chạy thử:  python ac3.py
Bản chạy từng dòng + highlight cho app nằm trong stepper.py.
"""


# ============================== Bài toán CSP ==============================
# class khởi tạo CSP
# - variables: danh sách biến
# - domains: {biến: danh sách giá trị có thể gán}
# - neighbors: {biến: danh sách biến có ràng buộc với nó}
# - constraint(X, x, Y, y): True nếu X = x và Y = y thỏa ràng buộc
class CSP:
    def __init__(self, variables, domains, neighbors, constraint):
        self.variables = variables
        self.domains = domains
        self.neighbors = neighbors
        self.constraint = constraint


# hàm sao chép CSP (để thu hẹp domain mà không làm đổi CSP gốc)
def copy_csp(csp):
    domains = {X: list(csp.domains[X]) for X in csp.variables}
    return CSP(csp.variables, domains, csp.neighbors, csp.constraint)


# ============================== AC-3 ==============================
# hàm tạo tất cả các cung (Xi, Xj) của CSP
def all_arcs(csp):
    return [(Xi, Xj) for Xi in csp.variables for Xj in csp.neighbors[Xi]]


# hàm lấy cung đầu tiên ra khỏi queue
def REMOVE_FIRST(queue):
    return queue.pop(0)


# hàm thuật toán AC-3
# queue ban đầu chứa mọi cung của csp (MAC trong backtracking.py chỉ truyền vào các cung cần xét lại)
def AC_3(csp, queue=None):
    if queue is None:
        queue = all_arcs(csp)

    while len(queue) > 0:
        Xi, Xj = REMOVE_FIRST(queue)
        if RM_INCONSISTENT_VALUES(csp, Xi, Xj):
            for Xk in csp.neighbors[Xi]:
                queue.append((Xk, Xi))

    return csp


# hàm xóa các giá trị của Xi không nhất quán với Xj, trả về True nếu có xóa
def RM_INCONSISTENT_VALUES(csp, Xi, Xj):
    removed = False
    for x in list(csp.domains[Xi]):
        # không có y nào của Xj để (x, y) thỏa ràng buộc
        if not any(csp.constraint(Xi, x, Xj, y)
                   for y in csp.domains[Xj]):
            csp.domains[Xi].remove(x)
            removed = True
    return removed


# ============================== Bài toán tô màu bản đồ Úc ==============================
VARIABLES = ["WA", "NT", "SA", "Q", "NSW", "V", "T"]
COLORS = ["Red", "Green", "Blue"]
NEIGHBORS = {
    "WA": ["NT", "SA"],
    "NT": ["WA", "SA", "Q"],
    "SA": ["WA", "NT", "Q", "NSW", "V"],
    "Q": ["NT", "SA", "NSW"],
    "NSW": ["SA", "Q", "V"],
    "V": ["SA", "NSW"],
    "T": [],
}


# ràng buộc: hai vùng kề nhau phải khác màu
def different_colors(X, x, Y, y):
    return x != y


# hàm tạo CSP tô màu: order = thứ tự biến, fixed = {vùng: màu} đã tô sẵn (domain chỉ còn 1 màu)
def map_coloring(order=VARIABLES, colors=COLORS, fixed={}):
    domains = {X: [fixed[X]] if X in fixed else list(colors) for X in order}
    return CSP(list(order), domains, NEIGHBORS, different_colors)


# hàm in domain của từng biến
def print_domains(csp):
    for X in csp.variables:
        print(f"{X}: {csp.domains[X]}")
    if any(csp.domains[X] == [] for X in csp.variables):
        print("Empty domain -> No solution")


# ============================== Chạy thử ==============================
if __name__ == "__main__":
    print("=== No region colored: nothing to remove ===")
    print_domains(AC_3(map_coloring()))
    print()

    print("=== WA = Red, NT = Green ===")
    print_domains(AC_3(map_coloring(fixed={"WA": "Red", "NT": "Green"})))
    print()

    print("=== WA = Red, Q = Green ===")
    print_domains(AC_3(map_coloring(fixed={"WA": "Red", "Q": "Green"})))
