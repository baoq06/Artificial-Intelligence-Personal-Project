# Search Visualizer — BFS, DFS, UCS, DLS, IDS, GBFS, A*, RBFS, Hill Climbing, Simulated Annealing, Local Beam & AND-OR trên 8-Puzzle và Vacuum Robot

Ứng dụng **Python + Pygame** minh họa từng bước mười hai thuật toán tìm kiếm **BFS**, **DFS**, **UCS** (Uniform Cost Search), **DLS** (Depth-Limited Search), **IDS** (Iterative Deepening Search), **GBFS** (Greedy Best-First Search), **A\***, **RBFS** (Recursive Best-First Search) và các thuật toán tìm kiếm cục bộ **Hill Climbing**, **Simulated Annealing**, **Local Beam Search**, cùng **AND-OR Search** cho môi trường không xác định trên hai bài toán **8-Puzzle** và **Vacuum Robot**, trong ba môi trường *Fully Observable*, *Partially Observable* và *Sensorless*. Mỗi lần bấm *Next*, thuật toán chạy đúng **một dòng code**: bảng **Code** highlight dòng đó, các bảng Node, Frontier (Queue/Stack), Empty cập nhật ngay theo dòng vừa chạy (`dequeue`, `explored.add`, `enqueue`…). Nút *Node tiếp* chạy hết cả vòng lặp để xét xong một node. Khi tìm thấy goal, bảng **Đường đi** hiện toàn bộ đường đi từ đầu đến goal.

> **Sinh viên:** Mai Quốc Bảo · **MSSV:** 24110080 · HCM-UTE

![8-Puzzle với BFS tìm thấy goal](screenshots/02_puzzle_bfs_found.png)

## Tính năng

