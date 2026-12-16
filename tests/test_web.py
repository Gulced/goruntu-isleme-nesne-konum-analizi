import json
import math
import threading
import urllib.error
import urllib.request
from pathlib import Path

import cv2
import numpy as np
import pytest

from src import web

ROOT = Path(__file__).resolve().parent.parent


def encode(image):
    return cv2.imencode(".png", image)[1].tobytes()


def test_frame_analysis_finds_objects_and_warns():
    image = np.full((540, 960, 3), 243, dtype=np.uint8)
    for x, y in ((200, 200), (290, 200), (700, 400)):
        cv2.circle(image, (x, y), 40, (60, 60, 60), -1)
    result = web.analyze_frame(encode(image), 120)
    assert len(result["centers"]) == 3
    assert result["distance"] == pytest.approx(90, abs=1.5)
    assert result["status"] == "Kritik Yakınlık"


def test_empty_frame_and_bad_data():
    assert web.analyze_frame(encode(np.full((100, 100, 3), 243, np.uint8)), 120)["centers"] == []
    with pytest.raises(ValueError):
        web.analyze_frame(b"bozuk", 120)


def test_points_trace_and_race():
    points = [[0, 0], [10, 0], [50, 50], [3, 40], [20, 20]]
    result = web.analyze_points({"points": points})
    assert result["hulls_match"] and {m["distance"] for m in result["methods"]} == {10.0}
    for algorithm in ("cift", "sinir", "graham"):
        assert web.trace_algorithm({"points": points, "algorithm": algorithm})["events"]
    assert web.race({"n": 300})["same"]
    with pytest.raises(ValueError):
        web.analyze_points({"points": [[1, 1]]})
    with pytest.raises(ValueError):
        web.analyze_points({"points": [[1, 1], [float("nan"), 2]]})


def test_video_detection_matches_known_positions():
    video = ROOT / "web" / "video" / "bant.mp4"
    if not video.is_file():
        pytest.skip("Video üretilmemiş: python -m src.generate_video")
    truth = json.loads((ROOT / "data" / "video_gercek_konumlar.json").read_text())["kareler"]
    capture = cv2.VideoCapture(str(video))
    for index in range(0, len(truth), 45):
        capture.set(cv2.CAP_PROP_POS_FRAMES, index)
        ok, frame = capture.read()
        assert ok
        found = web.analyze_frame(encode(frame), 120)["centers"]
        for expected in truth[index]:
            assert min(math.dist(expected, point) for point in found) < 3, (index, expected)
    capture.release()


def test_server_serves_page_and_rejects_foreign_origin():
    server = web.ThreadingHTTPServer(("127.0.0.1", 0), web.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    body = json.dumps({"points": [[0, 0], [1, 1]]}).encode()
    try:
        assert urllib.request.urlopen(base + "/").status == 200
        assert urllib.request.urlopen(urllib.request.Request(base + "/api/points", data=body)).status == 200
        for path, headers in (("/api/points", {"Origin": "http://ornek.invalid"}),):
            with pytest.raises(urllib.error.HTTPError) as error:
                urllib.request.urlopen(urllib.request.Request(base + path, data=body, headers=headers))
            assert error.value.code == 403
        with pytest.raises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(base + "/../requirements.txt")
        assert error.value.code == 404
    finally:
        server.shutdown()
        server.server_close()
