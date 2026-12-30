"""Thể hiện thuật toán trong app: chạy BFS / DFS / UCS / DLS / IDS / GBFS / A* / RBFS / Hill Climbing /
Simulated Annealing / Local Beam Search / AND-OR Search TỪNG BƯỚC và highlight dòng code.

  BFSStepper / DFSStepper / UCSStepper
        mỗi lần compute() = đúng 1 vòng `while` của BFS() (bfs.py) / DFS() (dfs.py) / UCS() (ucs.py),
        dùng chính Node, child_node và các hàm frontier (enqueue / dequeue, push / pop, heapq) của notebook
  DLSStepper / IDSStepper
        chạy recursive_DLS() (dls.py / ids.py) từng dòng; mỗi lần compute() = đúng 1 lời gọi đệ quy
        (IDS: thêm vòng lặp tăng dần giới hạn độ sâu bên ngoài)
  RBFSStepper
        chạy RBFS_recursive() (rbfs.py) từng dòng; mỗi lần compute() = đúng 1 lời gọi đệ quy
  HillClimbingStepper / SimulatedAnnealingStepper
        tìm kiếm cục bộ: mỗi lần compute() = đúng 1 vòng `while` của HILL_CLIMBING() (hill_climbing.py) /
        SIMULATED_ANNEALING() (simulated_annealing.py); Frontier = các successor của current
  LocalBeamStepper
        mỗi lần compute() = đúng 1 vòng `for iteration` của LOCAL_BEAM_SEARCH() (local_beam_search.py);
        Frontier = k trạng thái hiện tại (beam), Empty = all_successors đã sắp xếp
  AndOrStepper
        chạy OR_SEARCH / AND_SEARCH (and_or_search.py) từng dòng; mỗi lần compute() = đúng 1 lời gọi OR_SEARCH
  GBFSStepper / AStarStepper
        mỗi lần compute() = đúng 1 vòng `while` của GBFS() (gbfs.py) / A_star() (astar.py), dùng chính
        PriorityQueue / insert / pop / find / in_frontier / remove của notebook
  CSPMachine
        nhóm CSP (backtracking.py, ac3.py): ghi lại từng dòng code đã chạy của Backtracking / Backtracking +
        Inference / AC-3 kèm trạng thái lúc đó; mỗi bước = 1 lời gọi BACKTRACK hoặc 1 cung lấy khỏi queue
  SearchMachine
        Next / Prev theo từng dòng code hoặc từng vòng lặp, lưu lịch sử các vòng để lùi lại được
  code_lines / init_trace / step_trace / explain
        nội dung code hiển thị, các dòng code đã chạy trong mỗi vòng (để highlight) và lời giải thích
"""
import heapq
import inspect
import math
import random
import time
from collections import Counter

import ac3
import and_or_search
import astar
import backtracking
import bfs
import bfs_belief
import dfs
import dls
import gbfs
import hill_climbing
import ids
import local_beam_search
import rbfs
import simulated_annealing
import ucs
from problems import act_of, belief_percept, fmt_percept, percept_of


# ##############################################################################
# Dữ liệu 1 vòng lặp + tiện ích cho node
# ##############################################################################

class Step:
    """Một vòng lặp `while` của thuật toán (chỉ lưu phần thay đổi để có thể hoàn tác nhanh)."""
    __slots__ = ("popped", "added", "kids", "goal", "events", "costs", "stale", "exhaust", "trace", "ops",
                 "rets", "final", "result", "removed", "prios", "saved", "lim")

    def __init__(self, popped, added, kids, goal, events=(), costs=None, stale=False):
        self.popped = popped      # node vừa lấy ra khỏi frontier
        self.added = added        # có thêm vào explored ("Empty") không
        self.kids = kids          # các node con vừa được đẩy vào frontier
        self.goal = goal          # node goal nếu tìm thấy ở bước này
        self.events = events      # [(action, "skip"|"push"|"goal")] - dùng để highlight từng dòng code
        self.costs = costs        # UCS: path_cost của node con ứng với từng event
        self.stale = stale        # UCS: node lấy ra là bản cũ của trạng thái đã thăm -> `continue`
        self.exhaust = False      # sau bước này frontier rỗng (không có lời giải)
        self.trace = None         # [(tag, note)] - các dòng code chạy trong vòng lặp (tính khi cần)
        self.ops = None           # thao tác ứng với từng dòng trong trace
        self.rets = []            # DLS: các node lần lượt `return` (rời ngăn xếp đệ quy) trong bước này
        self.final = False        # DLS: bước cuối, DLS() đã trả về kết quả
        self.result = None        # DLS: kết quả cuối của DLS() ("cutoff" hoặc None) khi không tìm thấy goal
        self.lim = None           # DLS / IDS: giới hạn độ sâu của lần gọi DLS đang chạy
        self.saved = None         # IDS: bảng Empty trước khi xóa để chạy lần lặp mới (để hoàn tác)
        self.removed = []         # GBFS / A*: các node cũ bị remove khỏi frontier (thay bằng node con tốt hơn)
        self.prios = []           # GBFS / A*: (node con, độ ưu tiên con, độ ưu tiên node cũ hoặc None) theo event


def solution_actions(node):
    """Danh sách hành động từ start tới node."""
    acts = []
    while node is not None and node.parent is not None:
        acts.append(node.action)
        node = node.parent
    acts.reverse()
    return acts


def solution_costs(node):
    """path_cost g(n) tại từng trạng thái trên đường đi (chỉ node UCS có path_cost)."""
    costs = []
    while node is not None:
        costs.append(getattr(node, "path_cost", None))
        node = node.parent
    costs.reverse()
    return costs


def node_depth(node):
    """Độ sâu của node (số bước từ root) - Node trong notebook không lưu sẵn."""
    d = 0
    while node.parent is not None:
        node = node.parent
        d += 1
    return d


# ##############################################################################
# Lớp cơ sở: 1 thuật toán chạy từng bước
# ##############################################################################

class SearchAlgorithm:
    name = ""
    frontier_kind = ""            # mô tả cấu trúc frontier, vd "Queue (FIFO)"
    check_goal_at_init = True     # có `if is_goal(problem, node.state)` cho root trước vòng lặp không
    replay = False                # True: áp dụng / hoàn tác 1 bước bằng cách chạy lại từng thao tác (DLS)

    def __init__(self, machine):
        self.m = machine          # SearchMachine giữ frontier (m.q), explored (m.eset), ...

    def make_root(self):
        """node = Node(problem.initial_state)"""
        raise NotImplementedError

    def start(self, root):
        """Trạng thái frontier trước vòng lặp: mặc định frontier chỉ có root."""
        self.push(root)

    def has_next(self):
        """Còn bước nào để chạy không (khi đã chạy hết các bước trong lịch sử)."""
        return len(self.m.q) > 0

    def on_call(self, st, undo):
        """Thuật toán đệ quy: được gọi khi áp dụng / hoàn tác thao tác "call" của bước st."""

    def after_init(self):
        """Được gọi sau khi SearchMachine khởi tạo xong (tìm kiếm cục bộ: current = trạng thái đầu)."""

    def goal_test(self, state):
        raise NotImplementedError

    def push(self, node):
        """Đưa node vào frontier."""
        raise NotImplementedError

    def unpush(self, node):
        """Hoàn tác push()."""
        raise NotImplementedError

    def pop(self):
        """Lấy node kế tiếp ra khỏi frontier (đã biết trước là node nào, nên không cần trả về)."""
        raise NotImplementedError

    def unpop(self, node):
        """Hoàn tác pop(): đưa node trở lại đúng vị trí cũ trong frontier (dùng cho nút Prev)."""
        raise NotImplementedError

    def frontier_slice(self, start, count):
        """Các node trong frontier theo thứ tự SẼ ĐƯỢC LẤY RA."""
        raise NotImplementedError

    def compute(self):
        """Tính trước kết quả 1 vòng `while` (chưa thay đổi frontier / explored), trả về Step."""
        raise NotImplementedError


# ##############################################################################
# BFS chạy từng bước - notebook Buoi4 (bfs.py)
# ##############################################################################

class BFSStepper(SearchAlgorithm):
    name = "BFS"
    frontier_kind = "Queue (FIFO)"

    def make_root(self):
        return bfs.Node(self.m.problem.initial_state)

    def goal_test(self, state):
        # is_goal của Buoi4 chỉ so sánh `==` nên không chạy được goal dạng hàm (lambda) của Vacuum;
        # dùng bản Buoi5 (giống hệt khi goal là 1 trạng thái như 8-puzzle).
        return dfs.is_goal(self.m.problem, state)

    def push(self, node):
        bfs.enqueue(self.m.q, node)             # enqueue(frontier, child)

    def unpush(self, node):
        self.m.q.pop()                          # node vừa enqueue luôn nằm cuối queue

    def pop(self):
        bfs.dequeue(self.m.q)                   # node = dequeue(frontier)

    def unpop(self, node):
        self.m.q.insert(0, node)                # trả node về đầu queue

    def frontier_slice(self, start, count):
        return self.m.q[start:start + count]    # đầu queue (sẽ dequeue trước) đứng đầu

    def compute(self):
        m, problem = self.m, self.m.problem
        node = m.q[0]                           # node = dequeue(frontier)
        added = node.state not in m.eset        # explored.add(node.state)

        def in_explored(state):                 # (explored lúc này đã có node.state)
            return state == node.state or state in m.eset

        def in_frontier(state):                 # all(n.state != child.state for n in frontier) == False
            # m.fcount đếm số node của mỗi state trong frontier (khỏi duyệt cả queue, kết quả như nhau);
            # node vừa dequeue không còn trong frontier, các con vừa enqueue ở vòng này thì có.
            return m.fcount[state] - (1 if state == node.state else 0) > 0 or state in pushed

        kids, goal, pushed, events = [], None, set(), []
        for action in problem.actions(node.state):
            child = bfs.child_node(problem, node, action)
            if not in_explored(child.state) and not in_frontier(child.state):
                if self.goal_test(child.state):
                    events.append((action, "goal"))     # return solution(child)
                    goal = child
                    break
                events.append((action, "push"))         # enqueue(frontier, child)
                kids.append(child)
                pushed.add(child.state)
            else:
                events.append((action, "skip"))
        return Step(node, added, kids, goal, events)


# ##############################################################################
# DFS chạy từng bước - notebook Buoi5 (dfs.py)
# ##############################################################################

class DFSStepper(SearchAlgorithm):
    name = "DFS"
    frontier_kind = "Stack (LIFO)"

    def make_root(self):
        return dfs.Node(self.m.problem.initial_state)

    def goal_test(self, state):
        return dfs.is_goal(self.m.problem, state)

    def push(self, node):
        dfs.push(self.m.q, node)                # push(frontier, child)

    def unpush(self, node):
        self.m.q.pop()

    def pop(self):
        dfs.pop(self.m.q)                       # node = pop(frontier)

    def unpop(self, node):
        dfs.push(self.m.q, node)                # đặt node lại lên đỉnh stack

    def frontier_slice(self, start, count):
        q = self.m.q                            # đỉnh stack (sẽ pop trước) đứng đầu
        top = len(q) - 1 - start
        return [q[top - i] for i in range(count)]

    def compute(self):
        m, problem = self.m, self.m.problem
        node = m.q[-1]                          # node = pop(frontier)
        if self.goal_test(node.state):          # if is_goal(problem, node.state):
            return Step(node, False, [], node)  #     return solution(node)

        added = node.state not in m.eset        # explored.add(node.state)
        kids, events = [], []
        for action in problem.actions(node.state):
            child = dfs.child_node(problem, node, action)
            if child.state != node.state and child.state not in m.eset:     # child.state not in explored
                kids.append(child)                                          # push(frontier, child)
                events.append((action, "push"))
            else:
                events.append((action, "skip"))
        return Step(node, added, kids, None, events)


# ##############################################################################
# UCS chạy từng bước - notebook Buoi6 (ucs.py)
# ##############################################################################

class UCSStepper(SearchAlgorithm):
    """frontier = heap các bộ (path_cost, thứ tự, node) của ucs.push / ucs.pop.

    Giống notebook: node con rẻ hơn được push THÊM (không xóa bản cũ); bản cũ khi lấy ra
    sẽ gặp `if node.state in explored: continue`.
    """
    name = "UCS"
    frontier_kind = "Priority Queue (path_cost nhỏ nhất)"
    check_goal_at_init = False                  # UCS chỉ kiểm tra goal khi lấy node ra

    def __init__(self, machine):
        super().__init__(machine)
        self.best_cost = {}                     # best_cost: chi phí nhỏ nhất đã biết của mỗi trạng thái
        self.prev_best = {}                     # id(node) -> best_cost cũ trước khi push node (để hoàn tác)
        self.entries = {}                       # id(node) -> bộ (path_cost, thứ tự, node) đã lấy khỏi heap
        self._order = None                      # cache: các node theo thứ tự sẽ pop (để vẽ bảng Frontier)

    def make_root(self):
        return ucs.Node(self.m.problem.initial_state)

    def goal_test(self, state):
        return ucs.is_goal(self.m.problem, state)

    def push(self, node):
        # best_cost[child.state] = child.path_cost ; push(frontier, child)
        # (root: best_cost = {node.state: 0} ; push(frontier, node))
        self.prev_best[id(node)] = self.best_cost.get(node.state)
        self.best_cost[node.state] = node.path_cost
        ucs.push(self.m.q, node)
        self._order = None

    def unpush(self, node):
        q = self.m.q
        i = next(i for i, e in enumerate(q) if e[2] is node)
        q[i] = q[-1]
        q.pop()
        heapq.heapify(q)
        prev = self.prev_best.pop(id(node))
        if prev is None:
            del self.best_cost[node.state]
        else:
            self.best_cost[node.state] = prev
        self._order = None

    def pop(self):
        entry = self.m.q[0]                     # bộ có path_cost nhỏ nhất = cái ucs.pop sẽ lấy
        self.entries[id(entry[2])] = entry
        ucs.pop(self.m.q)                       # node = pop(frontier)
        self._order = None

    def unpop(self, node):
        heapq.heappush(self.m.q, self.entries[id(node)])   # trả lại đúng bộ cũ (giữ thứ tự)
        self._order = None

    def frontier_slice(self, start, count):
        need = start + count
        if self._order is None or len(self._order) < min(need, len(self.m.q)):
            self._order = [e[2] for e in heapq.nsmallest(max(need, 64), self.m.q)]
        return self._order[start:need]

    def compute(self):
        m, problem = self.m, self.m.problem
        node = m.q[0][2]                        # node = pop(frontier)
        if node.state in m.eset:                # if node.state in explored:
            return Step(node, False, [], None, stale=True)     # continue
        if self.goal_test(node.state):          # if is_goal(problem, node.state):
            return Step(node, False, [], node)  #     return solution(node), node.path_cost

        # explored.add(node.state)
        kids, events, costs, best = [], [], [], {}
        for action in problem.actions(node.state):
            child = ucs.child_node(problem, node, action)
            costs.append(child.path_cost)
            known = best.get(child.state, self.best_cost.get(child.state, float("inf")))
            explored = child.state == node.state or child.state in m.eset
            # if child.state not in explored and child.path_cost < best_cost.get(child.state, float("inf")):
            if not explored and child.path_cost < known:
                best[child.state] = child.path_cost         # best_cost[child.state] = child.path_cost
                kids.append(child)                          # push(frontier, child)
                events.append((action, "push"))
            else:
                events.append((action, "skip"))
        return Step(node, True, kids, None, events, costs)


# ##############################################################################
# DLS chạy từng bước - notebook Buoi7 (dls.py)
# ##############################################################################

def _child_note(action, note=""):
    """Ghi chú của dòng sinh node con; môi trường partial thì kèm percept nhận được."""
    pc = percept_of(action)
    if pc is None:
        return note
    return fmt_percept(pc) + (f" · {note}" if note else "")


def _fmt_result(result):
    if result is None:
        return "None"
    if result == "cutoff":
        return '"cutoff"'
    return f"đường đi {len(result) - 1} bước"


