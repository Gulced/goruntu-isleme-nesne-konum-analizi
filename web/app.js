"use strict";
const $ = (id) => document.getElementById(id);
const RED = "#d92d20", GREEN = "#12875a", BLUE = "#2a78d6", INK = "#14202e", AMBER = "#e08a00";
const W = 960, H = 540;

async function post(path, body) {
  const options = { method: "POST", body: body instanceof Blob ? body : JSON.stringify(body) };
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error);
  return data;
}

/* ---------- çizim yardımcıları ---------- */
function line(ctx, a, b, color, width = 2, dash = []) {
  ctx.save(); ctx.strokeStyle = color; ctx.lineWidth = width; ctx.setLineDash(dash);
  ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.stroke(); ctx.restore();
}
function dot(ctx, p, color = BLUE, radius = 5) {
  ctx.fillStyle = color; ctx.beginPath(); ctx.arc(p[0], p[1], radius, 0, 7); ctx.fill();
}
function polygon(ctx, points, color = GREEN, width = 3, fill = null) {
  if (points.length < 2) return;
  ctx.save(); ctx.beginPath(); ctx.moveTo(points[0][0], points[0][1]);
  points.slice(1).forEach((p) => ctx.lineTo(p[0], p[1])); ctx.closePath();
  if (fill) { ctx.fillStyle = fill; ctx.fill(); }
  ctx.strokeStyle = color; ctx.lineWidth = width; ctx.stroke(); ctx.restore();
}
function randomPoints(n, margin = 30) {
  return Array.from({ length: n }, () => [
    Math.round(margin + Math.random() * (W - 2 * margin)),
    Math.round(margin + Math.random() * (H - 2 * margin))]);
}
function canvasPoint(canvas, event) {
  const box = canvas.getBoundingClientRect();
  const scale = Math.min(box.width / canvas.width, box.height / canvas.height);
  const left = box.left + (box.width - canvas.width * scale) / 2;
  const top = box.top + (box.height - canvas.height * scale) / 2;
  return [Math.round((event.clientX - left) / scale), Math.round((event.clientY - top) / scale)];
}
const distance = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);

/* ---------- sekmeler ---------- */
let activeTab = "bant";
document.querySelectorAll("nav button").forEach((button) => button.addEventListener("click", () => {
  activeTab = button.dataset.tab;
  document.querySelectorAll("nav button").forEach((b) => b.classList.toggle("active", b === button));
  document.querySelectorAll("section").forEach((s) => s.classList.toggle("active", s.id === activeTab));
  if (activeTab !== "bant") pauseVideo();
  if (activeTab !== "adim") stopAuto();
  if (activeTab === "oyun" && !round) newRound().catch(console.error);
  if (activeTab === "serbest" && !free.length) update(randomPoints(50));
}));

/* ---------- 1 · üretim bandı ---------- */
const video = $("video");
const bant = $("bantCanvas").getContext("2d");
const frame = document.createElement("canvas");
let still = null, looping = false, critical = false, events = 0, objectUrl = null, audio = null;

function beep() {
  if (!$("sound").checked) return;
  audio = audio || new AudioContext();
  const oscillator = audio.createOscillator(), gain = audio.createGain();
  oscillator.frequency.value = 880; gain.gain.value = 0.15;
  oscillator.connect(gain).connect(audio.destination);
  oscillator.start(); oscillator.stop(audio.currentTime + 0.18);
}

function source() { return still || (video.videoWidth ? video : null); }

/* Kare yakalanır, analiz edilir ve AYNI kare sonucuyla birlikte çizilir. */
async function analyzeOnce() {
  const image = source();
  if (!image) return;
  const width = image.videoWidth || image.width, height = image.videoHeight || image.height;
  const scale = Math.min(1, W / width, H / height);
  frame.width = Math.round(width * scale); frame.height = Math.round(height * scale);
  frame.getContext("2d").drawImage(image, 0, 0, frame.width, frame.height);
  const blob = await new Promise((done) => frame.toBlob(done, "image/jpeg", 0.9));
  const result = await post(`/api/frame?threshold=${$("threshold").value}`, blob);
  drawFrame(result);
}