- **Chọn trò chơi và thuật toán** bằng dropdown: 8-Puzzle / Vacuum Robot, BFS / DFS / UCS / DLS / IDS / GBFS / A* / RBFS / Hill Climbing / Simulated Annealing / Local Beam / AND-OR. Với DLS, chỉnh giới hạn độ sâu `limit` bằng nút `−` / `+` ở góc trên phải (hoặc phím `-` / `+`).
- **Bài toán CSP — Tô màu bản đồ Úc**: Backtracking, Backtracking + Inference (Forward Checking / MAC) và AC-3, xem mục [CSP](#csp-tô-màu-bản-đồ-backtracking-ac-3).
- **Chọn môi trường** bằng dropdown: *Fully Observable* (mặc định), *Partially Observable*, *Sensorless*. Ở hai môi trường sau, thuật toán tìm kiếm trên **belief state** (tập các trạng thái có thể), xem mục [Partially Observable và Sensorless](#partially-observable-và-sensorless-notebook-buoi12).
- **Điều khiển từng bước**:
  - `Next` / `Prev`: chạy tới / lùi lại **1 dòng code**.
  - `Node tiếp`: chạy hết vòng lặp hiện tại (xét xong 1 node), highlight lướt qua các dòng còn lại.
  - `Auto`: tự bấm Next liên tục, thanh trượt chỉnh 1–240 dòng/giây.
  - `Kết quả`: chạy nhanh đến khi tìm thấy goal, bấm lần nữa để dừng.
  - `Reset`.
- **Bảng Code**: hiện code BFS/DFS/UCS giống notebook, kèm phần khởi tạo `Problem(...)` tương ứng với trò đang chọn (`actions_puzzle`/`result_puzzle` hoặc `actions_vacuum`/`result_vacuum`, trạng thái đầu và goal theo đầu vào hiện tại).
  - Mỗi lần *Next*, highlight chuyển sang dòng kế tiếp của vòng lặp (`while` → `pop`/`dequeue` → `for` → `if` → `push`/`enqueue` …), kèm giá trị như `action = 'Up'`, `True`/`False`. Bảng Node giải thích dòng vừa chạy.
  - Dòng đang chạy luôn được cuộn vào tầm nhìn; có thể tự cuộn bằng con lăn.
- **Bảng Đường đi**: sau khi tìm thấy goal, hiện chuỗi hành động (`Down → Right`) và từng trạng thái từ *Bước 0* đến *GOAL*, cuộn được khi đường đi dài. Đường đi cũng được in ra terminal giống output của notebook (`Step 0:`, `Step 1:` …).
- **Ba bảng trạng thái**:
  - **Node**: node vừa được lấy ra khỏi Frontier, kèm một câu giải thích dòng code vừa chạy.
  - **Frontier**: Queue (FIFO) với BFS, Stack (LIFO) với DFS, Priority Queue với UCS; có nhãn `HEAD` / `TOP` / `MIN` cho phần tử sắp được lấy ra.
  - **Empty**: các node đã thăm (explored), node mới nhất ở đầu.
- **Animation mượt**: ô số trượt, robot di chuyển giữa hai phòng, bụi mờ dần và có hiệu ứng hút. Thẻ mới sinh hiện dần kèm viền nổi bật.
- **Phát lại đường đi** từ đầu đến goal sau khi tìm thấy lời giải.
- **Tùy chỉnh đầu vào**:
  - 8-Puzzle: chỉnh trạng thái đầu và đích (click 2 ô để hoán đổi, hoặc click 1 ô rồi gõ `0–8`), có nút *Random* và *Về mặc định*. Đầu vào không giải được sẽ bị cảnh báo và khóa nút chạy.
  - Vacuum: đổi Dirty/Clean từng phòng, chọn vị trí xuất phát của robot, chỉnh trạng thái đích.

- **Trang cuộn được**: nếu màn hình không đủ cao, nội dung kéo dài xuống dưới và có thanh cuộn bên phải (kéo thanh cuộn, lăn chuột, hoặc dùng phím ↑ ↓ / PgUp PgDn). Nút *Đường đi* trên bàn chơi cuộn thẳng tới bảng Đường đi.

- **Cửa sổ co giãn được**: kéo giãn cửa sổ thì giao diện tự co/giãn theo chiều rộng. Muốn cửa sổ mặc định nhỏ hơn thì giảm hằng số `UI_SCALE` trong `visualizer.py` (ví dụ `0.85`).

### Bố cục

| Hàng | Bên trái | Bên phải |
|---|---|---|
| 1 | Bàn chơi + nút điều khiển + tốc độ Auto | Code (highlight dòng đang chạy) |
| 2 | Node · Frontier · Empty | |
| 3 | Đầu vào | Đường đi |

## Ảnh chụp ứng dụng

| 8-Puzzle · BFS đang chạy từng dòng (giữa vòng lặp 2) | 8-Puzzle · DFS (đường đi dài, cuộn được) |
|---|---|
| ![BFS đang chạy](screenshots/01_puzzle_bfs_running.png) | ![DFS](screenshots/03_puzzle_dfs.png) |

| Vacuum Robot · DFS | Dropdown chọn trò chơi |
|---|---|
| ![Vacuum Robot](screenshots/04_vacuum_dfs.png) | ![Dropdown](screenshots/05_dropdown.png) |

| 8-Puzzle · UCS (chi phí g trên từng thẻ) | Vacuum Robot · UCS |
|---|---|
| ![UCS 8-Puzzle](screenshots/06_puzzle_ucs.png) | ![UCS Vacuum](screenshots/07_vacuum_ucs.png) |

## Cài đặt và chạy

Yêu cầu: Python 3.9+ (đã thử với 3.11) và `pygame`.

```bash
pip install -r requirements.txt
python visualizer.py
```

### Phím tắt

| Phím | Chức năng |
|---|---|
| `→` / `←` | Next / Prev (1 dòng code) |
| `Shift` + `→` | Node tiếp (chạy hết vòng lặp) |
| `Shift` + `←` | Lùi về đầu vòng lặp (hoặc lùi cả vòng lặp trước) |
| `Space` | Auto / Pause |
| `R` | Reset |
| `-` / `+` | DLS: giảm / tăng `limit` |
| `Esc` | Đóng dropdown / bỏ chọn ô |
| `↑` `↓` / `PgUp` `PgDn` / `Home` `End` | Cuộn trang |

## Cách hoạt động của ba thuật toán

Logic bám theo hai notebook bài tập (`Problem`, `Node`, `child_node`, `solution`), chỉ khác là thuật toán được tách thành từng dòng để có thể bấm *Next* / *Prev* (mỗi dòng có thể hoàn tác).

| | BFS | DFS | UCS | DLS | IDS | GBFS | A* | RBFS |
|---|---|---|---|---|---|---|---|---|
| Frontier | Queue (FIFO) | Stack (LIFO) | Priority Queue theo g(n) | Ngăn xếp đệ quy (đường đi root → node đang xét) | Ngăn xếp đệ quy, chạy lại DLS với limit = 0, 1, 2… | Priority Queue theo h(n) | Priority Queue theo f(n) = g(n) + h(n) | Ngăn xếp đệ quy, đi vào node con có f nhỏ nhất với f_limit = min(f_limit, f nhỏ thứ hai) |
| Kiểm tra goal | Khi **sinh node con** | Khi **lấy node ra** | Khi **lấy node ra** | Khi **gọi đệ quy** `recursive_DLS(node, ...)` | Khi **gọi đệ quy** | Khi **lấy node ra** | Khi **lấy node ra** | Khi **gọi đệ quy** `RBFS_recursive(problem, node, f_limit)` |
| Bỏ qua node con | Đã ở Empty hoặc đã nằm trong Frontier | Chỉ cần đã ở Empty | Đã ở Empty, hoặc không rẻ hơn `best_cost` đã biết (đường rẻ hơn được `push` thêm; bản cũ khi lấy ra gặp `if node.state in explored: continue`) | Không có explored (tìm kiếm cây); `limit == 0` thì trả về `"cutoff"` | Không có explored (mỗi lần lặp làm mới bảng Empty) | Đã ở Empty; đã trong Frontier mà h nhỏ hơn thì `remove` node cũ + `insert` node mới | Như GBFS nhưng so sánh f | Không có explored; f vượt f_limit thì quay lui và cập nhật (back up) f của node con |
| Đường đi | Ít bước nhất | Có thể rất dài, không tối ưu | **Chi phí thấp nhất** | Đường đi trong giới hạn độ sâu, hoặc `"cutoff"` / `None` | Ít bước nhất (độ sâu nhỏ nhất) | Nhanh nhưng không đảm bảo tối ưu | **Chi phí thấp nhất** (h là heuristic chấp nhận được) | **Chi phí thấp nhất** như A*, nhưng chỉ nhớ đường đi đang xét |

### Tìm kiếm cục bộ: Hill Climbing, Simulated Annealing (notebook Buoi10)

Không có frontier / explored: chỉ có trạng thái `current` và hàm `VALUE` (càng lớn càng tốt, goal có VALUE = 0). Trong app, mỗi bước là 1 vòng `while`; bảng **Frontier** hiện các **successor** của current kèm VALUE (`MAX` = successor được Hill Climbing chọn, `CHỌN` = successor được Simulated Annealing chọn ngẫu nhiên), bảng **Empty** hiện các trạng thái đã đi qua.

- **Hill Climbing**: đi tới successor có VALUE lớn nhất, dừng khi không còn successor tốt hơn → có thể **kẹt ở cực đại địa phương**.
- **Simulated Annealing**: chọn ngẫu nhiên 1 successor, nhận trạng thái xấu hơn với xác suất `exp(delta / T)`, nhiệt độ `T = 0.995^t` giảm dần; chạy tới khi `T < 0.001` (khoảng 1378 vòng). Dùng cố định `seed = 24110080` như notebook nên mỗi lần chạy ra cùng kết quả.
- **VALUE**: 8-Puzzle = -(tổng khoảng cách Manhattan); Vacuum = -(số phòng bẩn + 1 nếu robot còn phải sang phòng kia).

### Local Beam Search, AND-OR Search (notebook Buoi11)

- **Local Beam Search**: bắt đầu từ **k trạng thái ngẫu nhiên** (`random_state`, seed 24110080 như notebook; không dùng trạng thái đầu của bảng nhập). Mỗi vòng gom mọi successor (bỏ trùng), giữ lại k trạng thái có VALUE lớn nhất. Bảng **Frontier** = beam (k trạng thái hiện tại), bảng **Empty** = `all_successors` đã sắp theo VALUE (`CHỌN` = được giữ lại). Chỉnh **k** bằng nút `−` / `+` (mặc định 10 với 8-Puzzle, 2 với Vacuum).
- **AND-OR Search**: chỉ dùng cho **Vacuum** (môi trường không xác định: `results` trả về nhiều kết quả). Mỗi bước = 1 lời gọi `OR_SEARCH`, bảng **Frontier** = ngăn xếp các lời gọi `OR_SEARCH`. Kết quả là **kế hoạch có điều kiện** dạng cây `if` (bảng Kế hoạch); nút *Phát lại* chạy thử kế hoạch (môi trường chọn ngẫu nhiên kết quả). Chọn mô hình `erratic` (vacuum thất thường, có kế hoạch) hoặc `slide` (Suck hút hỏng → không có kế hoạch) bằng nút `−` / `+`.

### Partially Observable và Sensorless (notebook Buoi12)

Robot không biết chắc mình đang ở trạng thái nào, nên mỗi node chứa một **belief** = tập các trạng thái có thể. Goal đạt được khi **mọi** trạng thái trong belief đều là goal.

- **Sensorless**: không có cảm biến. Mỗi hành động chỉ `PREDICT` (áp dụng hành động cho mọi trạng thái; trạng thái nào không làm được thì giữ nguyên). Đường đi tìm được đúng với mọi trạng thái trong belief.
- **Partially Observable**: sau `PREDICT`, robot nhận **percept** rồi `UPDATE` (chỉ giữ trạng thái cho đúng percept đó), nên một hành động sinh một node con cho mỗi percept. Percept của 8-Puzzle là hàng chứa ô trống, của Vacuum là (vị trí, tình trạng phòng đang đứng). Như notebook, đường đi **chỉ đúng khi nhận đúng các percept đó**; chỉ AND-OR Search cho kế hoạch đúng với mọi percept.

Trong app:

- **Bàn chơi** vẽ mọi trạng thái trong belief. Thẻ ghi `×n` = số trạng thái; rê chuột lên thẻ để xem đủ các trạng thái. Thẻ 8-Puzzle hiện `?` ở ô mà các trạng thái khác nhau; thẻ Vacuum là bản đồ 8 trạng thái, trạng thái thuộc belief thì sáng.
- **Đầu vào**: thêm / bỏ trạng thái trong belief ban đầu (8-Puzzle tối đa 4 trạng thái, Vacuum bật / tắt từng thẻ trong 8 trạng thái). Mặc định là ví dụ của notebook. Bấm ▶ *Phát lại* nhiều lần: mỗi lần app lấy một trạng thái làm **trạng thái thật** và báo nếu percept thật khác dự đoán.
- **BFS, DFS** dùng đúng code của notebook Buoi12. Các thuật toán còn lại notebook không có, app **mở rộng theo cùng mẫu** (`belief_actions`, `child_nodes`) với quy ước: chi phí tính theo hành động; `h(belief)` = h lớn nhất, `VALUE(belief)` = VALUE thấp nhất trong belief; k belief đầu của Local Beam = đi ngẫu nhiên từ belief ban đầu; AND-OR (chỉ Vacuum) có thêm mô hình `deterministic`.
- Không gian belief của 8-Puzzle sensorless rất lớn: từ 3 trạng thái trở lên có thể không tìm ra lời giải trong thời gian hợp lý. *Kết quả* tự tạm dừng sau 20 000 bước hoặc 20 giây, bấm lần nữa để chạy tiếp.

| 8-Puzzle · Partially Observable · BFS | Vacuum Robot · Sensorless · A* |
|---|---|
| ![Partially Observable](screenshots/08_puzzle_partial.png) | ![Sensorless](screenshots/09_vacuum_sensorless.png) |

### CSP: Tô màu bản đồ (Backtracking, AC-3)

Bài toán thỏa mãn ràng buộc không tìm đường đi mà tìm cách **gán giá trị cho các biến**: 7 vùng của nước Úc là 7 biến, mỗi vùng chọn 1 màu trong domain, hai vùng kề nhau phải khác màu. Khi chọn trò *Tô màu bản đồ*, danh sách thuật toán đổi sang nhóm CSP và ô *Môi trường* bị khóa (không áp dụng). Phần này viết theo mã giả trên slide, chưa có notebook.

- **Backtracking**: gán lần lượt từng biến, giá trị nào trùng màu với vùng kề thì bỏ qua, hết giá trị thì quay lui. Mỗi lần *Node tiếp* = 1 lời gọi `BACKTRACK`.
- **Backtracking + Inference**: sau mỗi lần gán thì gọi `INFERENCE` để thu hẹp domain của các biến khác, có domain rỗng thì quay lui ngay. Chọn *Forward Checking* (chỉ xét các vùng kề) hoặc *MAC* (chạy AC-3 lan truyền tiếp) bằng nút `−` / `+`.
- **AC-3**: xét từng cung `(Xi, Xj)` trong queue, xóa các giá trị của `Xi` không còn giá trị nào của `Xj` đi cùng được; domain của `Xi` thay đổi thì đưa các cung `(Xk, Xi)` vào lại queue. Mỗi lần *Node tiếp* = 1 cung.

| Bảng | Nội dung khi chạy CSP |
|---|---|
| Bàn chơi | Bản đồ: viền cam = biến đang xét (`Xi`), viền xanh = `Xj`, viền đỏ = xung đột hoặc domain rỗng; chấm màu = domain |
| Biến / Cung | Biến và giá trị đang thử, hoặc cung đang xét, kèm giải thích dòng code vừa chạy |
| Assignment / Queue | Ngăn xếp các biến đã gán, hoặc queue các cung (AC-3 và MAC) |
| Domain | Giá trị còn lại của từng biến; giá trị bị loại thì gạch, vừa bị loại thì viền đỏ |
| Lời giải | Màu của từng vùng, số lần gọi, số lần quay lui |
| Đầu vào | Số màu (2–4), thứ tự biến (bấm 2 ô để đổi chỗ), vùng tô sẵn (bấm vào vùng trên bản đồ nhỏ) |

Với thứ tự biến mặc định `WA, NSW, T, NT, V, Q, SA` và 3 màu:

| | Số lần gọi `BACKTRACK` | Số lần quay lui |
|---|---|---|
| Backtracking | 42 | 34 |
| + Forward Checking | 24 | 28 |
| + MAC | 12 | 10 |

AC-3 chỉ thu hẹp domain chứ không chọn giá trị: nếu mọi vùng còn đủ 3 màu thì không xóa được gì, nên mặc định tô sẵn `WA = Red`, `NT = Green` (suy ra được mọi vùng trừ Tasmania). Thử `WA = Red`, `Q = Green` để thấy AC-3 phát hiện bài toán vô nghiệm.

| Backtracking đang chạy | AC-3 đang chạy |
|---|---|
| ![Backtracking](screenshots/10_map_backtracking.png) | ![AC-3](screenshots/11_map_ac3.png) |

### Heuristic h(n) (dùng cho GBFS, A*, RBFS)

- **8-Puzzle**: tổng khoảng cách Manhattan của các ô tới vị trí trong goal (`heuristic_puzzle`, notebook Buoi8). App cho đổi goal nên h được tính theo goal đang chọn (`problems.py`); với goal mặc định dùng đúng hàm của notebook.
- **Vacuum Robot**: số phòng còn bẩn (`heuristic_vacuum`).

### Chi phí hành động (dùng cho UCS, GBFS, A*, RBFS)

- **8-Puzzle**: `Up` / `Down` tốn **1**, `Left` / `Right` tốn **2** (`step_cost_puzzle`, notebook Buoi6, trong `ucs.py`).
- **Vacuum Robot**: `Suck` tốn **1**, `Left` / `Right` tốn **2** (`step_cost_vacuum`, notebook Buoi6, trong `ucs.py`).
- Thẻ trong Frontier / Empty / Đường đi hiển thị `g=…` (tổng chi phí từ trạng thái đầu); bảng Node và Đường đi hiện chi phí từng bước và tổng chi phí.

Ví dụ với 8-Puzzle `((1,2,3),(4,0,6),(7,5,8))` → `((1,2,3),(4,5,6),(7,8,0))`: BFS tìm ra đường đi 2 nước (`Down`, `Right`) sau 3 vòng lặp, còn DFS đi qua hàng trăm nước vì đào sâu theo một nhánh.

> Ở BFS, khi con của node đang xét là goal, thuật toán dừng ngay. App hiển thị thẻ goal đó ở cuối Frontier (nhãn `GOAL`) để dễ theo dõi, dù trong code gốc nó không được `enqueue`.

## Cấu trúc dự án

```
├── visualizer.py   # giao diện app (chạy file này): theme, widget, bàn chơi, bảng nhập, bảng Code, bố cục, vòng lặp chính
├── bfs.py          # notebook Buoi4 chép đủ mọi cell: Problem, Node, Queue, enqueue, dequeue, BFS(), ...  (chạy thử: python bfs.py)
├── dfs.py          # notebook Buoi5 chép đủ mọi cell: Problem, Node, Stack, push, pop, DFS(), ...        (chạy thử: python dfs.py)
├── ucs.py          # notebook Buoi6 chép đủ mọi cell: PriorityQueue (heapq), push, pop, UCS(), step_cost  (chạy thử: python ucs.py)
├── dls.py          # notebook Buoi7 chép đủ mọi cell: recursive_DLS() đệ quy, DLS(problem, limit)       (chạy thử: python dls.py)
├── ids.py          # notebook Buoi8 IDS chép đủ mọi cell: IDS(problem, max_depth) gọi lại DLS           (chạy thử: python ids.py)
├── gbfs.py         # notebook Buoi8 GBFS chép đủ mọi cell: PriorityQueue, insert, find, remove, GBFS()  (chạy thử: python gbfs.py)
├── astar.py        # notebook Buoi8 A* chép đủ mọi cell: f = g + h, A_star(), heuristic Manhattan     (chạy thử: python astar.py)
├── rbfs.py         # notebook Buoi9 chép đủ mọi cell: expand, RBFS_recursive() đệ quy, RBFS()      (chạy thử: python rbfs.py)
├── hill_climbing.py        # notebook Buoi10 chép đủ mọi cell: successors, VALUE, HILL_CLIMBING()  (chạy thử: python hill_climbing.py)
├── simulated_annealing.py  # notebook Buoi10 chép đủ mọi cell: schedule, SIMULATED_ANNEALING()     (chạy thử: python simulated_annealing.py)
├── local_beam_search.py    # notebook Buoi11 chép đủ mọi cell: random_state, LOCAL_BEAM_SEARCH()  (chạy thử: python local_beam_search.py)
├── and_or_search.py        # notebook Buoi11 chép đủ mọi cell: OR_SEARCH, AND_SEARCH, print_plan (chạy thử: python and_or_search.py)
├── bfs_belief.py   # notebook Buoi12 BFS chép đủ mọi cell: belief_actions, predict, update, child_nodes, BFS() (chạy thử: python bfs_belief.py)
├── dfs_belief.py   # notebook Buoi12 DFS chép đủ mọi cell: như trên với Stack, DFS()                    (chạy thử: python dfs_belief.py)
├── backtracking.py # theo slide CSP: BACKTRACKING_SEARCH, bản có INFERENCE, FORWARD_CHECKING, MAC   (chạy thử: python backtracking.py)
├── ac3.py          # theo slide CSP: lớp CSP, AC_3, RM_INCONSISTENT_VALUES, bài toán tô màu bản đồ Úc (chạy thử: python ac3.py)
├── stepper.py      # 12 thuật toán chạy từng bước (BFSStepper … AndOrStepper, SearchMachine) và 3 thuật toán CSP (CSPMachine) + highlight dòng code
├── scaling.py      # vẽ sắc nét ở độ phân giải thật của cửa sổ (HiDPI): Surface + hàm vẽ theo toạ độ logic, Viewport
├── problems.py     # khởi tạo bài toán cho app: trạng thái mặc định, tạo Problem (cả belief), xáo trộn, kiểm tra giải được
├── ute_logo.png    # logo trường
└── screenshots/    # ảnh dùng trong README
```

## Thêm trò chơi hoặc thuật toán mới

Trong phần App của `visualizer.py` có hai danh sách `GAMES` và `ALGOS`; thêm một dòng vào đây là dropdown có thêm mục. Để mục mới chạy được còn cần:

- **Thuật toán mới**: chép notebook vào một file mới (như `bfs.py` / `dfs.py` / `ucs.py`), rồi trong `stepper.py` thêm một lớp con của `SearchAlgorithm` (xem `BFSStepper` / `DFSStepper` / `UCSStepper`), đăng ký trong `ALGORITHMS`, thêm code hiển thị (`code_lines`) và cách map từng bước sang dòng code (`step_trace`). Dòng code nào làm thay đổi Frontier/Empty thì khai báo trong `_TAG_OP` để Next/Prev theo dòng cập nhật đúng các bảng.
- **Trò chơi mới**: thêm `actions` / `result` / `step_cost` và hàm tạo `Problem` (`problems.py`), cách vẽ trạng thái và bảng nhập đầu vào (`visualizer.py`).

## Lưu ý

- DFS trên 8-Puzzle thường cho đường đi rất dài (có thể hàng nghìn nước). *Auto* chạy theo từng dòng code nên khá lâu với bài dài; dùng *Node tiếp* hoặc nút *Kết quả* để xem nhanh.
- BFS với đề rất khó (ví dụ lời giải 31 nước) cần khoảng 10 giây để chạy hết bằng *Kết quả*; app vẫn phản hồi và hiện số bước đang chạy trong lúc đó.
