"""Task 4 & Task 6 · Đo mức đồng thuận giữa người gán nhãn (IAA) và so với team-gold.

Chỉ số tính toán (khớp Mục 6 - Task 4 & Mục 11):
  1. F1 theo từng lớp (ghép tham lam từ IoU cao xuống với ngưỡng IoU >= 0.5 cho box/polygon;
     với polyline ghép theo khoảng cách trung bình <= 15 px và báo cáo thêm độ lệch trung bình px + tỉ lệ <= 5 px).
  2. Cohen's kappa theo từng thuộc tính trên các cặp đã ghép (color, position, style, kind, group, area_type, occluded...).
  3. ID switch giữa hai người gán (hoặc so với team-gold) trên chuỗi frame liên tiếp.
  4. Flicker thuộc tính trên từng track (thuộc tính nhảy qua lại vô lý giữa các frame liền nhau).
  5. Quy đổi điểm chất lượng nhãn so với team-gold (Rubric Mục 8: <=0.50 -> 0đ, >=0.85 -> 13đ, tuyến tính ở giữa).

Cách dùng:
  # Đo v0 trên 2 overlap clip:
  python code/iaa_metrics.py ^
      --pairs "c01:cvat_export/teamA_c01_ann1.xml:cvat_export/teamA_c01_ann2.xml" ^
              "c02:cvat_export/teamA_c02_ann1.xml:cvat_export/teamA_c02_ann2.xml" ^
      --version v0 --out iaa_report.md --out-json code/iaa_v0.json

  # Đo v1 + so sánh v0 -> v1 + chấm F1 với team-gold:
  python code/iaa_metrics.py ^
      --pairs "c01:cvat_export/teamA_c01_ann1_v1.xml:cvat_export/teamA_c01_ann2_v1.xml" ^
              "c02:cvat_export/teamA_c02_ann1_v1.xml:cvat_export/teamA_c02_ann2_v1.xml" ^
      --gold "c01:cvat_export/teamA_c01_gold.xml" "c02:cvat_export/teamA_c02_gold.xml" ^
      --prev-json code/iaa_v0.json --version v1 --out iaa_report.md --out-json code/iaa_v1.json
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from cvat_video_parser import (
    ALL_ROAD_V2_SCHEMA,
    ShapeObservation,
    Track,
    VideoAnnotation,
    is_observation_match,
    load_cvat_video_xml,
)


def cohen_kappa(y1: Sequence[str], y2: Sequence[str]) -> Optional[float]:
    """Tính Cohen's kappa chuẩn; trả về 1.0 nếu hai bên đồng nhất 100% trên 1 nhãn duy nhất."""
    n = len(y1)
    if n == 0 or n != len(y2):
        return None
    po = sum(1 for a, b in zip(y1, y2) if a == b) / n
    c1 = Counter(y1)
    c2 = Counter(y2)
    labels = set(c1.keys()) | set(c2.keys())
    pe = sum((c1[k] / n) * (c2[k] / n) for k in labels)
    if abs(1.0 - pe) < 1e-12:
        return 1.0 if abs(po - 1.0) < 1e-12 else 0.0
    return (po - pe) / (1.0 - pe)