class DLSStepper(SearchAlgorithm):
    """DLS đệ quy: không có frontier / explored như BFS-DFS-UCS.

    Bảng Frontier hiện NGĂN XẾP ĐỆ QUY (root ... node đang xét = các lời gọi recursive_DLS chưa return),
    bảng Empty hiện các node đã gọi theo thứ tự. Mỗi bước = 1 lời gọi recursive_DLS(node, ...), gồm cả các dòng
    chạy sau đó (return về hàm cha, xét action kế tiếp) cho tới ngay trước lời gọi đệ quy tiếp theo.
    """
    name = "DLS"
    frontier_kind = "Ngăn xếp đệ quy"
    check_goal_at_init = False                  # is_goal được kiểm tra bên trong recursive_DLS
    replay = True
    mod = dls                                   # module notebook chứa Node, is_goal, child_node, solution

    def __init__(self, machine):
        super().__init__(machine)
        self._events = None                     # generator chạy recursive_DLS, dừng ở từng dòng code
        self._pending = None                    # sự kiện "gọi đệ quy" đã đọc trước, thuộc về bước sau
        self._lim = machine.limit               # giới hạn độ sâu đang chạy

    def make_root(self):
        return self.mod.Node(self.m.problem.initial_state)

    def start(self, root):
        pass                                    # root chỉ vào ngăn xếp khi recursive_DLS(root, ...) được gọi

    def goal_test(self, state):
        return self.mod.is_goal(self.m.problem, state)

    def has_next(self):
        h = self.m.history
        return not (h and h[-1].final)

    def push(self, node):
        self.m.q.append(node)                   # vào hàm: thêm 1 lời gọi lên đỉnh ngăn xếp

    def unpush(self, node):
        self.m.q.pop()                          # return: lời gọi trên đỉnh ngăn xếp kết thúc

    def frontier_slice(self, start, count):
        q = self.m.q                            # đỉnh ngăn xếp (lời gọi đang chạy) đứng đầu
        top = len(q) - 1 - start
        return [q[top - i] for i in range(count)]

    # ---- chạy recursive_DLS của notebook, phát ra (tag dòng code, ghi chú, thao tác, dữ liệu) ở từng dòng
    def _run(self):
        m = self.m
        result = yield from self._rec(m.root, m.problem, m.limit)
        yield ("dls_return", f"→ {_fmt_result(result)}", "end", result)

    def _rec(self, node, problem, limit):
        label = "root" if node.action is None else node.action
        yield ("rec_def", f"node = {label}, limit = {limit}", "call", node)
        if self.mod.is_goal(problem, node.state):
            yield ("rec_goal", "True", None, None)
            yield ("rec_return_sol", "", "found", node)
            return self.mod.solution(node)
        yield ("rec_goal", "False", None, None)
        if limit == 0:
            yield ("rec_limit", "True", None, None)
            yield ("rec_return_cutoff", '"cutoff"', "ret", node)
            return "cutoff"
        yield ("rec_limit", "False", None, None)
        cutoff_occurred = False
        yield ("rec_flag_init", "", None, None)
        last_act = None
        for action in problem.actions(node.state):
            if percept_of(action) is None or act_of(action) != last_act:
                yield ("rec_for", f"action = '{act_of(action)}'", None, None)
            last_act = act_of(action)
            child = self.mod.child_node(problem, node, action)
            yield ("rec_child", _child_note(action, f"depth = {child.depth}"), None, None)
            yield ("rec_call", f"limit - 1 = {limit - 1}", None, None)
            result = yield from self._rec(child, problem, limit - 1)
            yield ("rec_call", f"result = {_fmt_result(result)}", None, None)
            if result == "cutoff":
                yield ("rec_is_cutoff", "True", None, None)
                cutoff_occurred = True
                yield ("rec_set_flag", "", None, None)
            else:
                yield ("rec_is_cutoff", "False", None, None)
                if result is not None:
                    yield ("rec_not_none", "True", None, None)
                    yield ("rec_return_result", "", "ret", node)
                    return result
                yield ("rec_not_none", "False", None, None)
        if cutoff_occurred:
            yield ("rec_if_flag", "True", None, None)
            yield ("rec_return_cutoff2", '"cutoff"', "ret", node)
            return "cutoff"
        yield ("rec_if_flag", "False", None, None)
        yield ("rec_return_none", "None", "ret", node)
        return None

    def _track(self, ev):
        if ev[0] == "ids_for" and isinstance(ev[3], int):     # IDS: bắt đầu lần lặp với limit mới
            self._lim = ev[3]

    def compute(self):
        if self._events is None:
            self._events = self._run()
        trace, ops, rets = [], [], []
        ev, self._pending = self._pending, None
        while ev is None:                       # (IDS) các dòng chạy trước lời gọi đệ quy đầu tiên
            e = next(self._events)
            self._track(e)
            if e[2] == "call":
                ev = e
            else:
                trace.append((e[0], e[1]))
                ops.append(e[2])
        tag, note, op, node = ev                # 1 lời gọi recursive_DLS(node, ...)
        lim = self._lim
        trace.append((tag, note))
        ops.append("call")
        goal, final, result = None, False, None
        for tag, note, op, data in self._events:
            self._track((tag, note, op, data))
            if op == "call":                    # lời gọi đệ quy kế tiếp -> thuộc bước sau
                self._pending = (tag, note, op, data)
                break
            trace.append((tag, note))
            ops.append(op)
            if op == "ret":
                rets.append(data)
            elif op == "found":                 # return solution(node) -> dừng, ngăn xếp = đường đi
                goal = data
                break
            elif op == "end":                   # DLS() trả về "cutoff" / None
                final, result = True, data
                break
        st = Step(node, True, [node], goal)
        st.trace, st.ops, st.rets, st.final, st.result, st.lim = trace, ops, rets, final, result, lim
        st.costs = getattr(node, "f", None)     # RBFS: giá trị f của node tại lúc được gọi
        st.exhaust = final and goal is None
        return st


# ##############################################################################
# IDS chạy từng bước - notebook Buoi8 IDS (ids.py)
# ##############################################################################

class IDSStepper(DLSStepper):
    """IDS = gọi lại DLS với limit = 0, 1, 2, ... Mỗi lần lặp mới, bảng Empty (các node đã gọi) được làm mới."""
    name = "IDS"
    mod = ids
    max_depth = 50                              # giống giá trị mặc định IDS(problem, max_depth = 50)

    def __init__(self, machine):
        super().__init__(machine)
        self._lim = 0

    def _run(self):
        problem = self.m.problem
        for depth in range(self.max_depth + 1):
            # for depth in range(max_depth + 1):   (lần lặp mới -> làm mới bảng Empty)
            yield ("ids_for", f"depth = {depth}", "restart" if depth else None, depth)
            yield ("ids_call", f"DLS(problem, {depth})", None, None)
            yield ("dls_def", f"limit = {depth}", None, None)
            node = self.m.root if depth == 0 else self.mod.Node(problem.initial_state)
            yield ("dls_node", "node = root", None, None)
            yield ("dls_return", "gọi recursive_DLS(root)", None, None)
            result = yield from self._rec(node, problem, depth)
            yield ("dls_return", f"→ {_fmt_result(result)}", None, None)
            yield ("ids_call", f"result = {_fmt_result(result)}", None, None)
            if result != "cutoff":
                yield ("ids_check", "True", None, None)
                yield ("ids_return", f"depth = {depth}", "end", result)
                return
            yield ("ids_check", "False", None, None)
        yield ("ids_for", "hết vòng lặp", None, None)
        yield ("ids_return_none", f"max_depth = {self.max_depth}", "end", None)


# ##############################################################################
# RBFS chạy từng bước - notebook Buoi9 (rbfs.py)
# ##############################################################################

def fmt_f(v):
    """Giá trị f để hiển thị: số nguyên hoặc ∞."""
    return "∞" if v == float("inf") else str(v)


class RBFSStepper(DLSStepper):
    """RBFS đệ quy: Frontier = ngăn xếp đệ quy (các lời gọi RBFS_recursive chưa return).

    Mỗi bước = 1 lời gọi RBFS_recursive(problem, node, f_limit). Giá trị f của các node thay đổi trong lúc chạy
    (backed-up), nên f hiển thị trên thẻ là f tại lúc node được gọi, và được hoàn tác đúng khi bấm Prev."""
    name = "RBFS"
    frontier_kind = "Ngăn xếp đệ quy (f_limit)"
    mod = rbfs

    def __init__(self, machine):
        super().__init__(machine)
        self._lim = float("inf")
        self.f_at = {}                          # id(node) -> f của node ở lần được gọi gần nhất (để vẽ thẻ)

    def on_call(self, st, undo):
        key = id(st.popped)
        if not undo:
            st.saved = self.f_at.get(key)
            self.f_at[key] = st.costs
        elif st.saved is None:
            self.f_at.pop(key, None)
        else:
            self.f_at[key] = st.saved

    def _run(self):
        m, mod = self.m, self.mod
        problem, node = m.problem, m.root
        node.f = mod.f(problem, node)                       # node.f = f(problem, node)
        result, _ = yield from self._rec_rbfs(problem, node, float("inf"))
        # (chỉ tới đây khi thất bại: tìm thấy goal thì app dừng ngay ở `return node, node.f`)
        yield ("rbfs_call", "result = None", None, None)
        yield ("rbfs_if_none", "True", None, None)
        yield ("rbfs_return_none", "", "end", None)

    def _rec_rbfs(self, problem, node, f_limit):
        mod = self.mod
        label = "root" if node.action is None else node.action
        self._lim = f_limit                                 # f_limit của lời gọi này (đọc trong compute)
        yield ("rb_def", f"node = {label}, f = {fmt_f(node.f)}, f_limit = {fmt_f(f_limit)}", "call", node)
        if mod.is_goal(problem, node.state):
            yield ("rb_goal", "True", None, None)
            yield ("rb_return_goal", f"f = {fmt_f(node.f)}", "found", node)
            return node, node.f
        yield ("rb_goal", "False", None, None)

        successors = mod.expand(problem, node)
        yield ("rb_expand", f"{len(successors)} node con", None, None)
        if len(successors) == 0:
            yield ("rb_if_empty", "True", None, None)
            yield ("rb_return_inf", "f = ∞", "ret", node)
            return None, float("inf")
        yield ("rb_if_empty", "False", None, None)

        for child in successors:
            yield ("rb_for_child", f"child = {child.action}", None, None)
            fc = mod.f(problem, child)
            child.f = max(fc, node.f)
            yield ("rb_set_f", f"max({fmt_f(fc)}, {fmt_f(node.f)}) = {fmt_f(child.f)}", None, None)

        while True:
            yield ("rb_while", "True", None, None)
            successors.sort(key=lambda n: n.f)
            yield ("rb_sort", " ".join(f"{c.action}:{fmt_f(c.f)}" for c in successors), None, None)
            best = successors[0]
            yield ("rb_best", f"best = {best.action}, f = {fmt_f(best.f)}", None, None)
            if best.f > f_limit:
                yield ("rb_if_over", f"True · {fmt_f(best.f)} > {fmt_f(f_limit)}", None, None)
                yield ("rb_return_fail", f"f = {fmt_f(best.f)}", "ret", node)
                return None, best.f
            yield ("rb_if_over", f"False · {fmt_f(best.f)} ≤ {fmt_f(f_limit)}", None, None)

            if len(successors) > 1:
                yield ("rb_if_alt", "True", None, None)
                alternative = successors[1].f
                yield ("rb_alt", f"alternative = {fmt_f(alternative)}", None, None)
            else:
                yield ("rb_if_alt", "False", None, None)
                alternative = float("inf")
                yield ("rb_alt_inf", "alternative = ∞", None, None)

            new_limit = min(f_limit, alternative)
            yield ("rb_call", f"f_limit = min({fmt_f(f_limit)}, {fmt_f(alternative)}) = {fmt_f(new_limit)}", None, None)
            result, best.f = yield from self._rec_rbfs(problem, best, new_limit)
            self._lim = f_limit                             # quay lại lời gọi này
            yield ("rb_call", f"result = {'goal' if result is not None else 'None'}, best.f = {fmt_f(best.f)}",
                   None, None)

            if result is not None:
                yield ("rb_if_result", "True", None, None)
                yield ("rb_return_result", "", "ret", node)
                return result, best.f
            yield ("rb_if_result", "False", None, None)


# ##############################################################################
# GBFS / A* chạy từng bước - notebook Buoi8 GBFS (gbfs.py) / A* (astar.py)
# ##############################################################################

class GBFSStepper(SearchAlgorithm):
    """frontier = list các cặp (độ ưu tiên, node) của notebook: insert thêm vào cuối, pop lấy độ ưu tiên nhỏ nhất
    (bằng nhau thì node vào trước ra trước), node con tốt hơn node cùng state trong frontier thì remove + insert."""
    name = "GBFS"
    frontier_kind = "Priority Queue (h nhỏ nhất)"
    prio_name = "h"
    check_goal_at_init = False                  # chỉ kiểm tra goal khi lấy node ra
    replay = True                               # thứ tự remove / insert trong 1 vòng ảnh hưởng vị trí -> chạy lại từng thao tác
    mod = gbfs

    def __init__(self, machine):
        super().__init__(machine)
        self.where = {}                         # id(node) -> (vị trí, phần tử) khi bị pop / remove (để hoàn tác)
        self._order = None                      # cache: các node theo thứ tự sẽ pop (để vẽ bảng Frontier)

    def priority(self, node):
        return self.mod.h(self.m.problem, node)            # GBFS: h(n)

    def make_root(self):
        return self.mod.Node(self.m.problem.initial_state)

    def goal_test(self, state):
        return self.mod.is_goal(self.m.problem, state)

    def push(self, node):
        self.mod.insert(self.m.q, node, self.priority(node))     # insert(frontier, child, h(problem, child))
        self._order = None

    def unpush(self, node):
        self.m.q.pop()                          # node vừa insert luôn nằm cuối list
        self._order = None

    @staticmethod
    def _best(q):
        best = 0                                # giống hàm pop của notebook
        for i in range(1, len(q)):
            if q[i][0] < q[best][0]:
                best = i
        return best

    def pop(self):
        q = self.m.q
        i = self._best(q)
        self.where[id(q[i][1])] = (i, q[i])
        self.mod.pop(q)                         # node = pop(frontier)
        self._order = None

    def unpop(self, node):
        i, entry = self.where[id(node)]
        self.m.q.insert(i, entry)
        self._order = None

    def remove(self, node):
        q = self.m.q
        i = next(i for i, e in enumerate(q) if e[1] is node)
        self.where[id(node)] = (i, q[i])
        self.mod.remove(q, node)                # remove(frontier, existing)
        self._order = None

    def restore(self, node):
        i, entry = self.where[id(node)]
        self.m.q.insert(i, entry)
        self._order = None

    def frontier_slice(self, start, count):
        if self._order is None:
            q = self.m.q
            self._order = [q[i][1] for i in sorted(range(len(q)), key=lambda i: (q[i][0], i))]
        return self._order[start:start + count]

    def compute(self):
        """Chạy thử 1 vòng `while` trên bản sao frontier bằng đúng các hàm của notebook."""
        m, problem, mod = self.m, self.m.problem, self.mod
        fr = list(m.q)
        node = mod.pop(fr)                                          # node = pop(frontier)
        if mod.is_goal(problem, node.state):                        # if is_goal(problem, node.state):
            st = Step(node, False, [], node)                        #     return solution(node), node.path_cost
            st.costs = self.priority(node)
            return st

        def in_explored(state):                                     # (explored lúc này đã có node.state)
            return state == node.state or state in m.eset

        kids, removed, events, prios = [], [], [], []
        for action in problem.actions(node.state):
            child = mod.child_node(problem, node, action)
            pc = self.priority(child)
            if not in_explored(child.state) and not mod.in_frontier(fr, child.state):
                mod.insert(fr, child, pc)
                kids.append(child)
                events.append((action, "push"))
                prios.append((child, pc, None))
            elif mod.in_frontier(fr, child.state):
                existing = mod.find(fr, child.state)
                pe = self.priority(existing)
                if pc < pe:
                    mod.remove(fr, existing)
                    mod.insert(fr, child, pc)
                    removed.append(existing)
                    kids.append(child)
                    events.append((action, "replace"))
                else:
                    events.append((action, "worse"))
                prios.append((child, pc, pe))
            else:
                events.append((action, "skip"))
                prios.append((child, pc, None))
        st = Step(node, node.state not in m.eset, kids, None, events)
        st.removed, st.prios, st.costs = removed, prios, self.priority(node)
        st.exhaust = len(fr) == 0
        return st


class AStarStepper(GBFSStepper):
    name = "A*"
    frontier_kind = "Priority Queue (f = g + h nhỏ nhất)"
    prio_name = "f"
    mod = astar

    def priority(self, node):
        return self.mod.f(self.m.problem, node)            # A*: f(n) = g(n) + h(n)


# ##############################################################################
# Tìm kiếm cục bộ - notebook Buoi10 Hill Climbing / Simulated Annealing
# ##############################################################################

class StateNode:
    """Notebook tìm kiếm cục bộ chỉ làm việc với trạng thái; app gói trạng thái vào node (parent, action)
    để vẽ bảng và đường đi giống các thuật toán khác."""
    __slots__ = ("state", "parent", "action")

    def __init__(self, state, parent=None, action=None):
        self.state = state
        self.parent = parent
        self.action = action


class LocalSearchStepper(SearchAlgorithm):
    """Không có frontier / explored: m.current = trạng thái current, bảng Frontier = các successor của current
    (successor được chọn đứng đầu), bảng Empty = các trạng thái đã đi qua. Mỗi bước = 1 vòng `while`."""
    check_goal_at_init = False
    replay = True
    mod = hill_climbing

    def make_root(self):
        return StateNode(self.m.problem.initial_state)          # current = problem.initial_state

    def start(self, root):
        pass

    def after_init(self):
        self.m._explore(self.m.root)                            # path = [current]
        self.m.current = self.m.root

    def goal_test(self, state):
        return self.mod.is_goal(self.m.problem, state)

    def has_next(self):
        h = self.m.history
        return not (h and h[-1].final)

    def frontier_slice(self, start, count):
        return self.m.q[start:start + count]

    def _succ_nodes(self, node):
        """successors(problem, current) của notebook, kèm tên hành động để hiển thị."""
        problem = self.m.problem
        states = self.mod.successors(problem, node.state)
        acts = problem.actions(node.state)
        return states, [StateNode(st, node, a) for st, a in zip(states, acts)]

    def _finish(self, st, node, trace, ops, tag, note):
        """return current, ... : kết thúc thuật toán (tới goal -> found, không thì dừng)."""
        goal = self.goal_test(node.state)
        trace.append((tag, note))
        ops.append("found" if goal else "end")
        st.goal = node if goal else None
        st.final, st.result = True, ("goal" if goal else "stop")
        st.exhaust = not goal


