"""Yerel web arayüzü: python -m src.web

Sunucu yalnızca bu bilgisayardan (127.0.0.1) erişilebilir ve internet gerektirmez.
Bütün hesaplar src/ altındaki algoritmalarla Python tarafında yapılır.
"""

import argparse
import json
import math
import random
import time
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Timer
from urllib.parse import parse_qs, urlparse

import cv2
import numpy as np

from .closest_pair_approximate import closest_pair_approximate
from .closest_pair_brute_force import closest_pair_brute_force
from .closest_pair_divide_conquer import closest_pair_divide_conquer
from .convex_hull import convex_hull
from .convex_hull_divide_conquer import convex_hull_divide_conquer
from .image_processing import detect_object_centers
from .placement_analysis import distribution_percentage, polygon_area, proximity_status, validate_threshold

WEB = Path(__file__).resolve().parent.parent / "web"
FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/video/bant.mp4": ("video/bant.mp4", "video/mp4"),
}
MAX_BODY = 20 * 1024 * 1024
MAX_POINTS = 5000
MAX_TRACE_POINTS = 200


def milliseconds(function, *args):
    start = time.perf_counter()
    result = function(*args)
    return result, (time.perf_counter() - start) * 1000


def analyze_frame(data: bytes, threshold: float) -> dict:
    """Tek bir video karesini veya fotoğrafı analiz et."""
    image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR) if data else None
    if image is None:
        raise ValueError("Görüntü okunamadı.")
    threshold = validate_threshold(threshold)
    height, width = image.shape[:2]
    # Boş bantta Otsu eşiklemesi gürültüyü nesne sanmasın.
    if int(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY).min()) > 180:
        centers = []
    else:
        min_area = max(50.0, 0.0006 * width * height)
        centers = detect_object_centers(image, min_area=min_area, exclude_border=True)
    response = {"width": width, "height": height, "centers": centers, "pair": None, "distance": None,
                "hull": [], "status": "Normal", "area_percentage": 0.0, "algorithm_ms": 0.0}
    if len(centers) >= 2:
        (pair, distance), pair_ms = milliseconds(closest_pair_divide_conquer, centers)
        hull, hull_ms = milliseconds(convex_hull_divide_conquer, centers)
        response.update(pair=pair, distance=distance, hull=hull, status=proximity_status(distance, threshold),
                        area_percentage=distribution_percentage(polygon_area(hull), width, height),
                        algorithm_ms=pair_ms + hull_ms)
    return response


def read_points(payload: dict, limit: int) -> list[tuple[float, float]]:
    raw = payload.get("points")
    if not isinstance(raw, list) or not 2 <= len(raw) <= limit:
        raise ValueError(f"2 ile {limit} arasında nokta gerekli.")
    points = [(float(x), float(y)) for x, y in raw]
    if not all(math.isfinite(v) for point in points for v in point):
        raise ValueError("Koordinatlar sonlu sayılar olmalıdır.")
    return points


def analyze_points(payload: dict) -> dict:
    points = read_points(payload, MAX_POINTS)
    methods = []
    for name, function in (("Brute Force", closest_pair_brute_force),
                           ("Böl ve Yönet", closest_pair_divide_conquer),
                           ("Yaklaşık (Z-sırası)", closest_pair_approximate)):
        (pair, distance), elapsed = milliseconds(function, points)
        methods.append({"name": name, "pair": pair, "distance": distance, "ms": elapsed})
    graham, graham_ms = milliseconds(convex_hull, points)
    hull, hull_ms = milliseconds(convex_hull_divide_conquer, points)
    return {"methods": methods, "hull": hull, "graham_ms": graham_ms, "hull_dc_ms": hull_ms,
            "hulls_match": graham == hull}


def trace_algorithm(payload: dict) -> dict:
    points = read_points(payload, MAX_TRACE_POINTS)
    functions = {"cift": closest_pair_divide_conquer, "sinir": convex_hull_divide_conquer, "graham": convex_hull}
    function = functions.get(payload.get("algorithm"))
    if function is None:
        raise ValueError("Bilinmeyen algoritma.")
    events: list = []
    result = function(points, events)
    return {"events": events, "result": result}


def race(payload: dict) -> dict:
    n = int(payload.get("n", 0))
    if not 100 <= n <= 8000:
        raise ValueError("Nokta sayısı 100 ile 8000 arasında olmalıdır.")
    rng = random.Random(int(payload.get("seed", 317)))
    points = [(rng.randrange(1000000), rng.randrange(1000000)) for _ in range(n)]
    (_, brute), brute_ms = milliseconds(closest_pair_brute_force, points)
    (_, divide), divide_ms = milliseconds(closest_pair_divide_conquer, points)
    events: list = []
    closest_pair_divide_conquer(points, events)
    return {"n": n, "brute_ms": brute_ms, "divide_ms": divide_ms, "same": brute == divide,
            "brute_count": n * (n - 1) // 2,
            "divide_count": sum(e["tip"] == "karsilastir" for e in events),
            "points": [(x / 1000000, y / 1000000) for x, y in points[:1500]]}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):  # Her video karesi için terminali doldurma.
        pass

    def reply(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def json(self, status: int, data: dict) -> None:
        self.reply(status, json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def local_request(self) -> bool:
        """Başka web sitelerinin yerel sunucuyu kullanmasını engelle."""
        hosts = {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in hosts and (origin is None or urlparse(origin).netloc in hosts)

    def do_GET(self):
        entry = FILES.get(urlparse(self.path).path)
        if not self.local_request() or entry is None or not (WEB / entry[0]).is_file():
            self.json(HTTPStatus.NOT_FOUND, {"error": "Bulunamadı"})
            return
        self.reply(HTTPStatus.OK, (WEB / entry[0]).read_bytes(), entry[1])

    def do_POST(self):
        url = urlparse(self.path)
        try:
            if not self.local_request():
                self.json(HTTPStatus.FORBIDDEN, {"error": "İzin yok"})
                return
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= MAX_BODY:
                raise ValueError("Geçersiz istek boyutu.")
            body = self.rfile.read(length)
            if url.path == "/api/frame":
                threshold = float(parse_qs(url.query).get("threshold", ["120"])[0])
                self.json(HTTPStatus.OK, analyze_frame(body, threshold))
                return
            handlers = {"/api/points": analyze_points, "/api/trace": trace_algorithm, "/api/race": race}
            if url.path not in handlers:
                self.json(HTTPStatus.NOT_FOUND, {"error": "Bulunamadı"})
                return
            self.json(HTTPStatus.OK, handlers[url.path](json.loads(body)))
        except (ValueError, TypeError, KeyError, AttributeError) as exc:
            self.json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})


def main() -> None:
    parser = argparse.ArgumentParser(description="Canlı Tezgâh web arayüzü")
    parser.add_argument("--port", type=int, default=8317)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    address = f"http://127.0.0.1:{args.port}"
    print(f"Canlı Tezgâh çalışıyor: {address}  (kapatmak için Ctrl+C)", flush=True)
    if not args.no_browser:
        Timer(0.5, webbrowser.open, (address,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()


if __name__ == "__main__":
    main()