def count_track_flickers(track: Track) -> List[dict]:
    """Đếm số lần flicker thuộc tính trong một track.

    - Thuộc tính tĩnh (VD: traffic_sign.group, lane.color, lane.kind, traffic_light.type):
      bất kỳ lần đổi giá trị nào giữa hai giá trị khác 'unknown' đều tính là flicker.
    - Thuộc tính động (VD: traffic_light.color, lane.position, lane.style):
      đổi thật một chiều (red -> green hoặc green -> yellow -> red) = 0 flicker;
      nhảy quay lại giá trị cũ đã xuất hiện trước đó trong clip 4 giây (VD: red -> green -> red) = flicker.
    """
    frames = track.sorted_frames()
    if len(frames) < 2:
        return []

    schema = ALL_ROAD_V2_SCHEMA.get(track.label, {})
    static_attrs = set(schema.get("static_attrs", ()))
    attr_names = set()
    for f in frames:
        attr_names.update(track.observations[f].attributes.keys())

    events: List[dict] = []
    for attr in sorted(attr_names):
        seq = [(f, track.observations[f].attributes.get(attr, "")) for f in frames]
        seq = [(f, v) for f, v in seq if v != ""]
        if len(seq) < 2:
            continue

        if attr in static_attrs:
            prev_f, prev_v = seq[0]
            for f, v in seq[1:]:
                if v != prev_v and prev_v != "unknown" and v != "unknown":
                    events.append({
                        "track_id": track.track_id,
                        "label": track.label,
                        "attribute": attr,
                        "frame": f,
                        "detail": f"Static attr '{attr}' đổi từ '{prev_v}' -> '{v}' tại frame {f}",
                    })
                prev_f, prev_v = f, v
        else:
            # Nén các giá trị giống nhau liên tiếp thành danh sách run [(frame_start, value), ...]
            runs: List[Tuple[int, str]] = [seq[0]]
            for f, v in seq[1:]:
                if v != runs[-1][1]:
                    runs.append((f, v))
            seen_values = {runs[0][1]}
            for idx in range(1, len(runs)):
                f, v = runs[idx]
                if v in seen_values:
                    prev_v = runs[idx - 1][1]
                    events.append({
                        "track_id": track.track_id,
                        "label": track.label,
                        "attribute": attr,
                        "frame": f,
                        "detail": f"Flicker '{attr}': quay lại '{v}' sau '{prev_v}' tại frame {f}",
                    })
                seen_values.add(v)
    return events


def greedy_match_frame(
    obs_a: List[ShapeObservation],
    obs_b: List[ShapeObservation],
    iou_threshold: float = 0.5,
    lane_match_px: float = 15.0,
) -> Tuple[List[Tuple[ShapeObservation, ShapeObservation, float, Optional[float]]], List[ShapeObservation], List[ShapeObservation]]:
    """Ghép tham lam từ điểm khớp cao xuống (IoU >= 0.5 cho box/polygon, dist <= 15px cho polyline)."""
    candidates: List[Tuple[float, int, int, Optional[float]]] = []
    for i, a in enumerate(obs_a):
        for j, b in enumerate(obs_b):
            matched, score, dist = is_observation_match(a, b, iou_threshold=iou_threshold, lane_match_px=lane_match_px)
            if matched:
                candidates.append((score, i, j, dist))

    candidates.sort(key=lambda x: x[0], reverse=True)
    used_a, used_b = set(), set()
    matched_pairs: List[Tuple[ShapeObservation, ShapeObservation, float, Optional[float]]] = []

    for score, i, j, dist in candidates:
        if i in used_a or j in used_b:
            continue
        used_a.add(i)
        used_b.add(j)
        matched_pairs.append((obs_a[i], obs_b[j], score, dist))

    unmatched_a = [obs_a[i] for i in range(len(obs_a)) if i not in used_a]
    unmatched_b = [obs_b[j] for j in range(len(obs_b)) if j not in used_b]
    return matched_pairs, unmatched_a, unmatched_b


