"""Sunum slaytlarını (16:9, konuşmacı notlarıyla) üretir.

Kullanım: python docs_uret/sunum.py "Ad Soyad" "Öğrenci No"   (ek paket: python-pptx)
"""

import csv
import random
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "data" / "results"
NAME = sys.argv[1] if len(sys.argv) > 1 else "[Ad Soyad]"
NUMBER = sys.argv[2] if len(sys.argv) > 2 else "[Öğrenci No]"
INK, MUTED, WHITE = RGBColor(0x14, 0x20, 0x2E), RGBColor(0x5D, 0x6B, 0x7C), RGBColor(255, 255, 255)
RED, GREEN, BLUE = RGBColor(0xD9, 0x2D, 0x20), RGBColor(0x12, 0x87, 0x5A), RGBColor(0x2A, 0x78, 0xD6)

bench = list(csv.DictReader((RESULTS / "benchmark_results.csv").open(encoding="utf-8")))


def seconds(name, n):
    row = next(r for r in bench if r["algoritma"] == name and int(r["nokta_sayisi"]) == n)
    return float(row["medyan_s"]) if row["medyan_s"] else None


def human(value):
    if value is None:
        return "—"
    out = f"{value:.1f} s" if value >= 1 else f"{value * 1000:.{2 if value < 0.001 else 1}f} ms"
    return out.replace(".", ",")


BRUTE, DIVIDE = seconds("Closest Pair - Brute Force", 50000), seconds("Closest Pair - Divide and Conquer", 50000)

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)


def text(slide, x, y, w, h, value, size=20, color=INK, bold=False, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.word_wrap = True
    for i, line in enumerate(value.split("\n")):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        p.alignment, p.space_after = align, Pt(8)
        run = p.add_run()
        run.text, run.font.size, run.font.bold, run.font.color.rgb = line, Pt(size), bold, color


def slide(title, notes, dark=False):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    if dark:
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = INK
    if title:
        text(s, 0.7, 0.45, 12, 0.9, title, 34, WHITE if dark else INK, True)
    s.notes_slide.notes_text_frame.text = notes
    return s


def circle(s, x, y, r, color):
    shape = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x - r), Inches(y - r), Inches(2 * r), Inches(2 * r))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()


def segment(s, a, b, color, width=2.5):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(a[0]), Inches(a[1]), Inches(b[0]), Inches(b[1]))
    c.line.color.rgb, c.line.width = color, Pt(width)


def table(s, rows, x, y, w, size=17):
    shape = s.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(0.5 * len(rows)))
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            cell = shape.table.cell(i, j)
            cell.text = str(value)
            cell.text_frame.paragraphs[0].runs[0].font.size = Pt(size)


def picture(s, path, x, y, w=None, h=None):
    s.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w) if w else None, Inches(h) if h else None)


SHOTS = ROOT / "docs_uret"
STEPS = SHOTS / "adimlar"
dist = list(csv.DictReader((RESULTS / "dagilim_deneyi.csv").open(encoding="utf-8")))
counts = {int(r["n"]): r for r in csv.DictReader((RESULTS / "islem_sayisi.csv").open(encoding="utf-8"))}
SOFT, EDGE = RGBColor(0xF4, 0xF6, 0xF9), RGBColor(0xD5, 0xDD, 0xE8)


def thousands(value):
    return f"{int(value):,}".replace(",", ".")


def panel(s, x, y, w, h):
    shape = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = SOFT
    shape.line.color.rgb = EDGE


def heading(title, sub, notes):
    s = slide("", notes)
    text(s, 0.45, 0.25, 12.4, 0.7, title, 30, INK, True)
    if sub:
        used = sub.startswith("Bu ekranda")
        text(s, 0.45, 0.9, 12.4, 0.4, sub, 16 if used else 15, BLUE if used else MUTED, used)
    return s


def steps(s, items, x=8.25, y=1.45, w=4.65, gap=None):
    """Numaralı, kısa açıklamalı işlem sırası."""
    gap = gap or 4.55 / len(items)
    for i, (name, detail) in enumerate(items):
        top = y + i * gap
        circle(s, x + 0.18, top + 0.22, 0.18, BLUE)
        text(s, x - 0.02, top + 0.05, 0.4, 0.3, str(i + 1), 13, WHITE, True, PP_ALIGN.CENTER)
        text(s, x + 0.45, top, w - 0.45, 0.3, name, 14, INK, True)
        text(s, x + 0.45, top + 0.28, w - 0.45, 0.5, detail, 12, MUTED)


def note(s, x, y, w, h, head_, body_, size=14):
    panel(s, x, y, w, h)
    text(s, x + 0.12, y + 0.07, w - 0.24, 0.35, head_, 14, BLUE, True)
    text(s, x + 0.12, y + 0.45, w - 0.24, h - 0.5, body_, size)


