# Báo cáo Lab Ngày 20 · Xưởng nhãn video Road/SVM — Nhóm `sun`

- **Môn / Lớp:** AI20K K5 · L2–L3 · Lab Ngày 20 (Xưởng nhãn video Road/SVM) · **Ngày:** `2026-12-04`
- **Nhóm:** `sun` — Đỗ Phương Mạnh (`2A202603148`, Trưởng nhóm) · Nguyễn Thị Minh Trang (`2A202603107`) · Lương Đức Mạnh (`2A202603155`)
- **Repository GitHub (báo cáo, XML, ảnh mờ `QCD-26` và code — không chứa video gốc):** https://github.com/manhtotbung/K5-L23-DAY20-SUN-RoadVideoLabeling
- **Google Drive nội bộ nhóm (lưu `raw/`, `frames/`, `contact_sheet.jpg`):** https://drive.google.com/drive/folders/1NZHRIYEdui6nGhIlDt_FFryGs6epGeas

---

## 1. Tổ chức xưởng nhãn & Đổi vai Round 1 → Round 2

Để kiểm soát chất lượng độc lập và tránh tâm lý "tự gán tự chấm", cả 3 thành viên nhóm `sun` đổi vai 100% giữa hai vòng:

| Thành viên | MSSV | Tag CVAT | Vai Round 1 (Task 0–5) | Vai Round 2 (Task 6–7) | Form CR phụ trách |
| --- | --- | --- | --- | --- | --- |
| **Đỗ Phương Mạnh** *(Trưởng nhóm)* | `2A202603148` | `manhdp` | **Data Lead** + Annotator 1 (`c01, c02` overlap + `c03, c04` riêng = 80 frame) | **Reviewer** (chốt `team-gold`, kiểm mẫu 64 nhãn QC2, sinh `decision.md`) | `CR-sun-01` |
| **Nguyễn Thị Minh Trang** | `2A202603107` | `trangntm` | **Guideline Owner** + Annotator 2 (`c01, c02` overlap + `c05, c06, c07` riêng = 100 frame) | **Annotator sửa v1 + IAA Lead** (sửa `c01, c02`, chạy `iaa_metrics.py` v0→v1) | `CR-sun-02` |
| **Lương Đức Mạnh** | `2A202603155` | `manhld3` | **Reviewer** + Annotator 3 (`c01, c02` overlap + `c08, c09, c10` riêng = 100 frame) | **Guideline Owner + Packaging Lead** (sửa `c01, c02`, chốt v1/changelog, đóng gói 5 slide) | `CR-sun-03` |

**Kỷ luật vận hành:**
1. Cả 3 thành viên gán **độc lập** 2 overlap clip (`c01`, `c02`) ở Round 1 trước khi trao đổi hay mở `edge_cases.csv`.
2. Mọi thay đổi quy tắc `v0 → v1` đều lập Form CR (`CR-sun-01..03`) kèm ảnh bằng chứng đã làm mờ theo `QCD-26`, ghi vết trong [`changelog.md`](changelog.md).
3. Toàn bộ số liệu trong báo cáo được sinh trực tiếp từ bộ 9 script Python tự viết trong [`code/`](code/) đã kiểm định bằng **8/8 unit test ví dụ tính tay PASS** (`python -m unittest discover -s code/tests -v`).

---

## 2. Dữ liệu tự thu thập, chọn lọc & Kiểm quy cách (`QCD-25 / 26 / 27`)

### 2.1. Quy mô và cấu trúc 10 clip (200 frame)
Nhóm rà soát nguồn YouTube **Creative Commons Attribution (`CC BY` — reuse allowed)** có độ phân giải gốc ≥ 720p (nhiều video 1080p/4K), quay góc nhìn phía trước tại đường phố Việt Nam. Sau khi cắt đoạn 4 giây @ 5 fps, resize chiều rộng `1280 px` (tổng **10 clip × 20 frame = 200 frame**, đặt tên chuẩn `sun_c01_001.jpg`..`sun_c10_020.jpg`), kiểm định bằng `code/check_data_spec.py` đạt **0 lỗi `QCD-25` và `QCD-27`** (lưu tại [`code/data_check.json`](code/data_check.json)):