def compute_pair_iaa(
    ann_a: VideoAnnotation,
    ann_b: VideoAnnotation,
    iou_threshold: float = 0.5,
    lane_match_px: float = 15.0,
    frame_step: int = 1,
    directed_ref_is_a: bool = False,
) -> dict:
    """So sánh hai bản gán nhãn (Annotator A vs Annotator B, hoặc Team-Gold A vs Annotator B)."""
    frames_a = ann_a.frames_index()
    frames_b = ann_b.frames_index()
    all_frames = sorted(set(frames_a.keys()) | set(frames_b.keys()))
    if frame_step > 1:
        all_frames = all_frames[::frame_step]

    counts_by_label: Dict[str, Dict[str, int]] = defaultdict(lambda: {"tp": 0, "fp": 0, "fn": 0})
    lane_dists: List[float] = []
    attr_pairs: Dict[str, Tuple[List[str], List[str]]] = defaultdict(lambda: ([], []))

    # Lưu chuỗi ghép ID theo frame để đếm ID switch
    a_to_b_history: Dict[int, List[Tuple[int, int]]] = defaultdict(list)
    b_to_a_history: Dict[int, List[Tuple[int, int]]] = defaultdict(list)

    for f in all_frames:
        list_a = frames_a.get(f, [])
        list_b = frames_b.get(f, [])
        labels_in_frame = sorted({o.label for o in list_a} | {o.label for o in list_b})

        for lbl in labels_in_frame:
            la = [o for o in list_a if o.label == lbl]
            lb = [o for o in list_b if o.label == lbl]
            matched, un_a, un_b = greedy_match_frame(la, lb, iou_threshold=iou_threshold, lane_match_px=lane_match_px)

            counts_by_label[lbl]["tp"] += len(matched)
            counts_by_label[lbl]["fn"] += len(un_a)  # có ở A nhưng thiếu ở B
            counts_by_label[lbl]["fp"] += len(un_b)  # có ở B nhưng thiếu ở A

            for oa, ob, _score, dist in matched:
                a_to_b_history[oa.track_id].append((f, ob.track_id))
                b_to_a_history[ob.track_id].append((f, oa.track_id))
                if dist is not None:
                    lane_dists.append(dist)

                # Thuộc tính (kể cả cờ occluded)
                attr_pairs[f"{lbl}.occluded"][0].append("true" if oa.occluded else "false")
                attr_pairs[f"{lbl}.occluded"][1].append("true" if ob.occluded else "false")
                common_attrs = set(oa.attributes.keys()) & set(ob.attributes.keys())
                for aname in common_attrs:
                    attr_pairs[f"{lbl}.{aname}"][0].append(oa.attributes[aname])
                    attr_pairs[f"{lbl}.{aname}"][1].append(ob.attributes[aname])

    # Tính Precision / Recall / F1 theo lớp và tổng hợp
    per_class: Dict[str, dict] = {}
    tot_tp = tot_fp = tot_fn = 0
    for lbl, c in sorted(counts_by_label.items()):
        tp, fp, fn = c["tp"], c["fp"], c["fn"]
        tot_tp += tp
        tot_fp += fp
        tot_fn += fn
        p = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        r = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * p * r / (p + r)) if (p + r) > 0 else 0.0
        per_class[lbl] = {
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "precision": round(p, 4),
            "recall": round(r, 4),
            "f1": round(f1, 4),
        }

    micro_p = tot_tp / (tot_tp + tot_fp) if (tot_tp + tot_fp) > 0 else 0.0
    micro_r = tot_tp / (tot_tp + tot_fn) if (tot_tp + tot_fn) > 0 else 0.0
    micro_f1 = (2 * micro_p * micro_r / (micro_p + micro_r)) if (micro_p + micro_r) > 0 else 0.0
    macro_f1 = (sum(v["f1"] for v in per_class.values()) / len(per_class)) if per_class else 0.0

    # Cohen's kappa theo từng thuộc tính
    kappa_by_attr: Dict[str, dict] = {}
    kappa_vals: List[float] = []
    for key, (y1, y2) in sorted(attr_pairs.items()):
        k = cohen_kappa(y1, y2)
        if k is not None:
            kappa_by_attr[key] = {"n": len(y1), "kappa": round(k, 4)}
            # Ưu tiên tính kappa trung bình trên thuộc tính nghiệp vụ (không bị pha loãng bởi occluded toàn false)
            if not key.endswith(".occluded"):
                kappa_vals.append(k)
    if not kappa_vals and kappa_by_attr:
        kappa_vals = [v["kappa"] for v in kappa_by_attr.values()]
    mean_kappa = (sum(kappa_vals) / len(kappa_vals)) if kappa_vals else 0.0

    # Đếm ID switch
    def _count_switches(hist: Dict[int, List[Tuple[int, int]]]) -> int:
        sw = 0
        for tid, seq in hist.items():
            seq_sorted = sorted(seq, key=lambda x: x[0])
            for idx in range(1, len(seq_sorted)):
                if seq_sorted[idx][1] != seq_sorted[idx - 1][1]:
                    sw += 1
        return sw

    sw_a_to_b = _count_switches(a_to_b_history)
    sw_b_to_a = _count_switches(b_to_a_history)
    id_switches = sw_a_to_b if directed_ref_is_a else (sw_a_to_b + sw_b_to_a)

    # Đếm flicker trên cả 2 bản gán
    flickers_a = [ev for tr in ann_a.tracks.values() for ev in count_track_flickers(tr)]
    flickers_b = [ev for tr in ann_b.tracks.values() for ev in count_track_flickers(tr)]

    mean_lane_dev = (sum(lane_dists) / len(lane_dists)) if lane_dists else None
    lane_within_5px = (
        round(100.0 * sum(1 for d in lane_dists if d <= 5.0) / len(lane_dists), 1)
        if lane_dists
        else None
    )

    return {
        "frames_evaluated": len(all_frames),
        "micro_f1": round(micro_f1, 4),
        "macro_f1": round(macro_f1, 4),
        "precision": round(micro_p, 4),
        "recall": round(micro_r, 4),
        "per_class": per_class,
        "mean_lane_dev_px": round(mean_lane_dev, 2) if mean_lane_dev is not None else None,
        "lane_within_5px_pct": lane_within_5px,
        "mean_kappa": round(mean_kappa, 4),
        "kappa_by_attr": kappa_by_attr,
        "id_switches": id_switches,
        "id_switches_a_to_b": sw_a_to_b,
        "id_switches_b_to_a": sw_b_to_a,
        "flicker_a": len(flickers_a),
        "flicker_b": len(flickers_b),
        "flicker_total": len(flickers_b) if directed_ref_is_a else (len(flickers_a) + len(flickers_b)),
        "flicker_events_a": flickers_a,
        "flicker_events_b": flickers_b,
    }