class HillClimbingStepper(LocalSearchStepper):
    name = "HC"
    frontier_kind = "Successors theo VALUE"
    mod = hill_climbing

    def compute(self):
        m, problem = self.m, self.m.problem
        node = m.current                                        # current
        states, kids = self._succ_nodes(node)
        neighbor = max(states, key=problem.value)               # neighbor = max(successors(...), key=problem.value)
        best = next(k for k in kids if k.state == neighbor)
        order = [best] + [k for k in sorted(kids, key=lambda k: -problem.value(k.state)) if k is not best]
        vn, vc = problem.value(neighbor), problem.value(node.state)
        st = Step(node, False, order, None)
        st.costs = {"value": vc}
        trace = [("hc_while", "True"), ("hc_max", f"neighbor = {best.action}, VALUE = {vn}"),
                 ("hc_if", f"{vn} <= {vc} → {vn <= vc}")]
        ops = [None, "succ", None]
        if vn <= vc:                                            # return current, path
            self._finish(st, node, trace, ops, "hc_return", f"VALUE = {vc}")
        else:
            trace += [("hc_move", f"current = {best.action}, VALUE = {vn}"), ("hc_append", f"len(path) = {len(m.explored) + 1}")]
            ops += ["move", "path"]
            st.rets = [best]
        st.trace, st.ops = trace, ops
        return st


class SimulatedAnnealingStepper(LocalSearchStepper):
    name = "SA"
    frontier_kind = "Successor ngẫu nhiên"
    mod = simulated_annealing
    seed = 24110080                     # giống notebook: random.seed(24110080) -> chạy ra cùng kết quả

    def __init__(self, machine):
        super().__init__(machine)
        self.rng = random.Random(self.seed)     # random riêng (cùng dãy số với random.seed của notebook)

    def compute(self):
        m, problem, mod = self.m, self.m.problem, self.mod
        node = m.current
        t = len(m.history) + 1                                  # t = 1, 2, ... (mỗi vòng t += 1)
        T = mod.schedule(t)                                     # T = schedule(t)
        moves = len(m.explored) - 1
        st = Step(node, False, [], None)
        st.costs = {"t": t, "T": T, "value": problem.value(node.state), "moves": moves}
        trace = [("sa_while", "True"), ("sa_T", f"t = {t}, T = {T:.4f}" if T else f"t = {t}, T = 0")]
        ops = [None, None]
        if T == 0:                                              # if T == 0: return current, moves
            trace.append(("sa_if_T0", "True"))
            ops.append(None)
            self._finish(st, node, trace, ops, "sa_return", f"moves = {moves}")
            st.trace, st.ops = trace, ops
            return st
        trace.append(("sa_if_T0", "False"))
        ops.append(None)

        states, kids = self._succ_nodes(node)
        next_state = self.rng.choice(states)                    # next_state = random.choice(successors(...))
        chosen = next(k for k in kids if k.state == next_state)
        st.kids = [chosen] + [k for k in kids if k is not chosen]
        vn, vc = problem.value(next_state), problem.value(node.state)
        delta = vn - vc
        trace += [("sa_choice", f"next = {chosen.action}, VALUE = {vn}"), ("sa_delta", f"delta = {vn} - ({vc}) = {delta}")]
        ops += ["succ", None]
        if delta > 0:
            trace += [("sa_if_better", "True"), ("sa_move1", f"current = {chosen.action}"),
                      ("sa_inc1", f"moves = {moves + 1}")]
            ops += [None, "move", "path"]
            st.rets = [chosen]
        else:
            r = self.rng.random()                               # random.random() < math.exp(delta / T)
            prob = math.exp(delta / T)
            trace += [("sa_if_better", "False"), ("sa_if_prob", f"{r:.3f} < {prob:.3f} → {r < prob}")]
            ops += [None, None]
            if r < prob:
                trace += [("sa_move2", f"current = {chosen.action}"), ("sa_inc2", f"moves = {moves + 1}")]
                ops += ["move", "path"]
                st.rets = [chosen]
        trace.append(("sa_t_inc", f"t = {t + 1}"))
        ops.append(None)
        st.trace, st.ops = trace, ops
        return st


# ##############################################################################
# Local Beam Search - notebook Buoi11 (local_beam_search.py)
# ##############################################################################

class LocalBeamStepper(LocalSearchStepper):
    """Bắt đầu từ k trạng thái NGẪU NHIÊN (problem.random_state, seed 24110080 như notebook), không dùng trạng thái
    đầu của bảng nhập. m.q = k trạng thái hiện tại (beam), bảng Empty = all_successors đã sắp xếp theo VALUE."""
    name = "LBS"
    frontier_kind = "Beam (k trạng thái)"
    mod = local_beam_search
    seed = 24110080
    max_iterations = 1000

    def __init__(self, machine):
        super().__init__(machine)
        self.parent = {}                        # parent: trạng thái -> trạng thái cha (để in đường đi)
        self.nodes = {}                         # trạng thái -> node (đường đi = chuỗi node cha)

    def _node(self, state, parent_state):
        node = self.nodes.get(state)
        if node is None:
            pn = self.nodes.get(parent_state) if parent_state is not None else None
            act = None
            if pn is not None:
                problem = self.m.problem
                act = next((a for a in problem.actions(parent_state) if problem.result(parent_state, a) == state), None)
            node = self.nodes[state] = StateNode(state, pn, act)
        return node

    def after_init(self):
        m = self.m
        # states = [problem.random_state() for _ in range(k)]   (random.seed(24110080) như notebook;
        # dùng tạm random toàn cục rồi trả lại trạng thái cũ để không ảnh hưởng phần khác của app)
        saved = random.getstate()
        random.seed(self.seed)
        states = [m.problem.random_state() for _ in range(m.limit)]
        random.setstate(saved)
        for st in states:                       # parent = {s: None for s in states}
            self.parent[st] = None
        m.q = [self._node(st, None) for st in states]
        m.current = m.q[0]

    def frontier_slice(self, start, count):
        return self.m.q[start:start + count]

    def compute(self):
        m, problem, mod = self.m, self.m.problem, self.mod
        it = len(m.history)                                     # for iteration in range(max_iterations)
        st = Step(m.current, False, [], None)
        if it >= self.max_iterations:
            st.trace, st.ops = [("lbs_return_none2", "hết max_iterations")], ["end"]
            st.final, st.exhaust, st.result = True, True, None
            return st
        states = [n.state for n in m.q]
        values = [problem.value(x) for x in states]
        st.costs = values
        trace = [("lbs_for", f"iteration = {it}"), ("lbs_print", f"VALUE = {values}"),
                 ("lbs_for_s", f"{len(states)} trạng thái")]
        ops = [None, None, None]
        goal_s = next((x for x in states if mod.is_goal(problem, x)), None)
        if goal_s is not None:                                  # return s, trace(parent, s)
            trace += [("lbs_goal", "True"), ("lbs_return", f"VALUE = {problem.value(goal_s)}")]
            ops += [None, "found"]
            st.goal = self.nodes[goal_s]
            st.final, st.result = True, "goal"
            st.trace, st.ops = trace, ops
            return st
        trace.append(("lbs_goal", "False"))
        ops.append(None)

        all_successors, total, new_parent = [], 0, 0
        for x in states:
            for child in mod.successors(problem, x):
                total += 1
                if child not in all_successors:
                    all_successors.append(child)
                    if child not in self.parent:
                        self.parent[child] = x
                        new_parent += 1
                        self._node(child, x)
        trace += [("lbs_all_init", ""), ("lbs_for_s2", f"{len(states)} trạng thái"),
                  ("lbs_for_child", f"{total} successor"), ("lbs_if_new", f"{len(all_successors)} khác nhau"),
                  ("lbs_append", ""), ("lbs_if_parent", f"{new_parent} chưa có cha"), ("lbs_set_parent", "")]
        ops += [None] * 7
        if len(all_successors) == 0:
            trace += [("lbs_if_empty", "True"), ("lbs_return_none", "")]
            ops += [None, "end"]
            st.final, st.exhaust, st.result = True, True, None
            st.trace, st.ops = trace, ops
            return st
        trace.append(("lbs_if_empty", "False"))
        ops.append(None)
        all_successors.sort(key=problem.value, reverse=True)    # sắp xếp theo VALUE giảm dần
        k = m.limit
        st.kids = [self.nodes[x] for x in all_successors]       # bảng Empty: all_successors đã sắp xếp
        st.rets = st.kids[:k]                                   # states = all_successors[:k]
        trace += [("lbs_sort", "VALUE: " + ", ".join(str(problem.value(x)) for x in all_successors[:12])
                   + (" …" if len(all_successors) > 12 else "")),
                  ("lbs_select", f"states = {min(k, len(all_successors))} trạng thái tốt nhất")]
        ops += ["cands", "beam"]
        st.trace, st.ops = trace, ops
        return st


# ##############################################################################
# AND-OR Search - notebook Buoi11 (and_or_search.py)
# ##############################################################################

def fmt_vac(state):
    """format_state của notebook: (Room A, A: Dirty, B: Clean)."""
    return and_or_search.format_state(state)


def results_deterministic(state, action):
    """Vacuum thường (hành động xác định) viết dưới dạng results của AND-OR."""
    return [bfs_belief.result_vacuum(state, action)]


def belief_and_results(q, results):
    """RESULTS(belief, action) cho AND-OR: PREDICT với mọi kết quả có thể của results(), rồi tách theo percept.
    Trả về danh sách belief (sensorless: đúng 1 belief)."""
    def f(belief, action):
        out = bfs_belief.make_belief([r for st in belief
                                      for r in (results(st, action) if action in q.actions(st) else [st])])
        if q.percept is None:
            return [out]
        percepts = []
        for st in out:
            if q.percept(st) not in percepts:
                percepts.append(q.percept(st))
        return [bfs_belief.update(q, out, pc) for pc in percepts]
    return f


class AndOrStepper(DLSStepper):
    """Mỗi bước = 1 lời gọi OR_SEARCH(problem, state, path). Bảng Frontier = ngăn xếp các lời gọi OR_SEARCH
    đang chạy, bảng Empty = các trạng thái đã gọi OR_SEARCH. Kết quả = kế hoạch có điều kiện (cây if).
    Chỉ dùng cho Vacuum (results trả về danh sách kết quả); m.limit = "erratic" hoặc "slide" chọn hàm results."""
    name = "AO"
    frontier_kind = "Ngăn xếp OR_SEARCH"
    mod = and_or_search

    def __init__(self, machine):
        super().__init__(machine)
        m = machine
        results = {"slide": self.mod.results_slide_vacuum, "deterministic": results_deterministic}.get(
            m.limit, self.mod.results_erratic_vacuum)
        self.q = getattr(m.problem, "q", None)  # khác None: state là belief (môi trường partial / sensorless)
        self.results0 = results                 # results trên trạng thái vật lý
        actions = m.problem.actions
        st0 = m.problem.initial_state
        self.ok = isinstance(st0[0], str)       # chỉ Vacuum: state = ("A", (...))
        if self.q is not None:
            self.ok = m.problem.game == "vacuum"
            actions = lambda b: bfs_belief.belief_actions(self.q, b)
            results = belief_and_results(self.q, results)
        # Problem của notebook: Problem(initial, goal, actions_vacuum, results_...)
        self.p = self.mod.Problem(m.problem.initial_state, m.problem.goal_condition, actions, results)

    def fmt(self, state):
        if self.q is None:
            return fmt_vac(state)
        pc = belief_percept(self.q.percept, state) if self.q.percept else None
        return (f"{fmt_percept(pc)} · " if pc else "") + f"{len(state)} trạng thái"

    def make_root(self):
        return StateNode(self.m.problem.initial_state)

    def goal_test(self, state):
        return self.mod.is_goal(self.p, state)

    def has_next(self):
        return self.ok and super().has_next()

    def _run(self):
        plan = yield from self._or(self.m.root, [])
        yield ("ao_call", f"→ {'kế hoạch' if plan is not None else 'None'}", "end", plan)

    def _or(self, node, path):
        p, mod, state = self.p, self.mod, node.state
        yield ("or_def", f"{self.fmt(state)}, path: {len(path)}", "call", node)
        if mod.is_goal(p, state):                               # S2
            yield ("or_goal", "True", None, None)
            yield ("or_return_goal", "[]", "ret", node)
            return []
        yield ("or_goal", "False", None, None)
        if state in path:                                       # vòng lặp -> thất bại
            yield ("or_in_path", "True", None, None)
            yield ("or_return_loop", "None", "ret", node)
            return None
        yield ("or_in_path", "False", None, None)
        for action in p.actions(state):                         # S3
            yield ("or_for", f"action = '{action}'", None, None)
            outs = p.results(state, action)                     # S4
            yield ("or_and_call", f"results: {len(outs)} {'trạng thái' if self.q is None else 'belief'}", None, None)
            plan = yield from self._and(outs, [state] + path, node, action)
            yield ("or_and_call", f"plan = {'None' if plan is None else 'có kế hoạch'}", None, None)
            if plan is not None:                                # S6
                yield ("or_if_plan", "True", None, None)
                yield ("or_return_plan", f"[{action}, …]", "ret", node)
                return [action, plan]
            yield ("or_if_plan", "False", None, None)           # S7
        yield ("or_return_none", "None", "ret", node)           # S8
        return None

    def _and(self, states, path, parent, action):
        yield ("and_def", f"{len(states)} kết quả", None, None)
        plans = {}
        yield ("and_plans_init", "", None, None)
        for st in states:                                       # S5
            yield ("and_for", f"s = {self.fmt(st)}", None, None)
            child = StateNode(st, parent, action)
            plan = yield from self._or(child, path)
            yield ("and_or_call", f"plan = {'None' if plan is None else 'có kế hoạch'}", None, None)
            if plan is None:
                yield ("and_if_none", "True", None, None)
                yield ("and_return_none", "None", None, None)
                return None
            yield ("and_if_none", "False", None, None)
            plans[st] = plan
            yield ("and_set", "", None, None)
        yield ("and_return", f"{len(plans)} nhánh", None, None)
        return plans

    def compute(self):
        st = super().compute()
        if st.final and st.result is not None:  # AND_OR_SEARCH trả về kế hoạch -> "tìm thấy"
            st.goal = self.m.root
            st.exhaust = False
            st.ops[-1] = "found"
        return st


# ##############################################################################
# Danh sách thuật toán: tên -> lớp (thêm thuật toán mới: thêm 1 dòng ở đây)
# ##############################################################################

ALGORITHMS = {cls.name: cls for cls in (BFSStepper, DFSStepper, UCSStepper, DLSStepper, IDSStepper,
                                         GBFSStepper, AStarStepper, RBFSStepper, HillClimbingStepper,
                                         SimulatedAnnealingStepper, LocalBeamStepper, AndOrStepper)}


# ##############################################################################
# SearchMachine: Next / Prev theo dòng code hoặc theo vòng lặp
# ##############################################################################

# tag dòng code -> thao tác lên frontier / explored khi chạy từng dòng
_TAG_OP = {"pop": "pop", "explored_add": "add", "push_child": "push",
           "return_child": "found", "return_pop": "found",
           "remove_old": "remove", "replace_child": "push"}         # GBFS / A*: thay node cũ trong frontier


