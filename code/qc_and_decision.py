"""Task 3 & Task 6 · Kiểm lỗi track tự động (QCV-21..24, QC1), quản lý Phiếu QC 2 mở rộng và ra quyết định Release/Hold/Rework.

Tính năng:
  1. Quét tự động các file CVAT XML cho lỗi video & Road:
     - QCV-21 (chính): Trùng lặp hình vẽ khác ID trên cùng 1 frame (nghi gộp/tách ID sai).
     - QCV-22 (chính): Flicker thuộc tính (nhảy thuộc tính vô lý giữa các frame liền nhau).
     - QCV-23 (nhẹ):   Hình vẽ giật (nhảy quá 10 px giữa hai frame liền nhau).
     - QCV-24 (chính): Đứt gãy vòng đời track (bỏ trống frame giữa chừng không rõ lý do hoặc vượt ngoài khung hình).
     - QC1-04 (chính): Chiều vẽ lane ngược (vẽ từ xa về gần thay vì từ gần xe ra xa).
     - QC1-08/10 (nhẹ): Box đèn/biển nhỏ hơn 8 px.
     - QC1-12 (nhẹ):   Label hoặc giá trị thuộc tính ngoài danh mục Road v2.0.
  2. Khởi tạo nhanh bảng lấy mẫu `qc2_sheet.csv` (>= 60 nhãn từ các clip riêng) kèm sẵn phát hiện tự động (`--init-sample 60`).
  3. Tổng hợp `qc2_sheet.csv` + kiểm tra dữ liệu (`QCD-25`, `QCD-27`) + `cr_forms.csv` -> áp dụng ĐÚNG 5 bước
     quy tắc quyết định Release / Hold / Rework (Mục 7) và xuất `decision.md` đúng mẫu 5 dòng.

Cách dùng:
  # Khởi tạo mẫu 60 nhãn từ các clip riêng trong cvat_export/ vào qc2_sheet.csv:
  python code/qc_and_decision.py --xml-dir cvat_export --sources sources.csv --init-sample 60 --qc-csv qc2_sheet.csv

  # Chạy QC tự động + tổng hợp phiếu + ra quyết định Release/Hold/Rework -> decision.md:
  python code/qc_and_decision.py --xml-dir cvat_export --sources sources.csv --frames-dir frames ^
      --team teamA --qc-csv qc2_sheet.csv --cr-csv cr_forms.csv ^
      --iaa-v0 code/iaa_v0.json --iaa-v1 code/iaa_v1.json --out-decision decision.md
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
import random
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from check_data_spec import check_data_spec
from cvat_video_parser import (
    ALL_ROAD_V2_SCHEMA,
    ShapeObservation,
    VideoAnnotation,
    is_observation_match,
    load_cvat_video_xml,
    polyline_mean_distance,
)
from iaa_metrics import count_track_flickers


# Danh mục mức lỗi chuẩn (kế thừa QC1-01..12 Ngày 11 + QC2-13..20 Ngày 20 + QCV-21..24 + QCD-25..27)
QC_SEVERITY_MAP: Dict[str, str] = {
    # QC1 (Ngày 11)
    "QC1-01": "nặng",
    "QC1-02": "nặng",
    "QC1-03": "nặng",
    "QC1-04": "chính",
    "QC1-05": "chính",
    "QC1-06": "chính",
    "QC1-07": "chính",
    "QC1-08": "chính",  # nặng nếu sai màu đèn facing=front
    "QC1-09": "chính",
    "QC1-10": "chính",
    "QC1-11": "chính",
    "QC1-12": "nhẹ",    # nặng nếu file hỏng/thiếu
    # QC2 (Ngày 20)
    "QC2-13": "chính",
    "QC2-14": "chính",
    "QC2-15": "chính",
    "QC2-16": "chính",
    "QC2-17": "chính",
    "QC2-18": "chính",
    "QC2-19": "chính",
    "QC2-20": "nhẹ",
    # QCV (Video mở rộng - Mục 7)
    "QCV-21": "chính",  # ID consistency
    "QCV-22": "chính",  # Flicker
    "QCV-23": "nhẹ",    # Jitter > 10 px
    "QCV-24": "chính",  # Track lifecycle / occluded
    # QCD (Dữ liệu tự thu thập - Mục 7)
    "QCD-25": "nặng",   # Nguồn & giấy phép (thiếu thông tin -> Hold; cấm -> Rework)
    "QCD-26": "chính",  # Quyền riêng tư (blur biển số, mặt, che GPS)
    "QCD-27": "nhẹ",    # Quy cách frame (20 frame, 1280px, đặt tên, trùng)
}


def scan_video_qc(ann: VideoAnnotation, clip_id: str, jitter_px: float = 10.0) -> List[dict]:
    """Quét tự động lỗi video (QCV-21..24) và lỗi Road cơ bản (QC1-04/08/10/12) trên 1 file CVAT XML."""
    findings: List[dict] = []
    by_frame = ann.frames_index()

    # 1. QCV-21: Kiểm tra 2 track khác ID nhưng vẽ đè lên cùng 1 vật trong cùng frame
    for f_idx, obs_list in sorted(by_frame.items()):
        for i in range(len(obs_list)):
            for j in range(i + 1, len(obs_list)):
                o1, o2 = obs_list[i], obs_list[j]
                if o1.label != o2.label or o1.track_id == o2.track_id:
                    continue
                matched, score, dist = is_observation_match(o1, o2, iou_threshold=0.70, lane_match_px=5.0)
                if matched:
                    findings.append({
                        "clip_id": clip_id,
                        "frame_idx": f_idx,
                        "label": o1.label,
                        "track_id": o1.track_id,
                        "qc_code": "QCV-21",
                        "severity": "chính",
                        "message": f"Nghi trùng ID: track #{o1.track_id} và #{o2.track_id} đè nhau tại frame {f_idx} (score={score:.2f})",
                    })

    # 2. Quét từng track cho QCV-22, QCV-23, QCV-24 và QC1
    for tid, tr in sorted(ann.tracks.items()):
        # QCV-22: Flicker
        for fl in count_track_flickers(tr):
            findings.append({
                "clip_id": clip_id,
                "frame_idx": fl["frame"],
                "label": tr.label,
                "track_id": tid,
                "qc_code": "QCV-22",
                "severity": "chính",
                "message": fl["detail"],
            })

        frames = tr.sorted_frames()
        # QCV-24: Khoảng trống đột ngột giữa vòng đời track
        for idx in range(1, len(frames)):
            gap = frames[idx] - frames[idx - 1]
            if gap > 1:
                findings.append({
                    "clip_id": clip_id,
                    "frame_idx": frames[idx - 1] + 1,
                    "label": tr.label,
                    "track_id": tid,
                    "qc_code": "QCV-24",
                    "severity": "chính",
                    "message": f"Track #{tid} bị hở {gap - 1} frame (giữa frame {frames[idx - 1]} và {frames[idx]}) mà không nối/occluded",
                })

            # QCV-23: Giật hình > 10 px giữa 2 frame liền nhau
            if gap == 1:
                o_prev = tr.observations[frames[idx - 1]]
                o_curr = tr.observations[frames[idx]]
                if o_prev.shape_type == "polyline":
                    shift = polyline_mean_distance(o_prev.points, o_curr.points)
                else:
                    c1, c2 = o_prev.centroid(), o_curr.centroid()
                    shift = math.hypot(c2[0] - c1[0], c2[1] - c1[1])
                if math.isfinite(shift) and shift > jitter_px:
                    findings.append({
                        "clip_id": clip_id,
                        "frame_idx": frames[idx],
                        "label": tr.label,
                        "track_id": tid,
                        "qc_code": "QCV-23",
                        "severity": "nhẹ",
                        "message": f"Hình vẽ track #{tid} nhảy {shift:.1f} px (> {jitter_px:.0f} px) từ frame {frames[idx - 1]} -> {frames[idx]}",
                    })

        # QC1-04 (chiều vẽ lane), QC1-08/10 (box < 8px), QC1-12 (label/attr lạ)
        schema = ALL_ROAD_V2_SCHEMA.get(tr.label)
        if schema is None:
            findings.append({
                "clip_id": clip_id,
                "frame_idx": frames[0],
                "label": tr.label,
                "track_id": tid,
                "qc_code": "QC1-12",
                "severity": "nhẹ",
                "message": f"Label '{tr.label}' không thuộc danh mục Road v2.0",
            })

        for f_idx in frames:
            obs = tr.observations[f_idx]
            if obs.label == "lane" and len(obs.points) >= 2:
                # Gần xe = y lớn (phía đáy ảnh), xa xe = y nhỏ (phía trên ảnh)
                if obs.points[0][1] < obs.points[-1][1] - 10.0:
                    findings.append({
                        "clip_id": clip_id,
                        "frame_idx": f_idx,
                        "label": obs.label,
                        "track_id": tid,
                        "qc_code": "QC1-04",
                        "severity": "chính",
                        "message": f"Lane #{tid} vẽ ngược chiều (từ xa về gần: y_start={obs.points[0][1]:.0f} < y_end={obs.points[-1][1]:.0f})",
                    })
                    break  # báo 1 lần đại diện cho track

            if obs.label in ("traffic_light", "traffic_sign") and obs.box_height() < 8.0:
                code = "QC1-08" if obs.label == "traffic_light" else "QC1-10"
                findings.append({
                    "clip_id": clip_id,
                    "frame_idx": f_idx,
                    "label": obs.label,
                    "track_id": tid,
                    "qc_code": code,
                    "severity": "nhẹ",
                    "message": f"Box {obs.label} #{tid} cao {obs.box_height():.1f} px (< 8 px)",
                })
                break

            if schema is not None:
                for aname, aval in obs.attributes.items():
                    allowed = schema["attributes"].get(aname)
                    if allowed is not None and aval not in allowed:
                        findings.append({
                            "clip_id": clip_id,
                            "frame_idx": f_idx,
                            "label": obs.label,
                            "track_id": tid,
                            "qc_code": "QC1-12",
                            "severity": "nhẹ",
                            "message": f"Giá trị thuộc tính lạ {obs.label}.{aname}='{aval}' (hợp lệ: {allowed})",
                        })
                        break

    return findings


def decide_release_status(
    sample_count: int,
    severe_errors: List[dict],
    major_count: int,
    pending_coach_cases: int,
    min_samples: int = 60,
    max_major_rate: float = 0.05,
) -> Tuple[str, str]:
    """Áp dụng đúng 5 bước quy tắc quyết định ở Mục 7 theo thứ tự ưu tiên."""
    # Bước 1: mẫu kiểm < 60 nhãn -> kiểm thêm cho đủ
    if sample_count < min_samples:
        return (
            "Hold",
            f"Mẫu kiểm mới đạt {sample_count}/{min_samples} nhãn — cần kiểm thêm cho đủ tối thiểu {min_samples} nhãn trước khi quyết định",
        )

    # Bước 2: >= 1 lỗi nặng -> Rework (riêng QCD-25 do thiếu thông tin nguồn -> Hold)
    if severe_errors:
        non_hold_severe = [
            e for e in severe_errors
            if not (e.get("qc_code") == "QCD-25" and e.get("sub_reason") == "missing_info")
        ]
        if non_hold_severe:
            codes = sorted({e.get("qc_code", "NẶNG") for e in non_hold_severe})
            return (
                "Rework",
                f"Có {len(non_hold_severe)} lỗi nặng ({', '.join(codes)}) vượt ngưỡng cho phép (0 lỗi nặng)",
            )
        return (
            "Hold",
            f"Có {len(severe_errors)} lỗi QCD-25 do thiếu thông tin nguồn/giấy phép — tạm giữ chờ bổ sung sources.csv",
        )

    # Bước 3: Lỗi chính > 5% số nhãn đã kiểm -> Rework
    major_rate = major_count / sample_count
    if major_rate > max_major_rate:
        return (
            "Rework",
            f"Tỉ lệ lỗi chính = {major_count}/{sample_count} ({100.0 * major_rate:.1f}%) vượt ngưỡng 5.0%",
        )

    # Bước 4: Còn ca chưa rõ đang chờ coach duyệt -> Hold
    if pending_coach_cases > 0:
        return (
            "Hold",
            f"Còn {pending_coach_cases} ca/CR form đang chờ coach duyệt hoặc phản hồi Need info",
        )

    # Bước 5: Còn lại -> Release
    return (
        "Release",
        f"Đạt toàn bộ tiêu chí: mẫu {sample_count} nhãn (>=60), 0 lỗi nặng, lỗi chính {100.0 * major_rate:.1f}% (<=5%), không còn ca chờ duyệt",
    )


def init_qc2_sample_csv(
    xml_dir: Path,
    sources_csv: Path,
    out_csv: Path,
    sample_size: int = 60,
    seed: int = 20,
) -> int:
    """Lấy mẫu ngẫu nhiên phân tầng >= 60 nhãn từ các clip riêng để Reviewer kiểm vào qc2_sheet.csv."""
    overlap_clips = set()
    if sources_csv.exists():
        with sources_csv.open("r", encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                if (row.get("overlap") or "").strip().lower() == "yes":
                    overlap_clips.add((row.get("clip_id") or "").strip())

    pool: List[Tuple[str, ShapeObservation]] = []
    auto_map: Dict[Tuple[str, int, int], dict] = {}

    for xml_path in sorted(xml_dir.glob("*.xml")):
        stem = xml_path.stem
        # Bỏ qua file prelabel hoặc overlap nếu nhận diện được
        if "prelabel" in stem.lower():
            continue
        clip_id = next((tok for tok in stem.split("_") if tok.startswith("c") and tok[1:].isdigit()), stem)
        if clip_id in overlap_clips:
            continue
        ann = load_cvat_video_xml(xml_path)
        for ev in scan_video_qc(ann, clip_id):
            auto_map.setdefault((clip_id, ev["frame_idx"], ev["track_id"]), ev)
        for tr in ann.tracks.values():
            for obs in tr.observations.values():
                pool.append((clip_id, obs))

    rng = random.Random(seed)
    rng.shuffle(pool)
    picked = pool[: min(sample_size, len(pool))]

    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["sample_id", "clip_id", "frame_idx", "label", "track_id", "qc_code", "severity", "status", "note", "reviewer"])
        for idx, (clip_id, obs) in enumerate(picked, 1):
            auto_ev = auto_map.get((clip_id, obs.frame, obs.track_id))
            if auto_ev:
                writer.writerow([
                    f"S{idx:03d}",
                    clip_id,
                    obs.frame,
                    obs.label,
                    obs.track_id,
                    auto_ev["qc_code"],
                    auto_ev["severity"],
                    "fail",
                    auto_ev["message"],
                    "AutoQC+Reviewer",
                ])
            else:
                writer.writerow([
                    f"S{idx:03d}",
                    clip_id,
                    obs.frame,
                    obs.label,
                    obs.track_id,
                    "",
                    "none",
                    "pass",
                    "Chờ Reviewer xác nhận",
                    "Reviewer_R2",
                ])
    return len(picked)


def render_decision_memo(
    team: str,
    date_str: str,
    data_summary: dict,
    sample_count: int,
    severe_count: int,
    major_pct: float,
    minor_count: int,
    qcd_count: int,
    iaa_v0: Optional[dict],
    iaa_v1: Optional[dict],
    decision: str,
    reason: str,
    residual_risk: str,
) -> str:
    sc = data_summary.get("source_counts", {})
    tu_quay = sc.get("tu_quay", 0)
    dashcam = sc.get("dashcam_nguoi_than", 0)
    cc = sc.get("creative_commons", 0)
    clips = data_summary.get("total_clips", 0)
    frames = data_summary.get("total_frames", 0)

    f1_0 = f"{iaa_v0['micro_f1']:.3f}" if iaa_v0 else "—"
    f1_1 = f"{iaa_v1['micro_f1']:.3f}" if iaa_v1 else "—"
    k_0 = f"{iaa_v0['mean_kappa']:.3f}" if iaa_v0 else "—"
    k_1 = f"{iaa_v1['mean_kappa']:.3f}" if iaa_v1 else "—"
    sw_0 = str(iaa_v0["id_switches"]) if iaa_v0 else "—"
    sw_1 = str(iaa_v1["id_switches"]) if iaa_v1 else "—"

    lines = [
        f"Nhóm: {team}   Guideline: v1   Ngày: {date_str}   Dữ liệu: {clips} clip / {frames} frame ({tu_quay} tự quay, {dashcam} dashcam người thân, {cc} Creative Commons)",
        f"Mẫu kiểm: {sample_count} nhãn (≥ 60) · lỗi nặng: {severe_count} · lỗi chính: {major_pct:.1f}% · lỗi nhẹ: {minor_count} · lỗi dữ liệu (QCD): {qcd_count}",
        f"Đồng thuận (2 overlap clip): F1 {f1_0} → {f1_1}, kappa {k_0} → {k_1}, ID switch {sw_0} → {sw_1}",
        f"Quyết định: {decision} — lý do: {reason}",
        f"Rủi ro còn lại: {residual_risk}",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Task 3 & 6: Quét lỗi track QC2 và sinh Memo quyết định 5 dòng.")
    parser.add_argument("--xml-dir", type=Path, default=Path("cvat_export"))
    parser.add_argument("--sources", type=Path, default=Path("sources.csv"))
    parser.add_argument("--frames-dir", type=Path, default=Path("frames"))
    parser.add_argument("--team", type=str, default="sun")
    parser.add_argument("--qc-csv", type=Path, default=Path("qc2_sheet.csv"))
    parser.add_argument("--cr-csv", type=Path, default=Path("cr_forms.csv"))
    parser.add_argument("--iaa-v0", type=Path, default=Path("code/iaa_v0.json"))
    parser.add_argument("--iaa-v1", type=Path, default=Path("code/iaa_v1.json"))
    parser.add_argument("--init-sample", type=int, default=0, help="Nếu >0, tạo nhanh qc2_sheet.csv với N mẫu từ clip riêng")
    parser.add_argument("--out-decision", type=Path, default=Path("decision.md"))
    parser.add_argument("--risk", type=str, default="Một số clip ban đêm/mưa và hẻm đông xe máy vẫn còn nguy cơ vạch mờ; cần rà kỹ biển số (QCD-26) trước khi dùng ngoài lớp.")
    args = parser.parse_args()

    if args.init_sample > 0:
        n = init_qc2_sample_csv(args.xml_dir, args.sources, args.qc_csv, sample_size=args.init_sample)
        print(f"[OK] Đã khởi tạo {n} mẫu kiểm trong {args.qc_csv}")
        return 0

    # 1. Kiểm dữ liệu tự thu thập (QCD-25, QCD-27)
    data_res = check_data_spec(args.sources, args.frames_dir, args.team)
    data_findings = data_res["findings"]

    # 2. Quét lỗi tự động trên các XML trong cvat_export/ (chỉ báo cáo để Reviewer tham chiếu)
    auto_findings: List[dict] = []
    if args.xml_dir.exists():
        for xp in sorted(args.xml_dir.glob("*.xml")):
            if "prelabel" in xp.stem.lower():
                continue
            clip_id = next((tok for tok in xp.stem.split("_") if tok.startswith("c") and tok[1:].isdigit()), xp.stem)
            auto_findings.extend(scan_video_qc(load_cvat_video_xml(xp), clip_id))

    # 3. Đọc phiếu qc2_sheet.csv
    sample_count = 0
    severe_errors: List[dict] = []
    major_count = 0
    minor_count = 0
    qcd_in_sheet = 0
    pending_cases = 0

    if args.qc_csv.exists():
        with args.qc_csv.open("r", encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                sample_count += 1
                status = (row.get("status") or "").strip().lower()
                sev = (row.get("severity") or "").strip().lower()
                code = (row.get("qc_code") or "").strip().upper()
                note = (row.get("note") or "").strip().lower()

                if status in ("pending", "hold", "need_info", "ambiguous"):
                    pending_cases += 1
                if status in ("pass", "ok", ""):
                    continue
                if code.startswith("QCD-"):
                    qcd_in_sheet += 1
                if sev in ("nặng", "nang", "severe", "critical"):
                    sub = "missing_info" if (code == "QCD-25" and ("thiếu" in note or "missing" in note)) else "other"
                    severe_errors.append({"qc_code": code or "SEVERE", "sub_reason": sub, "message": note})
                elif sev in ("chính", "chinh", "major"):
                    major_count += 1
                elif sev in ("nhẹ", "nhe", "minor"):
                    minor_count += 1

    # Gộp lỗi QCD-25 / QCD-27 tự động từ check_data_spec
    for df in data_findings:
        if df["severity"] == "nặng":
            severe_errors.append(df)
        elif df["severity"] == "chính":
            major_count += 1
        else:
            minor_count += 1
    qcd_total = qcd_in_sheet + len(data_findings)

    # Đọc cr_forms.csv để kiểm ca còn Pending / Need info
    if args.cr_csv.exists():
        with args.cr_csv.open("r", encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                st = (row.get("status") or "").strip().lower()
                if st in ("pending", "need info", "need_info", "chờ duyệt"):
                    pending_cases += 1

    decision, reason = decide_release_status(
        sample_count=sample_count,
        severe_errors=severe_errors,
        major_count=major_count,
        pending_coach_cases=pending_cases,
    )

    iaa_v0 = json.loads(args.iaa_v0.read_text(encoding="utf-8")) if args.iaa_v0.exists() else None
    iaa_v1 = json.loads(args.iaa_v1.read_text(encoding="utf-8")) if args.iaa_v1.exists() else None

    major_pct = (100.0 * major_count / sample_count) if sample_count > 0 else 0.0
    memo = render_decision_memo(
        team=args.team,
        date_str=dt.date.today().isoformat(),
        data_summary=data_res["summary"],
        sample_count=sample_count,
        severe_count=len(severe_errors),
        major_pct=major_pct,
        minor_count=minor_count,
        qcd_count=qcd_total,
        iaa_v0=iaa_v0,
        iaa_v1=iaa_v1,
        decision=decision,
        reason=reason,
        residual_risk=args.risk,
    )

    args.out_decision.parent.mkdir(parents=True, exist_ok=True)
    args.out_decision.write_text(memo, encoding="utf-8")

    print("=== KẾT QUẢ QC 2 & QUYẾT ĐỊNH ===")
    print(f"Auto-scan XML: {len(auto_findings)} cảnh báo ({dict(Counter(f['qc_code'] for f in auto_findings))})")
    print(f"QCD auto-scan: {len(data_findings)} lỗi ({dict(Counter(f['qc_code'] for f in data_findings))})")
    print(f"Phiếu QC2: {sample_count} mẫu | nặng={len(severe_errors)} | chính={major_count} ({major_pct:.1f}%) | nhẹ={minor_count} | chờ coach={pending_cases}")
    print("-" * 60)
    print(memo.strip())
    print("-" * 60)
    print(f"[OK] Đã ghi memo quyết định: {args.out_decision}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
