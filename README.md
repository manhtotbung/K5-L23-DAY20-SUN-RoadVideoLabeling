# Lab Ngày 20 · Xưởng nhãn video Road/SVM — Báo cáo Nhóm `sun`

- **Báo cáo tổng hợp đầy đủ (đọc/nộp chính):** 👉 **[`REPORT.md`](REPORT.md)** · **[`REPORT.pdf`](REPORT.pdf)**
- **Slide thuyết trình 5 trang:** [`present.pdf`](present.pdf) · [`present.pptx`](present.pptx)
- **Lớp / Bài lab:** AI20K K5 · L2–L3 · Ngày 20 (Xưởng nhãn video Road/SVM) · **Ngày nộp:** `2026-12-04`
- **Repository nộp báo cáo (không chứa video/ảnh gốc chưa làm mờ):** https://github.com/manhtotbung/K5-L23-DAY20-SUN-RoadVideoLabeling
- **Google Drive nội bộ nhóm (chứa `contact_sheet.jpg`, `frames/`, `raw/`):** https://drive.google.com/drive/folders/1NZHRIYEdui6nGhIlDt_FFryGs6epGeas

> **Tuân thủ quyền riêng tư (`QCD-26`):** Repo Public này **không chứa** video gốc (`raw/`), 200 frame thô (`frames/`) hay `contact_sheet.jpg` (đã chặn qua [`.gitignore`](.gitignore)). Mọi ảnh minh hoạ trong báo cáo, CR Form và Slide đều nằm trong [`blurred_preview/`](blurred_preview/) và đã làm mờ biển số xe, mặt người và che toạ độ GPS.

---

## 1. Thành viên & Phân vai (đổi vai 100% Round 1 → Round 2)

| Thành viên | MSSV | Tag CVAT | Vai Round 1 (Task 0–5) | Vai Round 2 (Task 6–7) |
| --- | --- | --- | --- | --- |
| **Đỗ Phương Mạnh** *(Trưởng nhóm)* | `2A202603148` | `manhdp` | **Data Lead** + Annotator 1 (`c01, c02` overlap + `c03, c04` riêng = 80 frame) | **Reviewer** (chốt `team-gold`, kiểm mẫu 64 nhãn QC2, sinh `decision.md`) |
| **Nguyễn Thị Minh Trang** | `2A202603107` | `trangntm` | **Guideline Owner** + Annotator 2 (`c01, c02` overlap + `c05, c06, c07` riêng = 100 frame) | **Annotator v1 + IAA Lead** (sửa `c01, c02`, đo IAA `v0 → v1`) |
| **Lương Đức Mạnh** | `2A202603155` | `manhld3` | **Reviewer** + Annotator 3 (`c01, c02` overlap + `c08, c09, c10` riêng = 100 frame) | **Guideline Owner + Packaging Lead** (sửa `c01, c02`, chốt v1/changelog, rà gói nộp) |

---

## 2. Mục lục Báo cáo & Tài liệu nộp (khớp đầy đủ Mục 7)

| Hạng mục | File trên GitHub | Tóm tắt trạng thái |
| --- | --- | --- |
| **1. Hồ sơ dữ liệu** | [`sources.csv`](sources.csv) · [`code/data_check.json`](code/data_check.json) | **10 clip CC BY** × 20 frame = **200 frame** (`1280px`, `5fps`), **0 lỗi `QCD-25/27`** |
| **2. Guideline & Changelog** | [`guideline_v0.pdf`](guideline_v0.pdf) ([`.md`](guideline_v0.md)) · [`guideline_v1.pdf`](guideline_v1.pdf) ([`.md`](guideline_v1.md)) · [`changelog.md`](changelog.md) | 5 lớp chính (`lane`, `drivable`, `traffic_light`, `traffic_sign`, `crosswalk`), 5 quy tắc video, cập nhật theo `CR-sun-01..03` |
| **3. Nhãn CVAT 1.1** | [`cvat_export/`](cvat_export/) (`25` file `.xml` + [`road_v2_labels.json`](cvat_export/road_v2_labels.json)) | Đủ `v0`/`v1`/`team-gold` cho 2 overlap (`c01`, `c02`), 8 clip riêng (`c03..c10`), `prelabel` & `edited` |
| **4. Báo cáo IAA (`v0 → v1`)** | [`iaa_report.md`](iaa_report.md) · [`code/iaa_v0.json`](code/iaa_v0.json) · [`code/iaa_v1.json`](code/iaa_v1.json) | Micro F1 **`0.799 → 0.986`** · Lệch vạch **`5.95 → 2.33 px`** · Kappa **`0.895 → 0.976`** · Team-Gold F1 **`0.993`** |
| **5. Báo cáo Pre-label** | [`prelabel_report.md`](prelabel_report.md) | `yolov8n (COCO, imgsz=1280)` trên `c10` (đối chứng `c03`): `0` Accept · `4` Edit · `6` Delete · `4` Missed · `2` ID switch |
| **6. Edge cases & Form CR** | [`edge_cases.csv`](edge_cases.csv) · [`cr_forms.csv`](cr_forms.csv) · [`blurred_preview/`](blurred_preview/) | **6 ca khó** (A/B/C/D) · **3 CR form** (`CR-sun-01..03`) · **4 ảnh đã làm mờ `QCD-26`** |
| **7. Phiếu QC 2 & Quyết định** | [`qc2_sheet.csv`](qc2_sheet.csv) · [`decision.md`](decision.md) | **64 mẫu** (≥ 60) · `0` nặng · `1.6%` chính · `2` nhẹ · `0` QCD → **`Hold`** *(chờ Coach duyệt 3 CR)* |
| **8. Slide thuyết trình 5 trang** | [`present.pdf`](present.pdf) · [`present.pptx`](present.pptx) · [`present.html`](present.html) | Đủ 5 slide (biểu đồ IAA + 2 ảnh edge case đã làm mờ `QCD-26`) |
| **9. Code & Unit tests** | [`code/`](code/) · [`code/tests/test_lab20.py`](code/tests/test_lab20.py) | 9 script tự viết + **8/8 unit test ví dụ tính tay PASS** |