class SearchMachine:
    """Vị trí hiện tại = (cursor, sub): đã chạy xong `cursor` vòng lặp, và đã chạy `sub` dòng
    của vòng lặp kế tiếp (sub = 0 nghĩa là chưa bắt đầu vòng đó)."""

    def __init__(self, problem, algo, tracer=None, limit=None):
        self.problem = problem
        self.algo = algo                      # tên thuật toán, khóa trong ALGORITHMS
        self.limit = limit                    # DLS: giới hạn độ sâu
        self.tracer = tracer                  # (algo, step, exhausted_after) -> [(tag, note)]
        self.sub = 0
        self.q = []                           # frontier: Queue / Stack (list) hoặc heap của UCS
        self.strategy = ALGORITHMS[algo](self)
        self.root = self.strategy.make_root()
        self.strategy.start(self.root)
        self.fcount = Counter({self.root.state: 1})
        self.explored = []                    # theo thứ tự thăm
        self.enodes = []                      # node tương ứng với từng state trong explored (để biết chi phí)
        self.eset = set()
        self.history = []
        self.cursor = 0
        self.current = None
        self.found = None
        self.strategy.after_init()
        if self.strategy.check_goal_at_init and self.strategy.goal_test(self.root.state):
            self.current = self.root
            self.found = self.root

    # ---- thông tin
    @property
    def frontier_len(self):
        return len(self.q)

    @property
    def exhausted(self):
        return (self.found is None and self.sub == 0 and self.cursor == len(self.history)
                and not self.strategy.has_next())

    @property
    def iteration(self):
        """Số thứ tự vòng lặp đang chạy / vừa chạy xong."""
        return self.cursor + (1 if self.sub else 0)

    def can_next(self):
        return self.found is None and (self.sub > 0 or self.cursor < len(self.history) or self.strategy.has_next())

    def can_prev(self):
        return self.cursor > 0 or self.sub > 0

    def last_step(self):
        return self.history[self.cursor - 1] if self.cursor > 0 else None

    def active_step(self):
        """Vòng lặp đang chạy dở, hoặc vòng vừa chạy xong."""
        if self.sub:
            return self.history[self.cursor]
        return self.last_step()

    def active_pos(self):
        """(step, chỉ số dòng vừa chạy trong trace của step) - None nếu chưa chạy vòng nào."""
        if self.sub:
            st = self.history[self.cursor]
            return st, self.sub - 1
        st = self.last_step()
        if st is None:
            return None, -1
        return st, len(self.trace_of(st)) - 1

    def pushed_kids(self):
        """Các node con đã được đẩy vào frontier trong vòng lặp đang xét (theo số dòng đã chạy)."""
        st, i = self.active_pos()
        if st is None:
            return []
        ops = self.ops_of(st)
        n = sum(1 for o in ops[:i + 1] if o in ("push", "call"))
        return st.kids[:n]

    def added_in_active(self):
        st, i = self.active_pos()
        if st is None or not st.added:
            return False
        return any(o in ("add", "call", "path", "cands") for o in self.ops_of(st)[:i + 1])

    def trace_of(self, st):
        if st.trace is None:
            st.trace = self.tracer(self.algo, st, st.exhaust) if self.tracer else []
        return st.trace

    def ops_of(self, st):
        if st.ops is None:
            st.ops = [_TAG_OP.get(tag) for tag, _ in self.trace_of(st)]
        return st.ops

    def frontier_slice(self, start, count):
        """Các node trong frontier theo thứ tự SẼ ĐƯỢC LẤY RA (đầu queue / đỉnh stack / g nhỏ nhất trước)."""
        n = self.frontier_len
        if start >= n:
            return []
        return self.strategy.frontier_slice(start, min(count, n - start))

    def explored_slice(self, start, count):
        """Các state đã thăm, mới nhất trước."""
        m = len(self.explored)
        if start >= m:
            return []
        count = min(count, m - start)
        top = m - 1 - start
        return [self.explored[top - i] for i in range(count)]

    def path_states(self):
        return ucs.solution(self.found) if self.found else []

    def path_actions(self):
        return solution_actions(self.found) if self.found else []

    # ---- điều khiển
    def next(self):
        """Chạy hết vòng lặp hiện tại (nếu đang chạy dở thì chạy nốt các dòng còn lại)."""
        if not self.can_next():
            return False
        if self.sub:
            while self.sub:
                self.line_next()
            return True
        if self.cursor < len(self.history):
            step = self.history[self.cursor]
        else:
            step = self._new_step()
        self._apply(step)
        return True

    def prev(self):
        """Lùi về đầu vòng lặp đang chạy dở, hoặc hoàn tác cả vòng lặp trước đó."""
        if not self.can_prev():
            return False
        if self.sub:
            while self.sub:
                self.line_prev()
            return True
        self._undo(self.history[self.cursor - 1])
        return True

    def line_next(self):
        """Chạy đúng 1 dòng code tiếp theo."""
        if not self.can_next():
            return False
        if self.sub == 0 and self.cursor == len(self.history):
            self._new_step()
        st = self.history[self.cursor]
        ops = self.ops_of(st)
        self._op(st, ops[self.sub], ops, self.sub, undo=False)
        self.sub += 1
        if self.sub >= len(ops):
            self.sub = 0
            self.cursor += 1
        return True

    def line_prev(self):
        """Lùi lại đúng 1 dòng code."""
        if not self.can_prev():
            return False
        if self.sub == 0:
            self.cursor -= 1
            self.sub = len(self.ops_of(self.history[self.cursor]))
        st = self.history[self.cursor]
        ops = self.ops_of(st)
        self.sub -= 1
        self._op(st, ops[self.sub], ops, self.sub, undo=True)
        return True

    def run_to_end(self, max_steps=400000, budget=6.0):
        """Chạy liên tục đến khi tìm thấy goal / hết frontier. Trả về số bước đã chạy."""
        t0 = time.time()
        n = 0
        while self.can_next() and n < max_steps:
            self.next()
            n += 1
            if (n & 1023) == 0 and time.time() - t0 > budget:
                break
        return n

    # ---- nội bộ
    def _new_step(self):
        step = self.strategy.compute()
        if not self.strategy.replay:
            step.exhaust = step.goal is None and self.frontier_len - 1 + len(step.kids) == 0
        self.history.append(step)
        return step

    def _op(self, st, op, ops, i, undo):
        """Thực hiện (hoặc hoàn tác) thao tác của dòng thứ i trong vòng lặp st."""
        if op is None:
            return
        if op == "pop":
            if not undo:
                self.strategy.pop()
                self.fcount[st.popped.state] -= 1
                self.current = st.popped
            else:
                self.strategy.unpop(st.popped)
                self.fcount[st.popped.state] += 1
                self.current = self.history[self.cursor - 1].popped if self.cursor > 0 else None
        elif op == "add":
            if st.added:
                if not undo:
                    self._explore(st.popped)
                else:
                    self._unexplore(st.popped)
        elif op == "push":
            j = sum(1 for o in ops[:i] if o == "push")
            self._add_kid(st.kids[j]) if not undo else self._del_kid(st.kids[j])
        elif op == "found":
            self.found = None if undo else st.goal
        elif op == "call":                    # DLS: vào recursive_DLS(node) -> lên đỉnh ngăn xếp, ghi vào Empty
            if not undo:
                self.strategy.push(st.popped)
                self._explore(st.popped)
                self.current = st.popped
            else:
                self.strategy.unpush(st.popped)
                self._unexplore(st.popped)
                self.current = self.history[self.cursor - 1].popped if self.cursor > 0 else None
            self.strategy.on_call(st, undo)
        elif op == "remove":                  # GBFS / A*: remove(frontier, existing)
            j = sum(1 for o in ops[:i] if o == "remove")
            old = st.removed[j]
            if not undo:
                self.strategy.remove(old)
                self.fcount[old.state] -= 1
            else:
                self.strategy.restore(old)
                self.fcount[old.state] += 1
        elif op == "succ":                    # tìm kiếm cục bộ: Frontier = các successor của current
            if not undo:
                st.saved = self.q
                self.q = list(st.kids)
            else:
                self.q = st.saved
        elif op == "move":                    # tìm kiếm cục bộ: current = neighbor / next_state
            self.current = st.popped if undo else st.rets[0]
        elif op == "path":                    # tìm kiếm cục bộ: path.append(current) / moves += 1
            if not undo:
                self._explore(st.rets[0])
            else:
                self._unexplore(st.rets[0])
        elif op == "cands":                   # Local Beam: bảng Empty = all_successors đã sắp xếp
            if not undo:
                st.saved = (self.explored, self.enodes, self.eset)
                order = list(reversed(st.kids))         # explored_slice hiện mới nhất trước -> VALUE lớn trước
                self.explored, self.enodes, self.eset = [n.state for n in order], order, set()
            else:
                self.explored, self.enodes, self.eset = st.saved
        elif op == "beam":                    # Local Beam: states = all_successors[:k]
            if not undo:
                st.prios = (self.q, self.current)
                self.q = list(st.rets)
                self.current = self.q[0]
            else:
                self.q, self.current = st.prios
        elif op == "restart":                 # IDS: lần lặp mới -> bảng Empty (các node đã gọi) làm mới
            if not undo:
                st.saved = (self.explored, self.enodes, self.eset)
                self.explored, self.enodes, self.eset = [], [], set()
            else:
                self.explored, self.enodes, self.eset = st.saved
        elif op == "ret":                     # DLS: return -> lời gọi trên đỉnh ngăn xếp kết thúc
            j = sum(1 for o in ops[:i] if o == "ret")
            if not undo:
                self.strategy.unpush(st.rets[j])
            else:
                self.strategy.push(st.rets[j])

    def _explore(self, node):
        self.explored.append(node.state)
        self.enodes.append(node)
        self.eset.add(node.state)

    def _unexplore(self, node):
        self.explored.pop()
        self.enodes.pop()
        self.eset.discard(node.state)

    def _add_kid(self, k):
        self.strategy.push(k)
        self.fcount[k.state] += 1

    def _del_kid(self, k):
        self.strategy.unpush(k)
        self.fcount[k.state] -= 1

    def _replay(self, st, undo):
        """Áp dụng / hoàn tác cả bước bằng cách chạy lại lần lượt từng thao tác trong trace (DLS)."""
        ops = self.ops_of(st)
        order = range(len(ops) - 1, -1, -1) if undo else range(len(ops))
        for i in order:
            self._op(st, ops[i], ops, i, undo)

    def _apply(self, st):
        if self.strategy.replay:
            self._replay(st, undo=False)
            self.cursor += 1
            return
        self.strategy.pop()
        self.fcount[st.popped.state] -= 1
        if st.added:
            self._explore(st.popped)
        for k in st.kids:
            self._add_kid(k)
        self.current = st.popped
        self.found = st.goal
        self.cursor += 1

    def _undo(self, st):
        self.cursor -= 1
        if self.strategy.replay:
            self._replay(st, undo=True)
            return
        for k in reversed(st.kids):
            self._del_kid(k)
        if st.added:
            self._unexplore(st.popped)
        self.strategy.unpop(st.popped)
        self.fcount[st.popped.state] += 1
        self.current = self.history[self.cursor - 1].popped if self.cursor > 0 else None
        self.found = None


# ##############################################################################
# Highlight dòng code: nội dung code hiển thị + dòng nào chạy ở mỗi vòng
# ##############################################################################

def _q(v):
    """repr với nháy kép giống notebook."""
    return repr(v).replace("'", '"')