def gold_f1_rubric_points(f1: float) -> float:
    """Thang điểm chất lượng nhãn Mục 8: F1 <= 0.50 -> 0đ; F1 >= 0.85 -> 13đ; ở giữa tuyến tính."""
    if f1 <= 0.50:
        return 0.0
    if f1 >= 0.85:
        return 13.0
    return round(13.0 * (f1 - 0.50) / (0.85 - 0.50), 2)


def aggregate_reports(clip_results: Dict[str, dict]) -> dict:
    """Gộp số liệu qua nhiều overlap clip thành 1 tổng hợp."""
    agg_class: Dict[str, Dict[str, int]] = defaultdict(lambda: {"tp": 0, "fp": 0, "fn": 0})
    lane_devs: List[float] = []
    kappa_lists: Dict[str, List[float]] = defaultdict(list)
    total_sw = 0
    total_fl = 0

    for res in clip_results.values():
        total_sw += res["id_switches"]
        total_fl += res["flicker_total"]
        if res["mean_lane_dev_px"] is not None:
            lane_devs.append(res["mean_lane_dev_px"])
        for lbl, c in res["per_class"].items():
            agg_class[lbl]["tp"] += c["tp"]
            agg_class[lbl]["fp"] += c["fp"]
            agg_class[lbl]["fn"] += c["fn"]
        for attr, kv in res["kappa_by_attr"].items():
            kappa_lists[attr].append(kv["kappa"])

    per_class = {}
    tot_tp = tot_fp = tot_fn = 0
    for lbl, c in sorted(agg_class.items()):
        tp, fp, fn = c["tp"], c["fp"], c["fn"]
        tot_tp += tp
        tot_fp += fp
        tot_fn += fn
        p = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        r = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * p * r / (p + r)) if (p + r) > 0 else 0.0
        per_class[lbl] = {"tp": tp, "fp": fp, "fn": fn, "precision": round(p, 4), "recall": round(r, 4), "f1": round(f1, 4)}

    micro_f1 = (2 * tot_tp / (2 * tot_tp + tot_fp + tot_fn)) if (2 * tot_tp + tot_fp + tot_fn) > 0 else 0.0
    macro_f1 = (sum(v["f1"] for v in per_class.values()) / len(per_class)) if per_class else 0.0

    kappa_by_attr = {k: round(sum(vs) / len(vs), 4) for k, vs in sorted(kappa_lists.items())}
    biz_kappas = [v for k, v in kappa_by_attr.items() if not k.endswith(".occluded")]
    mean_kappa = (sum(biz_kappas) / len(biz_kappas)) if biz_kappas else (
        sum(kappa_by_attr.values()) / len(kappa_by_attr) if kappa_by_attr else 0.0
    )

    # Tìm Top 3 chỗ đồng thuận thấp nhất (lớp F1 thấp hoặc thuộc tính kappa thấp)
    weak_spots: List[Tuple[float, str]] = []
    for lbl, c in per_class.items():
        weak_spots.append((c["f1"], f"Lớp `{lbl}`: F1 = {c['f1']:.3f} (TP={c['tp']}, FP={c['fp']}, FN={c['fn']})"))
    for attr, k in kappa_by_attr.items():
        if attr.endswith(".occluded"):
            continue
        weak_spots.append((k, f"Thuộc tính `{attr}`: Cohen's kappa = {k:.3f}"))
    weak_spots.sort(key=lambda x: x[0])

    return {
        "micro_f1": round(micro_f1, 4),
        "macro_f1": round(macro_f1, 4),
        "per_class": per_class,
        "mean_lane_dev_px": round(sum(lane_devs) / len(lane_devs), 2) if lane_devs else None,
        "mean_kappa": round(mean_kappa, 4),
        "kappa_by_attr": kappa_by_attr,
        "id_switches": total_sw,
        "flicker_total": total_fl,
        "top3_lowest": [msg for _, msg in weak_spots[:3]],
        "clips": clip_results,
    }


