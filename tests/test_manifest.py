"""Tests for manifest functions: load_manifest, load_manifest_meta, save_manifest."""

import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import mediasweep_pro as msp


class TestLoadManifest:
    def test_loads_entries_from_new_format(self, cache_dir):
        data = {
            "total_size": 5000,
            "count": 2,
            "entries": [
                {"original": "a.jpg", "moved_to": "/recycle/a.jpg"},
                {"original": "b.jpg", "moved_to": "/recycle/b.jpg"},
            ],
        }
        with open(msp.RECYCLE_MANIFEST, "w") as f:
            json.dump(data, f)
        entries = msp.load_manifest()
        assert len(entries) == 2
        assert entries[0]["original"] == "a.jpg"

    def test_loads_entries_from_old_list_format(self, cache_dir):
        data = [
            {"original": "x.jpg", "moved_to": "/recycle/x.jpg"},
        ]
        with open(msp.RECYCLE_MANIFEST, "w") as f:
            json.dump(data, f)
        entries = msp.load_manifest()
        assert len(entries) == 1

    def test_returns_empty_list_when_no_file(self, cache_dir):
        assert msp.load_manifest() == []

    def test_returns_empty_list_on_corrupt_file(self, cache_dir):
        with open(msp.RECYCLE_MANIFEST, "w") as f:
            f.write("invalid json")
        assert msp.load_manifest() == []


class TestLoadManifestMeta:
    def test_returns_count_and_size_from_new_format(self, cache_dir):
        data = {"total_size": 12345, "count": 3, "entries": [{}, {}, {}]}
        with open(msp.RECYCLE_MANIFEST, "w") as f:
            json.dump(data, f)
        meta = msp.load_manifest_meta()
        assert meta["count"] == 3
        assert meta["total_size"] == 12345

    def test_returns_count_from_old_list_format(self, cache_dir):
        data = [{"a": 1}, {"b": 2}]
        with open(msp.RECYCLE_MANIFEST, "w") as f:
            json.dump(data, f)
        meta = msp.load_manifest_meta()
        assert meta["count"] == 2
        assert meta["total_size"] is None

    def test_returns_zeros_when_no_file(self, cache_dir):
        meta = msp.load_manifest_meta()
        assert meta["count"] == 0
        assert meta["total_size"] is None


class TestSaveManifest:
    def test_saves_entries_with_metadata(self, cache_dir):
        entries = [
            {"original": "a.jpg", "moved_to": "/recycle/a.jpg"},
            {"original": "b.jpg", "moved_to": "/recycle/b.jpg"},
        ]
        msp.save_manifest(entries, total_size=9999)
        with open(msp.RECYCLE_MANIFEST) as f:
            data = json.load(f)
        assert data["count"] == 2
        assert data["total_size"] == 9999
        assert data["entries"] == entries

    def test_calculates_size_when_not_provided(self, cache_dir, tmp_path):
        # Create actual files to calculate size from
        f1 = tmp_path / "recycled1.jpg"
        f1.write_bytes(b"x" * 100)
        entries = [{"original": "orig.jpg", "moved_to": str(f1)}]
        msp.save_manifest(entries)
        with open(msp.RECYCLE_MANIFEST) as f:
            data = json.load(f)
        assert data["total_size"] == 100

    def test_handles_missing_files_in_size_calculation(self, cache_dir):
        entries = [{"original": "a.jpg", "moved_to": "/nonexistent/a.jpg"}]
        msp.save_manifest(entries)
        with open(msp.RECYCLE_MANIFEST) as f:
            data = json.load(f)
        assert data["total_size"] == 0
        assert data["count"] == 1