function drawFrame(r) {
  const canvas = $("bantCanvas");
  if (canvas.width !== frame.width || canvas.height !== frame.height) {
    canvas.width = frame.width; canvas.height = frame.height;
  }
  bant.drawImage(frame, 0, 0);
  const isCritical = r.status !== "Normal";
  polygon(bant, r.hull, GREEN, 3, "rgba(18,135,90,0.07)");
  if (r.pair) {
    line(bant, r.pair[0], r.pair[1], RED, isCritical ? 7 : 3);
    const mid = [(r.pair[0][0] + r.pair[1][0]) / 2, (r.pair[0][1] + r.pair[1][1]) / 2];
    bant.font = "bold 18px sans-serif"; bant.fillStyle = RED;
    bant.fillText(`${r.distance.toFixed(0)} px`, mid[0] + 8, mid[1] - 8);
    if (isCritical) r.pair.forEach((p) => { bant.strokeStyle = RED; bant.lineWidth = 3; bant.beginPath(); bant.arc(p[0], p[1], 55, 0, 7); bant.stroke(); });
  }
  r.centers.forEach((p) => dot(bant, p));
  if (isCritical && !critical) { events += 1; beep(); }
  critical = isCritical;
  $("alarm").hidden = !isCritical;
  $("sCount").textContent = r.centers.length;
  $("sDistance").textContent = r.distance === null ? "–" : `${r.distance.toFixed(1)} px`;
  $("sStatus").textContent = isCritical ? "Kritik" : "Normal";
  $("sStatus").style.color = isCritical ? RED : GREEN;
  $("sArea").textContent = `%${r.area_percentage.toFixed(1)}`;
  $("sTime").textContent = `${r.algorithm_ms.toFixed(2)} ms`;
  $("sEvents").textContent = events;
}

async function videoLoop() {
  if (looping) return;
  looping = true;
  while (!video.paused) {
    try { await analyzeOnce(); }
    catch (error) { console.error(error); pauseVideo(); $("sStatus").textContent = "Sunucu yok"; }
    await new Promise(requestAnimationFrame);
  }
  looping = false;
}
function pauseVideo() { video.pause(); $("play").textContent = "▶ Oynat"; }
$("play").addEventListener("click", async () => {
  if (still) return;
  if (!video.paused) return pauseVideo();
  await video.play();
  $("play").textContent = "⏸ Durdur";
  videoLoop();
});
video.addEventListener("loadeddata", () => analyzeOnce().catch(console.error));
$("threshold").addEventListener("input", () => {
  $("thresholdValue").textContent = $("threshold").value;
  if (video.paused) analyzeOnce().catch(console.error);
});

async function loadDefault() {
  pauseVideo(); still = null; events = 0; critical = false;
  const response = await fetch("/video/bant.mp4");
  setVideo(await response.blob());
}
function setVideo(blob) {
  if (objectUrl) URL.revokeObjectURL(objectUrl);
  objectUrl = URL.createObjectURL(blob);
  video.src = objectUrl; video.load();
}
$("defaultVideo").addEventListener("click", loadDefault);
$("upload").addEventListener("change", async () => {
  const file = $("upload").files[0];
  if (!file) return;
  pauseVideo(); events = 0; critical = false;
  if (file.type.startsWith("image/")) {
    still = await createImageBitmap(file);
    analyzeOnce().catch(console.error);
  } else {
    still = null; setVideo(file);
  }
  $("upload").value = "";
});
loadDefault().catch(console.error);

/* ---------- 2 · insan mı algoritma mı ---------- */
const oyunCanvas = $("oyunCanvas"), oyun = oyunCanvas.getContext("2d");
let round = null, human = 0, machine = 0;

function drawGame() {
  oyun.clearRect(0, 0, W, H);
  if (!round) return;
  if (round.done) {
    line(oyun, round.best[0], round.best[1], RED, 5);
    round.best.forEach((p) => { oyun.strokeStyle = RED; oyun.lineWidth = 2; oyun.beginPath(); oyun.arc(p[0], p[1], 20, 0, 7); oyun.stroke(); });
  }
  round.points.forEach((p) => dot(oyun, p, INK, 6));
  round.picked.forEach((p) => dot(oyun, p, AMBER, 10));
  if (round.picked.length === 2) line(oyun, round.picked[0], round.picked[1], AMBER, 3, [8, 6]);
}

