"""Tests for batch submission helpers and list_all_caches."""

import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import mediasweep_pro as msp


class TestSubmitBatched:
    def test_processes_all_items(self):
        items = list(range(10))
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = msp._submit_batched(executor, lambda x: x * 2, items)
        results = sorted(f.result() for f in futures)
        assert results == [0, 2, 4, 6, 8, 10, 12, 14, 16, 18]

    def test_empty_items(self):
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = msp._submit_batched(executor, lambda x: x, [])
        assert futures == []

    def test_single_item(self):
        with ThreadPoolExecutor(max_workers=1) as executor:
            futures = msp._submit_batched(executor, lambda x: x + 1, [5])
        assert futures[0].result() == 6


class TestSubmitStreaming:
    def test_processes_all_items(self):
        items = list(range(20))
        with ThreadPoolExecutor(max_workers=4) as executor:
            results = []
            for future in msp._submit_streaming(executor, lambda x: x * 3, items):
                results.append(future.result())
        assert sorted(results) == [i * 3 for i in range(20)]

    def test_empty_items(self):
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(msp._submit_streaming(executor, lambda x: x, []))
        assert results == []


class TestListAllCaches:
    def test_returns_empty_when_no_caches(self, cache_dir):
        result = msp.list_all_caches()
        assert result == []

    def test_finds_cache_files(self, cache_dir):
        # Create a cache file
        cache_file = os.path.join(cache_dir, "dedup_cache_PHOTOS_abc1234567.json")
        data = {
            "folder": "C:\\PHOTOS",
            "scanned_at": "2024-06-01 10:00:00",
            "last_loaded": "2024-06-02 10:00:00",
            "duplicates": {"h1": ["a.jpg", "b.jpg"], "h2": ["c.jpg", "d.jpg"]},
        }
        with open(cache_file, "w") as f:
            json.dump(data, f)

        result = msp.list_all_caches()
        assert len(result) == 1
        assert result[0]["folder"] == "C:\\PHOTOS"
        assert result[0]["n_groups"] == 2
        assert result[0]["scanned_at"] == "2024-06-01 10:00:00"

    def test_ignores_non_cache_files(self, cache_dir):
        # Create a file that doesn't match the pattern
        with open(os.path.join(cache_dir, "other_file.json"), "w") as f:
            json.dump({}, f)

        result = msp.list_all_caches()
        assert result == []

    def test_sorts_by_last_loaded_descending(self, cache_dir):
        for i, ts in enumerate(["2024-01-01", "2024-03-01", "2024-02-01"]):
            cache_file = os.path.join(cache_dir, f"dedup_cache_F{i}_{i:010d}a.json")
            data = {
                "folder": f"C:\\F{i}",
                "scanned_at": ts,
                "last_loaded": ts,
                "duplicates": {},
            }
            with open(cache_file, "w") as f:
                json.dump(data, f)

        result = msp.list_all_caches()
        assert len(result) == 3
        # Should be sorted most recent first
        assert result[0]["last_loaded"] == "2024-03-01"
        assert result[1]["last_loaded"] == "2024-02-01"
        assert result[2]["last_loaded"] == "2024-01-01"

    def test_handles_corrupt_cache_file(self, cache_dir):
        # One good file
        good = os.path.join(cache_dir, "dedup_cache_GOOD_0000000001.json")
        with open(good, "w") as f:
            json.dump({"folder": "GOOD", "scanned_at": "2024", "duplicates": {}}, f)
        # One corrupt file
        bad = os.path.join(cache_dir, "dedup_cache_BAD_0000000002.json")
        with open(bad, "w") as f:
            f.write("not json{{{")

        result = msp.list_all_caches()
        assert len(result) == 1
        assert result[0]["folder"] == "GOOD"