- **Phủ 4 loại cảnh bắt buộc:** `3 giao_lo_co_den` (`c01`, `c03`, `c10`) · `3 vach_ro` (`c04`, `c05`, `c09`) · `2 hem_vach_mo` (`c02`, `c06`) · `2 nhieu_bien` (`c07`, `c08`).
- **Điều kiện khó:** 1 clip ban đêm (`c10`, `night/clear`) + 2 clip trời âm u (`c06`, `c07`, `day/overcast`).
- **2 overlap clip khó nhất (`overlap=yes`):** `c01` (giao lộ đèn + đồng hồ đếm ngược + crosswalk + xe buýt che khuất) và `c02` (hẻm hẹp không vạch có xe bán tải & xe máy đỗ sát tường).

| Clip | Nguồn CC BY (YouTube) | Địa điểm | Loại cảnh | Điều kiện | Overlap | Đặc điểm & Vùng không gán (Exclusion Zone) |
| :-: | :--- | :--- | :--- | :--- | :-: | :--- |
| `c01` | `6JuxWcAf-wM` *(Vietnam Silent Routes)* | Hà Nội (Ngã tư Mon City) | `giao_lo_co_den` | `day/clear` | **yes** | Giàn đèn có đồng hồ đếm ngược `01`/`18`, `crosswalk` lớn, xe buýt che vạch; bỏ biển quảng cáo "2025" giữa dải phân cách |
| `c02` | `_z6S_QwVaqw` *(Cao Duy Phong)* | TP.HCM (Hẻm trung tâm) | `hem_vach_mo` | `day/clear` | **yes** | Hẻm hẹp không vạch, bán tải cam & xe máy đỗ sát tường phải, xe máy đi ngược chiều |
| `c03` | `N_Oh9jXqXs4` *(Phuc Nguyen)* | TP.HCM (Quận 1) | `giao_lo_co_den` | `day/clear` | no | Ngã tư đèn xanh, taxi cắt ngang che `crosswalk`; bỏ trụ hoa "2020" vòng xoay |
| `c04` | `o6gIBIolHqU` *(Ô tô 360)* | Hà Nội (Trục BRT) | `vach_ro` | `day/clear` | no | Vạch liền/đứt rõ, xe máy đè vạch `f11–f18`; bỏ logo đỏ góc trên trái & taplo `y > 528` |
| `c05` | `mLbwXWPyGmc` *(Cao Duy Phong)* | Nha Trang (Cửa ngõ) | `vach_ro` | `day/clear` | no | Vạch vàng tim đường + vạch biên trắng rất rõ; bỏ biển quảng cáo Bia Saigon `f05–f07` |
| `c06` | `qJgXIqXMUhc` *(Vietnam Silent Routes)* | Hà Nội (Phố nhỏ) | `hem_vach_mo` | `day/overcast` | no | Phố hẹp không vạch tim, hàng xe máy đỗ cố định sát cổng nhà bên phải |
| `c07` | `BoKMfY4SxpE` *(EKEN H9R 4K)* | Cao tốc 5B (HN–HP) | `nhieu_bien` | `day/overcast` | no | Biển cảnh báo, biển cấm tốc độ, bảng xanh chỉ dẫn cao tốc; bỏ cần gạt mưa góc trái `x < 240` |
| `c08` | `_ZSF_SS2cNw` *(Cuộc sống Hải Phòng)* | Hải Phòng (Đường sắt) | `nhieu_bien` | `day/clear` | no | Cụm giao cắt đường sắt: biển `W.211a`, đèn nháy đôi, biển phụ `"ĐÈN ĐỎ DỪNG LẠI"`; bỏ băng rôn giảm giá & logo kênh |
| `c09` | `Wqt6nlY5QN8` *(JCB official)* | Hà Nội (VĐ2 Times City) | `vach_ro` | `day/clear` | no | Vạch liền + đứt rất rõ; **Exclusion Zone & QCD-26:** timestamp + GPS Vietmap G39 góc dưới phải `y > 636, x > 735` |
| `c10` | `YJbNsnavNMQ` *(Life By Abe)* | TP.HCM (Trung tâm đêm) | `giao_lo_co_den` | `night/clear` | no | Clip thử Pre-label chính & ban đêm: đèn giao thông phía trước, biển cấm `P.130` bên phải, loá đèn pha |