async function newRound() {
  const points = randomPoints(Number($("gameSize").value));
  const data = await post("/api/points", { points });
  const answer = data.methods[1];
  round = { points, picked: [], best: answer.pair, d: answer.distance, ms: answer.ms, done: false, start: performance.now() };
  $("gTime").textContent = "–"; $("gAlgo").textContent = "gizli"; $("gResult").textContent = "";
  drawGame();
}

function finishRound(gaveUp) {
  if (!round || round.done) return;
  round.done = true;
  const seconds = (performance.now() - round.start) / 1000;
  const own = round.picked.length === 2 ? distance(...round.picked) : Infinity;
  const won = !gaveUp && own <= round.d + 1e-9;
  if (won) human += 1; else machine += 1;
  $("gTime").textContent = `${seconds.toFixed(1)} s`;
  $("gAlgo").textContent = `${round.ms.toFixed(2)} ms`;
  $("gScore").textContent = `${human} : ${machine}`;
  $("gResult").textContent = won ? "Doğru, en yakın çifti buldun."
    : gaveUp ? `Doğru cevap ${round.d.toFixed(1)} px.`
      : `Seninki ${own.toFixed(1)} px, en yakını ${round.d.toFixed(1)} px.`;
  drawGame();
}
oyunCanvas.addEventListener("click", (event) => {
  if (!round || round.done) return;
  const at = canvasPoint(oyunCanvas, event);
  const nearest = round.points.reduce((a, b) => (distance(at, a) < distance(at, b) ? a : b));
  if (distance(at, nearest) > 30 || round.picked.includes(nearest)) return;
  round.picked.push(nearest);
  if (round.picked.length === 2) finishRound(false); else drawGame();
});
$("newRound").addEventListener("click", () => newRound().catch(console.error));
$("giveUp").addEventListener("click", () => finishRound(true));

/* ---------- 3 · adım adım ---------- */
const adim = $("adimCanvas").getContext("2d");
let trace = null, stepPoints = [], position = 0, timer = null;

