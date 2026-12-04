# Hướng dẫn làm việc nhanh — Nhóm `sun` (Lab Ngày 20)

- **Drive chung của nhóm (đã mở quyền Upload/Editor):** https://drive.google.com/drive/folders/1NZHRIYEdui6nGhIlDt_FFryGs6epGeas
  - Up video gốc (`raw/`): https://drive.google.com/drive/folders/1X8qi001rDt9XuRTU_dwu88ZzkqxMzVlj
  - Lấy ảnh cắt (`frames/`): https://drive.google.com/drive/folders/1noVdgRDvq5TyFRrWGSCo5oZg9ZCSdfPL
  - Lấy `road_v2_labels.json` & up XML CVAT (`cvat_export/`): https://drive.google.com/drive/folders/10-etfG1LqXJFXb59Q3u1tmOPcL2M4r5H
  - Up ảnh đã làm mờ biển số/mặt (`blurred_preview/`): https://drive.google.com/drive/folders/1W80GOgnxP1EyAGYy4eu9UprebD8rsu7R
- **5 lớp chính gán nhãn:** `lane` (polyline), `drivable` (polygon), `traffic_light` (box), `traffic_sign` (box), `crosswalk` (polygon). **Không gán** xe máy, ô tô, người đi bộ (bị che thì tick `occluded`).

---

## 1. Việc của Nguyễn Thị Minh Trang (`trangntm` · `2A202603107`)