def code_lines(algo, game, initial, goal, limit=None):
    """Trả về list[(text, tag)]: code của notebook; tag dùng để map bước thuật toán -> dòng code."""
    if algo == "BFS":           # notebook Buoi4 - cell 10
        body = [
            ("def BFS(problem):", "def"),
            ("    node = Node(problem.initial_state)", "init_node"),
            ("    if is_goal(problem, node.state):", "init_goal"),
            ("        return solution(node)", "init_return"),
            ("", None),
            ("    frontier = Queue()", "frontier_init"),
            ("    enqueue(frontier, node)", "push_root"),
            ("    explored = set()", "explored_init"),
            ("", None),
            ("    while not is_empty(frontier):", "while"),
            ("        node = dequeue(frontier)", "pop"),
            ("        explored.add(node.state)", "explored_add"),
            ("        for action in problem.actions(node.state):", "for"),
            ("            child = child_node(problem, node, action)", "child"),
            ("            if child.state not in explored and \\", "if_new"),
            ("               all(n.state != child.state for n in frontier):", "if_new"),
            ("                if is_goal(problem, child.state):", "goal_child"),
            ("                    return solution(child)", "return_child"),
            ("                enqueue(frontier, child)", "push_child"),
            ("", None),
            ("    return None", "return_none"),
        ]
    elif algo == "UCS":         # notebook Buoi6 - cell 9
        body = [
            ("def UCS(problem):", "def"),
            ("    node = Node(problem.initial_state)", "init_node"),
            ("    frontier = PriorityQueue()", "frontier_init"),
            ("    push(frontier, node)", "push_root"),
            ("    best_cost = {node.state: 0}  # chi phí nhỏ nhất đã biết của mỗi trạng thái", "best_init"),
            ("    explored = set()", "explored_init"),
            ("", None),
            ("    while not is_empty(frontier):", "while"),
            ("        node = pop(frontier)", "pop"),
            ("        # bỏ qua bản cũ (chi phí cao hơn) của trạng thái đã xét", None),
            ("        if node.state in explored:", "if_stale"),
            ("            continue", "continue"),
            ("        # chỉ kiểm tra goal khi lấy node ra để đảm bảo tối ưu", None),
            ("        if is_goal(problem, node.state):", "goal_pop"),
            ("            return solution(node), node.path_cost", "return_pop"),
            ("", None),
            ("        explored.add(node.state)", "explored_add"),
            ("        for action in problem.actions(node.state):", "for"),
            ("            child = child_node(problem, node, action)", "child"),
            ("            if child.state not in explored and \\", "if_new"),
            ("               child.path_cost < best_cost.get(child.state,", "if_new"),
            ('                                               float("inf")):', "if_new"),
            ("                best_cost[child.state] = child.path_cost", "best_update"),
            ("                push(frontier, child)", "push_child"),
            ("", None),
            ("    return None, None", "return_none"),
        ]
    elif algo in ("GBFS", "A*"):   # notebook Buoi8 GBFS / A* - cell 11
        g = algo == "GBFS"
        pr = "h" if g else "f"
        body = [
            ("# hàm thuật toán Greedy Best First Search" if g else "# hàm thuật toán A*", None),
            ("def GBFS(problem):" if g else "def A_star(problem):", "def"),
            ("    node = Node(problem.initial_state)", "init_node"),
            ("    frontier = PriorityQueue()  # sắp xếp theo " + ("h(n)" if g else "f(n) = g(n) + h(n)"), "frontier_init"),
            (f"    insert(frontier, node, {pr}(problem, node))", "push_root"),
            ("    explored = set()", "explored_init"),
            ("", None),
            ("    while not is_empty(frontier):", "while"),
            (f"        node = pop(frontier)  # {pr}(n) nhỏ nhất", "pop"),
            ("        if is_goal(problem, node.state):", "goal_pop"),
            ("            return solution(node), node.path_cost", "return_pop"),
            ("", None),
            ("        explored.add(node.state)", "explored_add"),
            ("        for action in problem.actions(node.state):", "for"),
            ("            child = child_node(problem, node, action)", "child"),
            ("            if child.state not in explored and \\", "if_new"),
            ("               not in_frontier(frontier, child.state):", "if_new"),
            (f"                insert(frontier, child, {pr}(problem, child))", "push_child"),
            ("            elif in_frontier(frontier, child.state):", "elif_in"),
            ("                existing = find(frontier, child.state)", "find_old"),
            (f"                if {pr}(problem, child) < {pr}(problem, existing):", "if_better"),
            ("                    remove(frontier, existing)", "remove_old"),
            (f"                    insert(frontier, child, {pr}(problem, child))", "replace_child"),
            ("", None),
            ("    return None, None", "return_none"),
        ]
    elif algo == "LBS":            # notebook Buoi11 Local Beam Search - cell 4
        body = [
            ("# hàm thuật toán Local Beam Search", None),
            ("# trả về trạng thái goal (None nếu thất bại) và đường đi", None),
            ("def LOCAL_BEAM_SEARCH(problem, k, max_iterations = 1000):", "lbs_def"),
            ("    # k trạng thái sinh ngẫu nhiên", None),
            ("    states = [problem.random_state() for _ in range(k)]", "lbs_init"),
            ("    parent = {s: None for s in states}  # lưu trạng thái cha", "lbs_parent_init"),
            ("", None),
            ("    for iteration in range(max_iterations):", "lbs_for"),
            ('        print(f"Iteration {iteration}: VALUE = "', "lbs_print"),
            ('              f"{[problem.value(s) for s in states]}")', "lbs_print"),
            ("", None),
            ("        # nếu có trạng thái là goal thì trả về", None),
            ("        for s in states:", "lbs_for_s"),
            ("            if is_goal(problem, s):", "lbs_goal"),
            ("                return s, trace(parent, s)", "lbs_return"),
            ("", None),
            ("        # tất cả successor của tất cả trạng thái (bỏ trùng)", None),
            ("        all_successors = []", "lbs_all_init"),
            ("        for s in states:", "lbs_for_s2"),
            ("            for child in successors(problem, s):", "lbs_for_child"),
            ("                if child not in all_successors:", "lbs_if_new"),
            ("                    all_successors.append(child)", "lbs_append"),
            ("                    if child not in parent:", "lbs_if_parent"),
            ("                        parent[child] = s", "lbs_set_parent"),
            ("", None),
            ("        if len(all_successors) == 0:", "lbs_if_empty"),
            ("            return None, None", "lbs_return_none"),
            ("", None),
            ("        # chọn k trạng thái tốt nhất (VALUE lớn nhất)", None),
            ("        all_successors.sort(key=problem.value, reverse=True)", "lbs_sort"),
            ("        states = all_successors[:k]", "lbs_select"),
            ("", None),
            ("    return None, None", "lbs_return_none2"),
        ]
    elif algo == "AO":             # notebook Buoi11 AND-OR Search - cell 2, 3, 4
        body = [
            ("# hàm OR-SEARCH: robot được chọn hành động, chỉ cần 1 hành động thành công", None),
            ("# kế hoạch: [] nếu đã tới goal, hoặc [action, {kết quả: kế hoạch con}]", None),
            ("def OR_SEARCH(problem, state, path):", "or_def"),
            ("    # S2: trạng thái hiện tại là goal thì không cần làm gì", None),
            ("    if is_goal(problem, state):", "or_goal"),
            ("        return []", "or_return_goal"),
            ("    # quay lại trạng thái đã đi qua -> vòng lặp -> thất bại", None),
            ("    if state in path:", "or_in_path"),
            ("        return None", "or_return_loop"),
            ("", None),
            ("    # S3: thử lần lượt các hành động", None),
            ("    for action in problem.actions(state):", "or_for"),
            ("        # S4: tập tất cả trạng thái kết quả của hành động", None),
            ("        plan = AND_SEARCH(problem, problem.results(state, action),", "or_and_call"),
            ("                          [state] + path)", "or_and_call"),
            ("        # S6: mọi kết quả đều giải được -> chấp nhận hành động", None),
            ("        if plan is not None:", "or_if_plan"),
            ("            return [action, plan]", "or_return_plan"),
            ("        # S7: có kết quả không giải được -> thử hành động khác", None),
            ("", None),
            ("    # S8: không hành động nào thỏa mãn", None),
            ("    return None", "or_return_none"),
            ("", None),
            ("# hàm AND-SEARCH: môi trường chọn kết quả, MỌI kết quả phải có kế hoạch", None),
            ("def AND_SEARCH(problem, states, path):", "and_def"),
            ("    plans = {}", "and_plans_init"),
            ("    # S5: tìm kế hoạch cho từng trạng thái kết quả", None),
            ("    for s in states:", "and_for"),
            ("        plan = OR_SEARCH(problem, s, path)", "and_or_call"),
            ("        if plan is None:", "and_if_none"),
            ("            return None", "and_return_none"),
            ("        plans[s] = plan", "and_set"),
            ("    return plans", "and_return"),
            ("", None),
            ("# hàm thuật toán AND-OR Search", None),
            ("def AND_OR_SEARCH(problem):", "ao_def"),
            ("    # S1: bắt đầu từ trạng thái ban đầu", None),
            ("    return OR_SEARCH(problem, problem.initial_state, [])", "ao_call"),
        ]
    elif algo == "HC":             # notebook Buoi10 Hill Climbing - cell 3
        body = [
            ("# hàm thuật toán Hill Climbing", None),
            ("# trả về trạng thái dừng và các trạng thái đã đi qua (để in ra từng bước)", None),
            ("def HILL_CLIMBING(problem):", "hc_def"),
            ("    current = problem.initial_state", "hc_init"),
            ("    path = [current]", "hc_path_init"),
            ("", None),
            ("    while True:", "hc_while"),
            ("        # successor có VALUE lớn nhất", None),
            ("        neighbor = max(successors(problem, current),", "hc_max"),
            ("                       key=problem.value)", "hc_max"),
            ("", None),
            ("        if problem.value(neighbor) <= problem.value(current):", "hc_if"),
            ("            return current, path", "hc_return"),
            ("", None),
            ("        current = neighbor", "hc_move"),
            ("        path.append(current)", "hc_append"),
        ]
    elif algo == "SA":             # notebook Buoi10 Simulated Annealing - cell 3, 4
        body = [
            ("# hàm schedule: nhiệt độ giảm dần theo thời gian, T = T0 * alpha^t", None),
            ("# khi T quá nhỏ thì coi như T = 0 để dừng thuật toán", None),
            ("def schedule(t, T0 = 1, alpha = 0.995, T_min = 0.001):", None),
            ("    T = T0 * (alpha ** t)", None),
            ("    if T < T_min:", None),
            ("        return 0", None),
            ("    return T", None),
            ("", None),
            ("# hàm thuật toán Simulated Annealing", None),
            ("# trả về trạng thái cuối và số lần đổi trạng thái", None),
            ("def SIMULATED_ANNEALING(problem, schedule):", "sa_def"),
            ("    current = problem.initial_state", "sa_init"),
            ("    moves = 0", "sa_moves_init"),
            ("", None),
            ("    t = 1", "sa_t_init"),
            ("    while True:", "sa_while"),
            ("        T = schedule(t)", "sa_T"),
            ("", None),
            ("        if T == 0:", "sa_if_T0"),
            ("            return current, moves", "sa_return"),
            ("", None),
            ("        # chọn ngẫu nhiên một successor", None),
            ("        next_state = random.choice(", "sa_choice"),
            ("            successors(problem, current))", "sa_choice"),
            ("        delta = problem.value(next_state) - \\", "sa_delta"),
            ("                problem.value(current)", "sa_delta"),
            ("", None),
            ("        if delta > 0:", "sa_if_better"),
            ("            current = next_state", "sa_move1"),
            ("            moves += 1", "sa_inc1"),
            ("        else:", None),
            ("            # nhận trạng thái xấu hơn với xác suất exp(delta / T)", None),
            ("            if random.random() < math.exp(delta / T):", "sa_if_prob"),
            ("                current = next_state", "sa_move2"),
            ("                moves += 1", "sa_inc2"),
            ("", None),
            ("        t += 1", "sa_t_inc"),
        ]
    elif algo == "RBFS":           # notebook Buoi9 - cell 7, 8
        body = [
            ("# hàm đệ quy RBFS, trả về (node goal hoặc None nếu thất bại, giá trị f mới)", None),
            ("def RBFS_recursive(problem, node, f_limit):", "rb_def"),
            ("    if is_goal(problem, node.state):", "rb_goal"),
            ("        return node, node.f", "rb_return_goal"),
            ("", None),
            ("    successors = expand(problem, node)", "rb_expand"),
            ("    if len(successors) == 0:", "rb_if_empty"),
            ('        return None, float("inf")', "rb_return_inf"),
            ("", None),
            ("    for child in successors:", "rb_for_child"),
            ("        child.f = max(f(problem, child), node.f)", "rb_set_f"),
            ("", None),
            ("    while True:", "rb_while"),
            ("        successors.sort(key=lambda n: n.f)", "rb_sort"),
            ("        best = successors[0]  # successor có f nhỏ nhất", "rb_best"),
            ("        if best.f > f_limit:", "rb_if_over"),
            ("            return None, best.f", "rb_return_fail"),
            ("", None),
            ("        # f nhỏ thứ hai trong các successor", None),
            ("        if len(successors) > 1:", "rb_if_alt"),
            ("            alternative = successors[1].f", "rb_alt"),
            ("        else:", None),
            ('            alternative = float("inf")', "rb_alt_inf"),
            ("", None),
            ("        result, best.f = RBFS_recursive(problem, best,", "rb_call"),
            ("                                        min(f_limit, alternative))", "rb_call"),
            ("", None),
            ("        if result is not None:", "rb_if_result"),
            ("            return result, best.f", "rb_return_result"),
            ("", None),
            ("# hàm thuật toán RBFS (Recursive Best First Search)", None),
            ("def RBFS(problem):", "rbfs_def"),
            ("    node = Node(problem.initial_state)", "rbfs_node"),
            ("    node.f = f(problem, node)", "rbfs_f"),
            ('    result, _ = RBFS_recursive(problem, node, float("inf"))', "rbfs_call"),
            ("    if result is None:", "rbfs_if_none"),
            ("        return None, None", "rbfs_return_none"),
            ("    return solution(result), result.path_cost", "rbfs_return"),
        ]
    elif algo in ("DLS", "IDS"):   # notebook Buoi7 - cell 5, 6 (IDS: Buoi8 - cell 5, 6, 7)
        body = [
            ("# hàm đệ quy tìm kiếm giới hạn độ sâu", None),
            ("def recursive_DLS(node, problem, limit):", "rec_def"),
            ("    if is_goal(problem, node.state):", "rec_goal"),
            ("        return solution(node)", "rec_return_sol"),
            ("    elif limit == 0:", "rec_limit"),
            ('        return "cutoff"', "rec_return_cutoff"),
            ("    else:", None),
            ("        cutoff_occurred = False", "rec_flag_init"),
            ("        for action in problem.actions(node.state):", "rec_for"),
            ("            child = child_node(problem, node, action)", "rec_child"),
            ("            result = recursive_DLS(child, problem, limit - 1)", "rec_call"),
            ('            if result == "cutoff":', "rec_is_cutoff"),
            ("                cutoff_occurred = True", "rec_set_flag"),
            ("            elif result is not None:", "rec_not_none"),
            ("                return result", "rec_return_result"),
            ("        if cutoff_occurred:", "rec_if_flag"),
            ('            return "cutoff"', "rec_return_cutoff2"),
            ("        else:", None),
            ("            return None", "rec_return_none"),
            ("", None),
            ("# hàm thuật toán DLS (Depth-Limited Search)", None),
            ("def DLS(problem, limit):", "dls_def"),
            ("    node = Node(problem.initial_state)", "dls_node"),
            ("    return recursive_DLS(node, problem, limit)", "dls_return"),
        ]
        if algo == "IDS":
            body += [
                ("", None),
                ("# hàm thuật toán IDS (Iterative Deepening Search)", None),
                ("# tăng dần giới hạn độ sâu, mỗi lần gọi lại DLS", None),
                ("def IDS(problem, max_depth = 50):", "ids_def"),
                ("    for depth in range(max_depth + 1):", "ids_for"),
                ("        result = DLS(problem, depth)", "ids_call"),
                ('        if result != "cutoff":', "ids_check"),
                ("            # tìm được lời giải, hoặc None nghĩa là chắc chắn không có lời giải", None),
                ("            return result, depth", "ids_return"),
                ("    return None, max_depth", "ids_return_none"),
            ]
    else:                       # notebook Buoi5 - cell 9
        body = [
            ("def DFS(problem):", "def"),
            ("    node = Node(problem.initial_state)", "init_node"),
            ("    if is_goal(problem, node.state):", "init_goal"),
            ("        return solution(node)", "init_return"),
            ("", None),
            ("    frontier = Stack()", "frontier_init"),
            ("    push(frontier, node)", "push_root"),
            ("    explored = set()", "explored_init"),
            ("", None),
            ("    while not is_empty(frontier):", "while"),
            ("        node = pop(frontier)", "pop"),
            ("        if is_goal(problem, node.state):", "goal_pop"),
            ("            return solution(node)", "return_pop"),
            ("", None),
            ("        explored.add(node.state)", "explored_add"),
            ("        for action in problem.actions(node.state):", "for"),
            ("            child = child_node(problem, node, action)", "child"),
            ("            if child.state not in explored:", "if_new"),
            ("                push(frontier, child)", "push_child"),
            ("", None),
            ("    return None", "return_none"),
        ]
    if algo in ("LBS", "AO"):
        return body + [("", None)] + _setup_b11(algo, game, initial, goal, limit)
    ucs_ = algo == "UCS"
    if game == "puzzle":        # cell chạy thử 8-puzzle
        setup = [("# ---------------- 8-puzzle ----------------", None),
                 (f"initial = {_q(initial)}", "setup_init"),
                 (f"goal = {_q(goal)}", "setup_goal")]
        if ucs_:                # Buoi6 - cell 10
            setup += [("def step_cost_puzzle(state, action):", "setup_cost"),
                      ('    if action in ("Up", "Down"):', "setup_cost"),
                      ("        return 1", "setup_cost"),
                      ("    return 2", "setup_cost")]
        if algo in ("HC", "SA"):            # Buoi10 - VALUE = -Manhattan
            setup += [("# value_puzzle: -tổng khoảng cách Manhattan (goal có VALUE = 0)", "setup_cost"),
                      ("problem = Problem(initial, goal, actions_puzzle, result_puzzle,", "setup_problem"),
                      ("                  value_puzzle)", "setup_problem")]
        elif algo in ("GBFS", "A*", "RBFS"):   # Buoi8 / Buoi9: step_cost_puzzle + heuristic_puzzle
            setup += [("# step_cost_puzzle: Up/Down tốn 1, Left/Right tốn 2", "setup_cost"),
                      ("# heuristic_puzzle: tổng khoảng cách Manhattan tới goal", "setup_cost"),
                      ("problem = Problem(initial, goal, actions_puzzle, result_puzzle,", "setup_problem"),
                      ("                  step_cost_puzzle, heuristic_puzzle)", "setup_problem")]
        else:
            setup.append(("problem = Problem(initial, goal, actions_puzzle, result_puzzle"
                          + (", step_cost_puzzle)" if ucs_ else ")"), "setup_problem"))
    else:                       # cell chạy thử vacuum robot
        setup = [("# -------------- vacuum robot ---------------", None),
                 (f"initial = {_q(initial)}", "setup_init"),
                 (f"goal = lambda s: s[1] == {_q(goal)}", "setup_goal")]
        if ucs_:                # Buoi6 - cell 12
            setup += [("def step_cost_vacuum(state, action):", "setup_cost"),
                      ('    if action == "Suck":', "setup_cost"),
                      ("        return 1", "setup_cost"),
                      ("    return 2", "setup_cost")]
        if algo in ("HC", "SA"):            # Buoi10 - VALUE = -(phòng bẩn + 1 nếu còn phải di chuyển)
            setup += [("# value_vacuum: -(số phòng bẩn + 1 nếu còn phải sang phòng kia)", "setup_cost"),
                      ("problem = Problem(initial, goal, actions_vacuum, result_vacuum,", "setup_problem"),
                      ("                  value_vacuum)", "setup_problem")]
        elif algo in ("GBFS", "A*", "RBFS"):   # Buoi8 / Buoi9: step_cost_vacuum + heuristic_vacuum
            setup += [("# step_cost_vacuum: Suck tốn 1, Left/Right tốn 2", "setup_cost"),
                      ("# heuristic_vacuum: số phòng còn bẩn", "setup_cost"),
                      ("problem = Problem(initial, goal, actions_vacuum, result_vacuum,", "setup_problem"),
                      ("                  step_cost_vacuum, heuristic_vacuum)", "setup_problem")]
        else:
            setup.append(("problem = Problem(initial, goal, actions_vacuum, result_vacuum"
                          + (", step_cost_vacuum)" if ucs_ else ")"), "setup_problem"))
    if algo == "DLS":           # Buoi7 - cell 8, 10: result = DLS(problem, limit)
        setup += [(f"limit = {limit}", "setup_limit"), ("result = DLS(problem, limit)", "call")]
    elif algo == "IDS":         # Buoi8 IDS - cell 9, 11
        setup.append(("path, depth = IDS(problem)", "call"))
    elif algo in ("GBFS", "A*", "RBFS"):
        setup.append((f"path, cost = {'A_star' if algo == 'A*' else algo}(problem)", "call"))
    elif algo == "HC":
        setup.append(("state, path = HILL_CLIMBING(problem)", "call"))
    elif algo == "SA":
        setup += [("random.seed(24110080)  # cố định seed", "setup_seed"),
                  ("state, moves = SIMULATED_ANNEALING(problem, schedule)", "call")]
    else:
        setup.append(((f"path, cost = {algo}(problem)" if ucs_ else f"path = {algo}(problem)"), "call"))
    return body + [("", None)] + setup


def belief_code_lines(algo, game, env, initial, goal, limit=None):
    """Code hiển thị khi state là belief. BFS / DFS: đúng cell 10 của notebook Buoi12. Các thuật toán khác notebook
    không có: đổi code gốc theo cùng mẫu (belief_actions + vòng for child in child_nodes)."""
    src = code_lines(algo, "vacuum" if algo == "AO" else game,
                     ("A", ("Dirty", "Dirty")) if algo == "AO" else initial[0], goal, limit)
    end = next(i for i, (_, tag) in enumerate(src) if tag in ("setup_init", "setup_goal"))      # bỏ phần chạy thử cũ
    while end and (src[end - 1][0].startswith("# -") or not src[end - 1][0]):
        end -= 1
    body, nest = [], None                       # nest: thụt lề của `for action` khi đang ở trong vòng for child
    for text, tag in src[:end]:
        ind = len(text) - len(text.lstrip())
        if nest is not None and text.strip() and ind <= nest:
            nest = None
        if "in problem.actions(node.state):" in text:
            text = text.replace("problem.actions(node.state)", "belief_actions(problem, node.state)")
        elif "in problem.actions(state):" in text:
            text = text.replace("problem.actions(state)", "belief_actions(problem, state)")
        elif text.strip() == "child = child_node(problem, node, action)":
            body.append((" " * ind + "for child in child_nodes(problem, node, action):", tag))
            nest = ind - 4
            continue
        elif "problem.results(state, action)" in text:
            text = text.replace("problem.results(state, action)", "results(problem, state, action)")
        elif nest is not None and text.strip():
            text = "    " + text
        body.append((text, tag))
    while body and not body[-1][0]:
        body.pop()
    if algo in ("BFS", "DFS"):
        head = [(f"# hàm thuật toán {algo} trên không gian belief state", None)]
    elif algo == "AO":
        head = [("# state là belief (mở rộng từ Buoi11 + Buoi12)", None),
                ("# results: PREDICT rồi UPDATE, mỗi percept cho 1 belief", None)]
    else:
        head = [("# state là belief: mở rộng theo mẫu BFS / DFS của Buoi12", None),
                ("# (notebook Buoi12 không có thuật toán này)", None)]
    return head + body + [("", None)] + _setup_belief(algo, game, env, initial, goal, limit)


