# Guideline Gán Nhãn Video Road/SVM — Phiên bản v1

- **Nhóm:** `sun` (Đỗ Phương Mạnh · Nguyễn Thị Minh Trang · Lương Đức Mạnh)
- **Guideline owner (Round 2):** Lương Đức Mạnh (`2A202603155`) · **Reviewer (Round 2):** Đỗ Phương Mạnh (`2A202603148`) · **IAA Lead (Round 2):** Nguyễn Thị Minh Trang (`2A202603107`) · **Ngày:** `2026-12-04`
- **Cập nhật từ:** `guideline_v0` (xem chi tiết các mã form đã được coach duyệt trong `changelog.md`).

---

## 1. Năm lớp nhãn chính

Giữ nguyên 5 lớp chính từ v0: `lane`, `drivable`, `traffic_light`, `traffic_sign`, `crosswalk`. (Chi tiết bảng thuộc tính giữ nguyên từ v0, bổ sung các quy tắc làm rõ từ các CR form đã được duyệt bên dưới).

| Lớp nhãn | Dạng CVAT | Thuộc tính bắt buộc |
| --- | --- | --- |
| `lane` | `polyline` (track) | `position` (L1/R1/L2/R2/other) · `style` (solid/dashed) · `color` (white/yellow/other) · `kind` (single/double) |
| `drivable` | `polygon` (track) | `area_type` (direct/alternative) |
| `traffic_light` | `rectangle` (track) | `color` (red/yellow/green/off/unknown) · `type` (vehicle/pedestrian/beacon) · `facing` (front/side/back) · `edge_zone` |
| `traffic_sign` | `rectangle` (track) | `group` (prohibitory/mandatory/warning/information/supplementary/other) · `facing` (front/side/back) · `edge_zone` |
| `crosswalk` | `polygon` (track) | *(cờ `occluded` của CVAT)* |

---

## 2. Năm quy tắc video cốt lõi

Giữ nguyên 5 quy tắc video từ `guideline_v0` (QCV-21 đến QCV-24) và bổ sung các điều khoản đã được coach duyệt ở Mục 3.

---

## 3. Quy tắc bổ sung & làm rõ trong v1 *(cập nhật theo mã CR được Coach Approve)*

> **Hướng dẫn sử dụng trong buổi:** Thay thế `[CR-sun-01]`… bằng mã form thật mà Coach đã duyệt ở Task 5. Không đưa vào v1 những đề xuất bị Coach `Reject` hoặc chưa duyệt (`Need info`).

- **`[CR-sun-01]` Đèn đếm ngược tại giao lộ:** Không gán đồng hồ đếm ngược độc lập; nếu đồng hồ nằm liền khối trong cùng vỏ đèn tín hiệu thì hộp `traffic_light` chỉ ôm phần hộp chứa các bóng đèn đỏ/vàng/xanh (không kéo dài sang màn hình số).
- **`[CR-sun-02]` Vạch làn bị xe máy che kín dài trong hẻm/giao lộ:** Giữ cùng Track ID và bật `occluded = true` khi đoạn bị che ≤ 3 frame và vẫn thấy ít nhất một đầu vạch; nếu bị che hoàn toàn > 3 frame hoặc mất dấu hoàn toàn cả hai đầu thì đóng track (`outside = 1`) và mở track mới khi vạch hiện lại rõ.
- **`[CR-sun-03]` Ranh giới `drivable` trong hẻm có xe đỗ cố định sát tường:** Nếu dãy xe máy dựng thành hàng dọc cố định sát cửa nhà chiếm mép đường (chức năng đỗ xe, tương tự dải đỗ sát lề ở Road v1.0), ranh giới `drivable` dừng ở mép ngoài hàng xe đỗ; chỉ vẽ xuyên qua xe đang lưu thông.

---

## 4. Vùng không gán nhãn & Lỗi dữ liệu (Loại D)

Giữ nguyên danh sách vùng không gán từ v0 và bổ sung các vùng đặc thù phát hiện ở Task 5 (đồng bộ với cột `note` của `sources.csv`):
- `[VD: c05 — dải timestamp + tốc độ góc dưới bên trái (y > 660 px, x < 420 px)]`
- `[VD: c08 — vệt nước mờ cục bộ trên kính lái góc trên phải]`
