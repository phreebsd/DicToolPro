"""Tests for move_to_recycle function."""

import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import mediasweep_pro as msp


class TestMoveToRecycle:
    def test_moves_file_to_recycle_folder(self, tmp_path):
        src = tmp_path / "photo.jpg"
        src.write_bytes(b"image data")
        recycle = str(tmp_path / "recycle_bin")

        dest, error = msp.move_to_recycle(str(src), recycle)

        assert error is None
        assert dest is not None
        assert os.path.exists(dest)
        assert not os.path.exists(str(src))
        assert os.path.basename(dest) == "photo.jpg"

    def test_creates_recycle_folder_if_missing(self, tmp_path):
        src = tmp_path / "doc.png"
        src.write_bytes(b"data")
        recycle = str(tmp_path / "new_recycle")

        assert not os.path.exists(recycle)
        dest, error = msp.move_to_recycle(str(src), recycle)

        assert error is None
        assert os.path.isdir(recycle)

    def test_handles_name_collision(self, tmp_path):
        recycle = str(tmp_path / "recycle")
        os.makedirs(recycle)

        # Create source file
        src = tmp_path / "conflict.jpg"
        src.write_bytes(b"new data")

        # Create existing file with same name in recycle
        existing = os.path.join(recycle, "conflict.jpg")
        with open(existing, "wb") as f:
            f.write(b"old data")

        dest, error = msp.move_to_recycle(str(src), recycle)

        assert error is None
        assert dest is not None
        # Should have a different name (timestamp appended)
        assert dest != existing
        assert os.path.exists(dest)
        # Original collision file should still exist
        assert os.path.exists(existing)

    def test_returns_error_for_nonexistent_source(self, tmp_path):
        recycle = str(tmp_path / "recycle")
        dest, error = msp.move_to_recycle("/nonexistent/file.jpg", recycle)
        assert dest is None
        assert error is not None
        assert isinstance(error, str)

    def test_preserves_file_content(self, tmp_path):
        content = b"important image content" * 100
        src = tmp_path / "preserve.jpg"
        src.write_bytes(content)
        recycle = str(tmp_path / "recycle")

        dest, error = msp.move_to_recycle(str(src), recycle)

        assert error is None
        with open(dest, "rb") as f:
            assert f.read() == content