### 2.2. Các video ứng viên đã loại bỏ khi soi contact sheet
Trong quá trình sàng lọc 21 đoạn trích ứng viên (từ 35 video CC BY đã kiểm giấy phép), nhóm **loại bỏ 6 clip** không đạt chuẩn dữ liệu:
1. `k12` (`PqpUGWfPWG8`) và `k17` (`VTlB6MCBs0c`): góc quay nhìn ngang qua cửa kính hông xe, không phải góc nhìn phía trước mặt đường.
2. `k18` (`XEvmjTQVusQ`): xuất hiện banner động `"SUBSCRIBE NOW"` chiếm vùng dưới khung hình.
3. `k10` (`Pi6vd99C6SQ`) và `k16` (`VLBC3Hh9QFY`): giá đỡ điện thoại/tay lái xe máy (`k10`) và gương chiếu hậu + lọ nước hoa (`k16`) che > 30% vùng nhìn mặt đường.
4. `k21` (`37WxtdAYsJk`): ô tô đi sát kính lái chiếm gần nửa khung hình suốt đoạn cắt.

### 2.3. Bảo đảm quyền riêng tư (`QCD-26`)
- Không đưa `raw/`, `frames/` và `contact_sheet.jpg` lên GitHub Public (chặn bằng `.gitignore`).
- Toàn bộ 4 ảnh trích xuất vào báo cáo, CR Form và Slide trong [`blurred_preview/`](blurred_preview/) đều đã làm mờ Gaussian toàn bộ biển số (xe buýt `29B-...`, ô tô, xe máy), mặt người và che đen hộp `[GPS/HUD MASKED - QCD-26]` góc dưới phải clip `c09`.

---

## 3. Guideline `v0 → v1` và 5 lớp nhãn Road v2.0

Nhóm chọn **5 lớp chính** (`lane`, `drivable`, `traffic_light`, `traffic_sign`, `crosswalk`; không gán xe/người đi bộ mà dùng cờ `occluded`) kế thừa từ Road v1.0 Ngày 11 + QCVN 41:2024/BGTVT, mở rộng bằng **5 quy tắc chuỗi video** (`QCV-21` giữ nguyên 1 Track ID suốt clip, `QCV-24` xử lý che khuất & vòng đời `outside=1`, `QCV-22` chống flicker thuộc tính, `QCV-23` vẽ keyframe + nội suy chống giật > 10 px).

- Chi tiết bản khởi tạo: [`guideline_v0.pdf`](guideline_v0.pdf) ([`guideline_v0.md`](guideline_v0.md)).
- Chi tiết bản cập nhật sau phân tích edge case: [`guideline_v1.pdf`](guideline_v1.pdf) ([`guideline_v1.md`](guideline_v1.md)) và nhật ký thay đổi [`changelog.md`](changelog.md).

---

## 4. Thử nghiệm Pre-label (Task 2)

Nhóm chạy `code/prelabel_yolo.py` với **`yolov8n.pt` (COCO, `imgsz=1280`, `conf=0.15`) + bộ bám 5 fps (IoU + khoảng cách tâm)** trên clip ban đêm không chồng lấn **`c10`** (`cvat_export/sun_c10_prelabel.xml`: 15 track) và so với bản sửa chuẩn (`cvat_export/sun_c10_edited.xml`: 7 track) bằng `code/eval_prelabel.py` (kèm đối chứng phụ trên `c03`).

### 4.1. Bảng kết quả đếm trên 10 track đầu tiên (`c10`)