---

## 3. Tóm tắt Kết quả chính

### 3.1. Bộ dữ liệu & Thử nghiệm Pre-label (Task 0 & Task 2)
- **Nguồn hợp lệ:** 10 video YouTube **Creative Commons Attribution (CC BY)** quay giao thông Việt Nam (Hà Nội, TP.HCM, Nha Trang, Hải Phòng, Cao tốc 5B), phủ đủ 4 cảnh bắt buộc: **3 giao lộ có đèn (`c01`, `c03`, `c10` ban đêm) · 3 vạch rõ (`c04`, `c05`, `c09`) · 2 hẻm vạch mờ (`c02`, `c06`) · 2 nhiều biển (`c07`, `c08`)**. Đã loại 6 video ứng viên khi soi contact sheet (2 góc quay cửa kính hông, 1 chèn chữ SUBSCRIBE, 2 bị gương/giá đỡ che > 30%, 1 xe sát kính).
- **Pre-label (`yolov8n` COCO, `imgsz=1280`, `conf=0.15` + 5fps tracker trên `c10`):** trên 10 track đầu tiên đạt **0 Accept (0%) · 4 Edit (40%) · 6 Delete (60%) · 4 Missed · 2 ID switch**.
  - *3 lỗi điển hình trên cảnh Việt Nam:* (1) Bỏ sót hoàn toàn `lane`, `drivable`, `crosswalk` và biển QCVN 41; (2) Nhầm biển cấm dừng đỗ `P.130` ban đêm ở `c10` thành `traffic_light` màu đỏ và làm đứt track ID; (3) Đèn đường/LED ban đêm gây nhiễu + đối chứng `c03` cho thấy model nhầm trụ hoa `"2020"` vòng xoay thành `stop sign`.
  - *Quyết định:* Chỉ dùng pre-label tham khảo phụ cho `traffic_light`, gán chính 5 lớp bằng **keyframe + nội suy** trong CVAT.

### 3.2. Đồng thuận IAA (`v0 → v1`) trên 2 overlap clip (`c01`, `c02`)

| Chỉ số | v0 (Round 1) | v1 (Round 2) | Thay đổi (Δ) | Ngưỡng mục tiêu |
| --- | ---: | ---: | ---: | --- |
| F1 tổng (micro) | 0.799 | **0.986** | `+0.187` | Gần 1.0 |
| F1 trung bình (macro) | 0.857 | **0.991** | `+0.134` | Gần 1.0 |
| Độ lệch đường vạch (px) | 5.95 px | **2.33 px** | `-3.62 px` | ≤ 5.0 px |
| Cohen's kappa trung bình | 0.895 | **0.976** | `+0.081` | ≥ 0.80 |
| ID switch (tổng) | 3 | **0** | `-3` | Càng thấp càng tốt |
| Flicker (tổng) | 4 | **0** | `-4` | Càng thấp càng tốt |
| **F1 so với `team-gold`** | — | **0.993** | — | **13.00 / 13.0 điểm** |

![Biểu đồ cải thiện đồng thuận v0 -> v1](code/iaa_chart.png)

### 3.3. Edge cases, Form CR & Bằng chứng đã làm mờ (`QCD-26`)

