"""Task 2 · Đánh giá pre-label: đếm giữ (accept) / sửa (edit) / xoá (delete) / bỏ sót (missed) và ID switch.

So sánh file XML pre-label với file XML sau khi người kiểm và sửa trên CVAT:
  - Giữ (accept): track pre-label khớp track đã sửa, trùng đủ frame, trùng thuộc tính và sai lệch hình rất nhỏ
                  (IoU >= 0.90 cho box/polygon, hoặc lệch <= 3 px cho polyline).
  - Sửa (edit):   track pre-label khớp track đã sửa nhưng người phải chỉnh hình vẽ, thuộc tính hoặc số frame.
  - Xoá (delete): track pre-label không khớp track nào trong bản đã sửa (nhãn thừa / sai).
  - Bỏ sót (missed): track trong bản đã sửa không có track pre-label nào khớp (model bỏ sót).
  - ID switch trước khi sửa: nhiều track pre-label cùng ghép vào 1 vật (track đã sửa) → mỗi mảnh vỡ thừa tính 1 ID switch.

Cách dùng:
  python code/eval_prelabel.py --prelabel cvat_export/teamA_c03_prelabel.xml ^
      --edited cvat_export/teamA_c03_edited.xml --top-tracks 10 --clip c03 ^
      --model "yolov8n (COCO + ByteTrack)" --out prelabel_report.md
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from cvat_video_parser import (
    Track,
    VideoAnnotation,
    load_cvat_video_xml,
    observation_metric,
)


def _track_pair_similarity(pre_tr: Track, ed_tr: Track) -> Tuple[float, int, float]:
    """Trả về (mean_score, shared_frames, mean_lane_dist_or_0)."""
    if pre_tr.label != ed_tr.label or pre_tr.shape_type != ed_tr.shape_type:
        return (0.0, 0, float("inf"))
    shared = sorted(set(pre_tr.observations.keys()) & set(ed_tr.observations.keys()))
    if not shared:
        return (0.0, 0, float("inf"))

    scores: List[float] = []
    dists: List[float] = []
    for f in shared:
        sc, dist = observation_metric(pre_tr.observations[f], ed_tr.observations[f])
        scores.append(sc)
        if dist is not None:
            dists.append(dist)
    mean_score = sum(scores) / len(scores)
    mean_dist = (sum(dists) / len(dists)) if dists else 0.0
    return (mean_score, len(shared), mean_dist)


def _is_unchanged(pre_tr: Track, ed_tr: Track, accept_iou: float = 0.90, accept_lane_px: float = 3.0) -> bool:
    if set(pre_tr.observations.keys()) != set(ed_tr.observations.keys()):
        return False
    for f in pre_tr.observations:
        p_obs = pre_tr.observations[f]
        e_obs = ed_tr.observations[f]
        if p_obs.occluded != e_obs.occluded:
            return False
        if p_obs.attributes != e_obs.attributes:
            return False
        sc, dist = observation_metric(p_obs, e_obs)
        if p_obs.shape_type == "polyline":
            if dist is None or dist > accept_lane_px:
                return False
        else:
            if sc < accept_iou:
                return False
    return True


def evaluate_prelabel(
    pre_ann: VideoAnnotation,
    edited_ann: VideoAnnotation,
    top_tracks: Optional[int] = 10,
    match_iou: float = 0.30,
    match_lane_px: float = 20.0,
    accept_iou: float = 0.90,
    accept_lane_px: float = 3.0,
) -> dict:
    pre_tids = sorted(pre_ann.tracks.keys())
    if top_tracks is not None and top_tracks > 0:
        eval_pre_tids = pre_tids[:top_tracks]
    else:
        eval_pre_tids = pre_tids

    pre_to_ed: Dict[int, Optional[int]] = {}
    ed_to_pres: Dict[int, List[int]] = defaultdict(list)
    details: List[dict] = []

    for ptid in eval_pre_tids:
        pre_tr = pre_ann.tracks[ptid]
        best_etid: Optional[int] = None
        best_score = -1.0

        for etid, ed_tr in edited_ann.tracks.items():
            mean_sc, shared_n, mean_dist = _track_pair_similarity(pre_tr, ed_tr)
            if shared_n == 0:
                continue
            matched = (mean_dist <= match_lane_px) if pre_tr.shape_type == "polyline" else (mean_sc >= match_iou)
            if matched and mean_sc > best_score:
                best_score = mean_sc
                best_etid = etid

        pre_to_ed[ptid] = best_etid
        if best_etid is None:
            status = "delete"
        else:
            ed_to_pres[best_etid].append(ptid)
            ed_tr = edited_ann.tracks[best_etid]
            status = "accept" if _is_unchanged(pre_tr, ed_tr, accept_iou, accept_lane_px) else "edit"

        details.append({
            "pre_track_id": ptid,
            "label": pre_tr.label,
            "matched_edited_id": best_etid,
            "status": status,
        })

    # Track bỏ sót: mọi track trong edited_ann không khớp với bất kỳ pre-label track nào (trên toàn clip)
    all_matched_ed = set()
    for ptid, pre_tr in pre_ann.tracks.items():
        for etid, ed_tr in edited_ann.tracks.items():
            mean_sc, shared_n, mean_dist = _track_pair_similarity(pre_tr, ed_tr)
            if shared_n == 0:
                continue
            matched = (mean_dist <= match_lane_px) if pre_tr.shape_type == "polyline" else (mean_sc >= match_iou)
            if matched:
                all_matched_ed.add(etid)

    missed_tracks = [
        {"edited_track_id": etid, "label": tr.label, "frames": len(tr.observations)}
        for etid, tr in sorted(edited_ann.tracks.items())
        if etid not in all_matched_ed
    ]

    accept_n = sum(1 for d in details if d["status"] == "accept")
    edit_n = sum(1 for d in details if d["status"] == "edit")
    delete_n = sum(1 for d in details if d["status"] == "delete")
    total_pre = len(details)
    id_switches_pre = sum(max(0, len(ptids) - 1) for ptids in ed_to_pres.values())

    def _pct(n: int) -> float:
        return round(100.0 * n / total_pre, 1) if total_pre > 0 else 0.0

    return {
        "evaluated_pre_tracks": total_pre,
        "total_pre_tracks_in_clip": len(pre_ann.tracks),
        "total_edited_tracks_in_clip": len(edited_ann.tracks),
        "accept": accept_n,
        "edit": edit_n,
        "delete": delete_n,
        "missed": len(missed_tracks),
        "accept_pct": _pct(accept_n),
        "edit_pct": _pct(edit_n),
        "delete_pct": _pct(delete_n),
        "id_switches_before_edit": id_switches_pre,
        "warning_zero_edit": total_pre > 0 and edit_n == 0 and delete_n == 0,
        "details": details,
        "missed_tracks": missed_tracks,
    }


def render_prelabel_report(result: dict, model_name: str, clip_id: str) -> str:
    missed_by_label: Dict[str, int] = defaultdict(int)
    for m in result["missed_tracks"]:
        missed_by_label[m["label"]] += 1
    missed_summary = ", ".join(f"`{k}`: {v}" for k, v in sorted(missed_by_label.items())) or "Không có"

    warn_line = ""
    if result["warning_zero_edit"]:
        warn_line = (
            "\n> **Cảnh báo (Mục 6 - Task 3):** Tỉ lệ sửa/xoá = 0%. "
            "Cần kiểm tra lại kỹ từng track để tránh lỗi giữ nguyên sai số của model!\n"
        )

    lines = [
        "# Đánh giá Pre-label (Task 2)",
        "",
        f"- **Clip thử nghiệm:** `{clip_id}`",
        f"- **Model đã chọn:** `{model_name}`",
        f"- **Phạm vi đếm:** {result['evaluated_pre_tracks']} track đầu tiên "
        f"(tổng pre-label: {result['total_pre_tracks_in_clip']} track; tổng sau sửa: {result['total_edited_tracks_in_clip']} track)",
        warn_line,
        "## 1. Bảng đếm giữ / sửa / xoá / bỏ sót",
        "",
        "| Hạng mục | Số track | Tỉ lệ (%) | Diễn giải |",
        "| --- | ---: | ---: | --- |",
        f"| **Giữ (Accept)** | {result['accept']} | {result['accept_pct']:.1f}% | Đúng nhãn, thuộc tính và hình sát (không cần sửa) |",
        f"| **Sửa (Edit)** | {result['edit']} | {result['edit_pct']:.1f}% | Phải chỉnh lại khung, thuộc tính hoặc số frame |",
        f"| **Xoá (Delete)** | {result['delete']} | {result['delete_pct']:.1f}% | Nhãn sai / thừa (đèn quảng cáo, đếm ngược, biển giả) |",
        f"| **Bỏ sót (Missed)** | {result['missed']} | — | Theo lớp: {missed_summary} |",
        f"| **ID switch trước khi sửa** | {result['id_switches_before_edit']} | — | Số lần tracker đổi ID trên cùng 1 vật |",
        "",
        "## 2. Chi tiết từng track pre-label được đánh giá",
        "",
        "| Pre Track ID | Lớp | Khớp Edited Track | Phân loại |",
        "| ---: | --- | ---: | --- |",
    ]
    for d in result["details"]:
        ed_s = str(d["matched_edited_id"]) if d["matched_edited_id"] is not None else "—"
        lines.append(f"| {d['pre_track_id']} | `{d['label']}` | {ed_s} | **{d['status']}** |")

    lines.extend([
        "",
        "## 3. Ba chỗ model bỏ sót / sai điển hình trên cảnh Việt Nam",
        "1. **Phần tử mặt đường (`lane`, `drivable`, `crosswalk`):** Model detection học trên COCO không dự đoán vạch làn, vùng xe chạy hay vạch ngựa vằn.",
        "2. **Biển báo Việt Nam (QCVN 41):** COCO chỉ có `stop sign`, bỏ sót hầu hết biển cấm/hiệu lệnh/cảnh báo/chỉ dẫn/biển phụ Việt Nam.",
        "3. **Màu đèn & đếm ngược / xe máy che:** Heuristic màu dễ sai khi ngược sáng hoặc ban đêm; tracker dễ đứt track (ID switch) khi xe máy hoặc cột che cụm đèn.",
        "",
        "## 4. Chốt Pre-label cho Round 1",
        f"- Giữ `{model_name}` làm pre-label hỗ trợ cho `traffic_light` (tỉ lệ giữ+sửa hữu ích = {result['accept_pct'] + result['edit_pct']:.1f}%).",
        "- Các lớp `lane`, `drivable`, `crosswalk`, `traffic_sign` gán bằng **keyframe + nội suy (interpolation)** trong CVAT để giảm thời gian và tránh nhiễu từ model nước ngoài.",
        "",
    ])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Task 2: Đếm giữ / sửa / xoá / bỏ sót cho pre-label.")
    parser.add_argument("--prelabel", type=Path, required=True, help="File CVAT XML pre-label")
    parser.add_argument("--edited", type=Path, required=True, help="File CVAT XML sau khi người sửa")
    parser.add_argument("--top-tracks", type=int, default=10, help="Số track đầu tiên cần đếm (0 = đếm toàn bộ)")
    parser.add_argument("--model", type=str, default="yolov8n (COCO + ByteTrack)")
    parser.add_argument("--clip", type=str, default="c03")
    parser.add_argument("--out", type=Path, default=Path("prelabel_report.md"))
    parser.add_argument("--out-json", type=Path, default=None)
    args = parser.parse_args()

    pre_ann = load_cvat_video_xml(args.prelabel)
    ed_ann = load_cvat_video_xml(args.edited)
    res = evaluate_prelabel(pre_ann, ed_ann, top_tracks=(args.top_tracks if args.top_tracks > 0 else None))

    md = render_prelabel_report(res, model_name=args.model, clip_id=args.clip)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(md, encoding="utf-8")
    print(f"[OK] Đã ghi báo cáo pre-label: {args.out}")
    print(
        f"     Accept={res['accept']} ({res['accept_pct']}%) | Edit={res['edit']} ({res['edit_pct']}%) "
        f"| Delete={res['delete']} ({res['delete_pct']}%) | Missed={res['missed']} | ID_switch={res['id_switches_before_edit']}"
    )
    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
