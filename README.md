# approvalrank-lab — approval ranking tỉ lệ và Pareto, chính xác quy mô nhỏ

Mô phỏng chính xác quy mô nhỏ bài toán của **Efficient and
Proportional Approval Ranking**
([arXiv:2612.35194](https://arxiv.org/abs/2612.35194), nộp 21/12/2026).
Chỉ đọc abstract nên đây là **tái dựng tường minh** với định nghĩa
chuẩn của multiwinner approval, không phải tái lập bài báo.
Abstract công bố: có hồ sơ approval không ranking nào thỏa đồng thời
prefix-JR và prefix-PO; luôn có thuật toán đa thức cho prefix-JR +
prefix-wPO (kết hợp bao phủ cử tri chưa được đại diện với điểm
approval có trọng số từ chương trình minimax); prefix-EJR + wPO
không tương thích; prefix-PJR + wPO còn mở (khẳng định tác giả công
bố, chưa tái lập).

## Mô hình tái dựng

- Hồ sơ: `n` cử tri, `m` ứng viên, mỗi phiếu là tập approval
  (bitmask). Ranking là hoán vị; tiền tố độ dài `k` là committee
  kích thước `k`.
- **JR**: mọi nhóm ít nhất `n/k` cử tri cùng phê duyệt một ứng viên
  chung đều có ít nhất một cử tri phê duyệt thành viên của
  committee. Tương đương: không ứng viên nào có từ `ceil(n/k)`
  người ủng hộ mà tất cả đều chưa được đại diện.
- **PJR/EJR**: nhóm `S` với `|S| >= ell*n/k` và ít nhất `ell` ứng
  viên chung thì committee chứa ít nhất `ell` ứng viên được ai đó
  trong `S` phê duyệt (PJR), resp. một cử tri trong `S` phê duyệt
  ít nhất `ell` thành viên committee (EJR). Kiểm tra bằng đặc trưng
  chính xác trên tập người ủng hộ, không liệt kê tập con cử tri;
  test đối chiếu định nghĩa gốc trên 120 hồ sơ ngẫu nhiên, mọi
  committee.
- **PO**: không committee cùng kích thước nào cho mọi cử tri ít
  nhất bằng số thành viên được phê duyệt và một cử tri nhiều hơn.
  **wPO**: không committee nào cho mọi cử tri nhiều hơn hẳn.
- Tồn tại/đếm ranking thỏa prefix-X bằng DP chính xác trên lưới tập
  con; phúc lợi ranking là tổng số thành viên được phê duyệt trên
  mọi tiền tố, tối ưu có ràng buộc cũng bằng DP tập con. Quy tắc so
  sánh: điểm approval, bao phủ tham lam, sequential PAV, sequential
  Phragmén, và heuristic bao phủ có trọng số (cử tri chưa đại diện
  trọng số 1, đã đại diện `1/(1+rep)^2`) mô phỏng tinh thần thuật
  toán trong abstract. Thư viện chuẩn thuần.

## Phát hiện chính (benchmark 8 bảng, ~138 giây)

- **Không tái hiện được tính không tương thích ở quy mô đã thử**:
  census toàn bộ hồ sơ `n=3,m=4` (4.096) và `n=3,m=5` (32.768),
  ngẫu nhiên tới `n=16,m=9`, họ đảng/cyclic, nhân bản cử tri, thêm
  ứng viên dummy/universal — cả sáu tổ hợp JR/PJR/EJR × PO/wPO đều
  luôn có ranking thỏa mọi tiền tố, kể cả JR+PO và EJR+wPO mà
  abstract nói không tương thích nói chung. Leo đồi đối kháng tối
  thiểu hoá số ranking hợp lệ chỉ chạm **đúng 1** ranking JR+PO
  (n=8,m=6 và n=12,m=7; hồ sơ cực trị có phiếu lồng nhau gần như
  laminar), và 48/192 cho EJR+wPO. Phản ví dụ của bài báo phải cần
  hồ sơ lớn hơn hoặc cấu trúc đặc biệt hơn hẳn; ở quy mô nhỏ, ràng
  buộc prefix gần như không bao giờ cắn tới mức vô nghiệm.
- **wPO gần như không ràng buộc, PO mới là ràng buộc thật**: trên
  hồ sơ ngẫu nhiên n=10,m=8, tỉ lệ committee thỏa wPO là `1,000` ở
  mọi `k` (cho mọi cử tri nhiều hơn hẳn là rất khó), trong khi PO
  chỉ `0,38–0,69` theo `k`. Số ranking hợp lệ trung vị JR+wPO gấp
  khoảng 3–9 lần JR+PO. Khoảng cách PO/wPO trong abstract vì thế
  nằm ở phía PO bị vi phạm dễ, không phải wPO khó thỏa.
- **PJR/EJR hiếm khi mạnh hơn JR trên hồ sơ ngẫu nhiên**: số ranking
  hợp lệ của JR, PJR, EJR trùng nhau ở hầu hết cấu hình ngẫu nhiên
  (quota `ell>=2` cần nhiều cử tri cùng phê duyệt `ell` ứng viên
  chung). Chúng chỉ cắn trên họ có cấu trúc: đảng (7,3) số ranking
  PJR/EJR còn 12 so 20 của JR; đảng (3,3,2,2) còn 8.448 so 16.128;
  cyclic n=12,m=9,w=3 EJR còn 202.656 so 225.504.
- **Quy tắc đơn giản đã sạch ở quy mô thử, trừ điểm approval**:
  bao phủ tham lam, sequential PAV, Phragmén và bao phủ có trọng số
  đạt JR+wPO mọi tiền tố trên 80/80 hồ sơ n=12,m=9 và 30/30 hồ sơ
  n=20,m=10, vi phạm PO trung bình `0,00`. Thứ tự điểm approval
  vi phạm JR ở 3/80 hồ sơ ngẫu nhiên và vi phạm tới 5 tiền tố trên
  cyclic n=12,m=12 — đúng bệnh thiếu tỉ lệ kinh điển, trong khi mọi
  quy tắc có giảm trọng số người đã đại diện đều tránh được.
- **Giá phúc lợi của ràng buộc bằng 0 ở quy mô thử**: ranking phúc
  lợi tối đa dưới từng tổ hợp ràng buộc prefix đạt đúng phúc lợi
  không ràng buộc trên 60/60 hồ sơ n=10,m=8 (tỉ lệ `1,0000`, min
  `1,0000`) — phá hoà thứ tự điểm đúng cách là đủ, không phải hy
  sinh ứng viên được phê duyệt rộng rãi.
- **Họ đảng làm PO thành hư không**: với đảng rời nhau, số ranking
  JR+PO bằng JR+wPO từng cấu hình (đổi ứng viên giữa hai đảng luôn
  làm một đảng thiệt), nên xung đột JR/PO nếu có phải đến từ phiếu
  chồng chéo, không phải cấu trúc đảng thuần.

## Chạy

```bash
python3 -m unittest discover -s tests   # 14 test, ~1 giây
python3 -m benchmarks.bench             # 8 bảng, ~138 giây
```

## English summary

Exact small-scale lab for proportional approval ranking
(abstract-only reconstruction of arXiv:2612.35194) with standard
JR/PJR/EJR and Pareto/weak-Pareto committee definitions, exact
subset-lattice DP for counting prefix-valid rankings, and exact
constrained welfare optimisation. The abstract's incompatibilities
(prefix-JR + prefix-PO, prefix-EJR + wPO) do not appear at any
tested scale: full census at n=3, m=4/5, random profiles up to
n=16, m=9, party/cyclic families, voter scaling and dummy/universal
candidates all admit valid rankings for every combination, and
adversarial hill-climbing minimising the number of JR+PO rankings
only reaches exactly 1 (near-laminar ballots). Weak PO is nearly
vacuous committee-wise (fraction 1.000 at every k on random
profiles) while PO holds for only 0.38–0.69 of committees; PJR/EJR
rarely bind beyond JR on random profiles but halve the valid
ranking count on party profiles; coverage, sequential PAV,
Phragmen and weighted-coverage rules are prefix-JR+wPO clean on
every tested profile while plain approval score violates JR; and
the welfare price of every prefix constraint is exactly zero at
tested scale. Pure standard library, 14 tests.
