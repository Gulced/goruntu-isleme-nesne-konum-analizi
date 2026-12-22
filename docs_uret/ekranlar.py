"""Sunumdaki adım görsellerini çalışan siteden alır (önce site açık olmalı).

Kullanım: python docs_uret/ekranlar.py   (ek paket: playwright, Google Chrome)
"""

from pathlib import Path

import cv2
from playwright.sync_api import sync_playwright

from src.image_processing import detect_object_centers

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs_uret" / "adimlar"
URL = "http://127.0.0.1:8317/"
SEED = "(() => { let s = SEEDVALUE; Math.random = () => (s = (s * 16807) % 2147483647) / 2147483647; })()"


def pipeline():
    """Bir video karesinin işlenme aşamaları."""
    video = cv2.VideoCapture(str(ROOT / "web" / "video" / "bant.mp4"))
    total = int(video.get(cv2.CAP_PROP_FRAME_COUNT))
    best = None
    for index in range(0, total, 10):
        video.set(cv2.CAP_PROP_POS_FRAMES, index)
        ok, frame = video.read()
        if ok:
            count = len(detect_object_centers(frame, min_area=300, exclude_border=True))
            if best is None or count > best[0]:
                best = (count, frame)
    frame = best[1]
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    _, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    outline = frame.copy()
    cv2.drawContours(outline, [c for c in contours if cv2.contourArea(c) > 300], -1, (214, 120, 42), 3)
    centers = outline.copy()
    for x, y in detect_object_centers(frame, min_area=300, exclude_border=True):
        cv2.circle(centers, (x, y), 9, (32, 45, 217), -1)
    for name, image in (("kare", frame), ("maske", mask), ("kontur", outline), ("merkez", centers)):
        cv2.imwrite(str(OUT / f"islem_{name}.png"), image)


def montage():
    """Rapor için dörtlü görseller (soldan sağa, yukarıdan aşağıya numaralı)."""
    import numpy as np
    groups = {"islem": ["islem_kare", "islem_maske", "islem_kontur", "islem_merkez"]}
    groups |= {name: [f"{name}_{i}" for i in range(1, 5)] for name in ("cift", "sinir", "graham")}
    for group, names in groups.items():
        tiles = []
        for number, name in enumerate(names, 1):
            tile = cv2.resize(cv2.imread(str(OUT / f"{name}.png")), (800, 450))
            cv2.rectangle(tile, (0, 0), (799, 449), (196, 180, 165), 2)
            cv2.rectangle(tile, (2, 2), (52, 52), (46, 32, 20), -1)
            cv2.putText(tile, str(number), (16, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (255, 255, 255), 2, cv2.LINE_AA)
            tiles.append(cv2.copyMakeBorder(tile, 6, 6, 6, 6, cv2.BORDER_CONSTANT, value=(255, 255, 255)))
        cv2.imwrite(str(OUT / f"dortlu_{group}.png"), np.vstack([np.hstack(tiles[:2]), np.hstack(tiles[2:])]))


def canvas(page, selector, name):
    data = page.eval_on_selector(selector, "c => c.toDataURL('image/png')")
    import base64
    raw = base64.b64decode(data.split(",")[1])
    import numpy as np
    image = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_UNCHANGED)
    if image.shape[2] == 4:  # saydam zemin beyaz olsun
        alpha = image[:, :, 3:] / 255
        image = (image[:, :, :3] * alpha + 255 * (1 - alpha)).astype("uint8")
    cv2.imwrite(str(OUT / f"{name}.png"), image)


def main():
    OUT.mkdir(exist_ok=True)
    pipeline()
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=2)
        page.add_init_script(SEED.replace("SEEDVALUE", "317"))
        page.goto(URL)
        page.wait_for_timeout(1500)

        page.click("nav button[data-tab=adim]")
        for algorithm in ("cift", "sinir", "graham"):
            page.select_option("#algorithm", algorithm)
            page.wait_for_function("trace !== null")
            page.wait_for_timeout(700)
            events = page.evaluate("trace.events")
            kinds = [e["tip"] for e in events]
            if algorithm == "cift":
                strips = [i for i, k in enumerate(kinds) if k == "serit"]
                steps = [kinds.index("bol"), kinds.index("taban"), strips[-1], len(events)]
            elif algorithm == "sinir":
                merges = [i for i, k in enumerate(kinds) if k == "birlestir"]
                steps = [kinds.index("taban"), merges[len(merges) // 2], merges[-1], len(events)]
            else:
                n = len(events)
                steps = [2, n // 3, 2 * n // 3, n]
            for number, step in enumerate(steps, 1):
                page.evaluate(f"position = {step}; drawStep()")
                canvas(page, "#adimCanvas", f"{algorithm}_{number}")
                print(algorithm, number, step + 1, len(events) + 1, page.inner_text("#explain"))

        page.click("nav button[data-tab=oyun]")
        page.wait_for_function("round !== null")
        box = page.locator("#oyunCanvas").bounding_box()
        scale = min(box["width"] / 960, box["height"] / 540)
        left = box["x"] + (box["width"] - 960 * scale) / 2
        top = box["y"] + (box["height"] - 540 * scale) / 2
        page.wait_for_timeout(3000)
        for x, y in page.evaluate("[round.points[0], round.points[1]]"):
            page.mouse.click(left + x * scale, top + y * scale)
        page.wait_for_timeout(300)
        page.screenshot(path=str(OUT / "sekme_oyun.png"))

        page.click("nav button[data-tab=yaris]")
        page.select_option("#raceSize", "5000")
        page.click("#raceStart")
        page.wait_for_function("!document.getElementById('raceStart').disabled", timeout=30000)
        page.wait_for_timeout(300)
        page.screenshot(path=str(OUT / "sekme_yaris.png"))

        page.click("nav button[data-tab=serbest]")
        page.click("#random50")
        page.wait_for_timeout(1200)
        page.screenshot(path=str(OUT / "sekme_dene.png"))
        browser.close()
    montage()


if __name__ == "__main__":
    main()
