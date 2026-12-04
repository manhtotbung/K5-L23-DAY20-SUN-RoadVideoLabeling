# Lab Ngày 20 · Xưởng nhãn video Road/SVM — Nhóm `sun`

Workspace tự dựng phục vụ trọn bộ quy trình thực hành **Task 0 → Task 7** cho nhóm **sun** (AI20K K5 · L2–L3 · Ngày 20).

## Thành viên nhóm `sun` & Phân vai (Round 1 → Round 2)

| Thành viên | MSSV | Email VinUni | Tag CVAT | Vai Round 1 (Task 0–5) | Vai Round 2 (Task 6–7) |
| --- | --- | --- | --- | --- | --- |
| **Đỗ Phương Mạnh** *(Trưởng nhóm)* | `2A202603148` | `26ai.manhdp@vinuni.edu.vn` | `manhdp` | **Data Lead** + Annotator 1 (`c01, c02` overlap + `c03, c04` riêng = 80 frame) | **Reviewer** (chốt `team-gold`, kiểm mẫu ≥60 nhãn QC2, sinh `decision.md`) |
| **Nguyễn Thị Minh Trang** | `2A202603107` | `26ai.trangntm@vinuni.edu.vn` | `trangntm` | **Guideline Owner** + Annotator 2 (`c01, c02` overlap + `c05, c06, c07` riêng = 100 frame) | **Annotator sửa v1 + IAA Lead** (sửa `c01, c02`, chạy `iaa_metrics.py` v0→v1) |
| **Lương Đức Mạnh** | `2A202603155` | `26ai.manhld3@vinuni.edu.vn` | `manhld3` | **Reviewer** + Annotator 3 (`c01, c02` overlap + `c08, c09, c10` riêng = 100 frame) | **Guideline Owner + Packaging Lead** (sửa `c01, c02`, chốt v1/changelog, rà 9 mục Drive) |

## Cấu trúc gói nộp (khớp 9 mục trong Mục 7)

```text
K5-L23-DAY20-DoPhuongManh-2A202603148-RoadVideoLabelingFactory/
├── raw/                      # Video gốc v01.mp4..v10.mp4 (KHÔNG gửi qua email)
├── frames/                   # 10 clip × 20 frame (1280px, sun_c01_001.jpg..020.jpg)
├── blurred_preview/          # Ảnh frame đã làm mờ biển số/mặt/GPS cho slide & form (QCD-26)
├── sources.csv               # Nguồn, giấy phép/đồng ý, loại cảnh, start_time, overlap
├── contact_sheet.jpg         # Contact sheet tổng quan 10 clip (và per-clip 5×4 trong frames/)
├── guideline_v0.md / .pdf    # Guideline v0 (1 trang, 5 lớp chính + 5 quy tắc video + vùng không gán)
├── guideline_v1.md / .pdf    # Guideline v1 (sau khi Coach duyệt CR form)
├── changelog.md              # Nhật ký thay đổi v0 → v1 kèm mã CR-sun-xx
├── cvat_export/              # File CVAT for video 1.1 (.xml) từng clip + overlap + team-gold
│   └── road_v2_labels.json   # Cấu hình 5 lớp chính dán vào CVAT Project → Labels → Raw
├── prelabel_report.md        # Đánh giá pre-label (giữ/sửa/xoá/bỏ sót + ID switch + 3 lỗi bỏ sót)
├── iaa_report.md             # Báo cáo đồng thuận v0 → v1 (F1, độ lệch vạch, kappa, ID switch, flicker)
├── edge_cases.csv            # Edge-case log (≥5 ca, phân loại A/B/C/D)
├── cr_forms.csv              # Theo dõi các Google Form đề xuất sửa guideline (CR-sun-01..03)
├── qc2_sheet.csv             # Phiếu QC 2 mở rộng (≥60 nhãn clip riêng + mã QC1/QC2/QCV/QCD)
├── decision.md               # Memo quyết định Release / Hold / Rework (đúng mẫu 5 dòng)
├── present.pptx / .html/.pdf # Khuôn 5 slide trình bày 4 phút
└── code/                     # Toàn bộ script Python/ffmpeg nhóm tự viết + unit test tính tay
```

## Lệnh chạy nhanh cho nhóm `sun`