def _setup_belief(algo, game, env, initial, goal, param):
    names = {"partial": "Partially Observable", "sensorless": "Fully Sensorless"}
    out = [(f"# {'8-puzzle' if game == 'puzzle' else 'Vacuum robot'}: {names[env]}", None)]
    for i, st in enumerate(initial):
        left = "initial = (" if i == 0 else "           "
        out.append((left + _q(st) + ((",)" if len(initial) == 1 else ")") if i == len(initial) - 1 else ","), "setup_init"))
    out.append((f"goal = {_q(goal)}" if game == "puzzle" else f"goal = lambda s: s[1] == {_q(goal)}", "setup_goal"))
    extra = {"UCS": "step_cost", "GBFS": "step_cost, heuristic", "A*": "step_cost, heuristic",
             "RBFS": "step_cost, heuristic", "HC": "value", "SA": "value", "LBS": "value, random_state"}.get(algo)
    note = {"step_cost": "# step_cost: tính theo hành động", "step_cost, heuristic": "# h(belief) = h lớn nhất trong belief",
            "value": "# VALUE(belief) = VALUE thấp nhất trong belief",
            "value, random_state": "# k belief đầu: đi ngẫu nhiên từ initial"}.get(extra)
    if algo == "AO":
        note = {"deterministic": "# deterministic: Suck luôn hút sạch phòng đang đứng",
                "slide": "# slide: Suck có thể hút hỏng, phòng vẫn bẩn"}.get(
                    param, "# erratic: Suck có thể sạch luôn phòng bên / làm bẩn lại")
    if note:
        out.append((note, "setup_cost"))
    res = f"results_{param}" if algo == "AO" else f"result_{game}"
    out.append((f"problem = Problem(initial, goal, actions_{game}, {res}" + ("," if env == "partial" or extra else ")"),
                "setup_problem"))
    tail = ", ".join(x for x in (f"percept_{game}" if env == "partial" else None, extra) if x)
    if tail:
        out.append((f"                  {tail})", "setup_problem"))
    if algo == "DLS":
        out.append((f"limit = {param}", "setup_limit"))
    if algo in ("SA", "LBS"):
        out.append(("random.seed(24110080)  # cố định seed", "setup_seed"))
    out.append(({"DLS": "result = DLS(problem, limit)", "IDS": "path, depth = IDS(problem)",
                 "UCS": "path, cost = UCS(problem)", "GBFS": "path, cost = GBFS(problem)",
                 "A*": "path, cost = A_star(problem)", "RBFS": "path, cost = RBFS(problem)",
                 "HC": "state, path = HILL_CLIMBING(problem)",
                 "SA": "state, moves = SIMULATED_ANNEALING(problem, schedule)",
                 "LBS": f"state, path = LOCAL_BEAM_SEARCH(problem, k = {param})",
                 "AO": "plan = AND_OR_SEARCH(problem)"}.get(algo, f"path = {algo}(problem)"), "call"))
    return out


def _setup_b11(algo, game, initial, goal, param):
    """Phần chạy thử (Buoi11) hiển thị dưới code thuật toán."""
    if algo == "LBS":
        if game == "puzzle":
            return [("# ---------------- 8-puzzle ----------------", None),
                    (f"goal = {_q(goal)}", "setup_goal"),
                    ("# trạng thái đầu: k trạng thái ngẫu nhiên giải được", "setup_cost"),
                    ("problem = Problem(goal, actions_puzzle, result_puzzle,", "setup_problem"),
                    ("                  value_puzzle, random_state_puzzle)", "setup_problem"),
                    ("random.seed(24110080)  # cố định seed", "setup_seed"),
                    (f"state, path = LOCAL_BEAM_SEARCH(problem, k = {param})", "call")]
        return [("# -------------- vacuum robot ---------------", None),
                (f"goal = lambda s: s[1] == {_q(goal)}", "setup_goal"),
                ("# trạng thái đầu: k trạng thái ngẫu nhiên", "setup_cost"),
                ("problem = Problem(goal, actions_vacuum, result_vacuum,", "setup_problem"),
                ("                  value_vacuum, random_state_vacuum)", "setup_problem"),
                ("random.seed(24110080)  # cố định seed", "setup_seed"),
                (f"state, path = LOCAL_BEAM_SEARCH(problem, k = {param})", "call")]
    if game == "puzzle":
        return [("# AND-OR Search dùng cho môi trường KHÔNG XÁC ĐỊNH:", None),
                ("# chỉ áp dụng cho Vacuum Robot (results trả về nhiều kết quả).", None)]
    fn = "results_slide_vacuum" if param == "slide" else "results_erratic_vacuum"
    note = ("# slide: Suck có thể hút hỏng, phòng vẫn bẩn" if param == "slide"
            else "# erratic: Suck có thể sạch luôn phòng bên / làm bẩn lại")
    return [("# -------- vacuum robot " + ("theo slide" if param == "slide" else "thất thường") + " --------", None),
            (f"initial = {_q(initial)}", "setup_init"),
            (f"goal = lambda s: s[1] == {_q(goal)}", "setup_goal"),
            (note, "setup_cost"),
            ("problem = Problem(initial, goal, actions_vacuum,", "setup_problem"),
            (f"                  {fn})", "setup_problem"),
            ("plan = AND_OR_SEARCH(problem)", "call")]


def _node_label(node):
    return "root" if node.action is None else node.action


def init_trace(algo, root_is_goal, limit=None):
    """Các dòng chạy trước vòng lặp: tạo problem, gọi hàm, khởi tạo frontier."""
    if algo == "DLS":       # DLS: gọi DLS(problem, limit) -> tạo root -> gọi recursive_DLS(root, ...)
        return [("setup_init", ""), ("setup_goal", ""), ("setup_problem", ""), ("setup_limit", f"limit = {limit}"),
                ("call", ""), ("dls_def", f"limit = {limit}"), ("dls_node", "node = root"),
                ("dls_return", "gọi recursive_DLS(root)")]
    if algo == "LBS":
        return [("setup_goal", ""), ("setup_cost", ""), ("setup_problem", ""), ("setup_seed", ""),
                ("call", f"k = {limit}"), ("lbs_def", f"k = {limit}"), ("lbs_init", f"{limit} trạng thái ngẫu nhiên"),
                ("lbs_parent_init", "")]
    if algo == "AO":
        return [("setup_init", ""), ("setup_goal", ""), ("setup_cost", ""), ("setup_problem", ""), ("call", ""),
                ("ao_def", ""), ("ao_call", "OR_SEARCH(initial, [])")]
    if algo == "HC":
        return [("setup_init", ""), ("setup_goal", ""), ("setup_cost", ""), ("setup_problem", ""), ("call", ""),
                ("hc_def", ""), ("hc_init", "current = trạng thái đầu"), ("hc_path_init", "")]
    if algo == "SA":
        return [("setup_init", ""), ("setup_goal", ""), ("setup_cost", ""), ("setup_problem", ""),
                ("setup_seed", ""), ("call", ""), ("sa_def", ""), ("sa_init", "current = trạng thái đầu"),
                ("sa_moves_init", ""), ("sa_t_init", "")]
    if algo == "RBFS":      # RBFS: tạo root, tính f(root) rồi gọi RBFS_recursive(root, f_limit = ∞)
        return [("setup_init", ""), ("setup_goal", ""), ("setup_cost", ""), ("setup_problem", ""), ("call", ""),
                ("rbfs_def", ""), ("rbfs_node", "node = root"), ("rbfs_f", ""),
                ("rbfs_call", "f_limit = ∞")]
    if algo == "IDS":       # IDS: gọi IDS(problem); các lần gọi DLS chạy trong từng bước
        return [("setup_init", ""), ("setup_goal", ""), ("setup_problem", ""), ("call", ""),
                ("ids_def", "max_depth = 50")]
    t = [("setup_init", ""), ("setup_goal", "")]
    if algo in ("UCS", "GBFS", "A*"):
        t.append(("setup_cost", ""))
    t += [("setup_problem", ""), ("call", ""), ("def", ""), ("init_node", "node = root")]
    if algo in ("GBFS", "A*"):  # kiểm tra goal khi lấy node ra
        return t + [("frontier_init", ""), ("push_root", "insert root"), ("explored_init", "")]
    if algo == "UCS":       # UCS không kiểm tra goal ở root, mà kiểm tra khi lấy node ra
        return t + [("frontier_init", ""), ("push_root", "push root"), ("best_init", "root: 0"),
                    ("explored_init", "")]
    if root_is_goal:
        t += [("init_goal", "True"), ("init_return", "")]
    else:
        t += [("init_goal", "False"), ("frontier_init", ""), ("push_root", "push root"), ("explored_init", "")]
    return t


def step_trace(algo, step, exhausted_after):
    """Các dòng code đã chạy trong 1 vòng `while` (step), kèm giá trị hiện bên cạnh dòng.

    Môi trường partial: hành động là cặp (action, percept), code có 2 vòng for lồng nhau -> dòng `for action`
    chỉ chạy 1 lần cho mỗi hành động, dòng `for child in child_nodes(...)` chạy 1 lần cho mỗi percept."""
    t = _step_trace(algo, step, exhausted_after)
    if not any(percept_of(ev[0]) is not None for ev in step.events):
        return t
    out, k, last = [], -1, None
    for tag, note in t:
        if tag == "for":
            k += 1
            action = step.events[k][0]
            if act_of(action) == last:
                continue
            last = act_of(action)
            note = f"action = '{last}'"
        elif tag == "child":
            note = _child_note(step.events[k][0], note)
        out.append((tag, note))
    return out


def _step_trace(algo, step, exhausted_after):
    t = [("while", "True"), ("pop", f"node = {_node_label(step.popped)}")]
    if algo in ("GBFS", "A*"):
        return _best_first_trace(algo, step, exhausted_after, t)
    if algo == "UCS":
        t[1] = ("pop", f"node = {_node_label(step.popped)} · g={step.popped.path_cost}")
        if step.stale:
            t += [("if_stale", "True"), ("continue", "")]
        else:
            t.append(("if_stale", "False"))
            if step.goal is not None:
                return t + [("goal_pop", "True"), ("return_pop", f"cost = {step.goal.path_cost}")]
            t += [("goal_pop", "False"), ("explored_add", "")]
            for (action, outcome), cost in zip(step.events, step.costs):
                t += [("for", f"action = '{action}'"), ("child", f"g={cost}")]
                if outcome == "push":
                    t += [("if_new", "True"), ("best_update", f"= {cost}"), ("push_child", "")]
                else:
                    t.append(("if_new", "False"))
    elif algo == "BFS":
        t.append(("explored_add", ""))
        for action, outcome in step.events:
            t.append(("for", f"action = '{action}'"))
            t.append(("child", ""))
            if outcome == "skip":
                t.append(("if_new", "False"))
                continue
            t.append(("if_new", "True"))
            if outcome == "goal":
                t += [("goal_child", "True"), ("return_child", "")]
                break
            t += [("goal_child", "False"), ("push_child", "")]
    else:
        if step.goal is not None:
            return t + [("goal_pop", "True"), ("return_pop", "")]
        t += [("goal_pop", "False"), ("explored_add", "")]
        for action, outcome in step.events:
            t += [("for", f"action = '{action}'"), ("child", "")]
            if outcome == "push":
                t += [("if_new", "True"), ("push_child", "")]
            else:
                t.append(("if_new", "False"))
    if exhausted_after:
        t += [("while", "False"), ("return_none", "")]
    return t


def explain(algo, trace, i, belief=False):
    """Giải thích ngắn dòng trace[i] vừa chạy (hiện ở bảng Node). belief: state là belief (partial / sensorless)."""
    if not trace or i < 0:
        return ""
    tag, note = trace[i]
    if belief and tag in ("child", "rec_child"):
        act = next((nt.split("=", 1)[-1].strip() for tg, nt in reversed(trace[:i + 1]) if tg in ("for", "rec_for")), "")
        if note.startswith("("):            # partial: ghi chú bắt đầu bằng percept
            pc, _, rest = note.partition(" · ")
            return f"PREDICT với {act}, rồi UPDATE: chỉ giữ trạng thái cho percept {pc}." + (f" {rest}." if rest else "")
        return f"PREDICT: áp dụng {act} cho mọi trạng thái trong belief." + (f" {note}." if note else "")
    action = ""
    for tg, nt in reversed(trace[:i + 1]):
        if tg in ("for", "rec_for"):
            action = nt.split("=", 1)[-1].strip()
            break
    if algo == "LBS":
        return _explain_lbs(tag, note)
    if algo == "AO":
        return _explain_ao(tag, note)
    if algo in ("HC", "SA"):
        return _explain_local(tag, note)
    if algo == "RBFS":
        return _explain_rbfs(tag, note)
    if algo in ("DLS", "IDS"):
        return _explain_dls(tag, note, action)
    if algo in ("GBFS", "A*"):
        return _explain_best_first(algo, tag, note, action)
    fr = {"BFS": "Queue", "DFS": "Stack"}.get(algo, "Priority Queue")
    if tag == "while":
        return (f"{fr} chưa rỗng → vào vòng lặp." if note == "True"
                else f"{fr} rỗng → thoát vòng lặp.")
    if tag == "pop":
        if algo == "UCS":
            return f"Lấy node có path_cost nhỏ nhất ({note.rsplit('g=', 1)[-1]}) ra khỏi Frontier."
        where = "đầu Queue" if algo == "BFS" else "đỉnh Stack"
        return f"Lấy node ở {where} ra khỏi Frontier."
    if tag == "if_stale":
        return ("Trạng thái này đã thăm rồi (đây là bản cũ, chi phí cao hơn)." if note == "True"
                else "Trạng thái này chưa thăm → xét tiếp.")
    if tag == "continue":
        return "Bỏ qua node cũ này, quay lại đầu vòng lặp."
    if tag == "goal_pop":
        return "Node này là goal!" if note == "True" else "Node này chưa phải goal."
    if tag == "return_pop":
        if algo == "UCS":
            return "Trả về đường đi và chi phí → dừng (UCS kiểm tra goal khi lấy ra nên đường đi rẻ nhất)."
        return "Trả về đường đi tới node goal → dừng (DFS kiểm tra goal khi lấy ra)."
    if tag == "explored_add":
        return "Đánh dấu node đã thăm: thêm vào Empty (explored)."
    if tag == "for":
        return f"Xét hành động {action}."
    if tag == "child":
        if algo == "UCS":
            return f"Sinh node con bằng hành động {action}, path_cost = {note.replace('g=', '')}."
        return f"Sinh node con bằng hành động {action}."
    if tag == "if_new":
        if algo == "UCS":
            return ("Node con chưa thăm và rẻ hơn chi phí tốt nhất đã biết." if note == "True"
                    else "Node con đã thăm, hoặc không rẻ hơn chi phí tốt nhất đã biết → bỏ qua.")
        if note == "True":
            return "Node con chưa thăm" + (" và chưa có trong Frontier." if algo == "BFS" else ".")
        return "Node con đã thăm" + (" hoặc đã có trong Frontier" if algo == "BFS" else "") + " → bỏ qua."
    if tag == "best_update":
        return f"Ghi nhận chi phí nhỏ nhất đã biết của trạng thái con {note}."
    if tag == "goal_child":
        return "Node con là goal!" if note == "True" else "Node con chưa phải goal."
    if tag == "return_child":
        return "Trả về đường đi tới node con goal → dừng (BFS kiểm tra goal khi sinh con)."
    if tag == "push_child":
        if algo == "UCS":
            return f"Đưa node con ({action}) vào Priority Queue (xếp theo path_cost)."
        return f"Đưa node con ({action}) vào Frontier."
    if tag == "return_none":
        return "Không còn node nào để xét → không có lời giải."
    return ""


def _explain_dls(tag, note, action):
    """Giải thích các dòng của recursive_DLS / DLS (notebook Buoi7)."""
    if tag == "rec_def":
        return f"Gọi đệ quy recursive_DLS: {note} → thêm vào ngăn xếp đệ quy."
    if tag == "rec_goal":
        return "Node này là goal!" if note == "True" else "Node này chưa phải goal."
    if tag == "rec_return_sol":
        return "Trả về đường đi từ root tới node goal → dừng (ngăn xếp đệ quy chính là đường đi)."
    if tag == "rec_limit":
        return ("Đã hết độ sâu cho phép (limit = 0) → không đi sâu thêm." if note == "True"
                else "Còn độ sâu → xét các node con.")
    if tag in ("rec_return_cutoff", "rec_return_cutoff2"):
        return 'Trả về "cutoff" (chạm giới hạn độ sâu) cho hàm gọi nó; lời gọi này rời ngăn xếp.'
    if tag == "rec_flag_init":
        return "Đánh dấu: chưa có nhánh con nào bị cắt (cutoff)."
    if tag == "rec_for":
        return f"Xét hành động {action}."
    if tag == "rec_child":
        return f"Sinh node con bằng hành động {action} ({note})."
    if tag == "rec_call":
        if note.startswith("result"):
            return f"Lời gọi đệ quy của con {action} đã xong: {note}."
        return f"Gọi đệ quy cho node con {action} với {note}."
    if tag == "rec_is_cutoff":
        return "Nhánh con bị cắt vì chạm giới hạn độ sâu." if note == "True" else "Nhánh con không bị cắt."
    if tag == "rec_set_flag":
        return "Ghi nhận: có nhánh con bị cutoff."
    if tag == "rec_not_none":
        return ("Nhánh con tìm thấy goal → trả đường đi lên trên." if note == "True"
                else "Nhánh con không có lời giải (None) → xét hành động kế tiếp.")
    if tag == "rec_return_result":
        return "Trả đường đi tìm được lên hàm gọi nó."
    if tag == "rec_if_flag":
        return ("Đã xét hết con, có nhánh bị cutoff." if note == "True"
                else "Đã xét hết con, không nhánh nào bị cutoff.")
    if tag == "rec_return_none":
        return "Trả về None: nhánh này chắc chắn không có lời giải; lời gọi này rời ngăn xếp."
    if tag == "dls_def":
        return f"Gọi DLS với {note}."
    if tag == "dls_node":
        return "Tạo node gốc (root) từ trạng thái đầu."
    if tag == "dls_return":
        if note.startswith("gọi"):
            return "Bắt đầu tìm kiếm đệ quy từ root."
        if "cutoff" in note:
            return 'DLS trả về "cutoff": không tìm thấy goal trong giới hạn độ sâu → thử limit lớn hơn.'
        return "DLS trả về None: không có lời giải (dù không bị giới hạn độ sâu)."
    if tag == "ids_def":
        return "Gọi IDS: tăng dần giới hạn độ sâu từ 0."
    if tag == "ids_for":
        if note.startswith("depth"):
            return f"Lần lặp mới với {note}: chạy lại DLS từ đầu (bảng Empty làm mới)."
        return "Đã thử hết max_depth."
    if tag == "ids_call":
        if note.startswith("result"):
            return f"DLS đã chạy xong: {note}."
        return f"Gọi {note}."
    if tag == "ids_check":
        return ('Kết quả không phải "cutoff" → dừng lặp.' if note == "True"
                else 'Kết quả là "cutoff" → tăng giới hạn độ sâu thêm 1.')
    if tag == "ids_return":
        return f"Trả về kết quả và độ sâu ({note})."
    if tag == "ids_return_none":
        return "Không tìm thấy lời giải trong max_depth."
    return ""