- [ ] **Bước 1 (Gom video):** Up **3–4 video** giao thông VN vào [`raw/`](https://drive.google.com/drive/folders/1X8qi001rDt9XuRTU_dwu88ZzkqxMzVlj) (đặt tên tiếp theo `v01.mp4`…`v10.mp4`) hoặc nhắn link Creative Commons kèm giấy phép `CC BY...` + mốc giây bắt đầu (`start_time`) + loại cảnh.
- [ ] **Bước 2 (Guideline v0):** Xem `guideline_v0.pdf` trên Drive, rà 5 lớp chính & vùng không gán cho khớp 10 clip thật của nhóm (nếu cần sửa thì nhắn Phương Mạnh xuất lại PDF).
- [ ] **Bước 3 (Gán CVAT Round 1 — làm độc lập):**
  - Vào CVAT gán **2 overlap clip (`c01`, `c02`) trước** — *không trao đổi với 2 Mạnh*.
  - Sau đó gán 3 clip riêng: **`c05`, `c06`, `c07`** *(nếu trễ giờ có thể bớt `c07`, không bớt `c01, c02`)*.
  - Export **CVAT for video 1.1** (`.xml`) up vào [`cvat_export/`](https://drive.google.com/drive/folders/10-etfG1LqXJFXb59Q3u1tmOPcL2M4r5H) theo tên:
    `sun_c01_trangntm.xml`, `sun_c02_trangntm.xml`, `sun_c05_trangntm.xml`, `sun_c06_trangntm.xml`, `sun_c07_trangntm.xml`.
- [ ] **Bước 4 (IAA v0 + Edge case + Form CR):**
  - Điền dòng số liệu IAA v0 của nhóm lên **Google Sheet lớp (tab "Bảng đồng thuận")**.
  - Ghi tổng hợp **≥ 5 ca khó** vào `edge_cases.csv` (phân loại A/B/C/D).
  - Gửi **1 Google Form đề xuất sửa guideline (`CR-sun-02`)** lên form lớp *(ảnh kèm đã làm mờ biển số/mặt)*.
- [ ] **Bước 5 (Round 2 — đổi vai):** Sửa lại `c01, c02` theo `guideline_v1` → export `sun_c01_trangntm_v1.xml`, `sun_c02_trangntm_v1.xml` up vào `cvat_export/`.
- [ ] **Bước 6 (Present & Exit):** Trình bày **Slide 3–4** (~1′30″: IAA v0→v1 & 2 Edge case/CR) + tự làm **Exit ticket 3 câu & Retro 3 câu** lúc 12:50.

---

## 2. Việc của Lương Đức Mạnh (`manhld3` · `2A202603155`)

- [ ] **Bước 1 (Gom video):** Up **3–4 video** giao thông VN vào [`raw/`](https://drive.google.com/drive/folders/1X8qi001rDt9XuRTU_dwu88ZzkqxMzVlj) (ưu tiên có 1 clip ban đêm/mưa, đặt tên tiếp theo `v01.mp4`…`v10.mp4`), nhắn nguồn + mốc giây bắt đầu + loại cảnh.
- [ ] **Bước 2 (Sửa thử Pre-label trên `c03`):**
  - Đợi Phương Mạnh import `sun_c03_prelabel.xml` lên CVAT → kiểm và sửa **10 track đầu tiên** (giữ/sửa/xoá và vẽ thêm các nhãn model bỏ sót).
  - Export **CVAT for video 1.1** tên `sun_c03_edited.xml` up vào [`cvat_export/`](https://drive.google.com/drive/folders/10-etfG1LqXJFXb59Q3u1tmOPcL2M4r5H) để máy đếm tự động.
- [ ] **Bước 3 (Gán CVAT Round 1 — làm độc lập):**
  - Gán **2 overlap clip (`c01`, `c02`) trước** — *không trao đổi với 2 bạn*.
  - Sau đó gán 3 clip riêng: **`c08`, `c09`, `c10`** *(nếu trễ giờ có thể bớt `c10`, không bớt `c01, c02`)*.
  - Export **CVAT for video 1.1** (`.xml`) up vào [`cvat_export/`](https://drive.google.com/drive/folders/10-etfG1LqXJFXb59Q3u1tmOPcL2M4r5H) theo tên:
    `sun_c01_manhld3.xml`, `sun_c02_manhld3.xml`, `sun_c08_manhld3.xml`, `sun_c09_manhld3.xml`, `sun_c10_manhld3.xml`.
- [ ] **Bước 4 (Form CR & theo dõi Coach duyệt):**
  - Gửi **1 Google Form đề xuất sửa guideline (`CR-sun-03`)** lên form lớp *(ảnh kèm đã làm mờ biển số/mặt)*.
  - Theo dõi trạng thái Coach duyệt (`Approve / Reject / Need info`) của cả 3 form để chốt `guideline_v1` & `changelog.md`.
- [ ] **Bước 5 (Round 2 — đổi sang Guideline Owner):**
  - Sửa lại `c01, c02` theo `guideline_v1` → export `sun_c01_manhld3_v1.xml`, `sun_c02_manhld3_v1.xml` up vào `cvat_export/`.
  - Rà đủ **9 mục nộp trên Drive** và kiểm tra ảnh slide/form đã làm mờ biển số/mặt (`QCD-26`).
- [ ] **Bước 6 (Present & Exit):** Trình bày **Slide 5** (~1′10″: Quyết định Release/Hold/Rework & 1 Bài học) + tự làm **Exit ticket 3 câu & Retro 3 câu** lúc 12:50.

---

## 3. Việc Đỗ Phương Mạnh (`manhdp` — Trưởng nhóm) phụ trách song song

- Chạy script cắt **200 frame + `contact_sheet.jpg`**, kiểm `QCD-25/27`, tạo task CVAT và chạy pre-label YOLO trên `c03`.
- Gán độc lập **`c01, c02`** (overlap) + **`c03, c04`** (riêng); gửi **`CR-sun-01`** + làm mờ ảnh bằng chứng (`blurred_preview/`).
- Chạy toàn bộ script đo **pre-label**, **IAA v0 → v1**, chốt **`team-gold`**, kiểm mẫu **≥ 60 nhãn QC2**, xuất **`decision.md`** & **`present.pdf`**; trình bày **Slide 1–2** (~1′20″).

---

## 4. Năm quy tắc bắt buộc để không bị trừ điểm

1. **Nguồn video hợp lệ:** Quay ngang ≥ 720p, **tuyệt đối không vừa lái xe vừa quay** (bị 0 điểm thu thập); **không dùng** YouTube Standard License, TikTok, Facebook không rõ chủ.
2. **Đủ 4 loại cảnh trong 10 clip:** ≥ 2 giao lộ có đèn · ≥ 2 đường vạch rõ · ≥ 2 hẻm/vạch mờ · ≥ 2 nhiều biển báo.
3. **Vẽ đúng quy chuẩn video:** Dùng **keyframe + nội suy** (không vẽ tay lại từng frame); giữ nguyên 1 Track ID suốt clip; đèn chỉ đổi màu đúng frame đổi thật (không flicker).
4. **Sửa quy tắc phải qua Form CR:** Không bàn miệng sửa quy tắc (tự sửa không qua form bị trừ 5 điểm).
5. **Quyền riêng tư (`QCD-26`):** Mọi ảnh chụp frame đưa lên Form CR hoặc Slide bắt buộc đã làm mờ biển số xe, mặt người và che toạ độ GPS.
