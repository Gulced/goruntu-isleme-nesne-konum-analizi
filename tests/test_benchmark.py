import csv
import subprocess

import pytest

from src import benchmark


def test_worker_real_measurement_and_memory():
    for name in benchmark.ALGORITHMS:
        timing = benchmark.run_worker(name, 20, "time", 5)
        memory = benchmark.run_worker(name, 20, "memory", 5)
        assert timing["seconds"] >= 0 and timing["valid"]
        assert memory["peak_bytes"] > 0 and memory["valid"]


def test_csv_and_small_run(tmp_path):
    rows = benchmark.run_benchmarks((20,), repeats=2, timeout=5)
    assert len(rows) == len(benchmark.ALGORITHMS)
    assert all(row["durum"] == "tamamlandi" and row["tekrar_sayisi"] == 2 for row in rows)
    assert all(row["dogruluk"] == "gecti" for row in rows)
    path = tmp_path / "results.csv"
    benchmark.write_csv(rows, path)
    with path.open(encoding="utf-8", newline="") as file:
        data = list(csv.DictReader(file))
    assert len(data) == len(benchmark.ALGORITHMS) and data[0]["ortalama_s"] != ""
    assert set(data[0]) == set(benchmark.FIELDS)


def test_skipped_and_timeout_are_recorded(monkeypatch):
    def slow_worker(name, size, mode, timeout):
        raise subprocess.TimeoutExpired("test", timeout)
    monkeypatch.setattr(benchmark, "run_worker", slow_worker)
    rows = benchmark.run_benchmarks((20,), repeats=5, timeout=0.01, brute_limit=10)
    assert all(row["durum"] == "atlandi" for row in rows)
    assert "üst sınırı" in rows[0]["aciklama"]
    assert "süre sınırını" in rows[1]["aciklama"]
    assert all(row["ortalama_s"] == "" for row in rows)


def test_pilot_rejects_long_experiment(monkeypatch):
    monkeypatch.setattr(benchmark, "run_worker", lambda *args: {"seconds": 2, "valid": True})
    rows = benchmark.run_benchmarks((10,), repeats=5, max_estimated_seconds=1)
    assert all(row["durum"] == "atlandi" and "Pilot" in row["aciklama"] for row in rows)


def test_correctness_checks():
    points = [(0, 0), (2, 0), (2, 2), (0, 2), (1, 1)]
    assert benchmark.validate_result("Merge Sort", points, sorted(points))
    assert not benchmark.validate_result("Merge Sort", points, points)
    assert not benchmark.validate_result("Merge Sort", points, sorted(points)[:-1])
    assert benchmark.validate_result("Convex Hull - Graham Scan", points, [(0, 0), (2, 0), (2, 2), (0, 2)])
    assert not benchmark.validate_result("Convex Hull - Graham Scan", points, [(0, 0), (2, 0), (0, 2)])
    assert not benchmark.validate_result("Closest Pair - Brute Force", points, (((0, 0), (2, 0)), 1))


def test_distance_mismatch_is_detected(monkeypatch):
    def fake_worker(name, size, mode, timeout):
        result = {"seconds": 0.01, "peak_bytes": 10, "valid": True}
        if name.startswith("Closest Pair"):
            result["distance"] = 1 if name.endswith("Brute Force") else 2
        return result
    monkeypatch.setattr(benchmark, "run_worker", fake_worker)
    rows = benchmark.run_benchmarks((10,), repeats=1)
    assert rows[0]["dogruluk"] == rows[1]["dogruluk"] == "basarisiz"


def test_invalid_parameters():
    with pytest.raises(ValueError):
        benchmark.run_benchmarks((1,))