function spreadPoints(n) {
  const points = [];
  while (points.length < n) {
    const [p] = randomPoints(1, 50);
    if (points.every((q) => distance(p, q) > 55)) points.push(p);
  }
  return points;
}
async function loadTrace(fresh) {
  stopAuto();
  if (fresh || !stepPoints.length) stepPoints = spreadPoints(16);
  trace = await post("/api/trace", { points: stepPoints, algorithm: $("algorithm").value });
  position = 0; drawStep();
}
function drawStep() {
  adim.clearRect(0, 0, W, H);
  const algorithm = $("algorithm").value, total = trace.events.length;
  const finished = position === total;
  const e = finished ? null : trace.events[position];
  let text = "";
  if (algorithm === "cift") {
    let best = null;
    trace.events.slice(0, position + 1).forEach((v) => {
      if (v.tip === "taban" || v.tip === "serit" || v.tip === "daha_iyi") {
        const d = distance(v.a, v.b);
        if (!best || d < best.d) best = { a: v.a, b: v.b, d };
      }
      if (v.tip === "bol") line(adim, [v.x - 0.5, 0], [v.x - 0.5, H], "#b9c4d2", 1, [6, 6]);
    });
    if (e && e.tip === "bol") {
      adim.fillStyle = "rgba(42,120,214,0.08)"; adim.fillRect(e.sol - 15, 0, e.sag - e.sol + 30, H);
      line(adim, [e.x, 0], [e.x, H], BLUE, 4);
      text = "BÖL: Noktalar x koordinatına göre sıralı. Ortadan ikiye ayrılıyor; iki yarı ayrı ayrı çözülecek.";
    } else if (e && e.tip === "taban") {
      adim.fillStyle = "rgba(224,138,0,0.12)"; adim.fillRect(e.sol - 15, 0, e.sag - e.sol + 30, H);
      text = `TABAN DURUMU: 3 veya daha az nokta kaldı, doğrudan karşılaştırılır. Bu parçanın en yakını ${e.d.toFixed(1)} px.`;
    } else if (e && e.tip === "serit") {
      adim.fillStyle = "rgba(18,135,90,0.14)"; adim.fillRect(e.x - e.d, 0, 2 * e.d, H);
      line(adim, [e.x, 0], [e.x, H], GREEN, 3);
      e.noktalar.forEach((p) => dot(adim, p, GREEN, 11));
      text = `BİRLEŞTİR: İki yarının en iyisi d = ${e.d.toFixed(1)} px. Daha yakın bir çift ancak çizginin iki yanındaki d genişliğindeki şeritte olabilir.`;
    } else if (e && e.tip === "karsilastir") {
      line(adim, e.a, e.b, AMBER, 3, [6, 4]);
      text = `Karşılaştır: ${distance(e.a, e.b).toFixed(1)} px`;
    } else if (e) {
      text = `Şeritte daha yakın bir çift bulundu: ${e.d.toFixed(1)} px`;
    }
    if (finished) best = { a: trace.result[0][0], b: trace.result[0][1], d: trace.result[1] };
    if (best) line(adim, best.a, best.b, RED, finished ? 6 : 3);
    if (finished) text = `SONUÇ: En yakın çift ${best.d.toFixed(1)} px. Bütün çiftler yerine yalnızca gerekli olanlar karşılaştırıldı.`;
  } else if (algorithm === "sinir") {
    const done = trace.events.slice(0, position);
    done.slice(-4).forEach((v) => polygon(adim, v.sinir, "#b9c4d2", 2));
    if (e) {
      adim.fillStyle = "rgba(42,120,214,0.08)"; adim.fillRect(e.sol - 15, 0, e.sag - e.sol + 30, H);
      polygon(adim, e.sinir, e.tip === "taban" ? AMBER : GREEN, 4, "rgba(18,135,90,0.10)");
      text = e.tip === "taban" ? "TABAN DURUMU: En fazla 3 noktalı küçük parçanın sınırı doğrudan bulunur."
        : "BİRLEŞTİR: Sol ve sağ sınır tek sınır olur; içe dönen köşeler atılır, ortak teğetler kalır.";
    } else {
      polygon(adim, trace.result, GREEN, 5, "rgba(18,135,90,0.10)");
      text = `SONUÇ: ${trace.result.length} köşeli dışbükey sınır.`;
    }
  } else {
    const current = e ? e.sinir : trace.result;
    if (e) {
      current.slice(1).forEach((p, i) => line(adim, current[i], p, GREEN, 4));
      dot(adim, e.nokta, AMBER, 12);
      text = `Yeni nokta yığına eklendi. Sağa dönüş yapan köşeler yığından çıkarıldı. Yığında ${current.length} nokta var.`;
    } else {
      polygon(adim, current, GREEN, 5, "rgba(18,135,90,0.10)");
      text = `SONUÇ: ${current.length} köşeli dışbükey sınır.`;
    }
  }
  stepPoints.forEach((p) => dot(adim, p, INK, 6));
  $("explain").textContent = text;
  $("stepNumber").textContent = `${position + 1} / ${total + 1}`;
}
function stopAuto() { clearInterval(timer); timer = null; $("stepAuto").textContent = "Otomatik"; }
function move(by) {
  if (!trace) return;
  position = Math.max(0, Math.min(trace.events.length, position + by));
  drawStep();
  if (position === trace.events.length) stopAuto();
}
$("stepNext").addEventListener("click", () => move(1));
$("stepBack").addEventListener("click", () => move(-1));
$("stepAuto").addEventListener("click", () => {
  if (timer) return stopAuto();
  $("stepAuto").textContent = "Durdur";
  timer = setInterval(() => move(1), 700);
});
$("stepNew").addEventListener("click", () => loadTrace(true).catch(console.error));
$("algorithm").addEventListener("change", () => loadTrace(false).catch(console.error));
loadTrace(true).catch(console.error);

/* ---------- 4 · yarış ---------- */
const yaris = $("yarisCanvas").getContext("2d");
let racing = 0;

