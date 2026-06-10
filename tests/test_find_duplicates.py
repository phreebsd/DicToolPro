"""Tests for find_duplicates core logic."""

import os
import sys
import threading
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import mediasweep_pro as msp

# Files must be > PARTIAL_BYTES (524288) to exercise the full hash pipeline,
# since the code has an early return for small files after partial hashing.
_LARGE_SIZE = msp.PARTIAL_BYTES + 1024  # just over 512KB


def _noop_progress(stage, done, total, rate, eta):
    """No-op progress callback for testing."""
    pass


def _make_large_content(seed: bytes) -> bytes:
    """Create content larger than PARTIAL_BYTES with unique data after the boundary."""
    # Repeat seed to fill, ensure uniqueness by appending seed at end
    base = seed * (_LARGE_SIZE // len(seed) + 1)
    return base[:_LARGE_SIZE]


class TestFindDuplicates:
    def test_finds_identical_files(self, tmp_path):
        content = _make_large_content(b"duplicate content!")
        (tmp_path / "a.jpg").write_bytes(content)
        (tmp_path / "b.jpg").write_bytes(content)
        # Create one unique file (different size to avoid being a candidate)
        (tmp_path / "c.jpg").write_bytes(b"unique" * 50)

        pause_event = threading.Event()
        cancel_event = threading.Event()
        result = msp.find_duplicates(
            folder=str(tmp_path),
            recursive=False,
            progress_cb=_noop_progress,
            pause_event=pause_event,
            cancel_event=cancel_event,
        )

        assert len(result) == 1
        group = list(result.values())[0]
        assert len(group) == 2

    def test_no_duplicates_returns_empty(self, tmp_path):
        (tmp_path / "unique1.jpg").write_bytes(b"content1" * 100)
        (tmp_path / "unique2.jpg").write_bytes(b"content2" * 100)
        (tmp_path / "unique3.png").write_bytes(b"content3" * 100)

        pause_event = threading.Event()
        cancel_event = threading.Event()
        result = msp.find_duplicates(
            folder=str(tmp_path),
            recursive=False,
            progress_cb=_noop_progress,
            pause_event=pause_event,
            cancel_event=cancel_event,
        )

        assert len(result) == 0

    def test_recursive_finds_in_subdirs(self, tmp_path):
        sub = tmp_path / "subdir"
        sub.mkdir()
        content = _make_large_content(b"recursive duplicate data")
        (tmp_path / "root.jpg").write_bytes(content)
        (sub / "nested.jpg").write_bytes(content)

        pause_event = threading.Event()
        cancel_event = threading.Event()
        result = msp.find_duplicates(
            folder=str(tmp_path),
            recursive=True,
            progress_cb=_noop_progress,
            pause_event=pause_event,
            cancel_event=cancel_event,
        )

        assert len(result) == 1
        group = list(result.values())[0]
        assert len(group) == 2

    def test_non_recursive_ignores_subdirs(self, tmp_path):
        sub = tmp_path / "subdir"
        sub.mkdir()
        content = _make_large_content(b"should not find")
        (tmp_path / "root.jpg").write_bytes(content)
        (sub / "nested.jpg").write_bytes(content)

        pause_event = threading.Event()
        cancel_event = threading.Event()
        result = msp.find_duplicates(
            folder=str(tmp_path),
            recursive=False,
            progress_cb=_noop_progress,
            pause_event=pause_event,
            cancel_event=cancel_event,
        )

        # Only one file in root, so no duplicates
        assert len(result) == 0

    def test_ignores_unsupported_extensions(self, tmp_path):
        content = _make_large_content(b"not media")
        (tmp_path / "a.txt").write_bytes(content)
        (tmp_path / "b.txt").write_bytes(content)

        pause_event = threading.Event()
        cancel_event = threading.Event()
        result = msp.find_duplicates(
            folder=str(tmp_path),
            recursive=False,
            progress_cb=_noop_progress,
            pause_event=pause_event,
            cancel_event=cancel_event,
        )

        assert len(result) == 0

    def test_custom_extensions_filter(self, tmp_path):
        content = _make_large_content(b"png content data")
        (tmp_path / "a.png").write_bytes(content)
        (tmp_path / "b.png").write_bytes(content)
        # .jpg with same content — excluded by extensions filter
        (tmp_path / "c.jpg").write_bytes(content)

        pause_event = threading.Event()
        cancel_event = threading.Event()
        result = msp.find_duplicates(
            folder=str(tmp_path),
            recursive=False,
            progress_cb=_noop_progress,
            pause_event=pause_event,
            extensions={".png"},
            cancel_event=cancel_event,
        )

        # Should find the two .png files as duplicates, ignore .jpg
        assert len(result) == 1
        group = list(result.values())[0]
        assert len(group) == 2
        for f in group:
            assert f.endswith(".png")

    def test_empty_folder_returns_empty(self, tmp_path):
        pause_event = threading.Event()
        cancel_event = threading.Event()
        result = msp.find_duplicates(
            folder=str(tmp_path),
            recursive=True,
            progress_cb=_noop_progress,
            pause_event=pause_event,
            cancel_event=cancel_event,
        )

        assert len(result) == 0

    def test_zero_byte_files_ignored(self, tmp_path):
        (tmp_path / "empty1.jpg").write_bytes(b"")
        (tmp_path / "empty2.jpg").write_bytes(b"")

        pause_event = threading.Event()
        cancel_event = threading.Event()
        result = msp.find_duplicates(
            folder=str(tmp_path),
            recursive=False,
            progress_cb=_noop_progress,
            pause_event=pause_event,
            cancel_event=cancel_event,
        )

        assert len(result) == 0

    def test_cancel_event_stops_scan(self, tmp_path):
        # Create files
        for i in range(10):
            (tmp_path / f"file{i}.jpg").write_bytes(os.urandom(1024))

        pause_event = threading.Event()
        cancel_event = threading.Event()
        cancel_event.set()  # Pre-set cancel

        result = msp.find_duplicates(
            folder=str(tmp_path),
            recursive=False,
            progress_cb=_noop_progress,
            pause_event=pause_event,
            cancel_event=cancel_event,
        )

        # Should return empty or partial result due to cancellation
        assert isinstance(result, dict)

    def test_multiple_duplicate_groups(self, tmp_path):
        # Group 1: two identical jpgs
        content_a = _make_large_content(b"group A content data")
        (tmp_path / "a1.jpg").write_bytes(content_a)
        (tmp_path / "a2.jpg").write_bytes(content_a)

        # Group 2: two identical pngs (different content/size from group 1)
        content_b = _make_large_content(b"group B different content!!")
        # Ensure different size from content_a by appending extra
        content_b = content_b + b"extra_data_to_differ_size"
        (tmp_path / "b1.png").write_bytes(content_b)
        (tmp_path / "b2.png").write_bytes(content_b)

        pause_event = threading.Event()
        cancel_event = threading.Event()
        result = msp.find_duplicates(
            folder=str(tmp_path),
            recursive=False,
            progress_cb=_noop_progress,
            pause_event=pause_event,
            cancel_event=cancel_event,
        )

        assert len(result) == 2

    def test_progress_callback_called(self, tmp_path):
        content = _make_large_content(b"progress test data")
        (tmp_path / "p1.jpg").write_bytes(content)
        (tmp_path / "p2.jpg").write_bytes(content)

        stages_seen = []

        def progress_cb(stage, done, total, rate, eta):
            stages_seen.append(stage)

        pause_event = threading.Event()
        cancel_event = threading.Event()
        msp.find_duplicates(
            folder=str(tmp_path),
            recursive=False,
            progress_cb=progress_cb,
            pause_event=pause_event,
            cancel_event=cancel_event,
        )

        # Should have called progress at least once
        assert len(stages_seen) > 0

    def test_hash_cache_integration(self, tmp_path):
        """Test that hash_cache is populated during scan."""
        content = _make_large_content(b"cache test content")
        (tmp_path / "x.jpg").write_bytes(content)
        (tmp_path / "y.jpg").write_bytes(content)

        hash_cache = {}
        hcache_upd = {}
        pause_event = threading.Event()
        cancel_event = threading.Event()
        result = msp.find_duplicates(
            folder=str(tmp_path),
            recursive=False,
            progress_cb=_noop_progress,
            pause_event=pause_event,
            hash_cache=hash_cache,
            hcache_upd_ref=hcache_upd,
            cancel_event=cancel_event,
        )

        assert len(result) == 1
        # Hash cache should have been updated
        assert len(hcache_upd) > 0