def render_iaa_markdown(curr: dict, version: str, prev: Optional[dict] = None, gold_summary: Optional[dict] = None) -> str:
    def _fmt(v, suffix=""):
        return "—" if v is None else f"{v}{suffix}"

    lines = [
        f"# Báo cáo Đồng thuận IAA ({'v0 → ' + version if prev else version})",
        "",
        "## 1. Bảng tổng hợp chỉ số",
        "",
    ]
    if prev:
        if prev["mean_lane_dev_px"] is None or curr["mean_lane_dev_px"] is None:
            lane_delta_str = "—"
        else:
            lane_delta_str = f"{curr['mean_lane_dev_px'] - prev['mean_lane_dev_px']:+.2f} px"
        lines.extend([
            "| Chỉ số | v0 | " + version + " | Thay đổi (Δ) | Ngưỡng mục tiêu |",
            "| --- | ---: | ---: | ---: | --- |",
            f"| F1 tổng (micro) | {prev['micro_f1']:.3f} | {curr['micro_f1']:.3f} | {curr['micro_f1'] - prev['micro_f1']:+.3f} | Gần 1.0 |",
            f"| F1 trung bình (macro) | {prev['macro_f1']:.3f} | {curr['macro_f1']:.3f} | {curr['macro_f1'] - prev['macro_f1']:+.3f} | Gần 1.0 |",
            f"| Độ lệch đường vạch (px) | {_fmt(prev['mean_lane_dev_px'], ' px')} | {_fmt(curr['mean_lane_dev_px'], ' px')} | {lane_delta_str} | ≤ 5.0 px |",
            f"| Cohen's kappa trung bình | {prev['mean_kappa']:.3f} | {curr['mean_kappa']:.3f} | {curr['mean_kappa'] - prev['mean_kappa']:+.3f} | ≥ 0.80 (< 0.60 sửa quy tắc) |",
            f"| ID switch (tổng) | {prev['id_switches']} | {curr['id_switches']} | {curr['id_switches'] - prev['id_switches']:+d} | Càng thấp càng tốt |",
            f"| Flicker (tổng) | {prev['flicker_total']} | {curr['flicker_total']} | {curr['flicker_total'] - prev['flicker_total']:+d} | Càng thấp càng tốt |",
        ])
    else:
        lines.extend([
            "| Chỉ số | " + version + " | Ngưỡng mục tiêu |",
            "| --- | ---: | --- |",
            f"| F1 tổng (micro) | {curr['micro_f1']:.3f} | Gần 1.0 |",
            f"| F1 trung bình (macro) | {curr['macro_f1']:.3f} | Gần 1.0 |",
            f"| Độ lệch đường vạch (px) | {_fmt(curr['mean_lane_dev_px'], ' px')} | ≤ 5.0 px |",
            f"| Cohen's kappa trung bình | {curr['mean_kappa']:.3f} | ≥ 0.80 (< 0.60 sửa quy tắc) |",
            f"| ID switch (tổng) | {curr['id_switches']} | Càng thấp càng tốt |",
            f"| Flicker (tổng) | {curr['flicker_total']} | Càng thấp càng tốt |",
        ])

    lines.extend([
        "",
        f"## 2. Chi tiết F1 theo lớp ({version})",
        "",
        "| Lớp | TP | FP | FN | Precision | Recall | F1 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for lbl, c in curr["per_class"].items():
        lines.append(
            f"| `{lbl}` | {c['tp']} | {c['fp']} | {c['fn']} | {c['precision']:.3f} | {c['recall']:.3f} | **{c['f1']:.3f}** |"
        )

    lines.extend([
        "",
        f"## 3. Cohen's kappa theo thuộc tính ({version})",
        "",
        "| Thuộc tính | Cohen's kappa | Nhận xét |",
        "| --- | ---: | --- |",
    ])
    for attr, k in curr["kappa_by_attr"].items():
        note = "Tốt (≥0.8)" if k >= 0.8 else ("Trung bình (0.6–0.8)" if k >= 0.6 else "Thấp (<0.6) — cần sửa guideline")
        lines.append(f"| `{attr}` | {k:.3f} | {note} |")

    lines.extend(["", f"## 4. Ba chỗ đồng thuận thấp nhất ({version})", ""])
    for idx, item in enumerate(curr["top3_lowest"], 1):
        lines.append(f"{idx}. {item}")

    if gold_summary:
        pts = gold_f1_rubric_points(gold_summary["micro_f1"])
        lines.extend([
            "",
            "## 5. So sánh với Team-Gold (Rubric Chất lượng nhãn)",
            "",
            f"- **F1 so với team-gold (micro):** `{gold_summary['micro_f1']:.3f}` → quy đổi thang 13 điểm: **{pts:.2f} / 13.0**",
            f"- **Độ lệch đường vạch so với team-gold:** `{_fmt(gold_summary['mean_lane_dev_px'], ' px')}`",
            f"- **ID switch so với team-gold:** `{gold_summary['id_switches']}`",
        ])

    lines.append("")
    return "\n".join(lines)


def _parse_spec(spec: str, expected_parts: int) -> List[str]:
    """Tách chuỗi 'c01:path1:path2' an toàn cả trên Windows (có dấu ':' sau ổ đĩa C:)."""
    # Tách clip_id đầu tiên rồi xử lý phần còn lại
    first_colon = spec.find(":")
    if first_colon == -1:
        raise ValueError(f"Định dạng sai: '{spec}'")
    clip_id = spec[:first_colon]
    rest = spec[first_colon + 1 :]
    if expected_parts == 2:
        return [clip_id, rest]
    # Với expected_parts == 3, dùng dấu '|' hoặc tách theo '.xml:' / '.zip:'
    if "|" in rest:
        p1, p2 = rest.split("|", 1)
        return [clip_id, p1, p2]
    for ext in (".xml:", ".zip:"):
        pos = rest.lower().find(ext)
        if pos != -1:
            split_at = pos + len(ext) - 1
            return [clip_id, rest[:split_at], rest[split_at + 1 :]]
    parts = rest.split(":")
    if len(parts) == 2:
        return [clip_id, parts[0], parts[1]]
    raise ValueError(f"Không tách được 2 đường dẫn từ '{spec}'. Dùng định dạng 'c01:file1.xml|file2.xml'.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Task 4 & 6: Đo đồng thuận IAA (F1, lane px, kappa, ID switch, flicker).")
    parser.add_argument(
        "--pairs",
        nargs="+",
        required=True,
        help="Danh sách cặp so sánh 'clip_id:ann1.xml:ann2.xml' (hoặc dùng '|' thay ':')",
    )
    parser.add_argument(
        "--gold",
        nargs="*",
        default=[],
        help="Danh sách team-gold 'clip_id:gold.xml' để chấm điểm chất lượng nhãn",
    )
    parser.add_argument("--version", type=str, default="v0", help="Nhãn phiên bản (v0 hoặc v1)")
    parser.add_argument("--prev-json", type=Path, default=None, help="File JSON v0 để so sánh v0 -> v1")
    parser.add_argument("--frame-step", type=int, default=1, help="Bước nhảy frame (1=đủ 20 frame, 4=lấy mẫu 5 frame)")
    parser.add_argument("--out", type=Path, default=Path("iaa_report.md"))
    parser.add_argument("--out-json", type=Path, default=None)
    args = parser.parse_args()

    clip_results: Dict[str, dict] = {}
    ann_by_clip: Dict[str, List[Path]] = defaultdict(list)

    for idx, spec in enumerate(args.pairs):
        clip_id, p1_s, p2_s = _parse_spec(spec, 3)
        p1, p2 = Path(p1_s), Path(p2_s)
        ann_by_clip[clip_id].extend([p1, p2])
        key = clip_id if clip_id not in clip_results else f"{clip_id}_pair{idx + 1}"
        clip_results[key] = compute_pair_iaa(
            load_cvat_video_xml(p1),
            load_cvat_video_xml(p2),
            frame_step=args.frame_step,
        )

    summary = aggregate_reports(clip_results)

    gold_summary = None
    if args.gold:
        gold_clip_results = {}
        for spec in args.gold:
            clip_id, gp_s = _parse_spec(spec, 2)
            gold_ann = load_cvat_video_xml(Path(gp_s))
            unique_anns = list(dict.fromkeys(ann_by_clip.get(clip_id, [])))
            for ai, ap in enumerate(unique_anns):
                gold_clip_results[f"{clip_id}_ann{ai + 1}"] = compute_pair_iaa(
                    gold_ann,
                    load_cvat_video_xml(ap),
                    frame_step=args.frame_step,
                    directed_ref_is_a=True,
                )
        if gold_clip_results:
            gold_summary = aggregate_reports(gold_clip_results)
            summary["gold_eval"] = gold_summary

    prev = None
    if args.prev_json and args.prev_json.exists():
        prev = json.loads(args.prev_json.read_text(encoding="utf-8"))

    md = render_iaa_markdown(summary, version=args.version, prev=prev, gold_summary=gold_summary)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(md, encoding="utf-8")

    out_json = args.out_json or (Path("code") / f"iaa_{args.version}.json")
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"[OK] Đã xuất báo cáo IAA ({args.version}): {args.out} & {out_json}")
    print(
        f"     micro_F1={summary['micro_f1']:.3f} | macro_F1={summary['macro_f1']:.3f} "
        f"| lane_dev={summary['mean_lane_dev_px']}px | kappa={summary['mean_kappa']:.3f} "
        f"| ID_sw={summary['id_switches']} | flicker={summary['flicker_total']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
