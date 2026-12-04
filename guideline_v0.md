# Guideline Gán Nhãn Video Road/SVM — Phiên bản v0

- **Nhóm:** `sun` (Đỗ Phương Mạnh · Nguyễn Thị Minh Trang · Lương Đức Mạnh)
- **Guideline owner (Round 1):** Nguyễn Thị Minh Trang (`2A202603107`) · **Data lead:** Đỗ Phương Mạnh (`2A202603148`) · **Reviewer:** Lương Đức Mạnh (`2A202603155`) · **Ngày:** `2026-12-04`
- **Phạm vi dữ liệu:** 10 clip giao thông Việt Nam nguồn Creative Commons (CC BY, đã xác minh bản quyền & độ phân giải ≥ 720p), 10 × 20 frame = 200 frame (5 fps, rộng 1280 px, camera nhìn trước): **3 giao lộ có đèn (`c01`, `c03`, `c10` ban đêm) · 3 đường vạch rõ (`c04`, `c05`, `c09`) · 2 hẻm/phố vạch mờ (`c02`, `c06`) · 2 đoạn nhiều biển báo (`c07`, `c08`)**.
- **Overlap clips (3 người gán độc lập):** `c01` (giao lộ Hàm Nghi – Mon City, Hà Nội) và `c02` (hẻm dân cư hẹp có hàng xe đỗ sát tường, TP.HCM).
- **Kế thừa:** Taxonomy & quy ước từ Guideline Road v1.0 (Ngày 11) + QCVN 41:2024/BGTVT, mở rộng cho chuỗi video (Road v2.0).

---

## 1. Năm lớp nhãn chính được chọn và lý do

**5 lớp chính:** `lane`, `drivable`, `traffic_light`, `traffic_sign`, `crosswalk` (không gán xe máy, ô tô, xe buýt, xe tải, người đi bộ, xe đạp — chỉ đánh dấu `occluded` khi bị các vật này che).

**Lý do chọn 5 lớp này:**
- Phủ đủ 4 loại cảnh thực tế của 10 clip (giao lộ có đèn + đồng hồ đếm ngược, đường trục/cao tốc vạch rõ, hẻm hẹp vạch mờ, đoạn đường sắt/cao tốc nhiều biển báo).
- Trong các clip hẻm không có vạch phân làn (`c02`, `c06`), lớp `drivable` vẫn mô tả chính xác hành lang mặt đường xe chạy được.
- Tập trung vào 5 lớp cốt lõi giúp cả 3 thành viên đạt đồng thuận (IAA) cao trong khung giờ Round 1 mà không bị loãng nhãn.

| Lớp nhãn | Dạng CVAT | Đối tượng cần vẽ | Thuộc tính bắt buộc (select / checkbox) |
| --- | --- | --- | --- |
| `lane` | `polyline` (track) | Tâm vệt sơn kẻ làn, vẽ **từ gần xe ra xa**, lệch tâm ≤ 5 px | `position`: `L1`, `R1`, `L2`, `R2`, `other`<br>`style`: `solid`, `dashed`<br>`color`: `white`, `yellow`, `other`<br>`kind`: `single`, `double` |
| `drivable` | `polygon` (track) | Mặt đường xe chạy được **nếu đường trống** (không khoét lỗ quanh xe đang lưu thông, không gồm vỉa hè/nắp capo/dải đỗ sát lề) | `area_type`: `direct`, `alternative` |
| `traffic_light` | `rectangle` (track) | Toàn bộ vỏ cụm đèn cao ≥ 8 px, sát mép, không gồm cần treo | `color`: `red`, `yellow`, `green`, `off`, `unknown`<br>`type`: `vehicle`, `pedestrian`, `beacon`<br>`facing`: `front`, `side`, `back`<br>`edge_zone` (checkbox) |
| `traffic_sign` | `rectangle` (track) | Toàn bộ tấm biển cao ≥ 8 px (biển phụ vẽ hộp riêng) | `group`: `prohibitory`, `mandatory`, `warning`, `information`, `supplementary`, `other`<br>`facing`: `front`, `side`, `back`<br>`edge_zone` (checkbox) |
| `crosswalk` | `polygon` (track) | Một polygon kín bao trọn cả cụm vạch ngựa vằn qua đường | *(không có thuộc tính riêng; dùng cờ `occluded` của CVAT)* |

---

## 2. Năm quy tắc bắt buộc cho chuỗi video (20 frame/clip)