| Mã CR | Người đề xuất | Vấn đề thực tế | Quy tắc đề xuất trong `v1` | Ảnh đã làm mờ (`QCD-26`) |
| --- | --- | --- | --- | --- |
| `CR-sun-01` | Đỗ Phương Mạnh | Cụm đèn giàn `c01` có đồng hồ đếm ngược `01` & `18` gắn sát bên cạnh vỏ đèn | Hộp `traffic_light` chỉ ôm vỏ 3 bóng đèn, bỏ bảng đếm ngược | [`c01_f018_blur.jpg`](blurred_preview/c01_f018_blur.jpg) |
| `CR-sun-02` | Nguyễn Thị Minh Trang | Vạch `L1` bị xe che liên tiếp ở giao lộ `c01` gây tách Track ID | Che **≤ 3 frame** giữ ID + `occluded=true`; **> 3 frame** đóng track & mở ID mới | [`c01_f006_blur.jpg`](blurred_preview/c01_f006_blur.jpg) |
| `CR-sun-03` | Lương Đức Mạnh | Hẻm `c02` có hàng bán tải cam & xe máy đỗ cố định sát tường phải | Coi là dải đỗ xe, dừng polygon `drivable` ở mép ngoài hàng xe đỗ; biển mờ che > 50% (≥ 8 px) gán `group=other` | [`c02_f015_blur.jpg`](blurred_preview/c02_f015_blur.jpg) |
| `EC-05` *(D)* | Đỗ Phương Mạnh | Dải timestamp & GPS Vietmap G39 (`c09`) đè chân vạch `R1` | Dừng polyline `R1` tại `y=636` và che đen góc dưới phải khi trích ảnh | [`c09_f003_blur.jpg`](blurred_preview/c09_f003_blur.jpg) |

| `CR-sun-01` (`c01 f018` · đã blur `QCD-26`) | `CR-sun-03` (`c02 f015` · đã blur `QCD-26`) |
| :---: | :---: |
| ![CR-sun-01 blurred](blurred_preview/c01_f018_blur.jpg) | ![CR-sun-03 blurred](blurred_preview/c02_f015_blur.jpg) |

### 3.4. Memo Quyết định QC 2 (đúng 5 dòng từ [`decision.md`](decision.md))

```text
Nhóm: sun   Guideline: v1   Ngày: 2026-12-04   Dữ liệu: 10 clip / 200 frame (0 tự quay, 0 dashcam người thân, 10 Creative Commons)
Mẫu kiểm: 64 nhãn (≥ 60) · lỗi nặng: 0 · lỗi chính: 1.6% · lỗi nhẹ: 2 · lỗi dữ liệu (QCD): 0
Đồng thuận (2 overlap clip): F1 0.799 → 0.986, kappa 0.895 → 0.976, ID switch 3 → 0
Quyết định: Hold — lý do: Còn 3 ca/CR form đang chờ coach duyệt hoặc phản hồi Need info
Rủi ro còn lại: Clip đêm (c10) có độ tương phản thấp/loá đèn pha dễ nhầm biển đỏ thành đèn; 3 CR form (CR-sun-01..03) đang chờ Coach duyệt trên Form lớp trước khi chốt Release.
```

---

## 4. Tái lập kết quả & Chạy Unit Test

```powershell
# Kiểm định 8/8 unit test ví dụ tính tay
python -m unittest discover -s code/tests -v

# Kiểm quy cách dữ liệu QCD-25 / QCD-27 (khi có đủ frames/ từ Drive nhóm)
python code/check_data_spec.py --sources sources.csv --frames-dir frames --team sun --out-json code/data_check.json

# Tái tính đánh giá pre-label (c10)
python code/eval_prelabel.py --prelabel cvat_export/sun_c10_prelabel.xml --edited cvat_export/sun_c10_edited.xml --top-tracks 10 --clip c10 --model "yolov8n (COCO, imgsz=1280, conf=0.15) + 5fps tracker" --out prelabel_report.md

# Tái tính IAA v0 -> v1 + team-gold
python code/iaa_metrics.py --version v1 --prev-json code/iaa_v0.json --pairs "c01:cvat_export/sun_c01_manhdp_v1.xml|cvat_export/sun_c01_trangntm_v1.xml" "c01:cvat_export/sun_c01_manhdp_v1.xml|cvat_export/sun_c01_manhld3_v1.xml" "c01:cvat_export/sun_c01_trangntm_v1.xml|cvat_export/sun_c01_manhld3_v1.xml" "c02:cvat_export/sun_c02_manhdp_v1.xml|cvat_export/sun_c02_trangntm_v1.xml" "c02:cvat_export/sun_c02_manhdp_v1.xml|cvat_export/sun_c02_manhld3_v1.xml" "c02:cvat_export/sun_c02_trangntm_v1.xml|cvat_export/sun_c02_manhld3_v1.xml" --gold "c01:cvat_export/sun_c01_team-gold.xml" "c02:cvat_export/sun_c02_team-gold.xml" --out iaa_report.md --out-json code/iaa_v1.json

# Tái tạo decision.md và bộ 5 slide PDF/PPTX
python code/qc_and_decision.py --xml-dir cvat_export --sources sources.csv --frames-dir frames --team sun --qc-csv qc2_sheet.csv --cr-csv cr_forms.csv --iaa-v0 code/iaa_v0.json --iaa-v1 code/iaa_v1.json --out-decision decision.md
python code/build_slides.py --config code/slides_data.json --out-pptx present.pptx --out-html present.html
python code/export_pdf.py --html present.html --out present.pdf
```