def grid(title, sub, notes, prefix, captions, foot):
    """Bir algoritmanın dört aşaması."""
    s = heading(title, sub, notes)
    for i, (name, detail) in enumerate(captions):
        x, y = 0.55 + (i % 2) * 6.3, 1.4 + (i // 2) * 2.85
        panel(s, x - 0.02, y - 0.02, 3.79, 2.15)
        picture(s, STEPS / f"{prefix}_{i + 1}.png", x, y, w=3.75)
        text(s, x + 3.85, y + 0.1, 2.15, 0.6, f"{i + 1}. {name}", 15, INK, True)
        text(s, x + 3.85, y + 0.75, 2.15, 1.5, detail, 12.5, MUTED)
    text(s, 0.45, 6.95, 12.4, 0.4, foot, 14, BLUE, True)


# kapak
s = slide("", "Merhaba, ben Gülce Duru Koç. Üretim bandında birbirine fazla yaklaşan parçalar sorun çıkarabiliyor. Bu problemi en yakın iki noktayı bulma problemine indirdim.", dark=True)
text(s, 0.9, 1.3, 11.5, 1.0, "Görüntü İşleme ve Nesne Konum Analizi", 40, WHITE, True)
text(s, 0.9, 2.5, 11.5, 1.4, "Problem: üretim bandında parçalar birbirine fazla yaklaştığında sıkışma ve hatalı sayım olabilir.\nSoru: banttaki en yakın iki parça hangisi ve aralarında ne kadar mesafe var?", 20, RGBColor(0xC5, 0xD0, 0xDE))
text(s, 0.9, 5.0, 11.5, 1.8, f"{NAME} · {NUMBER}\nBMT317 Algoritmalar Dönem Projesi (2026-2027)\nDoç. Dr. Adem Tekerek\nGazi Üniversitesi · Teknoloji Fakültesi · Bilgisayar Mühendisliği", 17, WHITE)

# problem
s = heading("Problemimiz", "Çözmek istediğim sorun ve bunu algoritma sorusuna nasıl çevirdim", "Parçalar birbirine çok yaklaşınca sıkışabiliyor. Ben bunu kameradan fark edip uyaran bir program yaptım. Gerçek fabrikada denemedim, görüntü bir simülasyon.")
panel(s, 0.48, 1.43, 7.44, 4.21)
picture(s, STEPS / "islem_kare.png", 0.5, 1.45, w=7.4)
steps(s, [("Sorun", "Parçalar birbirine çok yaklaşırsa sıkışabilir veya iki parça tek sayılabilir."),
          ("İhtiyaç", "Yaklaşmayı kameradan otomatik fark edip uyarmak."),
          ("Sadeleştirme", "Her parça bir noktaya (merkezine) indirilir."),
          ("Algoritma sorusu", "Bu noktalardan en yakın ikisi hangisi?"),
          ("İkinci soru", "Parçalar ne kadarlık bir alana yayılmış?")])
text(s, 0.5, 5.9, 12.3, 0.9, "Kaynak (sektör yazısı): Roboflow, “Conveyor Jam Detection AI”: ürün yığılması ve aralık sorunları sıkışmanın habercisi olarak izleniyor.\nroboflow.com/ai/conveyor-jam-detection", 13, MUTED)

# neden bu algoritmalar
s = heading("Neden bu algoritmaları seçtim?", "Problemim iki soru soruyor: en yakın iki parça hangisi, parçalar ne kadar alana yayılmış?",
            "İki soru için yöntem seçtim ve her soruda karşılaştırabileceğim ikinci bir yol koydum. Az parçada Brute Force da yeter; ben parça sayısı arttığında da çalışacak yöntemi seçtim.")
table(s, [["Algoritma", "Neden seçtim?", "Problemimdeki görevi"],
          ["Böl ve Yönet en yakın çift", "Kesin sonuç verir, büyük veride hızlıdır", "En çok yaklaşan iki parçayı bulur"],
          ["Brute Force", "En basit ve sonucundan emin olunan yöntem", "Doğrulama ve hız karşılaştırması"],
          ["Z-sırası (yaklaşık)", "Daha hızlı ama garantisiz bir seçenek", "Kesinlikten vazgeçince ne kazanılır?"],
          ["Böl ve Yönet dış sınır", "Böl ve yönetin sınır problemine uygulanışı", "Parçaların yayıldığı alanı çıkarır"],
          ["Graham Scan", "Klasik yöntem, farklı bir mantıkla çalışır", "Aynı sınırı ikinci yolla bulur"],
          ["Merge Sort", "En kötü durumda da O(n log n)", "Diğer algoritmalar için noktaları sıralar"]], 0.55, 1.5, 12.2, 16)
for i, width in enumerate((3.0, 4.7, 4.5)):
    s.shapes[-1].table.columns[i].width = Inches(width)
note(s, 0.55, 5.4, 12.2, 1.55, "Neden diğerleri değil?", "Quick Sort ve Quickhull en kötü durumda O(n²) olabilir.\nJarvis March’ın süresi köşe sayısına bağlıdır; bütün noktalar sınırdaysa O(n²) olur.", 15)

# hangi sekmede ne var
s = heading("Neyi nerede kullandım?", "Kullandığım algoritmalar ve hangi ekranda çalıştıkları", "Ekranlar ayrı projeler değil, aynı iki problemin farklı gösterimleri. Şimdi sekmeleri sırayla anlatacağım.")
Y = "●"
table(s, [["Problem", "Algoritma", "1 Bant", "2 Oyun", "3 Adım", "4 Yarış", "5 Dene"],
          ["En yakın çift", "Böl ve Yönet", Y, Y, Y, Y, Y],
          ["En yakın çift", "Brute Force", "–", "–", "–", Y, Y],
          ["En yakın çift", "Z-sırası (yaklaşık)", "–", "–", "–", "–", Y],
          ["Dış sınır", "Böl ve Yönet", Y, "–", Y, "–", Y],
          ["Dış sınır", "Graham Scan", "–", "–", Y, "–", Y],
          ["Sıralama (yardımcı)", "Merge Sort", "arkada", "arkada", "arkada", "arkada", "arkada"]], 0.55, 1.5, 12.2, 17)
for i, width in enumerate((2.8, 2.9, 1.3, 1.3, 1.3, 1.3, 1.3)):
    s.shapes[-1].table.columns[i].width = Inches(width)
note(s, 0.55, 5.4, 12.2, 1.55, "Akılda tutmak için", "Bantta yalnız hızlı ve kesin olanı kullandım: Böl ve Yönet.\nDiğerleri karşılaştırmak için: Brute Force (yarış), Graham Scan (adım adım), Z-sırası (dene).", 16)

# sekme 1
s = heading("1 · Üretim bandı", "Bu ekranda: Böl ve Yönet en yakın çift  +  Böl ve Yönet dış sınır  (arkada Merge Sort)", "Kamera yerine simülasyon videosu. Bu ekranda iki algoritma çalışır: Böl ve Yönet en yakın çift ve Böl ve Yönet dış sınır.")
picture(s, SHOTS / "ekran_bant.png", 0.45, 1.45, w=7.5)
steps(s, [("Parçaları ayır (OpenCV)", "Kare griye çevrilir; Otsu eşiklemesiyle koyu parçalar zeminden ayrılır."),
          ("Merkezleri bul (moment)", "Her parçanın ağırlık merkezi: mavi noktalar."),
          ("En yakın çift", "Closest Pair, Böl ve Yönet: kırmızı çizgi."),
          ("Dış sınır", "Convex Hull, Böl ve Yönet: dıştaki çizgi."),
          ("Alan", "Shoelace formülü; sonuç görüntü alanına oranlanır."),
          ("Uyarı", "Mesafe < eşik (120 px) ise “Kritik Yakınlık”.")])
note(s, 0.45, 6.12, 12.4, 1.2, "Kısaca", "Böl ve Yönet: problemi ikiye böl, parçaları çöz, sonuçları birleştir.  ·  Merge Sort: çözümden önce noktaları sıralar.\nMesafeler parçaların kenarları arasında değil, merkezleri arasında ve piksel olarak ölçülür.")

# görüntüden merkeze
s = heading("Merkez neye göre belirleniyor?", "Görüntüden noktaya: dört aşama", "Merkez, parçanın kapladığı alanın ortalama konumu, yani ağırlık merkezi.")
for i, (name, label, detail) in enumerate((("kare", "Kare", "Videodan bir görüntü"), ("maske", "Eşikleme", "Koyu pikseller beyaz, zemin siyah"),
                                           ("kontur", "Kontur", "Her parçanın dış çizgisi"), ("merkez", "Merkez", "Momentlerle ağırlık merkezi"))):
    x = 0.45 + i * 3.15
    panel(s, x - 0.02, 1.53, 3.04, 1.73)
    picture(s, STEPS / f"islem_{name}.png", x, 1.55, w=3.0)
    text(s, x, 3.35, 3.0, 0.35, f"{i + 1}. {label}", 16, INK, True)
    text(s, x, 3.75, 3.0, 0.4, detail, 13, MUTED)
note(s, 0.45, 4.6, 6.1, 2.2, "Ağırlık merkezi formülü", "x = M10 / M00\ny = M01 / M00\n\nM00: alan  ·  M10, M01: alandaki x ve y toplamları", 16)
note(s, 6.75, 4.6, 6.1, 2.2, "Eşik (Otsu) nasıl seçiliyor?", "Gri tonları “parça” ve “zemin” diye iki gruba en iyi ayıran değer görüntüden otomatik hesaplanır.\n\nKareye yarım giren parçalar sayılmaz.", 15)

# sınır ve alan
s = heading("Dışbükey sınır ve alan", "Sınır neye göre belirleniyor?", "Noktaların etrafına bir lastik gerilmiş gibi düşünebiliriz. Lastiğin değdiği noktalar sınırın köşeleri oluyor.")
pts = [(1.0, 4.4), (1.7, 2.3), (3.9, 1.7), (6.0, 2.6), (5.5, 5.0), (3.0, 5.5)]
for a, b in zip(pts, pts[1:] + pts[:1]):
    segment(s, a, b, GREEN, 3)
for x, y in pts:
    circle(s, x, y, 0.09, BLUE)
for x, y in ((2.6, 3.4), (3.8, 4.2), (4.4, 3.0), (2.8, 4.6)):
    circle(s, x, y, 0.09, INK)
text(s, 0.7, 5.95, 6, 0.8, "Mavi: sınır köşeleri  ·  Koyu: içeride kalan noktalar\nÇizgi: dışbükey sınır", 13, MUTED)
note(s, 7.0, 1.5, 5.85, 2.5, "Hangi nokta köşe olur?", "Üç ardışık noktada dönüş yönüne bakılır (çapraz çarpım):\n(a − o) × (b − o)\n\nSola dönüyorsa nokta kalır; sağa dönüyor veya düz gidiyorsa çıkarılır.", 15)
note(s, 7.0, 4.25, 5.85, 2.5, "Shoelace (ayakkabı bağı) alan formülü", "Alan = ½ · | Σ (xᵢ · yᵢ₊₁ − xᵢ₊₁ · yᵢ) |\n\nKöşeler sırayla çapraz çarpılıp toplanır.\nDağılım alanı = sınır alanı / görüntü alanı", 15)

# sekme 2
s = heading("2 · İnsan mı, algoritma mı?", "Bu ekranda: yalnız Böl ve Yönet en yakın çift  (arkada Merge Sort)", "Bu ekranda önce gözle tahmin ediyoruz, sonra algoritma doğru cevabı gösteriyor.")
picture(s, STEPS / "sekme_oyun.png", 0.45, 1.45, w=7.5)
steps(s, [("Noktalar üretilir", "20, 40 veya 80 rastgele nokta."),
          ("Kullanıcı tahmin eder", "En yakın olduğunu düşündüğü iki noktaya tıklar."),
          ("Algoritma çözer", "Closest Pair, Böl ve Yönet."),
          ("Karşılaştırma", "Seçilen mesafe en küçük mesafeye eşitse kullanıcı puan alır."),
          ("Ne gösteriyor?", "Nokta artınca gözle bulmak zorlaşıyor, program birkaç milisaniyede buluyor.")])

# sekme 3
grid("3 · Adım adım: en yakın çift (Böl ve Yönet)", "Bu ekranda: Böl ve Yönet en yakın çift",
     "Kırmızı çizgi o ana kadarki en yakın çift.", "cift",
     [("Böl", "Sıralı noktalar ortadan ikiye ayrılır."), ("Küçük parça", "3 veya daha az nokta kalınca doğrudan karşılaştırılır."),
      ("Şeridi kontrol et", "d: iki yarının en iyisi. Daha yakın çift ancak d genişliğindeki şeritte olabilir."), ("Sonuç", "En yakın çift bulundu (kırmızı).")],
     "Zaman: O(n log n)  ·  Şeritte her nokta en çok 7 komşusuna bakar.")
grid("3 · Adım adım: dış sınır (Böl ve Yönet)", "Bu ekranda: Böl ve Yönet dış sınır",
     "Soluk çizgiler önceki küçük sınırlar.", "sinir",
     [("Küçük parça", "En fazla 3 noktanın sınırı hemen çizilir."), ("Birleştir", "Komşu iki sınır tek sınır yapılır."),
      ("Son birleştirme", "İçe dönen köşeler atılır."), ("Sonuç", "Bütün noktaları saran sınır.")],
     "Zaman: O(n log n)  ·  Üretim bandı ekranında bu yöntem kullanılır.")
grid("3 · Adım adım: dış sınır (Graham Scan)", "Bu ekranda: Graham Scan dış sınır  (aynı problem, farklı yaklaşım)",
     "Turuncu nokta yığına son eklenen nokta.", "graham",
     [("Başlangıç ve sıralama", "En alttaki nokta seçilir; diğerleri açıya göre sıralanır."), ("Tara", "Noktalar sırayla yığına eklenir."),
      ("Geri dön", "Sağa dönüş oluşturan köşeler yığından çıkarılır."), ("Sonuç", "Böl ve Yönet ile aynı sınır.")],
     "Zaman: O(n log n)  ·  Sıralama Merge Sort ile yapılır.")

# sekme 4
s = heading("4 · Yarış", "Bu ekranda: Brute Force  +  Böl ve Yönet en yakın çift", "Çubuklar ağır çekim; yazan süreler o anda ölçülen gerçek süreler.")
picture(s, STEPS / "sekme_yaris.png", 0.45, 1.45, w=7.5)
steps(s, [("Aynı veri", "1.000 – 8.000 rastgele nokta iki yönteme de verilir."),
          ("Brute Force", "Bütün çiftleri tek tek dener: O(n²)."),
          ("Böl ve Yönet", "Yalnız gerekli çiftlere bakar: O(n log n)."),
          ("Süre ve işlem sayısı", "İkisi de ekranda ölçülerek yazılır."),
          ("Doğrulama", "İki yöntem aynı en küçük mesafeyi bulmalıdır.")])

# sekme 5
s = heading("5 · Dene", "Bu ekranda: Brute Force + Böl ve Yönet + Z-sırası (en yakın çift)  ·  Graham Scan + Böl ve Yönet (dış sınır)", "Bu ekranda noktaları kendim ekleyebiliyorum. Kümeler ve çember düğmeleriyle farklı dağılımları da deniyorum.")
picture(s, STEPS / "sekme_dene.png", 0.45, 1.45, w=7.5)
steps(s, [("Nokta oluştur", "Tıklayarak veya rastgele, çember, küme düğmeleriyle."),
          ("Brute Force", "Bütün çiftleri dener; referans sonuç."),
          ("Böl ve Yönet", "Kesin sonuç, hızlı."),
          ("Yaklaşık (Z-sırası)", "Noktaları iki boyutu karıştıran tek sıraya dizer, yalnız yakın komşulara bakar."),
          ("İki dış sınır", "Graham Scan ve Böl ve Yönet; aynı olup olmadığı yazılır.")])
note(s, 0.45, 6.15, 12.4, 1.05, "Dikkat", "Z-sırası yöntemi hızlıdır ama gerçek en yakın çifti bulmayı garanti etmez.")

# özet
s = heading("Ne yaptım? 6 algoritma, 4 tasarım yaklaşımı", "Her algoritmanın görevi, yaklaşımı, karmaşıklığı ve görüldüğü ekran", "Toplam altı algoritma yazdım. Tabloda her birinin görevi, yaklaşımı ve karmaşıklığı var.")
table(s, [["Algoritma", "Görevi", "Yaklaşım", "Zaman", "Ek bellek", "Ekran"],
          ["Brute Force", "En yakın çift", "Kaba kuvvet", "O(n²)", "O(1)", "4, 5"],
          ["Closest Pair", "En yakın çift", "Böl ve yönet", "O(n log n)", "O(n)", "1, 2, 3, 4, 5"],
          ["Z-sırası", "Yaklaşık en yakın çift", "Sezgisel", "O(n log n + nk)", "O(n)", "5"],
          ["Graham Scan", "Dış sınır", "Geometrik tarama", "O(n log n)", "O(n)", "3, 5"],
          ["Convex Hull (B&Y)", "Dış sınır", "Böl ve yönet", "O(n log n)", "O(n)", "1, 3, 5"],
          ["Merge Sort", "Sıralama", "Böl ve yönet", "O(n log n)", "O(n)", "arka planda"]], 0.55, 1.6, 12.2, 17)
for i, width in enumerate((2.5, 2.6, 2.3, 1.9, 1.3, 1.6)):
    s.shapes[-1].table.columns[i].width = Inches(width)

# aynı problem
uniform = next(r for r in dist if r["n"] == "50000" and r["dagilim"] == "Düzgün")
s = heading("Aynı problem, farklı yöntemler", "Sonuçlar birbirini doğruluyor", "Kesin yöntemler aynı sonucu veriyor; yaklaşık yöntem yalnız hız kazandırıyor.")
text(s, 0.55, 1.45, 6, 0.4, "En yakın çift (50.000 nokta)", 19, BLUE, True)
table(s, [["Yöntem", "Süre", "Sonuç"], ["Brute Force", human(BRUTE), "Kesin (referans)"], ["Böl ve Yönet", human(DIVIDE), "Kesin"],
          ["Z-sırası", human(seconds("Closest Pair - Yaklasik (Z-sirasi)", 50000)), "Bu veride doğru, garantisiz"]], 0.55, 2.0, 6.0, 16)
text(s, 6.85, 1.45, 6, 0.4, "Dış sınır (50.000 nokta)", 19, GREEN, True)
table(s, [["Yöntem", "Süre", "Sonuç"], ["Graham Scan", human(seconds("Convex Hull - Graham Scan", 50000)), "Kesin"],
          ["Böl ve Yönet", human(seconds("Convex Hull - Divide and Conquer", 50000)), "Aynı köşeler"]], 6.85, 2.0, 5.9, 16)
note(s, 0.55, 4.6, 12.2, 2.0, "Nasıl ayrılıyorlar?", "Brute Force hiçbir şeyi elemez, her çifte bakar.\nBöl ve Yönet, daha yakın olamayacak çiftleri hiç hesaplamaz.\nZ-sırası yalnız sırada yakın düşen noktalara bakar; bu yüzden bazı yakın çiftleri kaçırabilir.\nGraham Scan açıya göre tek tarama yapar; Böl ve Yönet küçük sınırları birleştirir.", 15)

# neden hızlı
n = 50000
s = heading("Böl ve Yönet neden daha hızlı?", "Fark, kaç mesafe hesaplandığında", "Brute Force her çifti hesaplar. Böl ve Yönet uzak çiftleri hiç hesaplamaz.")
table(s, [["Nokta sayısı", "Brute Force hesabı", "Böl ve Yönet hesabı", "Brute Force süresi", "Böl ve Yönet süresi"]] +
      [[thousands(k), thousands(counts[k]["brute_force_mesafe_hesabi"]), thousands(counts[k]["bol_yonet_mesafe_hesabi"]),
        human(seconds("Closest Pair - Brute Force", k)), human(seconds("Closest Pair - Divide and Conquer", k))] for k in (100, 1000, 5000, 10000, 50000)],
      0.55, 1.45, 12.2, 16)
note(s, 0.55, 4.75, 6.0, 2.15, "Brute Force", f"Her nokta diğer hepsiyle: n(n−1)/2 hesap.\nNokta 10 katına çıkınca iş yaklaşık 100 katına çıkar.\n50.000 noktada {thousands(counts[n]['brute_force_mesafe_hesabi'])} hesap.", 15)
note(s, 6.75, 4.75, 6.0, 2.15, "Böl ve Yönet", f"İki yarı çözülünce yalnız d genişliğindeki şeride bakılır.\nT(n) = 2T(n/2) + O(n) = O(n log n)\n50.000 noktada {thousands(counts[n]['bol_yonet_mesafe_hesabi'])} hesap: {BRUTE / DIVIDE:.0f} kat daha kısa süre.", 15)

# karmaşıklık nasıl bulundu
s = heading("Karmaşıklığı nasıl buldum?", "Her algoritmada tekrar eden işi saydım", "Zamanı tekrar eden işlem sayısından, ek belleği de açtığım yeni listelerden buldum.")
table(s, [["Algoritma", "Saydığım iş", "Zaman", "Ek bellek", "Ölçülen (50.000)"],
          ["Brute Force", "n(n−1)/2 çiftin hepsi", "O(n²)", "O(1)", "0,4 KiB"],
          ["Böl ve Yönet (çift)", "log n seviye, her seviyede n iş", "O(n log n)", "O(n)", "12,18 MiB"],
          ["Z-sırası", "Sıralama + her noktada k komşu", "O(n log n + nk)", "O(n)", "5,43 MiB"],
          ["Graham Scan", "Sıralama + her nokta yığına bir kez girer", "O(n log n)", "O(n)", "8,61 MiB"],
          ["Böl ve Yönet (sınır)", "log n seviye, her seviyede birleştirme", "O(n log n)", "O(n)", "4,28 MiB"],
          ["Merge Sort", "log n seviye, her seviyede n birleştirme", "O(n log n)", "O(n)", "3,90 MiB"]], 0.55, 1.5, 12.2, 16)
for i, width in enumerate((2.6, 4.4, 2.0, 1.3, 1.9)):
    s.shapes[-1].table.columns[i].width = Inches(width)
note(s, 0.55, 5.35, 12.2, 1.6, "Örnek: Böl ve Yönet", "T(n) = 2T(n/2) + O(n): problem iki yarıya bölünüyor, birleştirme n ile orantılı.\nn her adımda yarıya indiği için log n seviye oluyor; toplam O(n log n).", 16)

# süreler
s = heading("Çalışma süreleri: altı algoritma", "Aynı bilgisayar, sabit tohumlu veri, 5 tekrarın medyanı", "Küçük girdide fark önemsiz, büyüdükçe belirleyici.")
names = (("Brute Force", "Closest Pair - Brute Force"), ("Closest Pair (B&Y)", "Closest Pair - Divide and Conquer"), ("Z-sırası", "Closest Pair - Yaklasik (Z-sirasi)"),
         ("Graham Scan", "Convex Hull - Graham Scan"), ("Convex Hull (B&Y)", "Convex Hull - Divide and Conquer"), ("Merge Sort", "Merge Sort"))
sizes = (100, 1000, 5000, 10000, 50000)
table(s, [["Algoritma"] + [thousands(k) for k in sizes]] + [[label] + [human(seconds(key, k)) for k in sizes] for label, key in names], 0.55, 1.4, 12.2, 14)
for row in s.shapes[-1].table.rows:
    row.height = Inches(0.4)
picture(s, RESULTS / "closest_pair_sure.png", 3.7, 4.3, h=3.1)
text(s, 9.4, 5.2, 4.1, 1.2, f"50.000 noktada\n{BRUTE / DIVIDE:.0f} kat fark", 24, RED, True)
text(s, 0.55, 5.2, 3.0, 1.4, "Grafik: en yakın çift yöntemleri (logaritmik ölçek)", 14, MUTED)

# testler
s = heading("Testlerin sonuçları", "Kodun doğru çalıştığını nasıl kontrol ettim?", "98 otomatik testin hepsi geçiyor.")
table(s, [["Kontrol", "Nasıl yapıldı?", "Sonuç"],
          ["Otomatik testler", "pytest: algoritmalar, görüntü işleme, web arayüzü", "98 / 98 geçti"],
          ["En yakın çift", "Böl ve Yönet, Brute Force ile karşılaştırıldı", "100 – 50.000: hepsi aynı"],
          ["Dış sınır", "Graham Scan ve Böl ve Yönet karşılaştırıldı", "Köşeler aynı"],
          ["Yaklaşık yöntem", "Kesin sonuca uzaklık ölçüldü", "Ana deneyde %0 hata"],
          ["Parça merkezi", "Videodaki gerçek konumlarla karşılaştırıldı", "Hata 3 pikselden az"]], 0.55, 1.6, 12.2, 17)
for i, width in enumerate((2.6, 6.4, 3.2)):
    s.shapes[-1].table.columns[i].width = Inches(width)

# kalite
s = heading("Çözüm kalitesi: optimale uzaklık", "Yaklaşık yöntem: komşu sayısı k arttıkça doğruluk da süre de artar", "Kümelenmiş 5.000 noktada en küçüğün iki katından büyük sonuç verdi.")
picture(s, RESULTS / "yaklasik_odunlesim.png", 0.7, 1.4, w=11.9)
text(s, 0.7, 6.65, 12, 0.6, "Kümelenmiş 5.000 noktada k=4 ile hata %120: hız, garantiden vazgeçilerek kazanılıyor.", 17, RED, True)

# doğruluk ve ölçeklenebilirlik
s = heading("Doğruluk ve ölçeklenebilirlik", "Dört farklı nokta dağılımı, 100 – 50.000 nokta", "Dar şerit ve çemberde 50.000'deki düşüş: aynı koordinatlı noktalar olduğu için algoritma sıfır mesafeyi görüp erken bitiriyor.")
picture(s, RESULTS / "dagilim_karsilastirma.png", 0.6, 1.4, w=9.0)
text(s, 9.8, 1.6, 3.1, 4.8, "Dağılımlar\n•  Düzgün\n•  Kümelenmiş\n•  Dar şerit\n•  Çember\n\nNokta sayısı büyüdükçe süre n log n ile uyumlu artıyor.", 16)
text(s, 0.6, 6.4, 12.2, 0.8, "Not: Dar şerit ve çemberde büyük n'de en yakın çift süresi düşüyor; aynı koordinatlı noktalar oluştuğu için algoritma 0 mesafeyi bulup erken bitiriyor.", 14, MUTED)

# sonuç
with open(RESULTS / "az_veri.csv", encoding="utf-8") as file:
    az = list(csv.DictReader(file))


def widths(s, values):
    for i, width in enumerate(values):
        s.shapes[-1].table.columns[i].width = Inches(width)


s = heading("Sonuç 1: Az veride hangisi?", "Tercihim: en yakın çift için Brute Force, dış sınır için Graham Scan", "Bantta 8 parça var. Bu boyutta basit yöntem gerçekten daha hızlı; uygulamada yine de Böl ve Yönet kullandım, parça sayısı artarsa hazır olsun diye.")
table(s, [["Nokta", "Brute Force", "Böl ve Yönet (çift)", "Graham Scan", "Böl ve Yönet (sınır)"]] +
      [[r["n"]] + [f"{float(r[k]):.3f} ms".replace(".", ",") for k in ("brute_ms", "bol_yonet_ms", "graham_ms", "sinir_bol_yonet_ms")] for r in az], 0.55, 1.5, 12.2, 17)
note(s, 0.55, 4.45, 6.0, 2.55, "Neden Brute Force?", "8 noktada yalnız 28 çift var; hepsine bakmak çok kısa.\nBöl ve Yönet önce sıralar, sonra özyineleme yapar; az veride bu hazırlık daha pahalı.\nEk bellek istemez, kodu kısa.", 15)
note(s, 6.75, 4.45, 6.0, 2.55, "Neden Graham Scan?", "Bir kez sıralayıp tek tarama yapar.\n8 ve 20 noktada biraz daha hızlı.\nFark küçük: iki yöntem de iş görür.", 15)

s = heading("Sonuç 2: Çok veride hangisi?", "Tercihim: iki problemde de Böl ve Yönet", "Az veride yük olan sıralama ve özyineleme, veri büyüyünce karşılığını veriyor.")
table(s, [["Problem (50.000 nokta)", "Böl ve Yönet", "Diğer yöntem"],
          ["En yakın çift", human(DIVIDE), f"Brute Force: {human(BRUTE)}"],
          ["Dış sınır", human(seconds("Convex Hull - Divide and Conquer", 50000)), f"Graham Scan: {human(seconds('Convex Hull - Graham Scan', 50000))}"]], 0.55, 1.5, 12.2, 18)
note(s, 0.55, 3.6, 6.0, 2.6, "Neden? (en yakın çift)", "Brute Force’un işi n² ile büyür: yaklaşık 1,25 milyar hesap.\nBöl ve Yönet uzak çiftlere hiç bakmaz: yaklaşık 71 bin hesap.\nSonuç aynı.", 15)
note(s, 6.75, 3.6, 6.0, 2.6, "Neden? (dış sınır)", "İkisi de O(n log n).\nÖlçümde Böl ve Yönet daha hızlı çıktı.\nKüçük hata kabul edilirse en yakın çiftte Z-sırası daha da hızlı, ama garantisiz.", 15)

s = heading("Gerçek hayatta nasıl kullanılır?", "Bandın üstünde sabit kamera: parçaları bul, mesafeyi ölç, gerekirse uyar", "Saniyede 30 kare için kare başına yaklaşık 33 ms var; bu süreye görüntü işleme dahil değil.")
table(s, [["Durum", "Örnek", "Yöntem"],
          ["Az parça", "Kutu, dişli, rulman hattı", "Basit yöntem yeter"],
          ["Çok parça", "Vida, tablet, tahıl ayıklama; depoda robotlar", "Böl ve Yönet"],
          ["Güvenlik kararı", "Uyarı verme, bandı yavaşlatma", "Yalnız kesin yöntem"]], 0.55, 1.5, 12.2, 17)
widths(s, (2.6, 6.2, 3.4))
note(s, 0.55, 4.0, 12.2, 1.75, "Gerçek hatta geçmeden önce", "Piksel mesafesi santimetreye çevrilmeli (kamera kalibrasyonu), aydınlatma ayarlanmalı ve gerçek görüntülerle denenmeli.", 16)
text(s, 0.45, 6.2, 12.4, 0.6, "Teşekkürler · Sorular?", 28, BLUE, True, PP_ALIGN.CENTER)

# her slaydın köşesine yönergedeki ilgili ölçüt
TASARIM, YAKLASIM, ISLEV = "Algoritma seçimi ve tasarımı", "Farklı yaklaşımların uygulanması", "Yazılımın işlevselliği ve doğruluğu"
PROBLEM, KARMASIK, PERF, KOD = "Problem tanımı ve özgünlük", "Karmaşıklık analizi", "Performans karşılaştırmaları", "Kodun açıklanması"
TAGS = [None, PROBLEM, TASARIM, YAKLASIM, ISLEV, KOD, TASARIM, ISLEV, KOD, KOD, KOD, PERF, ISLEV,
        YAKLASIM, YAKLASIM, KARMASIK, KARMASIK, PERF, ISLEV, "Çözüm kalitesi", "Ölçeklenebilirlik", PERF, PERF, PROBLEM]
assert len(TAGS) == len(prs.slides._sldIdLst)
for s, tag in zip(prs.slides, TAGS):
    if tag:
        text(s, 8.0, 0.05, 5.15, 0.3, f"Ölçüt: {tag}", 11, MUTED, False, PP_ALIGN.RIGHT)

# bütün yazılar siyah, yeşil yok
BLACK, LIGHT = RGBColor(0, 0, 0), RGBColor(0xD6, 0xE4, 0xF7)
for s in prs.slides:
    if s.background._element.bg is not None:
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = WHITE
    for shape in s.shapes:
        frames = []
        if shape.has_text_frame:
            frames = [shape.text_frame]
        if shape.has_table:
            for i, row in enumerate(shape.table.rows):
                for cell in row.cells:
                    cell.fill.solid()
                    cell.fill.fore_color.rgb = RGBColor(0xA9, 0xD6, 0xBC) if i == 0 else RGBColor(*((0xE3, 0xF2, 0xE9) if i % 2 else (0xF2, 0xF9, 0xF5)))
                    frames.append(cell.text_frame)
        for frame in frames:
            for p in frame.paragraphs:
                for run in p.runs:
                    run.font.color.rgb = BLACK
        if shape.shape_type == 1:  # otomatik şekil
            if shape.fill.type == 1 and shape.fill.fore_color.rgb in (BLUE, GREEN):
                shape.fill.fore_color.rgb = LIGHT if shape.width > Inches(0.3) else BLUE
        if shape.shape_type == 9 and shape.line.color.rgb == GREEN:  # çizgi
            shape.line.color.rgb = BLUE

(ROOT / "teslim").mkdir(exist_ok=True)
prs.save(ROOT / "teslim" / "BMT317_Sunum.pptx")
print("Sunum hazır:", len(prs.slides._sldIdLst), "slayt")
