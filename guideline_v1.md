# Guideline Gán Nhãn Video Road/SVM — Phiên bản v1

- **Nhóm:** `sun` (Đỗ Phương Mạnh · Nguyễn Thị Minh Trang · Lương Đức Mạnh)
- **Guideline owner (Round 2):** Lương Đức Mạnh (`2A202603155`) · **Reviewer (Round 2):** Đỗ Phương Mạnh (`2A202603148`) · **IAA Lead (Round 2):** Nguyễn Thị Minh Trang (`2A202603107`) · **Ngày:** `2026-12-04`
- **Cập nhật từ:** `guideline_v0` (xem chi tiết các mã CR Form trong `changelog.md` và `cr_forms.csv`).

---

## 1. Năm lớp nhãn chính

Giữ nguyên 5 lớp chính từ v0: `lane`, `drivable`, `traffic_light`, `traffic_sign`, `crosswalk` (không gán xe cộ và người đi bộ — dùng cờ `occluded`).

| Lớp nhãn | Dạng CVAT | Thuộc tính bắt buộc |
| --- | --- | --- |
| `lane` | `polyline` (track) | `position` (L1/R1/L2/R2/other) · `style` (solid/dashed) · `color` (white/yellow/other) · `kind` (single/double) |
| `drivable` | `polygon` (track) | `area_type` (direct/alternative) |
| `traffic_light` | `rectangle` (track) | `color` (red/yellow/green/off/unknown) · `type` (vehicle/pedestrian/beacon) · `facing` (front/side/back) · `edge_zone` |
| `traffic_sign` | `rectangle` (track) | `group` (prohibitory/mandatory/warning/information/supplementary/other) · `facing` (front/side/back) · `edge_zone` |
| `crosswalk` | `polygon` (track) | *(cờ `occluded` của CVAT)* |

---

## 2. Năm quy tắc video cốt lõi

Giữ nguyên 5 quy tắc video từ `guideline_v0` (QCV-21 giữ Track ID · QCV-24 xử lý che khuất & vòng đời track · QCV-22 chống flicker thuộc tính · QCV-23 keyframe + nội suy chống giật > 10 px) và bổ sung các làm rõ ở Mục 3.

---

## 3. Quy tắc bổ sung & làm rõ trong v1 *(gắn mã CR Form của nhóm `sun`)*

> **Trạng thái quản trị:** Các điều khoản dưới đây tương ứng 3 Form CR (`CR-sun-01..03`) nhóm đã lập bằng ảnh đã làm mờ `QCD-26` (xem `cr_forms.csv`). Bản `v1` chỉ chính thức chốt `Release` sau khi Coach bấm `Approve` trên Google Form của lớp.

- **`[CR-sun-01]` Đèn đếm ngược tại giao lộ (`c01` f015–f020 — `blurred_preview/c01_f018_blur.jpg`):** Hộp `traffic_light` chỉ ôm sát phần vỏ chứa 3 bóng đèn (đỏ/vàng/xanh); **không** ôm màn hình đồng hồ đếm ngược gắn cạnh (`01`, `18`) hoặc gắn phía trên vỏ đèn.
- **`[CR-sun-02]` Ngưỡng nối track khi vạch bị xe che khuất (`c01` f005–f009 — `blurred_preview/c01_f006_blur.jpg`, `c04` f011–f018):** Giữ cùng Track ID và bật `occluded = true` nếu đoạn bị che **≤ 3 frame liên tiếp** và vẫn thấy rõ đầu vạch; nếu bị che kín **> 3 frame** hoặc mất dấu hoàn toàn thì đóng track (`outside = 1`) và mở Track ID mới khi vạch hiện lại.
- **`[CR-sun-03]` Ranh giới `drivable` trong hẻm có xe đỗ cố định & biển mờ (`c02` f001–f020 — `blurred_preview/c02_f015_blur.jpg`, `c06`):** Trong hẻm không vỉa hè/không vạch, dãy ô tô và xe máy đỗ cố định dọc sát tường nhà được tính là vùng đỗ xe không thuộc `drivable` — polygon dừng ở mép ngoài hàng xe đỗ (chỉ vẽ xuyên qua xe đang lưu thông). Với biển nhỏ bị dây/cây che > 50% nhưng cao ≥ 8 px (`EC-04`), giữ track và gán `group = other`, `occluded = true`.
- **Ví dụ chuẩn (Loại A — `EC-06`, `c08` f008–f017):** Cụm giao cắt đường sắt trên cùng trụ luôn tách thành 3 track riêng: biển chữ thập `W.211a` (`traffic_sign / warning`), cặp đèn nháy đôi (`traffic_light / beacon`), và bảng chữ `"ĐÈN ĐỎ DỪNG LẠI"` (`traffic_sign / supplementary`).

---

## 4. Vùng không gán nhãn (Exclusion Zones) & Lỗi dữ liệu (Loại D)

Đồng bộ với cột `note` của `sources.csv` (không thay clip sau 10:05):
- **`c09` (`EC-05` — `blurred_preview/c09_f003_blur.jpg`):** Dải timestamp + toạ độ GPS Vietmap G39 góc dưới phải (`y > 636, x > 735`) — dừng polyline `R1` và polygon `drivable` tại `y = 636`; che đen góc dưới phải theo `QCD-26` khi trích ảnh ra ngoài.
- **`c04`:** Logo đỏ góc trên trái và nắp taplo đáy khung hình (`y > 528`).
- **`c07`:** Cần gạt mưa góc dưới trái (`x < 240, y > 180`).
- **`c01`, `c03`, `c05`, `c08`:** Bảng chúc mừng năm mới 2025 (`c01`), trụ hoa 2020 (`c03`), biển quảng cáo Bia Saigon (`c05`), băng rôn khuyến mãi 30.000đ (`c08`) và logo kênh góc trên trái (`c08`).