def _best_first_trace(algo, step, exhausted_after, t):
    """Các dòng của GBFS() / A_star() chạy trong 1 vòng `while`."""
    pr = "h" if algo == "GBFS" else "f"
    t[1] = ("pop", f"node = {_node_label(step.popped)} · {pr}={step.costs}")
    if step.goal is not None:
        return t + [("goal_pop", "True"), ("return_pop", f"cost = {step.goal.path_cost}")]
    t += [("goal_pop", "False"), ("explored_add", "")]
    for (action, outcome), (child, pc, pe) in zip(step.events, step.prios):
        if algo == "GBFS":
            note = f"h={pc}"
        else:
            note = f"g={child.path_cost} h={pc - child.path_cost} f={pc}"
        t += [("for", f"action = '{action}'"), ("child", note)]
        if outcome == "push":
            t += [("if_new", "True"), ("push_child", f"{pr}={pc}")]
            continue
        t.append(("if_new", "False"))
        if outcome in ("replace", "worse"):
            t += [("elif_in", "True"), ("find_old", f"existing: {pr}={pe}")]
            if outcome == "replace":
                t += [("if_better", f"True · {pc} < {pe}"), ("remove_old", ""), ("replace_child", f"{pr}={pc}")]
            else:
                t.append(("if_better", f"False · {pc} ≥ {pe}"))
        else:
            t.append(("elif_in", "False"))
    if exhausted_after:
        t += [("while", "False"), ("return_none", "")]
    return t


def _explain_best_first(algo, tag, note, action):
    """Giải thích các dòng của GBFS() / A_star() (notebook Buoi8)."""
    pr = "h(n)" if algo == "GBFS" else "f(n) = g(n) + h(n)"
    if tag == "while":
        return "Frontier chưa rỗng → vào vòng lặp." if note == "True" else "Frontier rỗng → thoát vòng lặp."
    if tag == "pop":
        return f"Lấy node có {pr} nhỏ nhất ra khỏi Frontier ({note.rsplit('·', 1)[-1].strip()})."
    if tag == "goal_pop":
        return "Node này là goal!" if note == "True" else "Node này chưa phải goal."
    if tag == "return_pop":
        return f"Trả về đường đi và chi phí ({note}) → dừng."
    if tag == "explored_add":
        return "Đánh dấu node đã thăm: thêm vào Empty (explored)."
    if tag == "for":
        return f"Xét hành động {action}."
    if tag == "child":
        return f"Sinh node con bằng hành động {action}: {note}."
    if tag == "if_new":
        return ("Node con chưa thăm và chưa có trong Frontier." if note == "True"
                else "Node con đã thăm hoặc đã có trong Frontier → xét tiếp elif.")
    if tag == "push_child":
        return f"Thêm node con ({action}) vào Frontier với {note}."
    if tag == "elif_in":
        return ("Node con đã có trong Frontier → so sánh với node cũ." if note == "True"
                else "Node con đã thăm → bỏ qua.")
    if tag == "find_old":
        return f"Tìm node cũ cùng trạng thái trong Frontier ({note})."
    if tag == "if_better":
        if note.startswith("True"):
            return f"Node con tốt hơn node cũ ({note.split('·', 1)[1].strip()}) → thay thế."
        return f"Node con không tốt hơn node cũ ({note.split('·', 1)[1].strip()}) → bỏ qua."
    if tag == "remove_old":
        return "Xóa node cũ khỏi Frontier."
    if tag == "replace_child":
        return f"Thêm node con ({action}) vào Frontier thay cho node cũ, {note}."
    if tag == "return_none":
        return "Không còn node nào để xét → không có lời giải."
    return ""


def _explain_rbfs(tag, note):
    """Giải thích các dòng của RBFS_recursive / RBFS (notebook Buoi9)."""
    if tag == "rb_def":
        return f"Gọi đệ quy RBFS_recursive: {note} → thêm vào ngăn xếp đệ quy."
    if tag == "rb_goal":
        return "Node này là goal!" if note == "True" else "Node này chưa phải goal."
    if tag == "rb_return_goal":
        return "Trả về node goal → dừng (ngăn xếp đệ quy chính là đường đi)."
    if tag == "rb_expand":
        return f"Mở rộng node: sinh {note}."
    if tag == "rb_if_empty":
        return "Không có node con." if note == "True" else "Có node con → tính f cho từng con."
    if tag == "rb_return_inf":
        return "Không có node con → thất bại, f = ∞."
    if tag == "rb_for_child":
        return f"Xét {note}."
    if tag == "rb_set_f":
        return f"f(con) = max(f(con), f(cha)) = {note} (f không giảm khi đi xuống)."
    if tag == "rb_while":
        return "Lặp: chọn node con tốt nhất để đi tiếp."
    if tag == "rb_sort":
        return f"Sắp xếp các node con theo f: {note}."
    if tag == "rb_best":
        return f"Node con tốt nhất: {note}."
    if tag == "rb_if_over":
        new, lim = note.split("·", 1)[1].split(">" if note.startswith("True") else "≤")
        if note.startswith("True"):
            return f"f tốt nhất ({new.strip()}) vượt f_limit ({lim.strip()}) → quay lui."
        return f"f tốt nhất ({new.strip()}) không vượt f_limit ({lim.strip()}) → đi tiếp vào node này."
    if tag == "rb_return_fail":
        return f"Thất bại, trả về {note} (giá trị backed-up) cho node cha; lời gọi này rời ngăn xếp."
    if tag == "rb_if_alt":
        return "Có node con thứ hai → lấy f của nó làm alternative." if note == "True" else "Chỉ có 1 node con."
    if tag in ("rb_alt", "rb_alt_inf"):
        return f"Phương án dự phòng: {note}."
    if tag == "rb_call":
        if note.startswith("result"):
            return f"Lời gọi đệ quy đã trả về: {note} (cập nhật f của node con)."
        return f"Gọi đệ quy cho node con tốt nhất với {note}."
    if tag == "rb_if_result":
        return "Đã tìm thấy goal → trả lên trên." if note == "True" else "Chưa tìm thấy → chọn lại node con tốt nhất."
    if tag == "rb_return_result":
        return "Trả kết quả lên hàm gọi nó."
    if tag == "rbfs_def":
        return "Gọi RBFS."
    if tag == "rbfs_node":
        return "Tạo node gốc (root) từ trạng thái đầu."
    if tag == "rbfs_f":
        return "Tính f(root) = g + h."
    if tag == "rbfs_call":
        return "Bắt đầu đệ quy từ root với f_limit = ∞." if note.startswith("f_limit") else ""
    if tag in ("rbfs_if_none", "rbfs_return_none"):
        return "Không tìm thấy lời giải."
    return ""


def _explain_local(tag, note):
    """Giải thích các dòng của HILL_CLIMBING / SIMULATED_ANNEALING (notebook Buoi10)."""
    if tag in ("hc_def", "sa_def"):
        return "Gọi thuật toán tìm kiếm cục bộ."
    if tag in ("hc_init", "sa_init"):
        return "current = trạng thái đầu."
    if tag == "hc_path_init":
        return "path ghi lại các trạng thái đã đi qua."
    if tag in ("hc_while", "sa_while"):
        return "Lặp: xét các successor của current."
    if tag == "hc_max":
        return f"Chọn successor có VALUE lớn nhất: {note}."
    if tag == "hc_if":
        if note.endswith("True"):
            return f"Không có successor tốt hơn ({note.split('→')[0].strip()}) → dừng."
        return f"Successor tốt hơn current ({note.split('→')[0].strip()} sai) → đi tiếp."
    if tag == "hc_return":
        return f"Trả về current ({note}): tới goal, hoặc kẹt ở cực đại địa phương."
    if tag == "hc_move":
        return f"Đi tới successor tốt nhất: {note}."
    if tag == "hc_append":
        return "Ghi current vào path."
    if tag == "sa_moves_init":
        return "moves đếm số lần đổi trạng thái."
    if tag == "sa_t_init":
        return "Bắt đầu với t = 1."
    if tag == "sa_T":
        return f"Nhiệt độ T = schedule(t): {note} (giảm dần theo t)."
    if tag == "sa_if_T0":
        return "T = 0 → dừng." if note == "True" else "T > 0 → chạy tiếp."
    if tag == "sa_return":
        return f"Trả về current và số lần đổi trạng thái ({note})."
    if tag == "sa_choice":
        return f"Chọn ngẫu nhiên một successor: {note}."
    if tag == "sa_delta":
        return f"Độ chênh VALUE: {note}."
    if tag == "sa_if_better":
        return "Successor tốt hơn → luôn nhận." if note == "True" else "Successor không tốt hơn → nhận với xác suất exp(delta / T)."
    if tag == "sa_if_prob":
        r, p = note.split("→")[0].split("<")
        ok = note.endswith("True")
        return f"Số ngẫu nhiên {r.strip()} {'<' if ok else '≥'} exp(delta / T) = {p.strip()} → {'nhận' if ok else 'không nhận'} trạng thái xấu hơn."
    if tag in ("sa_move1", "sa_move2"):
        return f"Đổi trạng thái: {note}."
    if tag in ("sa_inc1", "sa_inc2"):
        return f"Tăng số lần đổi trạng thái: {note}."
    if tag == "sa_t_inc":
        return f"Sang vòng tiếp theo: {note}."
    return ""


def _explain_lbs(tag, note):
    """Giải thích các dòng của LOCAL_BEAM_SEARCH (notebook Buoi11)."""
    return {
        "lbs_def": "Gọi Local Beam Search.",
        "lbs_init": f"Sinh {note} (không dùng trạng thái đầu của bảng nhập).",
        "lbs_parent_init": "parent lưu trạng thái cha để in đường đi.",
        "lbs_for": f"Vòng lặp mới: {note}.",
        "lbs_print": f"In VALUE của k trạng thái: {note}.",
        "lbs_for_s": "Kiểm tra từng trạng thái trong beam có phải goal không.",
        "lbs_goal": "Có trạng thái là goal!" if note == "True" else "Chưa trạng thái nào là goal.",
        "lbs_return": "Trả về goal và đường đi từ trạng thái ngẫu nhiên ban đầu tới goal.",
        "lbs_all_init": "Gom successor của tất cả trạng thái trong beam.",
        "lbs_for_s2": f"Xét {note}.",
        "lbs_for_child": f"Tổng cộng {note}.",
        "lbs_if_new": f"Bỏ trùng còn {note}.",
        "lbs_append": "Thêm successor mới vào all_successors.",
        "lbs_if_parent": f"{note.capitalize()} → ghi lại trạng thái cha.",
        "lbs_set_parent": "parent[child] = s.",
        "lbs_if_empty": "Không có successor nào." if note == "True" else "Có successor → chọn k cái tốt nhất.",
        "lbs_return_none": "Không có successor → thất bại.",
        "lbs_sort": f"Sắp xếp all_successors theo VALUE giảm dần ({note}).",
        "lbs_select": f"Giữ lại {note} làm beam mới (bảng Frontier).",
        "lbs_return_none2": "Hết số vòng lặp tối đa mà chưa tới goal.",
    }.get(tag, "")


def _explain_ao(tag, note):
    """Giải thích các dòng của OR_SEARCH / AND_SEARCH (notebook Buoi11)."""
    if tag == "or_def":
        return f"Gọi OR_SEARCH: {note} → thêm vào ngăn xếp đệ quy."
    if tag == "or_goal":
        return "Trạng thái này là goal!" if note == "True" else "Chưa phải goal."
    if tag == "or_return_goal":
        return "Đã tới goal → kế hoạch rỗng []."
    if tag == "or_in_path":
        return "Trạng thái đã có trong path → vòng lặp." if note == "True" else "Không lặp lại trạng thái cũ."
    if tag == "or_return_loop":
        return "Gặp vòng lặp → thất bại (None)."
    if tag == "or_for":
        return f"Robot thử hành động {note.split('=', 1)[-1].strip()}."
    if tag == "or_and_call":
        if note.startswith("plan"):
            return f"AND_SEARCH trả về: {note.split('=', 1)[-1].strip()}."
        return f"Hành động có {note.split(':', 1)[-1].strip()} → gọi AND_SEARCH (mọi kết quả phải giải được)."
    if tag == "or_if_plan":
        return "Mọi kết quả đều có kế hoạch → chọn hành động này." if note == "True" else "Có kết quả không giải được → thử hành động khác."
    if tag == "or_return_plan":
        return f"Trả về kế hoạch {note}."
    if tag == "or_return_none":
        return "Không hành động nào thỏa mãn → thất bại (None)."
    if tag == "and_def":
        return f"AND_SEARCH: môi trường có thể cho {note}."
    if tag == "and_plans_init":
        return "plans lưu kế hoạch con cho từng kết quả."
    if tag == "and_for":
        return f"Tìm kế hoạch cho kết quả {note.split('=', 1)[-1].strip()}."
    if tag == "and_or_call":
        return f"OR_SEARCH của kết quả này trả về: {note.split('=', 1)[-1].strip()}."
    if tag == "and_if_none":
        return "Kết quả này không có kế hoạch." if note == "True" else "Kết quả này có kế hoạch."
    if tag == "and_return_none":
        return "Một kết quả không giải được → cả AND_SEARCH thất bại."
    if tag == "and_set":
        return "Ghi kế hoạch con vào plans[s]."
    if tag == "and_return":
        return f"Mọi kết quả đều có kế hoạch ({note})."
    if tag == "ao_def":
        return "Gọi AND-OR Search."
    if tag == "ao_call":
        if note.startswith("→"):
            return "Tìm được kế hoạch có điều kiện." if "kế hoạch" in note else "Không có kế hoạch nào chắc chắn thành công."
        return "Bắt đầu OR_SEARCH từ trạng thái đầu với path rỗng."
    return ""


# ##############################################################################
# CSP: Backtracking, Backtracking + Inference, AC-3
# ##############################################################################

class CSPFrame:
    """Trạng thái ngay sau khi chạy 1 dòng code (đủ để vẽ lại, nên Prev chỉ là quay về frame trước)."""
    __slots__ = ("tag", "note", "msg", "assignment", "domains", "var", "value", "bad", "arc", "queue", "new_arcs",
                 "calls", "backs", "arcs", "step", "line")


