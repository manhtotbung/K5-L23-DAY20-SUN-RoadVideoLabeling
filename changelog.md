# Changelog Guideline Road/SVM — Nhóm `sun`

| Phiên bản | Ngày | Mã CR Form | Người đề xuất | Tóm tắt thay đổi | Phạm vi ảnh hưởng (lớp / track) | Trạng thái duyệt |
| --- | --- | --- | --- | --- | --- | --- |
| v0 | 2026-12-04 | — | Nguyễn Thị Minh Trang | Khởi tạo guideline 1 trang cho 5 lớp chính (`lane`, `drivable`, `traffic_light`, `traffic_sign`, `crosswalk`), 5 quy tắc video và vùng không gán từ `contact_sheet.jpg`. | Toàn bộ 10 clip (200 frame) | Baseline |
| v1 | 2026-12-04 | `CR-sun-01` | Đỗ Phương Mạnh | Chốt hộp `traffic_light` chỉ ôm vỏ chứa 3 bóng đèn, không ôm đồng hồ đếm ngược (`01`, `18`) gắn cạnh. | `traffic_light` (4 track giàn đèn trên `c01`; áp dụng `c03`, `c10`) | Pending (chờ Coach duyệt trên Form lớp) |
| v1 | 2026-12-04 | `CR-sun-02` | Nguyễn Thị Minh Trang | Chốt ngưỡng nối track khi xe che vạch: ≤ 3 frame giữ Track ID + `occluded=true`, > 3 frame đóng track và mở ID mới. | `lane` (track `#3` trên `c01`; `L1`/`R1` trên `c04`) | Pending (chờ Coach duyệt trên Form lớp) |
| v1 | 2026-12-04 | `CR-sun-03` | Lương Đức Mạnh | Chốt ranh giới `drivable` dừng ở mép ngoài hàng xe đỗ cố định sát tường hẻm; biển mờ bị che > 50% (≥ 8 px) gán `group=other` + `occluded=true`. | `drivable` (`c02`, `c06`) & `traffic_sign` (`c02` track `#2`) | Pending (chờ Coach duyệt trên Form lớp) |
| v1 | 2026-12-04 | `EC-05` (Loại D) | Đỗ Phương Mạnh | Bổ sung vùng không gán cho timestamp/GPS Vietmap G39 (`c09` `y > 636, x > 735`) và quy tắc che đen `QCD-26`. | `lane` (`R1`) & `drivable` trên `c09` | Ghi nhận vào `sources.csv` |

> **Lưu ý quy tắc buổi:** Khi Coach duyệt (`Approve`) 3 mã `CR-sun-01..03` trên Google Form của lớp, cập nhật cột *Trạng thái duyệt* trong file này và cột `status` trong `cr_forms.csv` thành `Approve`, sau đó chạy lại `python code/qc_and_decision.py` để quyết định tự động chuyển từ `Hold` sang `Release`.

