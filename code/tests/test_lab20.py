"""Unit tests bằng ví dụ tính tay nhỏ (Mục 11) + smoke test end-to-end với ffmpeg.

Chạy từ thư mục gốc workspace Day 20:
  python -m unittest discover -s code/tests -v
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from sklearn.metrics import cohen_kappa_score

CODE_DIR = Path(__file__).resolve().parents[1]
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from check_data_spec import check_data_spec
from cvat_video_parser import (
    ShapeObservation,
    Track,
    VideoAnnotation,
    box_iou,
    load_cvat_video_xml,
    polygon_iou,
    polyline_mean_distance,
    write_cvat_video_xml,
)
from eval_prelabel import evaluate_prelabel
from extract_and_sheet import (
    blur_privacy_regions,
    build_clip_contact_sheet,
    build_master_contact_sheet,
    extract_clip_frames,
)
from iaa_metrics import cohen_kappa, compute_pair_iaa, count_track_flickers, gold_f1_rubric_points
from qc_and_decision import decide_release_status, scan_video_qc


def _box_obs(frame: int, tid: int, label: str, bbox, attrs=None, occluded=False) -> ShapeObservation:
    return ShapeObservation(
        frame=frame,
        track_id=tid,
        label=label,
        shape_type="box",
        bbox=bbox,
        occluded=occluded,
        attributes=attrs or {},
    )


def _poly_obs(frame: int, tid: int, label: str, shape_type: str, pts, attrs=None) -> ShapeObservation:
    return ShapeObservation(
        frame=frame,
        track_id=tid,
        label=label,
        shape_type=shape_type,
        points=pts,
        attributes=attrs or {},
    )


class TestHandCalculatedMetrics(unittest.TestCase):
    def test_geometry_hand_values(self):
        # Box IoU: (0,0,10,10) vs (5,0,15,10) -> inter=50, union=150 -> 1/3
        self.assertAlmostEqual(box_iou((0, 0, 10, 10), (5, 0, 15, 10)), 1.0 / 3.0, places=6)

        # Polygon IoU: hai hình vuông 100x100 giao nhau 50x100 -> ~1/3
        sq1 = [(0, 0), (100, 0), (100, 100), (0, 100)]
        sq2 = [(50, 0), (150, 0), (150, 100), (50, 100)]
        self.assertAlmostEqual(polygon_iou(sq1, sq2), 1.0 / 3.0, places=2)

        # Polyline: hai đoạn song song cách nhau đúng 4 px -> mean distance = 4.0 px
        l1 = [(100, 700), (100, 300)]
        l2 = [(104, 700), (104, 300)]
        self.assertAlmostEqual(polyline_mean_distance(l1, l2), 4.0, places=3)

    def test_cohen_kappa_matches_hand_and_sklearn(self):
        y1 = ["red", "red", "green", "green", "yellow"]
        y2 = ["red", "green", "green", "green", "yellow"]
        # Tính tay: po=0.80, pe=0.36 -> kappa = 0.44 / 0.64 = 0.6875
        k = cohen_kappa(y1, y2)
        self.assertAlmostEqual(k, 0.6875, places=6)
        self.assertAlmostEqual(k, float(cohen_kappa_score(y1, y2)), places=6)

        # Trường hợp 100% giống nhau trên cùng 1 nhãn (không bị NaN)
        self.assertEqual(cohen_kappa(["red", "red", "red"], ["red", "red", "red"]), 1.0)

    def test_flicker_counting_exit_ticket_cases(self):
        def make_light(colors):
            obs = {
                f: _box_obs(f, 1, "traffic_light", (10, 10, 30, 50), {"color": c, "type": "vehicle"})
                for f, c in enumerate(colors)
            }
            return Track(track_id=1, label="traffic_light", shape_type="box", observations=obs)

        # Đổi thật: đỏ -> xanh (0 flicker)
        self.assertEqual(len(count_track_flickers(make_light(["red", "red", "green", "green"]))), 0)
        # Đổi thật theo chu kỳ: xanh -> vàng -> đỏ (0 flicker)
        self.assertEqual(len(count_track_flickers(make_light(["green", "green", "yellow", "red"]))), 0)
        # Flicker: đỏ -> xanh -> đỏ (1 flicker)
        self.assertEqual(len(count_track_flickers(make_light(["red", "green", "red", "red"]))), 1)
        # Flicker kép: đỏ -> xanh -> đỏ -> xanh (2 flicker)
        self.assertEqual(len(count_track_flickers(make_light(["red", "green", "red", "green"]))), 2)

        # Thuộc tính tĩnh đổi vô lý trên biển báo (1 flicker)
        sign_tr = Track(
            track_id=2,
            label="traffic_sign",
            shape_type="box",
            observations={
                0: _box_obs(0, 2, "traffic_sign", (50, 50, 80, 80), {"group": "prohibitory"}),
                1: _box_obs(1, 2, "traffic_sign", (50, 50, 80, 80), {"group": "warning"}),
            },
        )
        self.assertEqual(len(count_track_flickers(sign_tr)), 1)

    def test_iaa_f1_id_switch_and_gold_points(self):
        # Frame 0..3: A giữ 1 track đèn id=1; B tách thành id=10 (f0..1) và id=11 (f2..3) -> 1 ID switch
        # Ngoài ra tại frame 0: A có thêm 1 biển (FN=1), B có thêm 1 biển chỗ khác (FP=1)
        # Tổng cộng: TP=4 (đèn ở 4 frame), FP=1, FN=1 -> P=4/5=0.8, R=4/5=0.8, F1=0.8
        a_tracks = {
            1: Track(1, "traffic_light", "box", {
                f: _box_obs(f, 1, "traffic_light", (100, 100, 140, 180), {"color": "red"}) for f in range(4)
            }),
            2: Track(2, "traffic_sign", "box", {
                0: _box_obs(0, 2, "traffic_sign", (200, 100, 240, 140), {"group": "prohibitory"})
            }),
        }
        b_tracks = {
            10: Track(10, "traffic_light", "box", {
                f: _box_obs(f, 10, "traffic_light", (102, 100, 142, 180), {"color": "red"}) for f in (0, 1)
            }),
            11: Track(11, "traffic_light", "box", {
                f: _box_obs(f, 11, "traffic_light", (102, 100, 142, 180), {"color": "red"}) for f in (2, 3)
            }),
            20: Track(20, "traffic_sign", "box", {
                0: _box_obs(0, 20, "traffic_sign", (500, 100, 540, 140), {"group": "warning"})
            }),
        }
        res = compute_pair_iaa(
            VideoAnnotation("a", 4, 1280, 720, a_tracks),
            VideoAnnotation("b", 4, 1280, 720, b_tracks),
        )
        self.assertAlmostEqual(res["micro_f1"], 0.8, places=4)
        self.assertEqual(res["id_switches"], 1)
        self.assertEqual(res["flicker_total"], 0)

        # Kiểm tra thang điểm F1 so với team-gold (Rubric Mục 8)
        self.assertEqual(gold_f1_rubric_points(0.50), 0.0)
        self.assertEqual(gold_f1_rubric_points(0.85), 13.0)
        self.assertAlmostEqual(gold_f1_rubric_points(0.675), 6.5, places=2)

    def test_cvat_xml_roundtrip_and_outside_ignored(self):
        ann = VideoAnnotation(
            task_name="c01",
            num_frames=5,
            width=1280,
            height=720,
            tracks={
                0: Track(0, "lane", "polyline", {
                    0: _poly_obs(0, 0, "lane", "polyline", [(400, 700), (500, 400)], {"position": "L1", "style": "solid"}),
                    1: _poly_obs(1, 0, "lane", "polyline", [(402, 700), (502, 400)], {"position": "L1", "style": "solid"}),
                }),
            },
        )
        with tempfile.TemporaryDirectory() as tmp:
            xml_p = Path(tmp) / "sample.xml"
            write_cvat_video_xml(ann, xml_p)
            # Đảm bảo file có ghi outside="1" tại frame 2 và khi đọc lại sẽ bỏ qua frame 2
            raw_xml = xml_p.read_text(encoding="utf-8")
            self.assertIn('outside="1"', raw_xml)
            loaded = load_cvat_video_xml(xml_p)
            self.assertEqual(loaded.tracks[0].sorted_frames(), [0, 1])
            self.assertEqual(loaded.tracks[0].observations[0].attributes["position"], "L1")

    def test_prelabel_evaluator(self):
        # Pre-label có 4 track:
        #  #1: giống hệt edited #100 -> accept
        #  #2: trùng đèn edited #200 nhưng sai màu -> edit
        #  #3: nhãn thừa không có trong edited -> delete
        #  #4: mảnh vỡ thứ hai của đèn edited #200 (frame 1) -> edit + 1 ID switch trước khi sửa
        # Edited có thêm #300 (lane) -> missed = 1
        pre = VideoAnnotation("c03", 2, 1280, 720, {
            1: Track(1, "traffic_light", "box", {0: _box_obs(0, 1, "traffic_light", (10, 10, 40, 60), {"color": "green"})}),
            2: Track(2, "traffic_light", "box", {0: _box_obs(0, 2, "traffic_light", (200, 10, 240, 60), {"color": "unknown"})}),
            3: Track(3, "traffic_sign", "box", {0: _box_obs(0, 3, "traffic_sign", (900, 10, 940, 50), {"group": "prohibitory"})}),
            4: Track(4, "traffic_light", "box", {1: _box_obs(1, 4, "traffic_light", (200, 10, 240, 60), {"color": "red"})}),
        })
        edited = VideoAnnotation("c03", 2, 1280, 720, {
            100: Track(100, "traffic_light", "box", {0: _box_obs(0, 100, "traffic_light", (10, 10, 40, 60), {"color": "green"})}),
            200: Track(200, "traffic_light", "box", {
                0: _box_obs(0, 200, "traffic_light", (200, 10, 240, 60), {"color": "red"}),
                1: _box_obs(1, 200, "traffic_light", (200, 10, 240, 60), {"color": "red"}),
            }),
            300: Track(300, "lane", "polyline", {0: _poly_obs(0, 300, "lane", "polyline", [(300, 700), (450, 400)], {"position": "L1"})}),
        })
        res = evaluate_prelabel(pre, edited, top_tracks=10)
        self.assertEqual(res["accept"], 1)
        self.assertEqual(res["edit"], 2)
        self.assertEqual(res["delete"], 1)
        self.assertEqual(res["missed"], 1)
        self.assertEqual(res["id_switches_before_edit"], 1)

    def test_video_qc_scanner_and_decision_rules(self):
        ann = VideoAnnotation("c01", 4, 1280, 720, {
            # QCV-22 (flicker) + QCV-23 (nhảy 30px) + QCV-24 (hở frame 2)
            1: Track(1, "traffic_light", "box", {
                0: _box_obs(0, 1, "traffic_light", (100, 100, 130, 150), {"color": "red"}),
                1: _box_obs(1, 1, "traffic_light", (135, 100, 165, 150), {"color": "green"}),
                3: _box_obs(3, 1, "traffic_light", (135, 100, 165, 150), {"color": "red"}),
            }),
            # QC1-04 (lane vẽ ngược chiều từ y=300 xuống y=700)
            2: Track(2, "lane", "polyline", {
                0: _poly_obs(0, 2, "lane", "polyline", [(500, 300), (400, 700)], {"position": "L1"}),
            }),
        })
        codes = {f["qc_code"] for f in scan_video_qc(ann, "c01")}
        self.assertTrue({"QCV-22", "QCV-23", "QCV-24", "QC1-04"}.issubset(codes))

        # Kiểm 5 nhánh luật quyết định Release / Hold / Rework
        self.assertEqual(decide_release_status(59, [], 0, 0)[0], "Hold")
        self.assertEqual(decide_release_status(60, [{"qc_code": "QCD-25", "sub_reason": "missing_info"}], 0, 0)[0], "Hold")
        self.assertEqual(decide_release_status(60, [{"qc_code": "QCD-25", "sub_reason": "forbidden_source"}], 0, 0)[0], "Rework")
        self.assertEqual(decide_release_status(60, [{"qc_code": "QC1-02", "sub_reason": "other"}], 0, 0)[0], "Rework")
        self.assertEqual(decide_release_status(60, [], 4, 0)[0], "Rework")   # 6.7% > 5%
        self.assertEqual(decide_release_status(60, [], 3, 1)[0], "Hold")     # 5.0% ok nhưng còn 1 ca chờ coach
        self.assertEqual(decide_release_status(60, [], 3, 0)[0], "Release")  # 5.0% <= 5%, 0 nặng, 0 chờ coach


class TestEndToEndFfmpegSmoke(unittest.TestCase):
    def test_extract_contact_sheet_blur_and_spec(self):
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            self.skipTest("ffmpeg không có trong PATH")

        with tempfile.TemporaryDirectory() as tmp_s:
            tmp = Path(tmp_s)
            raw_dir = tmp / "raw"
            frames_dir = tmp / "frames"
            raw_dir.mkdir()
            vid = raw_dir / "v01.mp4"

            # Tạo video thử 5 giây 1280x720 có hình ảnh động (không trùng frame SHA-256)
            subprocess.run(
                [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi",
                 "-i", "testsrc2=size=1280x720:rate=10", "-t", "5", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(vid)],
                check=True,
            )

            extracted = extract_clip_frames(vid, frames_dir / "c01", team="teamA", clip_id="c01", start_time="00:00:00")
            self.assertEqual(len(extracted), 20)

            clip_sheet = build_clip_contact_sheet(extracted, frames_dir / "c01_contact_sheet.jpg", title="c01 test")
            self.assertTrue(clip_sheet.exists())

            master = build_master_contact_sheet([({"clip_id": "c01", "scene": "giao_lo_co_den", "conditions": "day", "overlap": "yes", "source_type": "tu_quay"}, extracted)], tmp / "contact_sheet.jpg")
            self.assertTrue(master.exists())

            blurred = blur_privacy_regions(extracted[0], tmp / "blur.jpg", [(100, 100, 300, 200)], mask_corner="bottom-left")
            self.assertTrue(blurred.exists())

            # Kiểm tra check_data_spec trên 1 clip vừa cắt (không bị lỗi QCD-27 về số frame, width, tên, trùng)
            src_csv = tmp / "sources.csv"
            src_csv.write_text(
                "clip_id,video_file,source_type,url_or_owner,licence_or_consent,recorded_date,location,start_time,scene,conditions,overlap,note\n"
                "c01,v01.mp4,tu_quay,TV1,nhóm tự quay (không lái xe),2026-12-04,Hà Nội,00:00:00,giao_lo_co_den,day/clear,yes,test\n",
                encoding="utf-8",
            )
            res = check_data_spec(src_csv, frames_dir, team="teamA")
            c01_findings = [f for f in res["findings"] if f["clip_id"] == "c01"]
            self.assertEqual(c01_findings, [], f"Không mong đợi lỗi cho c01: {c01_findings}")


if __name__ == "__main__":
    unittest.main()
