"""Tests for cache/persistence functions."""

import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import mediasweep_pro as msp


class TestLoadSavePrefs:
    def test_save_and_load_roundtrip(self, cache_dir):
        data = {"last_folder": "C:\\Photos", "recursive": True, "threads": 16}
        msp.save_prefs(data)
        loaded = msp.load_prefs()
        assert loaded == data

    def test_load_returns_empty_dict_when_no_file(self, cache_dir):
        assert msp.load_prefs() == {}

    def test_save_overwrites_previous(self, cache_dir):
        msp.save_prefs({"key": "old"})
        msp.save_prefs({"key": "new"})
        assert msp.load_prefs() == {"key": "new"}

    def test_load_returns_empty_dict_on_corrupt_file(self, cache_dir):
        with open(msp.PREFS_FILE, "w") as f:
            f.write("not valid json{{{")
        assert msp.load_prefs() == {}


class TestSaveLoadCache:
    def test_save_and_load_roundtrip(self, cache_dir):
        folder = "C:\\TestPhotos"
        duplicates = {"hash1": ["file1.jpg", "file2.jpg"]}
        msp.save_cache(folder, duplicates)
        loaded = msp.load_cache(folder=folder)
        assert loaded is not None
        assert loaded["duplicates"] == duplicates
        assert loaded["folder"] == msp._normalize_folder(folder)

    def test_load_nonexistent_returns_none(self, cache_dir):
        assert msp.load_cache(folder="C:\\NonExistent") is None

    def test_save_with_resolved(self, cache_dir):
        folder = "D:\\Media"
        duplicates = {"h1": ["a.jpg", "b.jpg"]}
        resolved = {"h1": "a.jpg"}
        msp.save_cache(folder, duplicates, resolved=resolved)
        loaded = msp.load_cache(folder=folder)
        assert loaded["resolved"] == resolved

    def test_save_preserves_existing_resolved(self, cache_dir):
        folder = "E:\\Pics"
        msp.save_cache(folder, {"h1": ["a.jpg", "b.jpg"]}, resolved={"h1": "keep"})
        # Save again without resolved — should preserve existing
        msp.save_cache(folder, {"h1": ["a.jpg", "b.jpg"]})
        loaded = msp.load_cache(folder=folder)
        assert loaded["resolved"] == {"h1": "keep"}

    def test_save_with_scanned_at(self, cache_dir):
        folder = "F:\\Test"
        msp.save_cache(folder, {}, scanned_at="2024-01-01 12:00:00")
        loaded = msp.load_cache(folder=folder)
        assert loaded["scanned_at"] == "2024-01-01 12:00:00"

    def test_load_by_cache_file_path(self, cache_dir):
        folder = "G:\\Direct"
        msp.save_cache(folder, {"h": ["x.jpg", "y.jpg"]})
        cache_file = msp.get_cache_file(folder)
        loaded = msp.load_cache(cache_file=cache_file)
        assert loaded is not None
        assert loaded["duplicates"] == {"h": ["x.jpg", "y.jpg"]}


class TestClearCache:
    def test_clear_removes_file(self, cache_dir):
        folder = "H:\\ToClear"
        msp.save_cache(folder, {"h": ["a", "b"]})
        cache_file = msp.get_cache_file(folder)
        assert os.path.exists(cache_file)
        msp.clear_cache(folder=folder)
        assert not os.path.exists(cache_file)

    def test_clear_nonexistent_no_error(self, cache_dir):
        msp.clear_cache(folder="Z:\\NoSuch")  # should not raise

    def test_clear_by_cache_file(self, cache_dir):
        folder = "I:\\ByFile"
        msp.save_cache(folder, {})
        path = msp.get_cache_file(folder)
        msp.clear_cache(cache_file=path)
        assert not os.path.exists(path)


class TestLoadResolved:
    def test_returns_resolved_dict(self, cache_dir):
        folder = "J:\\Resolved"
        msp.save_cache(folder, {"h1": ["a", "b"]}, resolved={"h1": "a"})
        assert msp.load_resolved(folder=folder) == {"h1": "a"}

    def test_returns_empty_dict_when_no_cache(self, cache_dir):
        assert msp.load_resolved(folder="Z:\\None") == {}


class TestSaveLoadPauseState:
    def test_save_and_load_roundtrip(self, cache_dir):
        msp.save_pause_state(
            folder="C:\\Scan",
            recursive=True,
            extensions_mode="images",
            all_paths=["a.jpg", "b.png"],
            completed_paths=["a.jpg"],
            file_stats_snap={"a.jpg": (1024, 1700000000), "b.png": (2048, 1700000001)},
            stage="hashing",
        )
        loaded = msp.load_pause_state()
        assert loaded is not None
        assert loaded["folder"] == "C:\\Scan"
        assert loaded["recursive"] is True
        assert loaded["extensions_mode"] == "images"
        assert loaded["all_paths"] == ["a.jpg", "b.png"]
        assert loaded["completed"] == ["a.jpg"]
        assert loaded["stage"] == "hashing"

    def test_load_returns_none_when_no_file(self, cache_dir):
        assert msp.load_pause_state() is None

    def test_clear_pause_state(self, cache_dir):
        msp.save_pause_state("X:\\", True, "all", ["f.jpg"], [], {"f.jpg": (100, 1)})
        msp.clear_pause_state()
        assert msp.load_pause_state() is None


class TestHashCache:
    def test_save_and_load_roundtrip(self, cache_dir):
        cache = {
            "C:\\photos\\img1.jpg": {"size": 1024, "mtime": 170000, "md5": "abc123"},
            "C:\\photos\\img2.jpg": {"size": 2048, "mtime": 170001, "md5": "def456"},
        }
        msp.save_hash_cache(cache)
        loaded = msp.load_hash_cache()
        assert loaded == cache

    def test_normalizes_slashes_on_load(self, cache_dir):
        # Save with forward slashes
        cache = {"C:/photos/img.jpg": {"size": 1024, "mtime": 1, "md5": "aaa"}}
        msp.save_hash_cache(cache)
        loaded = msp.load_hash_cache()
        # Should be normalized to backslashes
        assert "C:\\photos\\img.jpg" in loaded

    def test_load_returns_empty_dict_when_no_file(self, cache_dir):
        assert msp.load_hash_cache() == {}

    def test_load_returns_empty_dict_on_corrupt_file(self, cache_dir):
        with open(msp.HASH_CACHE_FILE, "w") as f:
            f.write("corrupted{{{")
        assert msp.load_hash_cache() == {}