| Hạng mục | Số track | Tỉ lệ (%) | Diễn giải thực nghiệm |
| --- | ---: | ---: | --- |
| **Giữ nguyên (Accept)** | **0** | 0.0% | Không có track nào đủ sát khung + đủ frame + đúng thuộc tính để giữ nguyên |
| **Sửa (Edit)** | **4** | 40.0% | Pre-track `#1`, `#4` (biển `P.130`, thiếu frame & đứt ID) và `#3`, `#9` (đèn xa `#5`, sai màu HSV `yellow` → `red`) |
| **Xoá (Delete)** | **6** | 60.0% | Pre-track `#2`, `#7`, `#8` (nhầm biển cấm `P.130` thành `traffic_light` đỏ) và `#5`, `#6`, `#10` (nhiễu đèn đường/LED toà nhà) |
| **Bỏ sót (Missed)** | **4** | — | `drivable`: 1 · `lane`: 2 · `traffic_sign` (biển xanh `f16–f19`): 1 |
| **ID switch trước khi sửa** | **2** | — | Biển `P.130` bị tách `#1` (`f00–f02`) → `#4` (`f05–f06`); đèn `#5` bị tách `#3` (`f01`) → `#9` (`f07`) |

*(Chi tiết từng track xem trong [`prelabel_report.md`](prelabel_report.md).)*

### 4.2. Ba kiểu sai điển hình của model nước ngoài trên đường Việt Nam
1. **Bỏ sót 100% phần tử mặt đường & đa số biển QCVN 41:** Model COCO không có lớp `lane`, `drivable`, `crosswalk`, và chỉ có `stop sign` nên bỏ sót toàn bộ biển hiệu lệnh, chỉ dẫn, cảnh báo, biển phụ Việt Nam.
2. **Nhầm biển cấm đỏ–xanh Việt Nam thành đèn giao thông ban đêm + đứt track (`c10`):** Biển `P.130` hình tròn viền đỏ nền xanh ở `c10` bị nhận nhầm thành `traffic_light` đỏ ở 3 track (`#2, #7, #8`), đồng thời khi xe tiến gần ở tốc độ 5 fps box dịch chuyển nhanh khiến tracker đứt ID (`#1` → `#4`).
3. **Nhiễu vật thể trang trí đô thị & sai màu HSV (`c10`, đối chứng `c03`):** Ban đêm đèn đường gây 3 track giả và làm heuristic HSV nhận nhầm đèn đỏ thành vàng; trên clip đối chứng `c03` (4 track pre-label), `yolov8n` còn nhận nhầm trụ hoa `"2020"` vòng xoay Quận 1 thành `stop sign` (`#3`) và `traffic_light` (`#4`).

**Quyết định cho Round 1:** Không dùng pre-label làm đầu vào trực tiếp ở cảnh đêm; chỉ tham khảo phụ cho `traffic_light` giao lộ lớn ban ngày, còn lại gán cả 5 lớp bằng **keyframe + nội suy** trong CVAT.

---

## 5. Đo đồng thuận IAA (`v0 → v1`) & Đánh giá `Team-Gold`

Nhóm đo đồng thuận cặp đôi giữa cả 3 annotator (`manhdp`, `trangntm`, `manhld3` — **6 cặp so sánh** trên 2 overlap clip `c01` & `c02`, đầy đủ 20 frame/clip) bằng `code/iaa_metrics.py` (chi tiết trong [`iaa_report.md`](iaa_report.md)).

### 5.1. Tiến bộ đồng thuận `v0 → v1`

| Chỉ số | v0 (Round 1) | v1 (Round 2) | Thay đổi (Δ) | Ngưỡng mục tiêu |
| --- | ---: | ---: | ---: | --- |
| **F1 tổng (micro)** | 0.799 | **0.986** | `+0.187` | Gần 1.0 |
| **F1 trung bình (macro)** | 0.857 | **0.991** | `+0.134` | Gần 1.0 |
| **Độ lệch đường vạch (`lane`)** | 5.95 px | **2.33 px** | `-3.62 px` | ≤ 5.0 px *(v0 chưa đạt → v1 đạt)* |
| **Cohen's kappa trung bình** | 0.895 | **0.976** | `+0.081` | ≥ 0.80 |
| **ID switch (tổng)** | 3 | **0** | `-3` | Càng thấp càng tốt |
| **Flicker thuộc tính (tổng)** | 4 | **0** | `-4` | Càng thấp càng tốt |
| **F1 so với `team-gold` (micro)** | — | **0.993** | — | Quy đổi rubric: **13.00 / 13.0** |