1. **Giữ nguyên Track ID suốt clip (QCV-21):** Mỗi vạch, biển, đèn, vùng qua đường chỉ mang **một ID duy nhất** từ lúc xuất hiện đến lúc ra khỏi khung hình; tuyệt đối không gộp hai vật khác nhau vào một ID.
2. **Xử lý khi bị xe máy / ô tô / xe buýt che khuất (QCV-24):**
   - Nếu vật bị che **≤ 3 frame liên tiếp** và chắc chắn là cùng một vật khi hiện lại → giữ nguyên ID cũ, nối qua chỗ che và bật cờ `occluded = true` ở các frame bị che.
   - Nếu bị che **> 3 frame** hoặc không chắc là cùng vật → kết thúc track (`outside = 1`), mở track mới khi xuất hiện lại và ghi vào `edge_cases.csv`.
3. **Vòng đời track (bắt đầu & kết thúc):** Tạo track ngay tại frame đầu tiên vật đạt ngưỡng nhìn thấy (đèn/biển cao ≥ 8 px, vạch nhận rõ); tắt `outside = 1` ngay frame đầu tiên vật rời hẳn khỏi khung hình.
4. **Đổi thuộc tính theo thời gian — chống flicker (QCV-22):**
   - Thuộc tính tĩnh (`traffic_sign.group`, `lane.color`, `lane.kind`, `traffic_light.type`) **không đổi** suốt clip trừ khi góc nhìn ban đầu quá mờ (`unknown` → rõ).
   - Thuộc tính động (`traffic_light.color`, `lane.position` khi xe chuyển làn) **chỉ đổi đúng tại frame ngoài thực tế đổi**; cấm nhảy qua lại kiểu `red → green → red` giữa 2 frame liền nhau.
5. **Dùng keyframe + nội suy, chống giật hình (QCV-23):** Vẽ chuẩn ở các keyframe (cách nhau 3–5 frame hoặc tại chỗ xe ngoặt/đèn đổi màu), để CVAT nội suy phần giữa rồi rà sửa frame lệch; hình vẽ không nhảy đột ngột > 10 px giữa hai frame liền nhau khi xe không ngoặt mạnh.

---

## 3. Vùng không gán nhãn (Ignore / Exclusion Zones) ghi nhận từ `contact_sheet.jpg`

- **Dòng chữ & toạ độ GPS camera hành trình:** `c09` (Vietmap G39 góc dưới phải `y > 640, x > 760` chứa ngày giờ, tốc độ, toạ độ GPS — bắt buộc che khi đưa lên slide/CR theo `QCD-26`); `c04` (logo đỏ nhỏ góc trên trái & phần taplo xe ở đáy khung hình `y > 530`).
- **Nội thất / cần gạt mưa / phản chiếu kính lái:** `c07` (cần gạt mưa góc dưới trái `x < 240, y > 180`), `c09` (vệt phản chiếu đỏ taplo ở đáy kính lái).
- **Biển quảng cáo / băng rôn không phải biển giao thông:** `c01` (bảng đỏ "CHÚC MỪNG NĂM MỚI 2025" trên dải phân cách giữa), `c03` (trụ trang trí hoa "2020" trên vòng xoay & băng rôn đỏ), `c05` (biển quảng cáo Bia Saigon bên phải `f005–f007`), `c08` (băng rôn khuyến mãi "30.000đ - 35%" góc phải `f001–f003`).
- **Quyền riêng tư (QCD-26):** Mọi ảnh chụp frame đưa vào slide, CR form hay bảng chung của lớp bắt buộc làm mờ biển số xe (xe buýt, ô tô, xe máy), mặt người và che toạ độ GPS.

---

## 4. Danh sách ca còn chưa rõ cần theo dõi ở Task 1 & Task 5

1. **Đèn đếm ngược (countdown timer) đặt ngay cạnh cụm đèn giao thông (`c01` f015–f020: số `01`, `18`):** gộp chung vào hộp `traffic_light` hay chỉ ôm vỏ 3 bóng đèn?
2. **Vạch kẻ làn bị xe máy / taxi / xe buýt che kéo dài (`c04` f011–f020, `c01` f005–f014):** ngưỡng số frame tối đa để giữ cùng Track ID và bật `occluded = true`?
3. **Hẻm hẹp không vỉa hè có hàng ô tô / xe máy đỗ cố định sát tường (`c02` f001–f020, `c06` f001–f020):** ranh giới `drivable` dừng ở mép ngoài hàng xe đỗ hay vẽ xuyên qua đến tường nhà?
4. **Cụm giao cắt đường sắt gồm biển chữ thập + đèn nháy đôi + bảng chữ "ĐÈN ĐỎ DỪNG LẠI" (`c08` f010–f017):** tách thành 3 track riêng (`traffic_sign` warning, `traffic_light` beacon, `traffic_sign` supplementary) hay gộp chung?