class CSPMachine:
    """Chạy trước toàn bộ thuật toán CSP và ghi lại 1 CSPFrame cho mỗi dòng code (không gian rất nhỏ nên tức thì).
    pos = số dòng đã chạy. Cùng cách điều khiển với SearchMachine: next / prev / line_next / line_prev.

    algo: "BT" (Backtracking), "BTI" (Backtracking + Inference, inference = "FC" | "MAC"), "AC3"."""

    def __init__(self, csp, algo, inference=None):
        self.csp = ac3.copy_csp(csp)            # bản gốc, không đổi: để biết giá trị nào đã bị loại
        self.algo, self.inference = algo, inference
        self.frames, self.steps = [], []        # steps[i] = chỉ số frame đầu của bước i
        self.pos = 0
        self._cur = dict(assignment={}, domains=ac3.copy_csp(csp).domains, var=None, value=None, bad=(), arc=None,
                         queue=[], new_arcs=0, calls=0, backs=0, arcs=0)
        self.initial = self._frame(None, "", "")
        if algo == "AC3":
            self.result = self._ac3()
        else:
            self._emit("bs_def", "", "Bắt đầu Backtracking Search.")
            self._emit("bs_ret", "assignment = {}", "Gọi BACKTRACK với assignment rỗng.")
            self.result = self._backtrack()

    # ---- ghi frame
    def _frame(self, tag, note, msg):
        c, f = self._cur, CSPFrame()
        f.tag, f.note, f.msg = tag, note, msg
        f.assignment = tuple(c["assignment"].items())
        f.domains = {X: tuple(d) for X, d in c["domains"].items()}
        f.queue = tuple(c["queue"])
        for k in ("var", "value", "bad", "arc", "new_arcs", "calls", "backs", "arcs"):
            setattr(f, k, c[k])
        f.step, f.line = len(self.steps) - 1, len(self.frames) - (self.steps[-1] if self.steps else 0)
        return f

    def _emit(self, tag, note="", msg="", start=False, **state):
        """1 dòng code vừa chạy. start: dòng này mở đầu một bước mới (Node tiếp)."""
        self._cur.update(state)
        if start or not self.steps:
            self.steps.append(len(self.frames))
        self.frames.append(self._frame(tag, note, msg))

    # ---- BACKTRACK (backtracking.py), thêm INFERENCE nếu algo = "BTI"
    def _backtrack(self):
        c, csp = self._cur, self.csp
        a = c["assignment"]
        c["calls"] += 1
        self._emit("bt_def", f"đã gán {len(a)}/{len(csp.variables)} biến",
                   f"Lời gọi BACKTRACK thứ {c['calls']}: đã gán {len(a)}/{len(csp.variables)} biến.",
                   start=c["calls"] > 1, var=None, value=None, bad=())
        done = len(a) == len(csp.variables)
        self._emit("bt_complete", str(done), "Mọi biến đã có giá trị." if done else "Còn biến chưa gán → tiếp tục.")
        if done:
            self._emit("bt_ret_ok", "", "assignment đã đầy đủ → trả về, đây là lời giải.")
            return dict(a)
        var = backtracking.SELECT_UNASSIGNED_VARIABLE(csp, a)
        self._emit("bt_var", f"var = '{var}'", f"Chọn biến chưa gán đầu tiên theo thứ tự: {var}.", var=var)
        now = ac3.CSP(csp.variables, c["domains"], csp.neighbors, csp.constraint)
        for value in backtracking.ORDER_DOMAIN_VALUES(now, var, a):
            self._emit("bt_for", f"value = '{value}'", f"Thử {var} = {value}.", var=var, value=value, bad=())
            bad = tuple(X for X in csp.neighbors[var] if X in a and not csp.constraint(var, value, X, a[X]))
            self._emit("bt_if", str(not bad), f"{var} = {value} trùng màu với {', '.join(bad)} → bỏ qua." if bad
                       else f"{var} = {value} không trùng màu với vùng kề nào đã tô.", bad=bad)
            if bad:
                continue
            a[var] = value
            self._emit("bt_add", f"{var} = {value}", f"Thêm {var} = {value} vào assignment.")
            saved, ok = c["domains"], True
            if self.algo == "BTI":
                name = "FORWARD_CHECKING" if self.inference == "FC" else "MAC"
                self._emit("bt_save", "", "Giữ lại domains hiện tại để khôi phục nếu phải quay lui.")
                self._emit("bt_inf", name, f"Gọi INFERENCE = {name}.")
                new = self._forward_checking(var, value) if self.inference == "FC" else self._mac(var, value)
                ok = new is not None
                c["domains"] = new if ok else saved     # failure: bỏ domains vừa thu hẹp
                self._emit("bt_if_inf", str(ok), "INFERENCE thành công." if ok else
                           "INFERENCE trả về failure → không cần đi sâu thêm.", arc=None, queue=[], bad=())
                if ok:
                    self._emit("bt_add_inf", "", "Dùng domains đã thu hẹp cho các lời gọi sau.")
            if ok:
                self._emit("bt_call", "", f"Gọi đệ quy BACKTRACK với {var} = {value}.")
                result = self._backtrack()
                c.update(var=var, value=value, bad=())
                self._emit("bt_if_res", str(result is not None), "Lời gọi con tìm được lời giải." if result is not None
                           else "Lời gọi con trả về failure.")
                if result is not None:
                    self._emit("bt_ret_res", "", "Trả lời giải về cho lời gọi phía trên.")
                    return result
            del a[var]
            c["backs"] += 1
            self._emit("bt_del", f"xóa {var}", f"Quay lui: xóa {var} = {value} khỏi assignment.")
            if self.algo == "BTI":
                self._emit("bt_restore", "", "Khôi phục domains như trước khi gán.", domains=saved)
        self._emit("bt_ret_fail", "", f"Đã thử hết giá trị của {var} → trả về failure.", value=None, bad=())
        return None

    # ---- INFERENCE (backtracking.py)
    def _forward_checking(self, var, value):
        c, csp = self._cur, self.csp
        self._emit("inf_def", f"{var} = {value}", f"Xét các vùng kề của {var}.")
        new = {X: list(d) for X, d in c["domains"].items()}
        self._emit("inf_copy", "", "Sao chép domains để thu hẹp.", domains=new)
        new[var] = [value]
        self._emit("inf_set", "", f"{var} chỉ còn giá trị {value}.")
        for Xk in csp.neighbors[var]:
            self._emit("fc_for", f"Xk = '{Xk}'", f"Xét vùng kề {Xk}.", arc=(Xk, var))
            old = new[Xk]
            new[Xk] = [y for y in old if csp.constraint(var, value, Xk, y)]
            gone = [y for y in old if y not in new[Xk]]
            self._emit("fc_filter", f"loại {gone[0]}" if gone else "không đổi",
                       f"Loại {gone[0]} khỏi domain của {Xk}." if gone else f"Domain của {Xk} không có {value}.")
            self._emit("fc_empty", str(not new[Xk]), f"{Xk} không còn giá trị nào!" if not new[Xk]
                       else f"{Xk} còn {', '.join(new[Xk])}.", bad=() if new[Xk] else (Xk,))
            if not new[Xk]:
                self._emit("fc_fail", "", f"Domain của {Xk} rỗng → failure.")
                return None
        self._emit("inf_ret", "", "Không có domain nào rỗng → trả về domains đã thu hẹp.", arc=None)
        return new

    def _mac(self, var, value):
        c, csp = self._cur, self.csp
        self._emit("inf_def", f"{var} = {value}", f"Duy trì nhất quán cung sau khi gán {var}.")
        new = {X: list(d) for X, d in c["domains"].items()}
        self._emit("inf_copy", "", "Sao chép csp để thu hẹp domains.", domains=new)
        new[var] = [value]
        self._emit("inf_set", "", f"{var} chỉ còn giá trị {value}.")
        queue = [(Xk, var) for Xk in csp.neighbors[var]]
        self._emit("mac_call", f"{len(queue)} cung", f"Chạy AC-3 với các cung đi tới {var}.", queue=queue,
                   new_arcs=len(queue))
        self._ac3_loop(queue, detail=False)
        empty = tuple(X for X in csp.variables if not new[X])
        self._emit("mac_empty", str(bool(empty)), f"Domain của {', '.join(empty)} rỗng." if empty
                   else "Không có domain nào rỗng.", arc=None, bad=empty)
        if empty:
            self._emit("mac_fail", "", "Có domain rỗng → failure.")
            return None
        self._emit("inf_ret", "", "Trả về domains đã nhất quán cung.")
        return new

    # ---- AC-3 (ac3.py)
    def _ac3(self):
        csp, queue = self.csp, []
        self._emit("ac_def", "", "Bắt đầu AC-3.")
        self._emit("ac_none", "True", "Chưa có queue → đưa vào mọi cung.")
        queue += ac3.all_arcs(csp)
        self._emit("ac_all", f"{len(queue)} cung", f"Queue ban đầu có {len(queue)} cung (mỗi cặp vùng kề có 2 cung).",
                   queue=queue)
        self._ac3_loop(queue, detail=True)
        self._emit("ac_ret", "", "Queue rỗng → trả về csp với domains đã thu hẹp.", arc=None)
        return self._cur["domains"]

    def _ac3_loop(self, queue, detail):
        """Vòng while của AC_3. detail: đi vào từng dòng của RM_INCONSISTENT_VALUES (thuật toán AC-3 riêng);
        khi AC-3 chạy bên trong MAC thì gộp lại cho gọn."""
        c, csp = self._cur, self.csp
        dom = c["domains"]
        while True:
            self._emit("ac_while", str(bool(queue)), f"Queue còn {len(queue)} cung." if queue else
                       "Queue rỗng → dừng.", start=detail, arc=None, bad=(), new_arcs=0)
            if not queue:
                return
            Xi, Xj = queue.pop(0)
            c["arcs"] += 1
            self._emit("ac_pop", f"({Xi}, {Xj})", f"Lấy cung ({Xi}, {Xj}) ra khỏi queue.", arc=(Xi, Xj))
            gone = [x for x in dom[Xi] if not any(csp.constraint(Xi, x, Xj, y) for y in dom[Xj])]
            if detail:
                self._emit("ac_if", "gọi hàm", f"Mỗi màu của {Xi} có màu nào của {Xj} khác nó không?")
                self._emit("rm_def", f"Xi = {Xi}, Xj = {Xj}", f"Kiểm tra domain của {Xi} so với {Xj}.")
                self._emit("rm_init", "", "Chưa xóa giá trị nào.")
                for x in list(dom[Xi]):
                    self._emit("rm_for", f"x = '{x}'", f"Xét {Xi} = {x}.", value=x)
                    ok = [y for y in dom[Xj] if csp.constraint(Xi, x, Xj, y)]
                    self._emit("rm_if", str(not ok), f"{Xi} = {x} đi được với {Xj} = {ok[0]} → giữ lại." if ok else
                               f"Không còn màu nào của {Xj} khác {x} → xóa {x}.")
                    if not ok:
                        dom[Xi].remove(x)
                        self._emit("rm_del", f"xóa {x}", f"Xóa {x} khỏi domain của {Xi}.",
                                   bad=() if dom[Xi] else (Xi,))
                        self._emit("rm_set", "", "Ghi nhận đã có giá trị bị xóa.")
                self._emit("rm_ret", str(bool(gone)), f"Domain của {Xi} " + ("đã thay đổi." if gone else "không đổi."),
                           value=None)
            else:
                dom[Xi][:] = [x for x in dom[Xi] if x not in gone]
            self._emit("ac_if", str(bool(gone)) + ("" if detail or not gone else f" · loại {', '.join(gone)}"),
                       f"Domain của {Xi} vừa bị thu hẹp → phải xét lại các vùng kề {Xi}." if gone else
                       f"Domain của {Xi} không đổi → sang cung tiếp theo.", bad=() if dom[Xi] else (Xi,))
            if not gone:
                continue
            groups = [[Xk] for Xk in csp.neighbors[Xi]] if detail else [csp.neighbors[Xi]]
            for g in groups:
                self._emit("ac_for", f"Xk = '{g[0]}'" if detail else ", ".join(g),
                           f"Vùng kề của {Xi}: {', '.join(g)}.")
                queue += [(Xk, Xi) for Xk in g]
                c["new_arcs"] += len(g)
                self._emit("ac_add", f"+({g[0]}, {Xi})" if detail else f"+{len(g)} cung",
                           f"Thêm {', '.join(f'({Xk}, {Xi})' for Xk in g)} vào cuối queue.")

    # ---- thông tin
    @property
    def frame(self):
        return self.frames[self.pos - 1] if self.pos else self.initial

    @property
    def status(self):
        """None: đang chạy; "ok": có lời giải; "fail": vô nghiệm; "open": AC-3 xong nhưng còn biến nhiều giá trị."""
        if self.pos < len(self.frames):
            return None
        if self.algo != "AC3":
            return "ok" if self.result is not None else "fail"
        sizes = [len(d) for d in self.result.values()]
        return "fail" if 0 in sizes else "ok" if max(sizes) == 1 else "open"

    @property
    def found(self):
        return self.status in ("ok", "open") or None

    @property
    def cursor(self):
        """Số bước đã chạy xong."""
        f = self.frame
        return 0 if not self.pos else f.step + (0 if self.sub else 1)

    @property
    def sub(self):
        """Số dòng đã chạy của bước đang dở (0: đang ở ranh giới giữa 2 bước)."""
        return 0 if not self.pos or self.pos == self._end(self.frame.step) else self.frame.line + 1

    def _end(self, step):
        return self.steps[step + 1] if step + 1 < len(self.steps) else len(self.frames)

    def step_trace(self):
        """(trace của bước đang chạy, chỉ số dòng vừa chạy) cho bảng Code."""
        f = self.frame
        if f.tag is None:
            return [], -1
        a = self.steps[f.step]
        return [(g.tag, g.note) for g in self.frames[a:self._end(f.step)]], f.line

    # ---- điều khiển
    def can_next(self):
        return self.pos < len(self.frames)

    def can_prev(self):
        return self.pos > 0

    def line_next(self):
        if not self.can_next():
            return False
        self.pos += 1
        return True

    def line_prev(self):
        if not self.can_prev():
            return False
        self.pos -= 1
        return True

    def next(self):
        """Chạy tới hết bước hiện tại."""
        if not self.can_next():
            return False
        self.pos = self._end(self.frames[self.pos].step)
        return True

    def prev(self):
        """Lùi về đầu bước đang chạy (hoặc đầu bước trước)."""
        if not self.can_prev():
            return False
        self.pos = self.steps[self.frame.step]
        return True

    def run_to_end(self, budget=None):
        self.pos = len(self.frames)


# ---- code hiển thị: lấy thẳng từ backtracking.py / ac3.py nên luôn khớp với file; mỗi dòng khớp mẫu thì có tag
_BT_TAGS = [("def BACKTRACK", "bt_def"), ("if is_complete", "bt_complete"), ("return assignment", "bt_ret_ok"),
            ("var = SELECT", "bt_var"), ("for value in", "bt_for"), ("if is_consistent", "bt_if"),
            ("assignment[var] = value", "bt_add"), ("domains = csp.domains", "bt_save"),
            ("inferences = INFERENCE", "bt_inf"), ("if inferences != failure", "bt_if_inf"),
            ("csp.domains = inferences", "bt_add_inf"), ("result = BACKTRACK", "bt_call"), ("INFERENCE)", "bt_call"),
            ("if result != failure", "bt_if_res"), ("return result", "bt_ret_res"), ("del assignment[var]", "bt_del"),
            ("csp.domains = domains", "bt_restore"), ("return failure", "bt_ret_fail")]
_BS_TAGS = [("def ", "bs_def"), ("return ", "bs_ret")]
_FC_TAGS = [("def ", "inf_def"), ("new = copy_csp", "inf_copy"), ("new.domains[var] =", "inf_set"),
            ("for Xk in", "fc_for"), ("new.domains[Xk] = [", "fc_filter"), ("if csp.constraint", "fc_filter"),
            ("if new.domains[Xk] ==", "fc_empty"), ("return failure", "fc_fail"), ("return new.domains", "inf_ret")]
_MAC_TAGS = [("def ", "inf_def"), ("new = copy_csp", "inf_copy"), ("new.domains[var] =", "inf_set"),
             ("AC_3(new", "mac_call"), ("if any(", "mac_empty"), ("return failure", "mac_fail"),
             ("return new.domains", "inf_ret")]
_AC_TAGS = [("def ", "ac_def"), ("if queue is None", "ac_none"), ("queue = all_arcs", "ac_all"),
            ("while ", "ac_while"), ("Xi, Xj = REMOVE_FIRST", "ac_pop"), ("if RM_INCONSISTENT", "ac_if"),
            ("for Xk in", "ac_for"), ("queue.append", "ac_add"), ("return csp", "ac_ret")]
_RM_TAGS = [("def ", "rm_def"), ("removed = False", "rm_init"), ("for x in", "rm_for"), ("if not any(", "rm_if"), ("for y in", "rm_if"),
            ("csp.domains[Xi].remove", "rm_del"), ("removed = True", "rm_set"), ("return removed", "rm_ret")]


def _tagged_source(func, tags):
    return [(line, next((t for pat, t in tags if line.strip().startswith(pat)), None))
            for line in inspect.getsource(func).rstrip().split("\n")]


def csp_code_lines(algo, inference, order, colors, fixed):
    """Code của thuật toán CSP + phần khởi tạo bài toán tô màu theo đầu vào hiện tại."""
    gap = [("", None)]
    if algo == "AC3":
        out = ([("# hàm thuật toán AC-3", None)] + _tagged_source(ac3.AC_3, _AC_TAGS) + gap
               + [("# xóa giá trị của Xi không nhất quán với Xj", None)]
               + _tagged_source(ac3.RM_INCONSISTENT_VALUES, _RM_TAGS))
        call = "AC_3(csp)"
    elif algo == "BT":
        out = ([("# hàm thuật toán Backtracking Search", None)] + _tagged_source(backtracking.BACKTRACKING_SEARCH, _BS_TAGS)
               + gap + _tagged_source(backtracking.BACKTRACK, _BT_TAGS))
        call = "assignment = BACKTRACKING_SEARCH(csp)"
    else:
        out = ([("# Backtracking Search cải thiện bằng INFERENCE", None)]
               + _tagged_source(backtracking.BACKTRACKING_SEARCH_INFERENCE, _BS_TAGS) + gap
               + _tagged_source(backtracking.BACKTRACK_INFERENCE, _BT_TAGS) + gap)
        if inference == "FC":
            out += [("# INFERENCE = Forward Checking", None)] + _tagged_source(backtracking.FORWARD_CHECKING, _FC_TAGS)
        else:
            out += ([("# INFERENCE = MAC (chạy AC-3 sau mỗi lần gán)", None)] + _tagged_source(backtracking.MAC, _MAC_TAGS)
                    + gap + _tagged_source(ac3.AC_3, _AC_TAGS))
        call = f"BACKTRACKING_SEARCH_INFERENCE(csp, {'FORWARD_CHECKING' if inference == 'FC' else 'MAC'})"
    fx = [f'"{X}": "{v}"' for X, v in fixed.items()]
    fx = [", ".join(fx[i:i + 3]) for i in range(0, len(fx), 3)] or [""]         # 3 vùng 1 dòng cho vừa bảng Code
    fx = [("fixed = {" if i == 0 else "         ") + t + ("}" if i == len(fx) - 1 else ",") for i, t in enumerate(fx)]
    out += gap + [("# Bài toán tô màu bản đồ Úc (fixed: vùng đã tô sẵn)", None),
                  ("order = [" + ", ".join(f'"{X}"' for X in order) + "]", "setup_init"),
                  ("colors = [" + ", ".join(f'"{x}"' for x in colors) + "]", "setup_init"),
                  *((t, "setup_goal") for t in fx),
                  ("csp = map_coloring(order, colors, fixed)", "setup_problem"),
                  (call, "call")]
    return out


CSP_INIT_TRACE = [("setup_init", ""), ("setup_goal", ""), ("setup_problem", ""), ("call", "")]