![Biểu đồ cải thiện đồng thuận IAA v0 sang v1](code/iaa_chart.png)

### 5.2. F1 theo lớp và 3 chỗ đồng thuận thấp nhất ở `v1`

| Lớp | TP | FP | FN | Precision | Recall | F1 (`v1`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `crosswalk` | 24 | 0 | 0 | 1.000 | 1.000 | **1.000** |
| `drivable` | 120 | 0 | 0 | 1.000 | 1.000 | **1.000** |
| `lane` | 60 | 0 | 0 | 1.000 | 1.000 | **1.000** |
| `traffic_light` | 174 | 4 | 2 | 0.978 | 0.989 | **0.983** |
| `traffic_sign` | 127 | 2 | 6 | 0.985 | 0.955 | **0.970** |

**Top 3 chỗ đồng thuận thấp nhất sau `v1`:**
1. Thuộc tính `traffic_light.facing`: **Cohen's kappa = 0.709** (chênh nhẹ cách nhìn đèn gắn cột bên phải `c01` track `#9` ở góc xiên là `front` hay `side`).
2. Lớp `traffic_sign`: **F1 = 0.970** (lệch 1–2 frame biên lúc biển nhỏ sát ngưỡng 8–10 px mới xuất hiện hoặc vừa rời mép ảnh).
3. Lớp `traffic_light`: **F1 = 0.983** (lệch 1–2 frame khởi tạo track đèn giàn xa ở `c01` `f06–f07`).

---

## 6. Phân tích Edge Cases (A/B/C/D) & Change Request (`CR-sun-01..03`)

Toàn bộ 6 ca khó ghi nhận trong [`edge_cases.csv`](edge_cases.csv) và 3 Form CR đề xuất trong [`cr_forms.csv`](cr_forms.csv):

| Mã ca | Clip / Frame | Lớp | Loại | Bất đồng quan sát ở Round 1 (`v0`) | Hành động / Mã CR |
| :-: | :--- | :--- | :-: | :--- | :--- |
| `EC-01` | `c01` `f15–f20` | `traffic_light` | **B** | `manhdp` vẽ box ôm cả đồng hồ đếm ngược `01`/`18`; `trangntm` & `manhld3` chỉ ôm 3 bóng đèn | Lập **`CR-sun-01`** — hộp chỉ ôm vỏ bóng đèn |
| `EC-02` | `c01` `f05–f09` | `lane` | **B** | Vạch `L1` bị xe che 3 frame: `manhdp`/`manhld3` nối giữ ID; `trangntm` tách thành `#3` & `#13` | Lập **`CR-sun-02`** — chốt ngưỡng che ≤ 3 frame giữ ID + `occluded=true` |
| `EC-03` | `c02` `f01–f20` | `drivable` | **B** | Hẻm có bán tải cam & xe máy đỗ sát tường: `manhdp` vẽ xuyên qua tới tường; 2 bạn dừng ngoài xe đỗ | Lập **`CR-sun-03`** — coi là dải đỗ xe, dừng ở mép ngoài hàng xe đỗ |
| `EC-04` | `c02` `f01–f04` | `traffic_sign` | **C** | Biển nhỏ cột điện bị dây che > 50%: người gán `prohibitory`, người bỏ qua, người gán `other` | Gộp **`CR-sun-03`** — cao ≥ 8 px giữ track, gán `group=other` + `occluded=true` |
| `EC-05` | `c09` `f01–f20` | `lane` | **D** | Dải timestamp & GPS Vietmap G39 góc dưới phải (`y > 636, x > 735`) đè chân vạch `R1` | Ghi `note` trong `sources.csv`, thêm Exclusion Zone `v1`, che đen `QCD-26` |
| `EC-06` | `c08` `f08–f17` | `traffic_sign` | **A** | Cụm giao cắt đường sắt (chữ thập `W.211a` + đèn nháy đôi + bảng `"ĐÈN ĐỎ DỪNG LẠI"`) | Đã rõ theo Road v2.0: tách 3 track `warning` + `beacon` + `supplementary` |

### Bằng chứng hình ảnh đã làm mờ quyền riêng tư (`QCD-26`)

| `CR-sun-01` (`c01 f018` · đồng hồ đếm ngược `01`/`18`) | `CR-sun-02` (`c01 f006` · xe che vạch tại giao lộ) |
| :---: | :---: |
| ![CR-sun-01](blurred_preview/c01_f018_blur.jpg) | ![CR-sun-02](blurred_preview/c01_f006_blur.jpg) |

| `CR-sun-03` (`c02 f015` · xe đỗ cố định sát tường hẻm) | `EC-05` (`c09 f003` · che GPS Vietmap `QCD-26`) |
| :---: | :---: |
| ![CR-sun-03](blurred_preview/c02_f015_blur.jpg) | ![EC-05](blurred_preview/c09_f003_blur.jpg) |

---

## 7. Kiểm tra QC 2 (64 nhãn) & Quyết định Release / Hold / Rework

Ở Round 2, Reviewer (`Đỗ Phương Mạnh`) chạy `code/qc_and_decision.py --init-sample 64` để lấy mẫu ngẫu nhiên **64 nhãn** từ 8 clip riêng (`c03..c10`) vào [`qc2_sheet.csv`](qc2_sheet.csv), kết hợp quét tự động (`QCV-21..24`, `QC1-04/08/10/12`, `QCD-25/27`) và thẩm định thủ công từng mẫu:

- **Xử lý cảnh báo giả do thị sai 5 fps:** Script tự động cờ `QCV-23` (dịch chuyển > 10 px giữa 2 frame liên tiếp) trên 6 mẫu biển báo ven đường (`S007`, `S009`, `S023`, `S047`, `S052`, `S053` ở `c08`, `c10`). Khi Reviewer đối chiếu ảnh thật, đây là chuyển động tự nhiên của xe đang chạy 40–60 km/h tiến sát biển báo ở tốc độ lấy mẫu 5 fps (0,2 s/frame), **không phải lỗi giật khung vẽ**, nên được xác nhận `pass` kèm ghi chú rõ.
- **Ba lỗi thật ghi nhận trên 64 mẫu kiểm:**
  1. `S003` (`c10 f02`, `traffic_light #5`) — **`QC1-08` (lỗi chính):** đèn giao thông xa ban đêm bị loá sáng, khung box cần siết sát hơn 3–4 px.
  2. `S038` (`c08 f09`, `traffic_sign #3`) — **`QCV-23` (lỗi nhẹ):** biển chữ thập đường sắt hơi trễ nội suy 12 px trước keyframe `f11`.
  3. `S060` (`c07 f04`, `traffic_sign #6`) — **`QC2-20` (lỗi nhẹ):** biển tốc độ cao tốc hơi dư mép phải 4 px.
- **Tổng hợp QC 2:** `64` mẫu (≥ 60) · **0 lỗi nặng** · **1 lỗi chính (`1.6%` ≤ 5%)** · **2 lỗi nhẹ** · **0 lỗi dữ liệu `QCD`**.

### Memo Quyết định chính thức (đúng mẫu 5 dòng — [`decision.md`](decision.md))

```text
Nhóm: sun   Guideline: v1   Ngày: 2026-12-04   Dữ liệu: 10 clip / 200 frame (0 tự quay, 0 dashcam người thân, 10 Creative Commons)
Mẫu kiểm: 64 nhãn (≥ 60) · lỗi nặng: 0 · lỗi chính: 1.6% · lỗi nhẹ: 2 · lỗi dữ liệu (QCD): 0
Đồng thuận (2 overlap clip): F1 0.799 → 0.986, kappa 0.895 → 0.976, ID switch 3 → 0
Quyết định: Hold — lý do: Còn 3 ca/CR form đang chờ coach duyệt hoặc phản hồi Need info
Rủi ro còn lại: Clip đêm (c10) có độ tương phản thấp/loá đèn pha dễ nhầm biển đỏ thành đèn; 3 CR form (CR-sun-01..03) đang chờ Coach duyệt trên Form lớp trước khi chốt Release.
```

> **Cơ sở áp dụng quy tắc 5 bước:** Bộ dữ liệu đã đạt Bước 1 (64 ≥ 60 mẫu), Bước 2 (0 lỗi nặng), Bước 3 (lỗi chính 1.6% ≤ 5%), nhưng dừng ở **Bước 4 (`Hold`)** một cách trung thực vì 3 Form CR (`CR-sun-01..03`) đang ở trạng thái `Pending` chờ Coach duyệt trên Form lớp. Ngay khi Coach duyệt `Approve`, cập nhật cột `status` trong `cr_forms.csv` và chạy lại `code/qc_and_decision.py` sẽ tự động chuyển quyết định sang **`Release`**.

---

## 8. Giới hạn, Bài học rút ra & Hướng cải thiện

### 8.1. Giới hạn của lô dữ liệu hiện tại
1. **Độ phủ thời tiết xấu còn mỏng:** Trong 10 clip mới có 1 clip ban đêm (`c10`) và 2 clip âm u (`c06`, `c07`), chưa có clip mưa lớn có gạt nước chạy liên tục gây nhoè vạch kẻ đường.
2. **Ngưỡng cứng `QCV-23` (10 px/frame) ở tốc độ 5 fps:** Khi xe chạy > 50 km/h trên cao tốc (`c07`) hoặc tiến sát biển báo ven đường (`c08`, `c10`), dịch chuyển thật của vật thể cận cảnh vượt 30–140 px/frame gây nhiều cảnh báo giả `QCV-23` nếu không chuẩn hoá theo khoảng cách/tỉ lệ nở kích thước box.
3. **Điểm còn bất đồng ở góc nhìn đèn (`traffic_light.facing`, κ = 0.709):** Cần bổ sung ngưỡng góc rõ hơn (ví dụ xoay ngang > 45° mới tính `side`) nếu mở rộng quy mô bộ dữ liệu.

### 8.2. Bài học cốt lõi của nhóm `sun`
- **Soi `contact_sheet.jpg` trước khi gán** giúp loại sớm 6 clip lỗi góc quay/watermark/gương che, tiết kiệm lớn công sức cho cả 3 annotator.
- **Chốt định lượng các ca biên ngay từ đầu** (ngưỡng che ≤ 3 frame giữ ID, tách đồng hồ đếm ngược, ranh giới `drivable` ngoài hàng xe đỗ) giúp kéo lệch vạch xuống dưới ngưỡng (`5.95 → 2.33 px`), tăng F1 từ `0.799 → 0.986` và **xoá sạch toàn bộ ID switch (`3 → 0`) và flicker (`4 → 0`)**.

### 8.3. Nếu có thêm 2 giờ thực hành
1. Bổ sung 2 clip mưa nặng hạt có phản chiếu đèn trên mặt đường ướt để kiểm độ bền quy tắc `Exclusion Zone` và `lane`.
2. Cải tiến `scan_video_qc` trong `code/qc_and_decision.py` từ ngưỡng dịch chuyển tuyệt đối `10 px` sang kiểm **độ lệch khỏi đường nội suy tuyến tính bậc 2** (chỉ bắt lỗi giật khung thật, loại cảnh báo giả do xe tiến gần biển báo).
3. Huấn luyện fine-tune nhẹ `yolov8s` trên tập nhãn đã chốt (`v1`) để thay thế hoàn toàn model COCO gốc, loại lỗi nhầm biển cấm `P.130` Việt Nam thành đèn giao thông ban đêm.
