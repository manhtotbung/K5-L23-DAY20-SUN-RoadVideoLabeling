# Hướng dẫn Chia file & Commit Git — Nhóm `sun`

- **Repository:** `https://github.com/manhtotbung/K5-L23-DAY20-SUN-RoadVideoLabeling`
- **Clone URL:** `https://github.com/manhtotbung/K5-L23-DAY20-SUN-RoadVideoLabeling.git`

> **CẢNH BÁO QUYỀN RIÊNG TƯ (REPO ĐANG PUBLIC — QCD-26):**
> - **TUYỆT ĐỐI KHÔNG** commit/push `raw/`, `frames/`, `contact_sheet.jpg` hay bất kỳ video/ảnh chưa làm mờ biển số xe, mặt người, toạ độ GPS lên repo này (`.gitignore` đã chặn sẵn, không dùng `git add -f`).
> - Video gốc, 200 frame (`frames/`) và `contact_sheet.jpg` chỉ chia sẻ & nộp trên **Google Drive nội bộ của nhóm**.
> - Chỉ đưa ảnh **đã làm mờ biển số/mặt & che GPS** vào `blurred_preview/`.

---

## 1. Phân quyền sở hữu file (chống xung đột merge)

Mỗi thành viên chỉ chỉnh sửa và commit đúng các file thuộc trách nhiệm của mình:

| Thành viên | Tag | Các file sở hữu & commit lên repo |
| --- | --- | --- |
| **Đỗ Phương Mạnh** *(Trưởng nhóm)* | `manhdp` | `.gitignore`, `README.md`, `TEAM_GIT_GUIDE.md`, `code/*.py`, `code/tests/*`, `cvat_export/road_v2_labels.json`, `cvat_export/sun_c01_manhdp.xml`, `sun_c02_manhdp.xml`, `sun_c03_manhdp.xml`, `sun_c04_manhdp.xml`, `sun_c03_prelabel.xml`, `sun_c01_gold.xml`, `sun_c02_gold.xml`, `blurred_preview/*`, `prelabel_report.md`, `qc2_sheet.csv`, `decision.md` |
| **Nguyễn Thị Minh Trang** | `trangntm` | `sources.csv`, `guideline_v0.md`, `guideline_v0.pdf`, `cvat_export/sun_c01_trangntm.xml`, `sun_c02_trangntm.xml`, `sun_c05_trangntm.xml`, `sun_c06_trangntm.xml`, `sun_c07_trangntm.xml`, `sun_c01_trangntm_v1.xml`, `sun_c02_trangntm_v1.xml`, `edge_cases.csv`, `iaa_report.md` |
| **Lương Đức Mạnh** | `manhld3` | `cvat_export/sun_c03_edited.xml`, `sun_c01_manhld3.xml`, `sun_c02_manhld3.xml`, `sun_c08_manhld3.xml`, `sun_c09_manhld3.xml`, `sun_c10_manhld3.xml`, `sun_c01_manhld3_v1.xml`, `sun_c02_manhld3_v1.xml`, `cr_forms.csv`, `guideline_v1.md`, `guideline_v1.pdf`, `changelog.md`, `code/slides_data.json`, `present.pptx`, `present.html`, `present.pdf` |

---

## 2. Quy trình Git cho từng thành viên

### Lần đầu kéo repo về máy (sau khi `manhdp` mời Collaborator và push bản khung)
```bash
git clone https://github.com/manhtotbung/K5-L23-DAY20-SUN-RoadVideoLabeling.git
cd K5-L23-DAY20-SUN-RoadVideoLabeling
```
*(Nếu làm trên nhánh riêng cho an toàn tuyệt đối, dùng `git checkout -b work/trangntm` hoặc `work/manhld3` rồi mở Pull Request vào `main`; hoặc commit trực tiếp lên `main` bằng `git pull --rebase origin main` trước khi push vì file đã chia không trùng nhau.)*

### Mỗi lần commit & đẩy bài (chạy đúng 4 lệnh)
```bash
git pull --rebase origin main
git status                          # Kiểm tra KHÔNG có file ảnh/video gốc nào lọt vào
git add <chỉ_add_file_của_mình>
git commit -m "[<tag>][Task X] Mô tả ngắn gọn việc đã làm"
git push origin main
```

---

## 3. Lịch mốc commit đề xuất (mỗi người ≥ 4 commit rõ ràng)

### Đỗ Phương Mạnh (`manhdp`)
1. `[manhdp][Init] Khởi tạo khung workspace, bộ 9 script và .gitignore chống rò rỉ dữ liệu`
2. `[manhdp][Task2-3] Commit sun_c03_prelabel.xml, prelabel_report.md và XML Round 1 (c01-c04)`
3. `[manhdp][Task4-5] Commit ảnh đã làm mờ (QCD-26) vào blurred_preview/ và iaa_v0.json`
4. `[manhdp][Task6] Commit team-gold (c01, c02), qc2_sheet.csv (>=60 mẫu) và decision.md`

### Nguyễn Thị Minh Trang (`trangntm`)
1. `[trangntm][Task0-1] Cập nhật sources.csv 10 clip thật và guideline_v0.md/.pdf`
2. `[trangntm][Task3] Commit CVAT XML Round 1 (c01, c02 overlap + c05-c07 riêng)`
3. `[trangntm][Task5] Commit edge_cases.csv (>=5 ca phân loại A-D)`
4. `[trangntm][Task6] Commit CVAT XML Round 2 v1 (c01, c02) và cập nhật iaa_report.md (v0 -> v1)`

### Lương Đức Mạnh (`manhld3`)
1. `[manhld3][Task2] Commit sun_c03_edited.xml sau khi sửa 10 track pre-label`
2. `[manhld3][Task3] Commit CVAT XML Round 1 (c01, c02 overlap + c08-c10 riêng)`
3. `[manhld3][Task5-6] Commit cr_forms.csv, guideline_v1.md/.pdf, changelog.md và XML Round 2 v1 (c01, c02)`
4. `[manhld3][Task7] Cập nhật slides_data.json và xuất present.pptx / present.html / present.pdf`