### Task 0 · Cắt 200 frame, contact sheet & kiểm QCD-25/27 (Đỗ Phương Mạnh)
```powershell
# (Nếu có link Creative Commons đã ghi rõ giấy phép trong sources.csv)
python code/extract_and_sheet.py --sources sources.csv --team sun --download-cc

# Cắt 10 clip × 20 frame + tạo contact sheet
python code/extract_and_sheet.py --sources sources.csv --team sun

# Kiểm quy cách trước mốc Coach kiểm 10:05
python code/check_data_spec.py --sources sources.csv --frames-dir frames --team sun

# Làm mờ biển số/mặt & che góc GPS cho ảnh đưa lên slide/CR form (QCD-26)
python code/extract_and_sheet.py --blur-image frames/c01/sun_c01_001.jpg --out blurred_preview/c01_f001_blur.jpg --boxes "100,400,260,460" --mask-corner bottom-left
```

### Task 1 · Xuất Guideline v0 PDF (Nguyễn Thị Minh Trang)
```powershell
python code/export_pdf.py --md guideline_v0.md --out guideline_v0.pdf
```

### Task 2 · Chạy Pre-label YOLO & đánh giá trên `c03` (Đỗ Phương Mạnh + Lương Đức Mạnh)
```powershell
python code/prelabel_yolo.py --frames-dir frames/c03 --out cvat_export/sun_c03_prelabel.xml --model yolov8n.pt
# Import sun_c03_prelabel.xml vào CVAT -> Lương Đức Mạnh sửa -> export sun_c03_edited.xml
python code/eval_prelabel.py --prelabel cvat_export/sun_c03_prelabel.xml --edited cvat_export/sun_c03_edited.xml --top-tracks 10 --model "yolov8n (COCO + ByteTrack)" --clip c03 --out prelabel_report.md
```

### Task 4 · Đo đồng thuận IAA v0 (Đỗ Phương Mạnh + Nguyễn Thị Minh Trang)
```powershell
python code/iaa_metrics.py `
  --pairs "c01:cvat_export/sun_c01_manhdp.xml:cvat_export/sun_c01_trangntm.xml" `
          "c01:cvat_export/sun_c01_manhdp.xml:cvat_export/sun_c01_manhld3.xml" `
          "c01:cvat_export/sun_c01_trangntm.xml:cvat_export/sun_c01_manhld3.xml" `
          "c02:cvat_export/sun_c02_manhdp.xml:cvat_export/sun_c02_trangntm.xml" `
          "c02:cvat_export/sun_c02_manhdp.xml:cvat_export/sun_c02_manhld3.xml" `
          "c02:cvat_export/sun_c02_trangntm.xml:cvat_export/sun_c02_manhld3.xml" `
  --version v0 --out iaa_report.md --out-json code/iaa_v0.json
```

### Task 6 · Đo IAA v1, kiểm mẫu QC2 ≥60 nhãn & xuất Decision (Đổi vai Round 2)
```powershell
# 1) Nguyễn Thị Minh Trang chạy IAA v1 + so với team-gold
python code/iaa_metrics.py `
  --pairs "c01:cvat_export/sun_c01_trangntm_v1.xml:cvat_export/sun_c01_manhld3_v1.xml" `
          "c02:cvat_export/sun_c02_trangntm_v1.xml:cvat_export/sun_c02_manhld3_v1.xml" `
  --gold  "c01:cvat_export/sun_c01_gold.xml" "c02:cvat_export/sun_c02_gold.xml" `
  --prev-json code/iaa_v0.json --version v1 --out iaa_report.md --out-json code/iaa_v1.json

# 2) Đỗ Phương Mạnh khởi tạo mẫu 60 nhãn clip riêng -> rà soát qc2_sheet.csv -> sinh decision.md
python code/qc_and_decision.py --xml-dir cvat_export --sources sources.csv --init-sample 60 --qc-csv qc2_sheet.csv
python code/qc_and_decision.py --xml-dir cvat_export --sources sources.csv --frames-dir frames --team sun --qc-csv qc2_sheet.csv --cr-csv cr_forms.csv --iaa-v0 code/iaa_v0.json --iaa-v1 code/iaa_v1.json --out-decision decision.md
```

### Task 7 · Xuất Guideline v1 PDF & 5 Slide Present PDF (Lương Đức Mạnh)
```powershell
python code/export_pdf.py --md guideline_v1.md --out guideline_v1.pdf
python code/build_slides.py --config code/slides_data.json --out-pptx present.pptx --out-html present.html
python code/export_pdf.py --html present.html --out present.pdf
```

### Chạy unit test ví dụ tính tay
```powershell
python -m unittest discover -s code/tests -v
```