function drawRace(data, elapsed, scale) {
  yaris.clearRect(0, 0, W, H);
  data.points.forEach(([x, y]) => dot(yaris, [30 + x * 900, 20 + y * 200], "#9aa8ba", 1.6));
  const lanes = [["Brute Force · O(n²)", data.brute_ms, data.brute_count, RED, 290],
    ["Böl ve Yönet · O(n log n)", data.divide_ms, data.divide_count, GREEN, 420]];
  lanes.forEach(([name, ms, count, color, y]) => {
    const progress = Math.min(1, elapsed / (ms * scale) + 1e-9);
    yaris.fillStyle = INK; yaris.font = "bold 22px sans-serif"; yaris.fillText(name, 30, y - 14);
    yaris.fillStyle = "#e8edf3"; yaris.fillRect(30, y, 900, 36);
    yaris.fillStyle = color; yaris.fillRect(30, y, 900 * progress, 36);
    yaris.fillStyle = INK; yaris.font = "18px sans-serif";
    yaris.fillText(`${Math.round(count * progress).toLocaleString("tr-TR")} mesafe hesabı`, 30, y + 62);
    if (progress === 1) { yaris.font = "bold 18px sans-serif"; yaris.fillText(`✓ Bitti: ${ms.toFixed(1)} ms`, 760, y + 62); }
  });
}
$("raceStart").addEventListener("click", async () => {
  const id = ++racing;
  $("raceStart").disabled = true; $("raceResult").textContent = "Ölçülüyor…";
  try {
    const data = await post("/api/race", { n: Number($("raceSize").value), seed: Math.floor(Math.random() * 1e6) });
    const scale = 6000 / data.brute_ms, start = performance.now();
    $("raceResult").textContent = "Yarış sürüyor…";
    const tick = () => {
      const elapsed = performance.now() - start;
      drawRace(data, elapsed, scale);
      if (id === racing && elapsed < 6000) return requestAnimationFrame(tick);
      drawRace(data, 6000, scale);
      $("raceResult").textContent = `Böl ve Yönet ${(data.brute_ms / data.divide_ms).toFixed(0)} kat hızlı. `
        + `İki sonuç ${data.same ? "birebir aynı ✓" : "FARKLI!"}`;
      $("raceStart").disabled = false;
    };
    requestAnimationFrame(tick);
  } catch (error) {
    $("raceResult").textContent = error.message; $("raceStart").disabled = false;
  }
});

/* ---------- 5 · serbest deneme ---------- */
const serbestCanvas = $("serbestCanvas"), serbest = serbestCanvas.getContext("2d");
let free = [], request = 0;

async function drawFree() {
  const id = ++request;
  const data = free.length >= 2 ? await post("/api/points", { points: free }) : null;
  if (id !== request) return;
  serbest.clearRect(0, 0, W, H);
  if (data) {
    polygon(serbest, data.hull, GREEN, 3, "rgba(18,135,90,0.07)");
    line(serbest, ...data.methods[1].pair, RED, 4);
    data.methods[1].pair.forEach((p) => dot(serbest, p, RED, 8));
  }
  free.forEach((p) => dot(serbest, p, INK, free.length > 200 ? 2.5 : 5));
  $("methods").innerHTML = data ? "<tr><th>Yöntem</th><th>Mesafe</th><th>Süre</th></tr>" + data.methods
    .map((m) => `<tr><td>${m.name}</td><td>${m.distance.toFixed(2)}</td><td>${m.ms.toFixed(2)} ms</td></tr>`).join("") : "";
  $("hullInfo").textContent = data ? `${free.length} nokta · sınır ${data.hull.length} köşe · Graham ${data.graham_ms.toFixed(2)} ms · `
    + `Böl ve Yönet ${data.hull_dc_ms.toFixed(2)} ms · ${data.hulls_match ? "iki sınır aynı ✓" : "FARKLI!"}` : "";
}
const update = (points) => { free = points; drawFree().catch(console.error); };
serbestCanvas.addEventListener("click", (event) => update([...free, canvasPoint(serbestCanvas, event)]));
$("random50").addEventListener("click", () => update(randomPoints(50)));
$("random500").addEventListener("click", () => update(randomPoints(500)));
$("clear").addEventListener("click", () => update([]));
$("circle").addEventListener("click", () => update(Array.from({ length: 60 }, (_, i) =>
  [Math.round(480 + 240 * Math.cos(i * Math.PI / 30)), Math.round(270 + 240 * Math.sin(i * Math.PI / 30))])));
$("cluster").addEventListener("click", () => update(randomPoints(5, 90).flatMap(([x, y]) =>
  Array.from({ length: 30 }, () => [Math.round(x + (Math.random() - 0.5) * 120), Math.round(y + (Math.random() - 0.5) * 120)]))));

/* Adres sonundaki #oyun, #adim gibi ekler doğrudan o sekmeyi açar. */
const wanted = document.querySelector(`nav button[data-tab="${location.hash.slice(1)}"]`);
if (wanted) wanted.click();
