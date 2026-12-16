"""Üretim bandı simülasyon videosunu üret: python -m src.generate_video

Görüntü gerçek bir fabrika kaydı değildir. Parçaların gerçek merkez koordinatları
bilindiği için nesne tespitinin doğruluğu da bu veriyle ölçülebilir.
"""

import json
import math
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
VIDEO = ROOT / "web" / "video" / "bant.mp4"
TRUTH = ROOT / "data" / "video_gercek_konumlar.json"
WIDTH, HEIGHT, FPS = 960, 540, 30
LOOP_SECONDS, SPEED = 20, 80.0
TRACK = SPEED * LOOP_SECONDS  # Döngünün kesintisiz olması için toplam yol.

# (tür, başlangıç x, y, yarıçap, dikey kayma, kaymanın en büyük olduğu x)
PARTS = [
    ("somun", 0, 130, 40, 0, 0),
    ("pul", 130, 410, 38, 0, 0),
    ("disli", 260, 270, 44, 0, 0),
    ("kare", 430, 130, 34, 42, 480),
    ("pul", 440, 270, 38, -0, 0),
    ("somun", 640, 410, 40, 0, 0),
    ("disli", 790, 140, 42, 0, 0),
    ("pul", 900, 300, 34, 46, 560),
    ("somun", 910, 440, 38, -0, 0),
    ("kare", 1090, 200, 34, 0, 0),
    ("disli", 1240, 390, 42, -44, 430),
    ("somun", 1250, 250, 38, 0, 0),
    ("pul", 1420, 120, 36, 0, 0),
    ("disli", 1450, 420, 40, 0, 0),
]


def position(part, t):
    """t anındaki merkez: bantla sağa gider, bazı parçalar yanal kayar."""
    _, x0, y0, _, drift, peak = part
    x = (x0 + SPEED * t) % TRACK - 120
    y = y0 + drift * math.exp(-((x - peak) / 170.0) ** 2)
    return x, y


def outline(kind, radius, angle):
    if kind == "somun":
        steps = [(radius, i * math.tau / 6) for i in range(6)]
    elif kind == "kare":
        steps = [(radius * 1.12, math.pi / 4 + i * math.tau / 4) for i in range(4)]
    elif kind == "disli":
        steps = []
        for i in range(10):
            base = i * math.tau / 10
            steps += [(radius, base), (radius, base + 0.26), (radius * 0.76, base + 0.34), (radius * 0.76, base + 0.55)]
    else:
        steps = [(radius, i * math.tau / 48) for i in range(48)]
    return np.array([(r * math.cos(a + angle), r * math.sin(a + angle)) for r, a in steps])


def sprite(kind, radius):
    """Metal görünümlü parça dokusu ve maskesi (2 kat çözünürlükte çizilip küçültülür)."""
    scale, size = 2, int(radius * 3)
    big = size * scale
    mask = np.zeros((big, big), np.uint8)
    center = np.array([big / 2, big / 2])
    points = (outline(kind, radius * scale, 0.2) + center).astype(np.int32)
    cv2.fillPoly(mask, [points], 255, cv2.LINE_AA)
    yy, xx = np.mgrid[0:big, 0:big].astype(np.float32)
    light = np.clip(1 - np.hypot(xx - big * 0.36, yy - big * 0.34) / (big * 0.55), 0, 1)
    brushed = 6 * np.sin((xx + yy) * 0.55)
    tone = 52 + 95 * light ** 2 + brushed
    color = np.dstack((tone * 1.08, tone * 1.0, tone * 0.94)).clip(0, 255).astype(np.uint8)
    cv2.polylines(color, [points], True, (38, 36, 34), 4, cv2.LINE_AA)
    hole = int(radius * scale * (0.42 if kind == "pul" else 0.3))
    middle = (big // 2, big // 2)
    cv2.circle(color, middle, int(hole * 1.3), (60, 56, 52), -1, cv2.LINE_AA)
    cv2.circle(mask, middle, hole, 0, -1, cv2.LINE_AA)
    color = cv2.resize(color, (size, size), interpolation=cv2.INTER_AREA)
    mask = cv2.resize(mask, (size, size), interpolation=cv2.INTER_AREA)
    return color, mask.astype(np.float32) / 255


def paste(frame, color, mask, x, y):
    """Parçayı yumuşak gölgesiyle birlikte kareye yerleştir (kenarda kırparak)."""
    size = mask.shape[0]
    for dx, dy, layer, alpha in ((7, 9, None, 0.13), (0, 0, color, 1.0)):
        left, top = int(round(x - size / 2)) + dx, int(round(y - size / 2)) + dy
        x0, y0 = max(left, 0), max(top, 0)
        x1, y1 = min(left + size, WIDTH), min(top + size, HEIGHT)
        if x0 >= x1 or y0 >= y1:
            continue
        part = mask[y0 - top:y1 - top, x0 - left:x1 - left, None] * alpha
        source = 0 if layer is None else layer[y0 - top:y1 - top, x0 - left:x1 - left]
        region = frame[y0:y1, x0:x1]
        region[:] = (region * (1 - part) + source * part).astype(np.uint8)


def background(t):
    frame = np.full((HEIGHT, WIDTH, 3), (241, 243, 244), np.uint8)
    offset = int(SPEED * t) % 80
    for x in range(offset - 80, WIDTH, 80):
        cv2.line(frame, (x, 0), (x, HEIGHT), (231, 233, 234), 2)
    noise = np.random.default_rng(317).integers(-3, 4, (HEIGHT, WIDTH + 80), np.int16)
    shifted = noise[:, 80 - offset:80 - offset + WIDTH, None]
    return np.clip(frame.astype(np.int16) + shifted, 0, 255).astype(np.uint8)


def main():
    VIDEO.parent.mkdir(parents=True, exist_ok=True)
    writer = cv2.VideoWriter(str(VIDEO), cv2.VideoWriter_fourcc(*"avc1"), FPS, (WIDTH, HEIGHT))
    if not writer.isOpened():
        raise OSError("H.264 video yazıcısı açılamadı.")
    sprites = [sprite(part[0], part[3]) for part in PARTS]
    truth, closest_gap = [], math.inf
    for index in range(FPS * LOOP_SECONDS):
        t = index / FPS
        frame = background(t)
        positions = [position(part, t) for part in PARTS]
        for i in range(len(PARTS)):
            for j in range(i + 1, len(PARTS)):
                gap = math.dist(positions[i], positions[j]) - PARTS[i][3] - PARTS[j][3]
                closest_gap = min(closest_gap, gap)
        visible = []
        for part, (color, mask), (x, y) in zip(PARTS, sprites, positions):
            paste(frame, color, mask, x, y)
            radius = part[3] * 1.12
            if radius < x < WIDTH - radius and radius < y < HEIGHT - radius:
                visible.append([round(x, 2), round(y, 2)])
        truth.append(visible)
        writer.write(frame)
        if index == FPS * 6:
            cv2.imwrite(str(ROOT / "data" / "images" / "bant_ornek_kare.png"), frame)
    writer.release()
    TRUTH.write_text(json.dumps({"fps": FPS, "kareler": truth}), encoding="utf-8")
    print(f"{VIDEO} yazıldı; parçalar arası en küçük boşluk {closest_gap:.1f} px")


if __name__ == "__main__":
    main()
