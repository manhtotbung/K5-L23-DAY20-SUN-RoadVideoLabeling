# Changelog Guideline Road/SVM — Nhóm `sun`

| Phiên bản | Ngày | Mã CR Form | Người đề xuất | Tóm tắt thay đổi | Phạm vi ảnh hưởng (lớp / track) | Trạng thái duyệt |
| --- | --- | --- | --- | --- | --- | --- |
| v0 | 2026-12-04 | — | Nguyễn Thị Minh Trang | Khởi tạo guideline 1 trang cho 5 lớp chính (`lane`, `drivable`, `traffic_light`, `traffic_sign`, `crosswalk`), 5 quy tắc video và vùng không gán. | Toàn bộ 10 clip (200 frame) | Baseline |
| v1 | 2026-12-04 | `CR-sun-01` | Đỗ Phương Mạnh | Làm rõ ranh giới hộp `traffic_light` với đồng hồ đếm ngược tại giao lộ. | `traffic_light` (~X track trên `c01`, `c03`, `c10`) | Approve (Coach) |
| v1 | 2026-12-04 | `CR-sun-02` | Nguyễn Thị Minh Trang | Chốt ngưỡng nối track khi xe máy che vạch (≤ 3 frame giữ ID + `occluded`, > 3 frame tách track). | `lane` (~X track trên `c01`, `c02`) | Approve (Coach) |
| v1 | 2026-12-04 | `CR-sun-03` | Lương Đức Mạnh | Chốt ranh giới polygon `drivable` trong hẻm có hàng xe đỗ sát tường. | `drivable` (~X track trên `c02`, `c06`) | Approve (Coach) |

> **Lưu ý quy tắc buổi:** Mọi dòng thay đổi từ `v0` → `v1` bắt buộc gắn kèm mã `CR-sun-...` đã gửi qua Google Form của lớp và được Coach duyệt (`Approve`).
